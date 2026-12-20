"""Al-Rafidain Essentials: only the Image Lab is real; the other labs are honest 'coming soon' contracts."""
import os

from snowfx import suite
from snowfx.api.app import create_app
from tests.asgi_client import Client


def _c(tmp_path, login=True):
    app = create_app(str(tmp_path / "d"), workers=1); c = Client(app)
    if login:
        c.post("/api/setup", {"username": "admin1", "password": "a-long-password-1"})
        c = Client(app, c.post("/api/login", {"username": "admin1", "password": "a-long-password-1"}).json()["token"])
    return c


def test_suite_lists_four_labs_one_available(tmp_path):
    j = _c(tmp_path, False).get("/api/suite").json()
    assert j["name_ar"] == "أساسيات الرافدين" and j["name"] == "Al-Rafidain Essentials"
    assert [l["id"] for l in j["labs"]] == ["image", "video", "file", "web"]
    assert [l["id"] for l in j["labs"] if l["state"] == "available"] == ["image"]


def test_unbuilt_labs_return_501_coming_soon_and_run_nothing(tmp_path):
    c = _c(tmp_path)
    for lab in ("file", "video", "web"):
        r = c.get(f"/api/labs/{lab}"); assert r.status == 501 and r.json()["state"] == "coming_soon" and "Coming soon" in r.json()["message"]
        r = c.post(f"/api/labs/{lab}/analyze", {"anything": 1}); assert r.status == 501 and r.json()["state"] == "coming_soon"
        assert "findings" not in r.json() and "result" not in r.json()
    assert c.get("/api/labs/nope").status == 404
    assert c.get("/api/labs/image").status == 200


def test_unbuilt_lab_post_requires_login(tmp_path):
    assert _c(tmp_path, False).post("/api/labs/video/analyze", {}).status in (401, 403)


def test_state_vocabulary_matches_feature_status():
    from snowfx import feature_status as FS
    ids = {f["id"]: f for f in FS.FEATURES}
    for l in suite.LABS:
        if l["state"] == "coming_soon":
            assert ids[f"lab.{l['id']}"]["state"] == "PLACEHOLDER"
