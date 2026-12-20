"""RAFIDAIN AI FORENSICS tests: availability state machine, isolation from classical engines, admin-only switches.
The state-machine tests use a TEST-ONLY ModelSpec (no real model is claimed or executed)."""
import hashlib
import os
import sys
from dataclasses import replace

from snowfx.ai import registry as AI
from snowfx.api.app import create_app
from tests.asgi_client import Client


def test_no_model_is_claimed_integrated_or_ready(tmp_path):
    st = AI.all_status(str(tmp_path))
    assert {m["id"] for m in st} == {"trufor", "mvssnet", "catnet", "psccnet"}
    assert all(m["state"] == "not_integrated" and m["blockers"] and m["adapter"] is None for m in st)
    assert all(m["weights_redistributable"] is None or m["weights_redistributable"] is False for m in st)   # no weights shipped


def test_classical_registry_never_contains_ai_models():
    from snowfx.core.engine import REGISTRY
    from snowfx.engines import load_all
    load_all()
    assert not {"trufor", "mvssnet", "catnet", "psccnet"} & set(REGISTRY)
    assert not any(m.startswith("snowfx.ai") for m in sys.modules if m.startswith("snowfx.engines"))


def test_state_machine_with_test_only_spec(tmp_path):
    d = str(tmp_path); w = tmp_path / "ai_models" / "t"; w.mkdir(parents=True)
    good = b"weights-bytes"; sha = hashlib.sha256(good).hexdigest()
    spec = replace(AI.MODELS[0], id="t", adapter="tests.fake", weight_files={"w.bin": sha}, runtime_modules=("json",))
    AI.BY_ID["t"] = spec
    try:
        assert AI.status(spec, d)["state"] == "disabled"
        AI.set_enabled(d, "t", True)
        assert AI.status(spec, d)["state"] == "weights_unavailable" and AI.status(spec, d)["weights"]["w.bin"] == "missing"
        (w / "w.bin").write_bytes(b"tampered")
        assert AI.status(spec, d)["weights"]["w.bin"] == "hash-mismatch"
        (w / "w.bin").write_bytes(good)
        assert AI.status(spec, d)["state"] == "ready"
        assert AI.status(replace(spec, runtime_modules=("definitely_not_installed_mod",)), d)["state"] == "runtime_unavailable"
        assert AI.status(replace(spec, weight_files={"w.bin": None}), d)["state"] == "weights_unavailable"   # unknown hash is never 'ready'
    finally:
        AI.BY_ID.pop("t", None)


def test_api_lists_models_and_switch_is_admin_only_and_audited(tmp_path):
    app = create_app(str(tmp_path / "d"), workers=1)
    c = Client(app)
    c.post("/api/setup", {"username": "admin1", "password": "a-long-password-1"})
    adm = Client(app, c.post("/api/login", {"username": "admin1", "password": "a-long-password-1"}).json()["token"])
    r = adm.get("/api/ai/models").json()
    assert len(r["models"]) == 4 and all(m["state"] == "not_integrated" for m in r["models"])
    assert Client(app).get("/api/ai/models").status == 401
    assert adm.post("/api/users", {"username": "viewer1", "password": "another-long-pass", "role": "viewer"}).status == 200
    vt = Client(app, c.post("/api/login", {"username": "viewer1", "password": "another-long-pass"}).json()["token"])
    assert vt.post("/api/ai/models/trufor/enable", {"enabled": True}).status == 403
    assert adm.post("/api/ai/models/nope/enable", {"enabled": True}).status == 400
    assert adm.post("/api/ai/models/trufor/enable", {"enabled": True}).status == 200
    assert adm.get("/api/ai/models").json()["models"][0]["enabled"] is True
    assert any("ai.model_switch" in str(e) for e in adm.get("/api/audit").json())
