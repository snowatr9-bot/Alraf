"""Pass 4 security tests on the new surfaces (real app, real ASGI client, real files)."""
import io
import os
import stat

from PIL import Image

from snowfx.api.app import create_app
from tests.asgi_client import Client, multipart
from tests.conftest import synth_scene


def _env(tmp_path):
    app = create_app(str(tmp_path / "d"), workers=1); anon = Client(app)
    anon.post("/api/setup", {"username": "admin1", "password": "a-long-password-1"})
    adm = Client(app, anon.post("/api/login", {"username": "admin1", "password": "a-long-password-1"}).json()["token"])
    return app, anon, adm


def _png():
    b = io.BytesIO(); Image.fromarray(synth_scene(320, 240, 3)).save(b, "PNG"); return b.getvalue()


def test_arabic_unicode_filename_roundtrip_and_hash_integrity(tmp_path):
    app, anon, adm = _env(tmp_path)
    inv = adm.post("/api/investigations", {"case_number": "ع-1", "title": "قضية"}).json()["id"]
    body, ct = multipart({"investigation_id": inv, "notes": "ملاحظة"}, "صورة_الدليل.png", _png())
    r = adm.post("/api/evidence/upload", raw=body, ctype=ct); assert r.status == 200
    ev = r.json(); assert ev["original_name"] == "صورة_الدليل.png" and "stored_rel_path" not in ev
    assert adm.post(f"/api/evidence/{ev['id']}/verify").json()["ok"] is True
    import hashlib
    assert ev["sha256"] == hashlib.sha256(_png()).hexdigest()           # original bytes preserved bit-for-bit


def test_tampered_evidence_is_detected_and_refused_by_new_endpoints(tmp_path):
    app, anon, adm = _env(tmp_path)
    inv = adm.post("/api/investigations", {"case_number": "T-1", "title": "t"}).json()["id"]
    body, ct = multipart({"investigation_id": inv, "notes": ""}, "a.png", _png())
    ev = adm.post("/api/evidence/upload", raw=body, ctype=ct).json()
    assert adm.get(f"/api/correlation/{ev['id']}").status == 200
    import glob
    path = [f for f in glob.glob(str(tmp_path / "d" / "**" / "*"), recursive=True) if os.path.isfile(f) and open(f, "rb").read() == _png()][0]
    os.chmod(path, stat.S_IWUSR | stat.S_IRUSR)
    with open(path, "ab") as fh:
        fh.write(b"\x00tamper")                                                  # change one byte-range of the stored original
    assert adm.post(f"/api/evidence/{ev['id']}/verify").json()["ok"] is False
    assert adm.get(f"/api/correlation/{ev['id']}").status >= 400                # correlation refuses to describe changed evidence
    assert any(e["action"] == "evidence.integrity_failure" or "integrity" in e["action"] for e in adm.get("/api/audit").json())
    assert adm.get("/api/audit/verify").json()["ok"] is True                     # the audit chain itself is intact and recorded the event


def test_ai_enable_requires_admin_and_unknown_model_cannot_be_enabled(tmp_path):
    app, anon, adm = _env(tmp_path)
    adm.post("/api/users", {"username": "analyst1", "password": "another-long-pass", "role": "analyst"})
    an = Client(app, anon.post("/api/login", {"username": "analyst1", "password": "another-long-pass"}).json()["token"])
    assert an.get("/api/ai/models").status == 200                                # read-only status visible to analysts
    assert an.post("/api/ai/models/trufor/enable", {"enabled": True}).status == 403
    assert adm.post("/api/ai/models/../../etc/passwd/enable", {"enabled": True}).status in (400, 404, 405)
    assert not os.path.exists(os.path.join(str(tmp_path / "d"), "ai_config.json"))   # denied calls changed nothing
