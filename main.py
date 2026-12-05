"""Nevo Space - self-hosted cloud storage. Run: python main.py  (add --lan for your Wi-Fi)"""
import argparse, asyncio, hashlib, hmac, os, re, secrets, shutil, sqlite3, time
from contextlib import closing
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.requests import ClientDisconnect

BASE = Path(__file__).resolve().parent
DB = Path(os.environ.get("NEVO_DB", BASE / "database.db"))
MAX_CHUNK = 16 * 1024 * 1024
RESERVE = 200 * 1024 * 1024          # always leave this much free on a drive
SESSION_SECONDS = 7 * 24 * 3600
FOLDER, TMP = "NevoSpace", ".nevo_tmp"


def query(sql, args=()):
    with closing(sqlite3.connect(DB, timeout=30)) as con:
        con.row_factory = sqlite3.Row
        with con:
            return con.execute(sql, args).fetchall()


for statement in (
    "CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT)",
    "CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, expires REAL)",
    "CREATE TABLE IF NOT EXISTS drives(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, path TEXT UNIQUE, public INTEGER)",
    "CREATE TABLE IF NOT EXISTS uploads(id TEXT PRIMARY KEY, drive INTEGER, name TEXT, size INTEGER, fingerprint TEXT)",
):
    query(statement)

SETUP_CODE = secrets.token_hex(4)
login_lock, init_lock = asyncio.Lock(), asyncio.Lock()
busy: set[str] = set()               # upload ids currently being written
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def security(request: Request, call_next):
    # A custom header cannot be sent cross-site without CORS permission, which we never grant.
    if request.method not in ("GET", "HEAD") and request.headers.get("x-nevo") != "1":
        return JSONResponse({"detail": "Request blocked"}, 403)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'"
    response.headers["Cache-Control"] = "no-store"
    return response


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def hash_password(password, salt):
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex()


def stored_password():
    rows = query("SELECT value FROM settings WHERE key='password'")
    return rows[0]["value"] if rows else None


def signed_in(request: Request):
    token = request.cookies.get("nevo")
    return bool(token and query("SELECT 1 FROM sessions WHERE token=? AND expires>?", (digest(token), time.time())))


def owner(request: Request):
    if not signed_in(request):
        raise HTTPException(401, "Sign in to continue")


def start_session(request, response):
    token = secrets.token_urlsafe(32)
    query("DELETE FROM sessions WHERE expires<?", (time.time(),))
    query("INSERT INTO sessions VALUES(?,?)", (digest(token), time.time() + SESSION_SECONDS))
    https = request.headers.get("x-forwarded-proto", request.url.scheme) == "https"
    response.set_cookie("nevo", token, max_age=SESSION_SECONDS, httponly=True, samesite="strict", secure=https)


class Setup(BaseModel):
    code: str
    password: str = Field(min_length=10, max_length=200)


class Login(BaseModel):
    password: str = Field(max_length=200)


class Drive(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    path: str = Field(min_length=1, max_length=1000)
    public: bool = False


class Visibility(BaseModel):
    public: bool


class NewUpload(BaseModel):
    drive: int
    name: str = Field(min_length=1, max_length=500)
    size: int = Field(ge=0, le=2**62)
    fingerprint: str = Field(max_length=100)


@app.get("/api/state")
def state(request: Request):
    return {"setup": stored_password() is None, "signedIn": signed_in(request)}


@app.post("/api/setup")
async def setup(body: Setup, request: Request, response: Response):
    async with login_lock:
        if stored_password():
            raise HTTPException(409, "Already set up")
        if not hmac.compare_digest(body.code.strip().encode(), SETUP_CODE.encode()):
            await asyncio.sleep(1)
            raise HTTPException(403, "Wrong setup code. Copy it from the server window.")
        salt = secrets.token_hex(16)
        query("INSERT INTO settings VALUES('password',?)", (salt + ":" + hash_password(body.password, salt),))
    start_session(request, response)
    return {"ok": True}


@app.post("/api/login")
async def login(body: Login, request: Request, response: Response):
    async with login_lock:           # one guess at a time, slow on failure
        saved = stored_password()
        if not saved:
            raise HTTPException(409, "Finish setup first")
        salt, expected = saved.split(":")
        if not hmac.compare_digest(hash_password(body.password, salt), expected):
            await asyncio.sleep(1.5)
            raise HTTPException(401, "Wrong password. Try again.")
    start_session(request, response)
    return {"ok": True}


@app.post("/api/logout")
def logout(request: Request, response: Response):
    query("DELETE FROM sessions WHERE token=?", (digest(request.cookies.get("nevo", "")),))
    response.delete_cookie("nevo")
    return {"ok": True}


def get_drive(drive_id, request, write=False):
    rows = query("SELECT * FROM drives WHERE id=?", (drive_id,))
    if not signed_in(request) and (write or not rows or not rows[0]["public"]):
        raise HTTPException(401, "Sign in to continue")
    if not rows:
        raise HTTPException(404, "Drive not found")
    return rows[0]


def root_of(drive):
    root = Path(drive["path"]) / FOLDER
    if not root.is_dir():
        raise HTTPException(503, "This drive is offline. Reconnect it and refresh.")
    return root


def clean_name(name):
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip().lstrip(".").rstrip(". ")
    if re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?", name):
        name = "_" + name
    if len(name.encode()) > 240:
        suffix = Path(name).suffix[:20]
        name = name.encode()[:220].decode(errors="ignore") + suffix
    return name or "file"


def file_in(drive, name):
    path = root_of(drive) / name
    if clean_name(name) != name or path.is_symlink() or not path.is_file():
        raise HTTPException(404, "File not found")
    return path


@app.get("/api/drives")
def drives(request: Request):
    mine = signed_in(request)
    result = []
    for d in query("SELECT * FROM drives ORDER BY id"):
        if not (mine or d["public"]):
            continue
        item = {"id": d["id"], "name": d["name"], "public": bool(d["public"]), "online": (Path(d["path"]) / FOLDER).is_dir()}
        if mine:
            item["path"] = d["path"]
            if item["online"]:
                usage = shutil.disk_usage(d["path"])
                # strings, so very large numbers survive the trip to the browser
                item.update(total=str(usage.total), used=str(usage.used), free=str(usage.free))
        result.append(item)
    return result


@app.post("/api/drives", dependencies=[Depends(owner)])
def add_drive(body: Drive):
    path = Path(body.path.strip().strip('"')).expanduser()
    if not path.is_absolute() or not path.is_dir():
        raise HTTPException(400, "Enter the full path of a folder or drive that exists, such as D:\\")
    path = path.resolve()
    if query("SELECT 1 FROM drives WHERE path=?", (str(path),)):
        raise HTTPException(409, "That location is already connected")
    try:
        (path / FOLDER / TMP).mkdir(parents=True, exist_ok=True)
    except OSError:
        raise HTTPException(400, "Nevo Space cannot write to that location")
    query("INSERT INTO drives(name,path,public) VALUES(?,?,?)", (body.name.strip(), str(path), body.public))
    return {"ok": True}


@app.patch("/api/drives/{drive_id}", dependencies=[Depends(owner)])
def set_visibility(drive_id: int, body: Visibility):
    query("UPDATE drives SET public=? WHERE id=?", (body.public, drive_id))
    return {"ok": True}


@app.delete("/api/drives/{drive_id}", dependencies=[Depends(owner)])
def disconnect(drive_id: int):
    query("DELETE FROM uploads WHERE drive=?", (drive_id,))
    query("DELETE FROM drives WHERE id=?", (drive_id,))
    return {"ok": True}             # files stay on disk


@app.get("/api/drives/{drive_id}/files")
def files(drive_id: int, request: Request, q: str = ""):
    result = []
    for entry in os.scandir(root_of(get_drive(drive_id, request))):
        if entry.is_file(follow_symlinks=False) and clean_name(entry.name) == entry.name and q.lower() in entry.name.lower():
            info = entry.stat()
            result.append({"name": entry.name, "size": str(info.st_size), "modified": info.st_mtime})
    return sorted(result, key=lambda f: -f["modified"])


@app.api_route("/api/drives/{drive_id}/download", methods=["GET", "HEAD"])
def download(drive_id: int, name: str, request: Request):
    path = file_in(get_drive(drive_id, request), name)
    return FileResponse(path, filename=name, media_type="application/octet-stream")  # supports Range


@app.delete("/api/drives/{drive_id}/files", dependencies=[Depends(owner)])
def delete_file(drive_id: int, name: str, request: Request):
    file_in(get_drive(drive_id, request, True), name).unlink()
    return {"ok": True}


def part_of(upload_id, request):
    rows = query("SELECT * FROM uploads WHERE id=?", (upload_id,))
    if not rows:
        raise HTTPException(404, "Upload not found. Choose the file again.")
    drive = get_drive(rows[0]["drive"], request, True)
    return rows[0], drive, root_of(drive) / TMP / (upload_id + ".part")


def finish(upload, drive, part):
    root, name = root_of(drive), upload["name"]
    stem, suffix, n = Path(name).stem, Path(name).suffix, 1
    while (root / name).exists():    # never overwrite an existing file
        name = clean_name(f"{stem} ({n}){suffix}")
        n += 1
    os.replace(part, root / name)
    query("DELETE FROM uploads WHERE id=?", (upload["id"],))
    return name


@app.post("/api/uploads", dependencies=[Depends(owner)])
async def new_upload(body: NewUpload, request: Request):
    async with init_lock:
        drive = get_drive(body.drive, request, True)
        tmp = root_of(drive) / TMP
        tmp.mkdir(exist_ok=True)
        name = clean_name(body.name)
        for row in query("SELECT * FROM uploads WHERE drive=? AND name=? AND size=? AND fingerprint=?",
                         (body.drive, name, body.size, body.fingerprint)):
            part = tmp / (row["id"] + ".part")
            if part.is_file():
                return {"id": row["id"], "offset": part.stat().st_size, "done": False}
            query("DELETE FROM uploads WHERE id=?", (row["id"],))
        if body.size > shutil.disk_usage(tmp).free - RESERVE:
            raise HTTPException(507, "Not enough free space on this drive")
        upload_id = secrets.token_hex(16)
        part = tmp / (upload_id + ".part")
        part.touch()
        query("INSERT INTO uploads VALUES(?,?,?,?,?)", (upload_id, body.drive, name, body.size, body.fingerprint))
        if body.size == 0:
            finish({"id": upload_id, "name": name}, drive, part)
        return {"id": upload_id, "offset": 0, "done": body.size == 0}


@app.put("/api/uploads/{upload_id}", dependencies=[Depends(owner)])
async def chunk(upload_id: str, offset: int, request: Request):
    if upload_id in busy:
        raise HTTPException(423, "This upload is already receiving data")
    busy.add(upload_id)
    try:
        upload, drive, part = part_of(upload_id, request)
        if not part.is_file() or part.stat().st_size != offset:
            raise HTTPException(409, "Upload position changed. Retrying.")
        received = 0
        try:
            with open(part, "ab") as out:
                async for data in request.stream():
                    received += len(data)
                    if received > MAX_CHUNK or offset + received > upload["size"]:
                        out.truncate(offset)
                        raise HTTPException(413, "Chunk is too large")
                    await asyncio.to_thread(out.write, data)
        except ClientDisconnect:
            raise HTTPException(400, "Connection lost")
        except OSError:
            raise HTTPException(507, "The drive could not save this data. Check free space (FAT32 has a 4 GB file limit).")
        position = offset + received
        done = position == upload["size"]
        if done:
            finish(upload, drive, part)
        return {"offset": position, "done": done}
    finally:
        busy.discard(upload_id)


@app.delete("/api/uploads/{upload_id}", dependencies=[Depends(owner)])
def cancel(upload_id: str, request: Request):
    if upload_id in busy:
        raise HTTPException(423, "Wait a moment, then cancel again")
    _, _, part = part_of(upload_id, request)
    part.unlink(missing_ok=True)
    query("DELETE FROM uploads WHERE id=?", (upload_id,))
    return {"ok": True}


app.mount("/", StaticFiles(directory=BASE / "static", html=True))

if __name__ == "__main__":
    import uvicorn
    args = argparse.ArgumentParser()
    args.add_argument("--lan", action="store_true", help="allow other devices on your network (plain HTTP)")
    args.add_argument("--port", type=int, default=8000)
    opts = args.parse_args()
    print(f"\n  NEVO SPACE  ->  http://localhost:{opts.port}")
    if not stored_password():
        print(f"  Setup code  ->  {SETUP_CODE}\n")
    uvicorn.run(app, host="0.0.0.0" if opts.lan else "127.0.0.1", port=opts.port)
