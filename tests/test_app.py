import os, sys, tempfile, time
from pathlib import Path

os.environ["NEVO_DB"] = str(Path(tempfile.mkdtemp()) / "test.db")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient

import main, security as sec

H = {"X-Nevo": "1"}
PW = "correct-horse-battery"


def client():
    return TestClient(main.app, base_url="http://localhost", headers=H)


@pytest.fixture(autouse=True)
def fresh():
    for table in ("settings", "logins", "drives", "uploads", "activity"):
        main.query(f"DELETE FROM {table}")
    sec._failures.clear()


@pytest.fixture
def me():
    c = client()
    assert c.post("/api/setup", json={"code": main.SETUP_CODE, "password": PW}).status_code == 200
    return c


def add(me, tmp_path, public=False):
    assert me.post("/api/drives", json={"name": "d", "path": str(tmp_path), "public": public}).status_code == 200
    return me.get("/api/drives").json()[-1]["id"]


def upload(me, drive, data, name="a.bin"):
    info = me.post("/api/uploads", json={"drive": drive, "name": name, "size": len(data), "fingerprint": "1"}).json()
    return me.put(f"/api/uploads/{info['id']}?offset=0", content=data)


def test_upload_download_delete(me, tmp_path):
    d = add(me, tmp_path)
    assert upload(me, d, b"hello world").json()["done"]
    url = f"/api/drives/{d}/download?name=a.bin"
    assert me.get(url).content == b"hello world"
    assert me.get(url, headers={"Range": "bytes=6-"}).content == b"world"
    assert client().get(url).status_code == 401
    assert me.delete(f"/api/drives/{d}/files?name=a.bin").status_code == 200


def test_traversal_links_and_hidden_files(me, tmp_path):
    d = add(me, tmp_path)
    (tmp_path / "secret").write_text("no")
    try:
        os.symlink(tmp_path / "secret", tmp_path / "NevoSpace" / "link")
    except OSError:
        pass  # Windows without link permission
    for name in ("../secret", "link", ".nevo_drive", "..", "/etc/passwd"):
        assert me.get(f"/api/drives/{d}/download", params={"name": name}).status_code == 404


def test_missing_disk_goes_offline(me, tmp_path):
    d = add(me, tmp_path)
    (tmp_path / "NevoSpace" / ".nevo_drive").unlink()
    assert me.get("/api/drives").json()[0]["online"] is False
    assert me.get(f"/api/drives/{d}/files").status_code == 503


def test_unmounted_wsl_drive_detected():
    assert sec.unmounted_wsl_path("/mnt/d/x", "5.15-microsoft", lambda p: False)
    assert not sec.unmounted_wsl_path("/mnt/d/x", "5.15-microsoft", lambda p: True)
    assert not sec.unmounted_wsl_path("/mnt/d/x", "6.1-generic", lambda p: False)


def test_lockout(me):
    sec.failed("testclient"); [sec.failed("testclient") for _ in range(4)]
    assert client().post("/api/login", json={"password": PW}).status_code == 429


def test_request_checks(me):
    assert TestClient(main.app, base_url="http://evil.example").get("/api/state").status_code == 400
    assert TestClient(main.app, base_url="http://localhost").post("/api/logout").status_code == 403
    assert client().post("/api/login", content=b"x" * 70000).status_code == 413
    assert client().get("/api/activity").status_code == 401


def test_two_step(me, monkeypatch):
    secret = me.post("/api/two-step/start", json={"password": PW}).json()["secret"]
    now = int(time.time() // 30)
    assert me.post("/api/two-step/confirm", json={"code": sec.totp(secret, now)}).status_code == 200
    assert client().post("/api/login", json={"password": PW}).status_code == 403
    assert client().post("/api/login", json={"password": PW, "code": sec.totp(secret, now)}).status_code == 403  # replay
    assert client().post("/api/login", json={"password": PW, "code": sec.totp(secret, now + 1)}).status_code == 200


def test_password_change_signs_out_others(me):
    other = client()
    assert other.post("/api/login", json={"password": PW}).status_code == 200
    assert me.post("/api/password", json={"password": PW, "new_password": "another-long-one"}).status_code == 200
    assert other.get("/api/activity").status_code == 401
    assert me.get("/api/activity").status_code == 200


def test_totp_standard_vector():
    assert sec.totp("GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ", 1) == "287082"


def test_cannot_publish_the_app(me, tmp_path, monkeypatch):
    # use a copy named like the real app folder, so the result does not depend on where the repo is checked out
    app = tmp_path / "NevoSpace"
    (app / "static").mkdir(parents=True)
    monkeypatch.setattr(main, "BASE", app)
    for path in (tmp_path, app):
        assert me.post("/api/drives", json={"name": "x", "path": str(path)}).status_code == 400


def test_names_are_safe_and_stable():
    for raw in (". notes.txt", " .x", "a" * 239 + " b", "x." + "\u00e9" * 200, "\u00e9" * 300 + ".txt"):
        name = main.clean_name(raw)
        assert main.clean_name(name) == name and len(name.encode()) <= 240 and not name.startswith((".", " "))


def test_long_duplicate_names(me, tmp_path):
    d = add(me, tmp_path)
    for _ in range(3):
        assert upload(me, d, b"x", "a" * 234 + ".txt").json()["done"]
    assert len(me.get(f"/api/drives/{d}/files").json()) == 3


@pytest.mark.skipif(os.name == "nt", reason="byte-string paths are a Linux and macOS case")
def test_odd_filename_does_not_break_listing(me, tmp_path):
    d = add(me, tmp_path)
    try:
        with open(os.fsencode(tmp_path / "NevoSpace") + b"/bad\xff", "wb"):
            pass
    except OSError:
        pytest.skip("file system refuses this name")
    assert me.get(f"/api/drives/{d}/files").status_code == 200


def test_outsiders_cannot_lock_out_the_computer(me):
    for n in range(sec.EVERYONE):
        sec.failed(f"10.0.0.{n}")
    assert sec.locked("8.8.8.8") and not sec.locked("127.0.0.1", True)
    assert sec.client_group("2001:db8::1") == sec.client_group("2001:db8::2")


def upload_in(me, drive, data, name, folder):
    info = me.post("/api/uploads", json={"drive": drive, "name": name, "size": len(data),
                                         "fingerprint": "f", "folder": folder})
    assert info.status_code == 200, info.text
    info = info.json()
    return info if info["done"] else me.put(f"/api/uploads/{info['id']}?offset=0", content=data).json()


def test_folder_upload_browse_download_delete(me, tmp_path):
    d = add(me, tmp_path)
    assert upload_in(me, d, b"one", "a.txt", "photos/2026/trip")["done"]
    assert upload_in(me, d, b"two", "b.txt", "photos")["done"]
    assert (tmp_path / "NevoSpace" / "photos" / "2026" / "trip" / "a.txt").read_bytes() == b"one"
    top = me.get(f"/api/drives/{d}/files").json()
    assert [(f["name"], f["type"]) for f in top] == [("photos", "folder")]
    inner = me.get(f"/api/drives/{d}/files", params={"path": "photos"}).json()
    assert [(f["name"], f["type"]) for f in inner] == [("2026", "folder"), ("b.txt", "file")]
    found = me.get(f"/api/drives/{d}/files", params={"q": "a.txt"}).json()
    assert found[0]["path"] == "photos/2026/trip"
    got = me.get(f"/api/drives/{d}/download", params={"name": "photos/2026/trip/a.txt"})
    assert got.content == b"one"
    assert me.get(f"/api/drives/{d}/download", params={"name": "photos"}).status_code == 404
    assert me.delete(f"/api/drives/{d}/files", params={"name": "photos"}).status_code == 200
    assert me.get(f"/api/drives/{d}/files").json() == []


def test_folder_paths_cannot_escape(me, tmp_path):
    d = add(me, tmp_path)
    (tmp_path / "secret.txt").write_text("no")
    assert upload_in(me, d, b"x", "x.txt", "../../escape")["done"]
    assert not (tmp_path / "escape").exists()
    for bad in ("..", "../secret.txt", "a/../../secret.txt", "/etc", "a\\..\\b", ".nevo_tmp"):
        assert me.get(f"/api/drives/{d}/files", params={"path": bad}).status_code == 404
        assert me.get(f"/api/drives/{d}/download", params={"name": bad}).status_code == 404
    assert me.delete(f"/api/drives/{d}/files", params={"name": ""}).status_code == 400
    assert me.delete(f"/api/drives/{d}/files", params={"name": ".."}).status_code == 404
    assert (tmp_path / "secret.txt").exists()


def test_file_in_the_way_of_a_folder(me, tmp_path):
    d = add(me, tmp_path)
    assert upload(me, d, b"x", "pics").json()["done"]
    r = me.post("/api/uploads", json={"drive": d, "name": "a.txt", "size": 1, "fingerprint": "g", "folder": "pics"})
    assert r.status_code == 400


def test_create_folder(me, tmp_path):
    d = add(me, tmp_path)
    assert me.post(f"/api/drives/{d}/folders", json={"path": "docs/work"}).status_code == 200
    assert (tmp_path / "NevoSpace" / "docs" / "work").is_dir()
    assert client().post(f"/api/drives/{d}/folders", json={"path": "x"}).status_code == 401


def test_connect_link_and_qr(me):
    assert client().get("/api/connect").status_code == 401
    assert me.put("/api/connect/custom", json={"url": "javascript:alert(1)"}).status_code == 400
    assert me.put("/api/connect/custom", json={"url": "https://files.example.com/"}).status_code == 200
    links = me.get("/api/connect").json()["links"]
    assert any(l["kind"] == "custom" and l["url"] == "https://files.example.com/" for l in links)
    qr = me.get("/api/connect/qr.svg", params={"url": "https://files.example.com/"})
    assert qr.status_code == 200 and qr.headers["content-type"].startswith("image/svg+xml") and b"<svg" in qr.content
    assert me.get("/api/connect/qr.svg", params={"url": "file:///etc/passwd"}).status_code == 400
