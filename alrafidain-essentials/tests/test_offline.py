"""No hidden internet dependency: a full upload + analysis + report must work with every non-loopback connection refused."""
import io, socket, time

import numpy as np
import pytest
from PIL import Image

from snowfx.api.app import create_app
from tests.asgi_client import Client, multipart


def test_full_flow_with_network_blocked(tmp_path, monkeypatch):
    attempts = []
    real = socket.socket.connect

    def guard(self, addr, *a, **k):
        host = addr[0] if isinstance(addr, tuple) else addr
        if isinstance(addr, tuple) and host not in ("127.0.0.1", "::1", "localhost"):
            attempts.append(addr); raise OSError("network blocked by test")
        return real(self, addr, *a, **k)
    monkeypatch.setattr(socket.socket, "connect", guard)
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: (_ for _ in ()).throw(OSError("dns blocked by test")))
    app = create_app(str(tmp_path / "d"), workers=2); c = Client(app)
    c.post("/api/setup", {"username": "admin1", "password": "a-long-password-1"})
    c = Client(app, c.post("/api/login", {"username": "admin1", "password": "a-long-password-1"}).json()["token"])
    inv = c.post("/api/investigations", {"case_number": "O", "title": "o", "description": ""}).json()["id"]
    b = io.BytesIO(); Image.fromarray(np.random.default_rng(5).integers(0, 255, (192, 192, 3), dtype=np.uint8)).save(b, "JPEG", quality=90)
    body, ct = multipart({"investigation_id": inv}, "a.jpg", b.getvalue()); ev = c.post("/api/evidence/upload", raw=body, ctype=ct).json()
    engines = ["metadata", "file_structure", "steganography", "ela", "double_jpeg", "copy_move", "noise_residual"]
    c.post("/api/jobs/submit", {"engines": engines, "evidence_ids": [ev["id"]]})
    t0 = time.time()
    while time.time() - t0 < 90 and not all(any(j["engine"] == e and j["state"] in ("completed", "failed", "unsupported") for j in c.get("/api/jobs").json()) for e in engines):
        time.sleep(0.2)
    states = {j["engine"]: j["state"] for j in c.get("/api/jobs").json()}
    assert all(states.get(e) == "completed" for e in engines), states
    assert c.get(f"/api/evidence/{ev['id']}/photo-facts").status == 200
    assert c.get(f"/api/correlation/{ev['id']}").status == 200
    assert attempts == [], f"unexpected outbound connections: {attempts}"
