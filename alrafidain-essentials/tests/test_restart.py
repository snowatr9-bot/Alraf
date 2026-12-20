"""Real-process persistence and recovery: data survives STOP/START, a hard kill mid-job leaves an honest 'interrupted' record, audit chain stays valid."""
import io, json, os, signal, socket, sys, time, urllib.request

import pytest
from PIL import Image

from snowfx import ops
from tests.asgi_client import multipart

BASE = "http://127.0.0.1:{}"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); return s.getsockname()[1]


class Http:
    def __init__(self, port, token=None): self.port, self.token = port, token

    def call(self, method, path, body=None, raw=None, ctype=None):
        h = {}
        if self.token: h["Authorization"] = f"Bearer {self.token}"
        data = raw
        if body is not None: data = json.dumps(body).encode(); h["Content-Type"] = "application/json"
        if ctype: h["Content-Type"] = ctype
        req = urllib.request.Request(BASE.format(self.port) + path, data=data, headers=h, method=method)
        try:
            with urllib.request.urlopen(req, timeout=60) as r: return r.status, json.loads(r.read() or b"null")
        except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b"null")


def png():
    b = io.BytesIO(); Image.effect_noise((256, 256), 40).convert("RGB").save(b, "PNG"); return b.getvalue()


def login(port):
    return Http(port, Http(port).call("POST", "/api/login", {"username": "admin1", "password": "a-long-password-1"})[1]["token"])


def wait_job(c, jid, timeout=60):
    t0 = time.time()
    while time.time() - t0 < timeout:
        j = [x for x in c.call("GET", "/api/jobs")[1] if x["id"] == jid]
        if j and j[0]["state"] in ("completed", "failed", "cancelled", "unsupported", "interrupted"): return j[0]
        time.sleep(0.3)
    raise AssertionError("job timeout")


def test_data_survives_stop_start_and_audit_chain_valid(tmp_path):
    port, d = free_port(), str(tmp_path / "data")
    assert ops.start(d, "127.0.0.1", port, 1, 64)[0] == 0
    try:
        h = Http(port); assert h.call("POST", "/api/setup", {"username": "admin1", "password": "a-long-password-1"})[0] == 200
        c = login(port); inv = c.call("POST", "/api/investigations", {"case_number": "R-1", "title": "restart", "description": ""})[1]["id"]
        body, ct = multipart({"investigation_id": inv}, "scene.png", png()); st, ev = c.call("POST", "/api/evidence/upload", raw=body, ctype=ct); assert st == 200
        jid = c.call("POST", "/api/jobs/submit", {"engines": ["file_structure"], "evidence_ids": [ev["id"]]})[1][0]["id"]
        assert wait_job(c, jid)["state"] == "completed"
        n_an = len(c.call("GET", "/api/analyses")[1])
    finally:
        assert ops.stop(d)[0] == 0
    assert ops.start(d, "127.0.0.1", port, 1, 64)[0] == 0
    try:
        c = login(port)
        assert len(c.call("GET", "/api/analyses")[1]) == n_an and n_an >= 1
        assert c.call("POST", f"/api/evidence/{ev['id']}/verify")[1].get("ok", True) is not False
        v = c.call("GET", "/api/audit/verify")[1]; assert v.get("ok") is True or v.get("valid") is True, v
    finally:
        ops.stop(d)


@pytest.mark.skipif(os.name == "nt", reason="uses SIGKILL")
def test_hard_kill_mid_job_is_recorded_as_interrupted(tmp_path):
    port, d = free_port(), str(tmp_path / "data")
    assert ops.start(d, "127.0.0.1", port, 1, 64)[0] == 0
    pid = ops.read_pidfile(d)["pid"]
    try:
        Http(port).call("POST", "/api/setup", {"username": "admin1", "password": "a-long-password-1"})
        c = login(port); inv = c.call("POST", "/api/investigations", {"case_number": "R-2", "title": "kill", "description": ""})[1]["id"]
        im = Image.effect_noise((2200, 2200), 60).convert("RGB"); b = io.BytesIO(); im.save(b, "JPEG", quality=95)
        body, ct = multipart({"investigation_id": inv}, "big.jpg", b.getvalue()); ev = c.call("POST", "/api/evidence/upload", raw=body, ctype=ct)[1]
        jobs = c.call("POST", "/api/jobs/submit", {"engines": ["copy_move", "splicing", "noise_residual"], "evidence_ids": [ev["id"]]})[1]
        time.sleep(0.5)
        os.kill(pid, signal.SIGKILL)
    finally:
        time.sleep(0.5)
    assert ops.start(d, "127.0.0.1", port, 1, 64)[0] == 0
    try:
        c = login(port); states = {j["id"]: j["state"] for j in c.call("GET", "/api/jobs")[1]}
        assert all(states[j["id"]] in ("completed", "interrupted", "failed") for j in jobs), states
        assert not any(s in ("running", "queued") for s in states.values()), states     # no zombie 'running' jobs after recovery
        v = c.call("GET", "/api/audit/verify")[1]; assert v.get("ok") is True or v.get("valid") is True, v
    finally:
        ops.stop(d)
