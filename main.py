"""Nevo Space - self-hosted cloud storage. Run: python main.py  (add --lan for your Wi-Fi)"""
import argparse, asyncio, getpass, hashlib, hmac, os, re, secrets, shutil, sqlite3, sys, time
from contextlib import closing
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.requests import ClientDisconnect

import security as sec

FROZEN = getattr(sys, "frozen", False)           # true inside the one-click app
BASE = Path(getattr(sys, "_MEIPASS", None) or Path(__file__).resolve().parent)
DATA = Path(sys.executable).resolve().parent if FROZEN else BASE   # database lives next to the app
DB = Path(os.environ.get("NEVO_DB", DATA / "database.db"))
MAX_CHUNK = 16 * 1024 * 1024
RESERVE = 200 * 1024 * 1024          # always leave this much free on a drive
SESSION_SECONDS = 7 * 24 * 3600
IDLE_SECONDS = 12 * 3600
MAX_JSON = 64 * 1024
FOLDER, TMP = "NevoSpace", ".nevo_tmp"


def query(sql, args=()):
    with closing(sqlite3.connect(DB, timeout=30)) as con:
        con.row_factory = sqlite3.Row
        with con:
            return con.execute(sql, args).fetchall()


for statement in (
    "CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT)",
    "DROP TABLE IF EXISTS sessions",
    "CREATE TABLE IF NOT EXISTS logins(token TEXT PRIMARY KEY, expires REAL, seen REAL)",
    "CREATE TABLE IF NOT EXISTS activity(id INTEGER PRIMARY KEY AUTOINCREMENT, at REAL, client TEXT, event TEXT)",
    "CREATE TABLE IF NOT EXISTS drives(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, path TEXT UNIQUE, public INTEGER)",
    "CREATE TABLE IF NOT EXISTS uploads(id TEXT PRIMARY KEY, drive INTEGER, name TEXT, size INTEGER, fingerprint TEXT)",
):
    query(statement)
if "marker" not in [c["name"] for c in query("PRAGMA table_info(drives)")]:
    query("ALTER TABLE drives ADD COLUMN marker TEXT")
if os.name != "nt":
    os.chmod(DB, 0o600)

SETUP_CODE = secrets.token_hex(8)
login_lock, init_lock = asyncio.Lock(), asyncio.Lock()
busy: set[str] = set()               # upload ids currently being written
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def guard_requests(request: Request, call_next):
    refusal = None
    if not sec.host_allowed(request.headers.get("host", "")):
        refusal = (400, "This address is not allowed. Add it to NEVO_HOSTS.")
    elif request.method not in ("GET", "HEAD"):
        # A custom header cannot be sent cross-site without CORS permission, which we never grant.
        length = request.headers.get("content-length", "0")
        if request.headers.get("x-nevo") != "1":
            refusal = (403, "Request blocked")
        elif not (request.method == "PUT" and request.url.path.startswith("/api/uploads/")) and (
                "transfer-encoding" in request.headers or not length.isdigit() or int(length) > MAX_JSON):
            refusal = (413, "Request is too large")
    response = JSONResponse({"detail": refusal[1]}, refusal[0]) if refusal else await call_next(request)
    response.headers.update({
        "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer",
        "Content-Security-Policy": "default-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
        "Cross-Origin-Resource-Policy": "same-origin", "Cross-Origin-Opener-Policy": "same-origin",
        "Permissions-Policy": "camera=(), microphone=(), geolocation=()", "Cache-Control": "no-store"})
    if is_https(request):
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
    return response


def is_https(request):
    return request.headers.get("x-forwarded-proto", request.url.scheme) == "https"


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def setting(key):
    rows = query("SELECT value FROM settings WHERE key=?", (key,))
    return rows[0]["value"] if rows else None


def save_setting(key, value):
    query("INSERT OR REPLACE INTO settings VALUES(?,?)", (key, value))


def client_of(request):
    return sec.client_group(request.client.host if request.client else "unknown")


def at_this_computer(request):
    return client_of(request) in ("127.0.0.1", "::1") and "x-forwarded-for" not in request.headers


def log(request, event):
    query("INSERT INTO activity(at,client,event) VALUES(?,?,?)", (time.time(), client_of(request), event[:300]))
    query("DELETE FROM activity WHERE id <= (SELECT MAX(id) FROM activity) - 1000")


def signed_in(request: Request):
    token = request.cookies.get("nevo")
    if not token:
        return False
    now, key = time.time(), digest(token)
    if not query("SELECT 1 FROM logins WHERE token=? AND expires>? AND seen>?", (key, now, now - IDLE_SECONDS)):
        return False
    query("UPDATE logins SET seen=? WHERE token=?", (now, key))
    return True


def owner(request: Request):
    if not signed_in(request):
        raise HTTPException(401, "Sign in to continue")


def start_session(request, response):
    token, now = secrets.token_urlsafe(32), time.time()
    query("DELETE FROM logins WHERE expires<? OR seen<?", (now, now - IDLE_SECONDS))
    query("INSERT INTO logins VALUES(?,?,?)", (digest(token), now + SESSION_SECONDS, now))
    response.set_cookie("nevo", token, max_age=SESSION_SECONDS, httponly=True, samesite="strict", secure=is_https(request))


async def verify_owner(request, password, code):
    """Check password (and two-step code if on). Used for sign-in and sensitive changes."""
    async with login_lock:
        client = client_of(request)
        if sec.locked(client, at_this_computer(request)):
            raise HTTPException(429, "Too many wrong attempts. Wait 15 minutes and try again.")
        saved = setting("password")
        if not saved:
            raise HTTPException(409, "Finish setup first")
        good = await asyncio.to_thread(sec.check_password, password, saved)
        secret, step = setting("totp"), None
        if good and secret:
            step = sec.match_totp(secret, code, int(setting("totp_last") or 0))
            good = step is not None
        if not good:
            sec.failed(client)
            log(request, "Failed sign-in or confirmation")
            await asyncio.sleep(1)
            raise HTTPException(403, "Wrong password or code. Try again.")
        if step is not None:
            save_setting("totp_last", str(step))
        sec.succeeded(client)


class Setup(BaseModel):
    code: str
    password: str = Field(min_length=10, max_length=200)


class Login(BaseModel):
    password: str = Field(max_length=200)
    code: str = Field(default="", max_length=20)


class NewPassword(Login):
    new_password: str = Field(min_length=10, max_length=200)


class Confirm(BaseModel):
    code: str = Field(max_length=20)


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
    return {"setup": setting("password") is None, "signedIn": signed_in(request), "twoStep": bool(setting("totp"))}


@app.post("/api/setup")
async def setup(body: Setup, request: Request, response: Response):
    async with login_lock:
        if setting("password"):
            raise HTTPException(409, "Already set up")
        if sec.locked(client_of(request), at_this_computer(request)):
            raise HTTPException(429, "Too many wrong attempts. Wait 15 minutes and try again.")
        if not hmac.compare_digest(body.code.strip().encode(), SETUP_CODE.encode()):
            sec.failed(client_of(request))
            await asyncio.sleep(1)
            raise HTTPException(403, "Wrong setup code. Copy it from the server window.")
        save_setting("password", sec.hash_password(body.password))
    start_session(request, response)
    log(request, "Password created")
    return {"ok": True}


@app.post("/api/login")
async def login(body: Login, request: Request, response: Response):
    await verify_owner(request, body.password, body.code)
    start_session(request, response)
    log(request, "Signed in")
    return {"ok": True}


@app.post("/api/logout")
def logout(request: Request, response: Response):
    query("DELETE FROM logins WHERE token=?", (digest(request.cookies.get("nevo", "")),))
    response.delete_cookie("nevo")
    return {"ok": True}


@app.post("/api/logout-all", dependencies=[Depends(owner)])
def logout_all(request: Request, response: Response):
    query("DELETE FROM logins")
    response.delete_cookie("nevo")
    log(request, "Signed out all devices")
    return {"ok": True}


@app.post("/api/password", dependencies=[Depends(owner)])
async def change_password(body: NewPassword, request: Request, response: Response):
    await verify_owner(request, body.password, body.code)
    save_setting("password", sec.hash_password(body.new_password))
    query("DELETE FROM logins")
    start_session(request, response)
    log(request, "Password changed")
    return {"ok": True}


@app.post("/api/two-step/start", dependencies=[Depends(owner)])
async def two_step_start(body: Login, request: Request):
    if setting("totp"):
        raise HTTPException(409, "Two-step sign-in is already on")
    await verify_owner(request, body.password, "")
    secret = sec.new_secret()
    save_setting("totp_pending", secret)
    return {"secret": secret}


@app.post("/api/two-step/confirm", dependencies=[Depends(owner)])
def two_step_confirm(body: Confirm, request: Request, response: Response):
    secret = setting("totp_pending")
    step = sec.match_totp(secret, body.code, 0) if secret else None
    if step is None:
        raise HTTPException(403, "That code did not match. Check your phone's clock and try the newest code.")
    save_setting("totp", secret)
    save_setting("totp_last", str(step))
    query("DELETE FROM settings WHERE key='totp_pending'")
    query("DELETE FROM logins")
    start_session(request, response)
    log(request, "Two-step sign-in turned on")
    return {"ok": True}


@app.post("/api/two-step/off", dependencies=[Depends(owner)])
async def two_step_off(body: Login, request: Request):
    await verify_owner(request, body.password, body.code)
    query("DELETE FROM settings WHERE key IN ('totp','totp_pending','totp_last')")
    log(request, "Two-step sign-in turned off")
    return {"ok": True}


@app.get("/api/activity", dependencies=[Depends(owner)])
def activity():
    return [dict(r) for r in query("SELECT at, client, event FROM activity ORDER BY id DESC LIMIT 50")]


def marker_of(path):
    try:
        file = Path(path) / FOLDER / ".nevo_drive"
        return None if file.is_symlink() else file.read_text().strip()[:64]
    except (OSError, UnicodeError):
        return None


def same(a, b):
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


def exposes_app(path):
    """True if serving path/NevoSpace would reveal or change the app or its database."""
    storage = Path(path) / FOLDER
    holds = any(same(storage, p) for target in (BASE, DB.resolve()) for p in (target, *target.parents))
    inside = any(same(p, BASE) for p in (storage, *storage.parents))
    return holds or inside


def is_online(drive):
    """The connected disk itself must be present, not just a folder with the same path."""
    if exposes_app(drive["path"]) or sec.unmounted_wsl_path(drive["path"]) or not (Path(drive["path"]) / FOLDER).is_dir():
        return False
    return bool(drive["marker"]) and marker_of(drive["path"]) == drive["marker"]


def adopt_drives():
    """Give drives connected by an earlier version their identity file."""
    for d in query("SELECT * FROM drives WHERE marker IS NULL"):
        root = Path(d["path"]) / FOLDER
        if root.is_dir() and not sec.unmounted_wsl_path(d["path"]):
            marker = marker_of(d["path"]) or secrets.token_hex(16)
            try:
                (root / ".nevo_drive").write_text(marker)
                query("UPDATE drives SET marker=? WHERE id=?", (marker, d["id"]))
            except OSError:
                pass


adopt_drives()


def get_drive(drive_id, request, write=False):
    rows = query("SELECT * FROM drives WHERE id=?", (drive_id,))
    if not signed_in(request) and (write or not rows or not rows[0]["public"]):
        raise HTTPException(401, "Sign in to continue")
    if not rows:
        raise HTTPException(404, "Drive not found")
    return rows[0]


def root_of(drive):
    root = Path(drive["path"]) / FOLDER
    if not is_online(drive) or root.is_symlink():
        raise HTTPException(503, "This drive is offline. Reconnect it and refresh.")
    return root


def trim(text, limit):
    return text.encode()[:limit].decode(errors="ignore")


def tidy(name):
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name.encode(errors="replace").decode())
    name = name.lstrip(". \t").rstrip(". ")
    if re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?", name):
        name = "_" + name
    if len(name.encode()) > 240:
        suffix = trim(Path(name).suffix, 40)
        name = trim(name, 240 - len(suffix.encode())) + suffix
    return name or "file"


def clean_name(name):
    """A safe file name. Applying it twice gives the same result."""
    while (result := tidy(name)) != name:
        name = result
    return name


def numbered(name, n):
    suffix = trim(Path(name).suffix, 40)
    stem = name[:len(name) - len(Path(name).suffix)]
    tail = f" ({n}){suffix}"
    return clean_name(trim(stem, 240 - len(tail.encode())) + tail)


def file_in(drive, name):
    root = root_of(drive)
    path = root / name
    # the exact listed name is required, so Windows short names cannot reach hidden files
    if clean_name(name) != name or name not in os.listdir(root) or path.is_symlink() or not path.is_file():
        raise HTTPException(404, "File not found")
    return path


@app.get("/api/drives")
def drives(request: Request):
    mine = signed_in(request)
    adopt_drives()                   # a legacy drive may have been plugged in after start
    result = []
    for d in query("SELECT * FROM drives ORDER BY id"):
        if not (mine or d["public"]):
            continue
        item = {"id": d["id"], "name": d["name"], "public": bool(d["public"]), "online": is_online(d)}
        if mine:
            item["path"] = d["path"]
            if item["online"]:
                usage = shutil.disk_usage(d["path"])
                # strings, so very large numbers survive the trip to the browser
                item.update(total=str(usage.total), used=str(usage.used), free=str(usage.free))
        result.append(item)
    return result


def local_path(text, windows=os.name == "nt", mounts="/mnt"):
    """Strip pasted quotes; under WSL, turn D:\\folder into /mnt/d/folder."""
    text = text.strip().strip("\"'").strip()
    match = re.fullmatch(r"([A-Za-z]):(?:[\\/](.*))?", text)
    if windows or not match:
        return text
    drive = Path(mounts) / match[1].lower()
    if not drive.is_dir():
        return text
    return str(drive / (match[2] or "").replace("\\", "/"))


@app.post("/api/drives", dependencies=[Depends(owner)])
def add_drive(body: Drive, request: Request):
    path = Path(local_path(body.path)).expanduser()
    if not path.is_absolute() or not path.is_dir():
        raise HTTPException(400, f"No folder found at {path}. Create it first, then enter its full path.")
    path = path.resolve()
    if sec.unmounted_wsl_path(str(path)):
        letter = str(path).split("/")[2]
        raise HTTPException(400, f"{letter.upper()}: is not connected to WSL. Run: sudo mount -t drvfs {letter.upper()}: /mnt/{letter}")
    if query("SELECT 1 FROM drives WHERE path=?", (str(path),)):
        raise HTTPException(409, "That location is already connected")
    if exposes_app(path):
        raise HTTPException(400, "That location holds the Nevo Space app itself. Choose another drive or folder.")
    try:
        if (path / FOLDER).is_symlink() or (path / FOLDER / TMP).is_symlink():
            raise HTTPException(400, "The NevoSpace folder there is a link. Remove it first.")
        (path / FOLDER / TMP).mkdir(parents=True, exist_ok=True)
        marker = marker_of(path) or secrets.token_hex(16)
        (path / FOLDER / ".nevo_drive").write_text(marker)
    except OSError:
        raise HTTPException(400, "Nevo Space cannot write to that location")
    query("INSERT INTO drives(name,path,public,marker) VALUES(?,?,?,?)", (body.name.strip(), str(path), body.public, marker))
    log(request, f"Connected {'public' if body.public else 'private'} drive {body.name.strip()}")
    return {"ok": True}


@app.patch("/api/drives/{drive_id}", dependencies=[Depends(owner)])
def set_visibility(drive_id: int, body: Visibility, request: Request):
    log(request, f"Drive {drive_id} made {'public' if body.public else 'private'}")
    query("UPDATE drives SET public=? WHERE id=?", (body.public, drive_id))
    return {"ok": True}


@app.delete("/api/drives/{drive_id}", dependencies=[Depends(owner)])
def disconnect(drive_id: int, request: Request):
    log(request, f"Disconnected drive {drive_id}")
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
    log(request, f"Deleted {name}")
    return {"ok": True}


def part_of(upload_id, request):
    rows = query("SELECT * FROM uploads WHERE id=?", (upload_id,))
    if not rows:
        raise HTTPException(404, "Upload not found. Choose the file again.")
    drive = get_drive(rows[0]["drive"], request, True)
    part = root_of(drive) / TMP / (upload_id + ".part")
    if part.is_symlink() or part.parent.is_symlink():
        raise HTTPException(503, "Unsafe temporary file on this drive")
    return rows[0], drive, part


def finish(upload, drive, part):
    root, name, n = root_of(drive), upload["name"], 1
    while os.path.lexists(root / name):    # never overwrite an existing file
        if n > 10000:
            raise HTTPException(409, "Too many files share this name. Rename it and try again.")
        name = numbered(upload["name"], n)
        n += 1
    os.replace(part, root / name)
    query("DELETE FROM uploads WHERE id=?", (upload["id"],))
    return name


@app.post("/api/uploads", dependencies=[Depends(owner)])
async def new_upload(body: NewUpload, request: Request):
    async with init_lock:
        drive = get_drive(body.drive, request, True)
        tmp = root_of(drive) / TMP
        if tmp.is_symlink():
            raise HTTPException(503, "The temporary folder on this drive is a link. Remove it.")
        tmp.mkdir(exist_ok=True)
        name = clean_name(body.name)
        for row in query("SELECT * FROM uploads WHERE drive=? AND name=? AND size=? AND fingerprint=?",
                         (body.drive, name, body.size, body.fingerprint)):
            part = tmp / (row["id"] + ".part")
            if part.is_file() and not part.is_symlink():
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
            log(request, f"Uploaded {finish(upload, drive, part)}")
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
    args.add_argument("--share", choices=("funnel", "serve"), help="turn on Tailscale sharing: funnel is public, serve is private")
    args.add_argument("--open", action="store_true", help="open the browser (always on in the one-click app)")
    args.add_argument("--no-browser", action="store_true")
    args.add_argument("--install", action="store_true", help="Windows: put a Nevo Space icon on the desktop")
    args.add_argument("--autostart", action="store_true", help="Windows: start Nevo Space when you sign in")
    args.add_argument("--reset-password", action="store_true", help="set a new password and turn two-step off")
    opts = args.parse_args()
    import launcher
    if opts.install or opts.autostart:
        extra = " ".join(a for a in sys.argv[1:] if a not in ("--install", "--autostart"))
        launcher.shortcuts(opts.install, opts.autostart, extra)
        raise SystemExit(0)
    if opts.reset_password:
        new = getpass.getpass("New password (10+ characters): ")
        if len(new) < 10 or new != getpass.getpass("Type it again: "):
            raise SystemExit("Not changed: too short or the two entries differ.")
        save_setting("password", sec.hash_password(new))
        query("DELETE FROM settings WHERE key IN ('totp','totp_pending','totp_last')")
        query("DELETE FROM logins")
        raise SystemExit("Password changed. Two-step sign-in is off. All devices signed out.")
    launcher.banner()
    print(f"  NEVO SPACE  ->  http://localhost:{opts.port}")
    if not setting("password"):
        print(f"  Setup code  ->  {SETUP_CODE}\n")
    launcher.after_start(opts.port, (FROZEN or opts.open) and not opts.no_browser, opts.share)
    uvicorn.run(app, host="0.0.0.0" if opts.lan else "127.0.0.1", port=opts.port, server_header=False)
