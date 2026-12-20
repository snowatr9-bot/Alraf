"""Upload limits and file-type policy (image-only; video is NOT supported and must be refused clearly)."""
import io, os

from PIL import Image

from snowfx.api.app import create_app
from tests.asgi_client import Client, multipart


def _png(n=64):
    b = io.BytesIO(); Image.new("RGB", (n, n), (10, 20, 30)).save(b, "PNG"); return b.getvalue()


def _client(tmp_path, max_mb=1):
    app = create_app(str(tmp_path / "d"), workers=1, max_upload_bytes=max_mb * 1024 * 1024)
    c = Client(app); c.post("/api/setup", {"username": "admin1", "password": "a-long-password-1"})
    c = Client(app, c.post("/api/login", {"username": "admin1", "password": "a-long-password-1"}).json()["token"])
    inv = c.post("/api/investigations", {"case_number": "T-1", "title": "t", "description": ""}).json()["id"]
    return c, inv


def up(c, inv, name, data):
    body, ct = multipart({"investigation_id": inv}, name, data); return c.post("/api/evidence/upload", raw=body, ctype=ct)


def test_valid_png_accepted(tmp_path):
    c, inv = _client(tmp_path); r = up(c, inv, "a.png", _png()); assert r.status == 200 and r.json()["detected_format"] == "png"


def test_video_files_refused_with_clear_status(tmp_path):
    c, inv = _client(tmp_path)
    mp4 = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom" + os.urandom(2000)
    avi = b"RIFF\x00\x10\x00\x00AVI LIST" + os.urandom(2000)
    for name, data in (("v.mp4", mp4), ("v.avi", avi), ("v.mov", mp4), ("v.mkv", b"\x1a\x45\xdf\xa3" + os.urandom(500))):
        r = up(c, inv, name, data); assert r.status == 415, (name, r.status, r.body[:100])


def test_over_limit_rejected_and_nothing_stored(tmp_path):
    c, inv = _client(tmp_path, max_mb=1)
    big = _png() + os.urandom(1_200_000)                                   # valid PNG prefix + 1.2 MB > 1 MB limit
    assert up(c, inv, "big.png", big).status == 413
    assert c.get("/api/evidence").json() == [] or c.get("/api/evidence").json().get("items", []) == []


def test_just_under_limit_is_not_refused_for_size(tmp_path):
    c, inv = _client(tmp_path, max_mb=1)
    r = up(c, inv, "ok.png", _png() + b"\x00" * 100_000)                   # trailing data: may be flagged by content rules but never as 413
    assert r.status != 413


def test_extension_signature_mismatch_and_traversal_names(tmp_path):
    c, inv = _client(tmp_path)
    assert up(c, inv, "a.jpg", _png()).status == 415                       # PNG bytes with .jpg extension
    assert up(c, inv, "noext", _png()).status == 415
    r = up(c, inv, "../../etc/passwd.png", _png()); assert r.status == 200
    ev = r.json(); assert ev["original_name"] == "../../etc/passwd.png"           # kept verbatim as evidence metadata (forensic fidelity)...
    root = os.path.realpath(str(tmp_path / "d"))
    stored = [os.path.join(dp, f) for dp, _, fs in os.walk(root) for f in fs]
    assert all(os.path.realpath(p).startswith(root) for p in stored) and not os.path.exists(str(tmp_path / "etc"))   # ...but never used as a path
    dl = c.get(f"/api/evidence/{ev['id']}/preview?original=1")
    assert dl.status in (200, 400, 404)
    if "content-disposition" in {k.lower() for k in dl.headers}:
        cd = [v for k, v in dl.headers.items() if k.lower() == "content-disposition"][0]; assert "/" not in cd and ".." not in cd.split("filename=")[-1]


def test_markup_in_file_name_cannot_inject_into_pdf(tmp_path):
    import subprocess, shutil
    c, inv = _client(tmp_path)
    name = '<img src="file:///etc/hostname"/><b>x</b> & y.png'
    r = up(c, inv, name, _png()); assert r.status == 200
    rep = c.post("/api/reports", {"investigation_id": inv, "lang": "en"}); assert rep.status == 200, rep.body[:200]
    exp = c.get("/api/exports").json(); pdf = [e for e in exp if e["name"].endswith(".pdf")][-1]["name"]
    path = os.path.join(str(tmp_path / "d"), "exports", pdf)
    if shutil.which("pdftotext"):
        txt = subprocess.run(["pdftotext", path, "-"], capture_output=True, text=True).stdout
        assert "<b>x</b>" in txt and "file:///etc/hostname" in txt                 # shown as literal text, not interpreted


def test_not_an_image_with_image_extension(tmp_path):
    c, inv = _client(tmp_path); assert up(c, inv, "x.png", b"#!/bin/sh\necho pwned\n").status == 415


def test_pixel_budget(tmp_path, monkeypatch):
    from snowfx.security import upload as U
    monkeypatch.setattr(U, "MAX_PIXELS", 1000)
    import snowfx.api.app as A; monkeypatch.setattr(A, "validate_upload", lambda p, n, max_pixels=1000: U.validate_upload(p, n, max_pixels))
    c, inv = _client(tmp_path); assert up(c, inv, "p.png", _png(64)).status == 413
