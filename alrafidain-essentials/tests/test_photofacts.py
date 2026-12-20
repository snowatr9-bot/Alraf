"""Photo facts card: device / capture time / location / hidden-data indicators, built only from existing engine results."""
import io, time

import numpy as np
from PIL import Image

from snowfx import photofacts as PF
from snowfx.api.app import create_app
from tests.asgi_client import Client, multipart


def _jpeg(exif=True, tail=b"", seed=3):
    im = Image.fromarray(np.random.default_rng(seed).integers(0, 255, (160, 160, 3), dtype=np.uint8))
    ex = Image.Exif()
    if exif:
        ex[0x010F] = "TestCam"; ex[0x0110] = "Model-X1"
        ex.get_ifd(0x8769)[0x9003] = "2024:05:06 07:08:09"
        g = ex.get_ifd(0x8825)
        g[1] = "N"; g[2] = (33.0, 18.0, 0.0); g[3] = "E"; g[4] = (44.0, 25.0, 0.0)
    b = io.BytesIO(); im.save(b, "JPEG", quality=92, exif=ex); return b.getvalue() + tail


def _run(tmp_path, data, engines):
    app = create_app(str(tmp_path / "d"), workers=2)
    c = Client(app); c.post("/api/setup", {"username": "admin1", "password": "a-long-password-1"})
    c = Client(app, c.post("/api/login", {"username": "admin1", "password": "a-long-password-1"}).json()["token"])
    inv = c.post("/api/investigations", {"case_number": "T", "title": "t", "description": ""}).json()["id"]
    body, ct = multipart({"investigation_id": inv}, "p.jpg", data); ev = c.post("/api/evidence/upload", raw=body, ctype=ct).json()
    if engines:
        c.post("/api/jobs/submit", {"engines": engines, "evidence_ids": [ev["id"]]})
        t0 = time.time()
        while time.time() - t0 < 60 and not all(any(j["engine"] == e and j["state"] == "completed" for j in c.get("/api/jobs").json()) for e in engines):
            time.sleep(0.2)
    return c, ev["id"]


def test_not_run_is_stated_not_guessed(tmp_path):
    c, eid = _run(tmp_path, _jpeg(), [])
    r = c.get(f"/api/evidence/{eid}/photo-facts"); assert r.status == 200; j = r.json()
    assert all(j[k]["state"] == "not_run" for k in ("device", "captured_at", "location", "hidden_data"))
    assert "verdict" in j["no_verdict"]


def test_exif_device_time_location(tmp_path):
    c, eid = _run(tmp_path, _jpeg(), ["metadata", "steganography"])
    j = c.get(f"/api/evidence/{eid}/photo-facts").json()
    assert j["device"]["state"] == "found" and j["device"]["make"] == "TestCam" and j["device"]["model"] == "Model-X1"
    assert j["captured_at"]["state"] == "found" and j["captured_at"]["time"].startswith("2024-05-06T07:08:09")
    loc = j["location"]; assert loc["state"] == "found" and abs(loc["latitude"] - 33.3) < 1e-3 and abs(loc["longitude"] - 44.416667) < 1e-3
    assert loc["map_link"].startswith("https://") and "never does it on its own" in loc["map_link_note"]
    assert j["hidden_data"]["state"] in ("none_detected", "inconclusive", "indicators_found")


def test_no_metadata_says_not_present(tmp_path):
    c, eid = _run(tmp_path, _jpeg(exif=False), ["metadata", "steganography"])
    j = c.get(f"/api/evidence/{eid}/photo-facts").json()
    assert j["device"]["state"] == j["captured_at"]["state"] == j["location"]["state"] == "not_present"


def test_hidden_trailing_data_is_reported_as_indicator_only(tmp_path):
    c, eid = _run(tmp_path, _jpeg(tail=b"SECRET MESSAGE: meet at noon" * 3), ["metadata", "steganography"])
    h = c.get(f"/api/evidence/{eid}/photo-facts").json()["hidden_data"]
    assert h["state"] == "indicators_found" and h["items"] and "not proof" in h["note"]


def test_failed_engine_is_not_reported_as_clean():
    assert PF._hidden({"exec_status": "failed"})["state"] == "engine_failed"
    assert PF._device({"exec_status": "unsupported"})["state"] == "engine_failed"
    assert PF._hidden(None)["state"] == "not_run"


def test_clean_result_never_claims_absence():
    h = PF._hidden({"exec_status": "completed", "raw_measurements": {}, "findings": [{"status": "No Anomaly Detected"}]})
    assert h["state"] == "none_detected" and "does NOT prove" in h["note"]


def test_requires_login(tmp_path):
    app = create_app(str(tmp_path / "d"), workers=1); assert Client(app).get("/api/evidence/1/photo-facts").status in (401, 403)
