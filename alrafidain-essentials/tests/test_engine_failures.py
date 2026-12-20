"""Engines must never report success when they could not analyse the input, and a failing engine must not stop the others."""
import hashlib, io, os, time

import numpy as np
import pytest
from PIL import Image

from snowfx.core.engine import REGISTRY, RunContext
from snowfx.core.models import ExecStatus, Status
from snowfx.engines import load_all

load_all()
SINGLE = [e for e in REGISTRY if e not in ("compare", "prnu")]


def run(name, path, tmp):
    sha = hashlib.sha256(open(path, "rb").read()).hexdigest()
    return REGISTRY[name].execute(RunContext(str(path), sha, str(tmp / name), {}))


@pytest.fixture(scope="module")
def inputs(tmp_path_factory):
    d = tmp_path_factory.mktemp("hostile")
    rng = np.random.default_rng(1)
    good = io.BytesIO(); Image.fromarray(rng.integers(0, 255, (200, 200, 3), dtype=np.uint8)).save(good, "JPEG", quality=90)
    g = good.getvalue(); out = {}
    for name, data in {"empty.jpg": b"", "text.jpg": b"not an image at all" * 50, "trunc.jpg": g[: len(g) // 3], "garbage.jpg": g[:200] + os.urandom(3000),
                       "header_only.jpg": g[:20]}.items():
        p = d / name; p.write_bytes(data); out[name] = p
    b = io.BytesIO(); Image.new("RGB", (1, 1), (5, 5, 5)).save(b, "PNG"); (d / "one.png").write_bytes(b.getvalue()); out["one.png"] = d / "one.png"
    b = io.BytesIO(); Image.new("RGB", (7, 5), (5, 5, 5)).save(b, "JPEG"); (d / "tiny.jpg").write_bytes(b.getvalue()); out["tiny.jpg"] = d / "tiny.jpg"
    return out


@pytest.mark.parametrize("engine", SINGLE)
@pytest.mark.parametrize("fname", ["empty.jpg", "text.jpg", "trunc.jpg", "garbage.jpg", "header_only.jpg", "one.png", "tiny.jpg"])
def test_hostile_inputs_never_crash_and_never_look_successful(engine, fname, inputs, tmp_path):
    r = run(engine, inputs[fname], tmp_path)                        # must return, never raise
    assert r.exec_status in (ExecStatus.COMPLETED, ExecStatus.FAILED, ExecStatus.UNSUPPORTED)
    sts = {f.status for f in r.findings}
    if r.exec_status in (ExecStatus.FAILED, ExecStatus.UNSUPPORTED):
        assert r.error and sts <= {Status.FAILED, Status.UNSUPPORTED}, (engine, fname, r.error, sts)
    if fname in ("empty.jpg", "text.jpg", "header_only.jpg") and engine not in ("file_structure", "metadata", "steganography"):
        # an undecodable image must not yield a 'No Anomaly Detected' from a pixel engine
        assert Status.NO_ANOMALY not in sts, (engine, fname, r.exec_status, r.error)
    assert r.output_sha256 and r.evidence_sha256 == hashlib.sha256(open(inputs[fname], "rb").read()).hexdigest()


def test_injected_failure_is_visible_and_isolated(monkeypatch, tmp_path):
    from snowfx.api.app import create_app
    from tests.asgi_client import Client, multipart
    eng = REGISTRY["ela"]; monkeypatch.setattr(type(eng), "_run", lambda self, ctx, p: (_ for _ in ()).throw(RuntimeError("boom-injected")))
    app = create_app(str(tmp_path / "d"), workers=2)
    c = Client(app); c.post("/api/setup", {"username": "admin1", "password": "a-long-password-1"})
    c = Client(app, c.post("/api/login", {"username": "admin1", "password": "a-long-password-1"}).json()["token"])
    inv = c.post("/api/investigations", {"case_number": "F-1", "title": "f", "description": ""}).json()["id"]
    b = io.BytesIO(); Image.fromarray(np.random.default_rng(2).integers(0, 255, (128, 128, 3), dtype=np.uint8)).save(b, "PNG")
    body, ct = multipart({"investigation_id": inv}, "x.png", b.getvalue()); ev = c.post("/api/evidence/upload", raw=body, ctype=ct).json()
    jobs = c.post("/api/jobs/submit", {"engines": ["ela", "file_structure", "metadata"], "evidence_ids": [ev["id"]]}).json()
    t0 = time.time(); final = {}
    while time.time() - t0 < 60 and len(final) < 3:
        for j in c.get("/api/jobs").json():
            if j["state"] in ("completed", "failed", "unsupported", "cancelled", "interrupted"): final[j["engine"]] = j
        time.sleep(0.2)
    assert final["ela"]["state"] == "failed" and "boom-injected" in (final["ela"]["error"] or "")
    assert final["file_structure"]["state"] == "completed" and final["metadata"]["state"] == "completed"     # optional/failed tool does not stop the others
    corr = c.get(f"/api/correlation/{ev['id']}").json(); assert corr["classical"]["engines"]["ela"]["state"] == "failed"
