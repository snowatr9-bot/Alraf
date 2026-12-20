"""Detector subsystem: nothing is ever 'ready' without verified files AND a validated adapter; no fabricated results."""
import hashlib, json, os
from dataclasses import replace

import pytest

from snowfx import detectors as DET
from snowfx.api.app import create_app
from tests.asgi_client import Client


def test_both_candidates_listed_and_not_verified(tmp_path):
    st = DET.all_status(str(tmp_path))
    assert {s["id"] for s in st} == {"raiw_vits", "commfor_vits"}
    for s in st:
        assert s["state"] == "not_verified" and s["task"] == "ai_generation_detection" and not s["validated"] and not s["localization_verified"] and s["license_verified"] is False
        assert s["required_files"] and s["blockers"] and s["reasons"]


def test_analyze_always_refused_and_never_returns_a_score(tmp_path):
    for d in DET.DETECTORS:
        with pytest.raises(DET.NotVerified) as e:
            DET.analyze(d.id, str(tmp_path), "x.jpg")
        assert e.value.state == "not_verified"
    with pytest.raises(KeyError):
        DET.analyze("nope", str(tmp_path), "x.jpg")


def _supply(tmp_path, spec, valid_hash=True):
    d = DET.model_dir(str(tmp_path), spec.id); os.makedirs(d)
    files = []
    for f, _ in spec.required_files:
        open(os.path.join(d, f), "wb").write(b"abc")
        files.append({"path": f, "role": "license" if "LICENSE" in f else "code" if f.endswith(".zip") else "config" if f.endswith((".json", ".toml")) else "weights",
                      "sha256": hashlib.sha256(b"abc").hexdigest() if valid_hash else None})
    json.dump({"candidate": spec.name, "files": files}, open(os.path.join(d, "manifest.json"), "w"))
    return d


def test_verified_files_alone_do_not_make_a_detector_ready(tmp_path):
    spec = DET.DETECTORS[0]; _supply(tmp_path, spec)
    s = DET.status(spec, str(tmp_path))
    assert s["files_verified"] is True and s["state"] != "ready" and any("adapter not validated" in r for r in s["reasons"])
    with pytest.raises(DET.NotVerified):
        DET.analyze(spec.id, str(tmp_path), "x.jpg")


def test_missing_hash_or_pickle_blocks_verification(tmp_path):
    spec = DET.DETECTORS[1]; _supply(tmp_path, spec, valid_hash=False)
    assert DET.status(spec, str(tmp_path))["files_verified"] is False


def test_state_machine_with_test_only_validated_spec(tmp_path):
    spec = replace(DET.DETECTORS[0], validated=True, runtime_modules=("json",)); _supply(tmp_path, spec)
    assert DET.status(spec, str(tmp_path))["state"] == "ready"
    assert DET.status(replace(spec, runtime_modules=("no_such_runtime_mod",)), str(tmp_path))["state"] == "runtime_unavailable"
    os.remove(os.path.join(DET.model_dir(str(tmp_path), spec.id), spec.required_files[0][0]))
    assert DET.status(spec, str(tmp_path))["state"] == "not_verified"


def test_symlink_in_detector_folder_not_followed(tmp_path):
    spec = DET.DETECTORS[0]; d = _supply(tmp_path, spec)
    f = os.path.join(d, spec.required_files[0][0]); os.remove(f); os.symlink(__file__, f)
    assert DET.status(spec, str(tmp_path))["files_verified"] is False


def test_never_in_manipulation_registry():
    from snowfx.core.engine import REGISTRY
    from snowfx.engines import load_all
    load_all(); assert not {"raiw_vits", "commfor_vits", "raiw", "commfor"} & set(REGISTRY)


def test_manifest_templates_do_not_invent_hashes():
    for d in DET.DETECTORS:
        t = DET.manifest_template(d.id); assert t["files"] and all(f["sha256"] is None for f in t["files"])


def test_api_contract(tmp_path):
    app = create_app(str(tmp_path / "d"), workers=1); c = Client(app)
    c.post("/api/setup", {"username": "admin1", "password": "a-long-password-1"})
    adm = Client(app, c.post("/api/login", {"username": "admin1", "password": "a-long-password-1"}).json()["token"])
    assert Client(app).get("/api/detectors").status == 401
    r = adm.get("/api/detectors").json(); assert len(r["detectors"]) == 2 and all(d["state"] == "not_verified" for d in r["detectors"])
    a = adm.post("/api/detectors/raiw_vits/analyze", {}); assert a.status == 409 and a.json()["state"] == "not_verified" and "score" not in a.json()
    assert adm.post("/api/detectors/nope/analyze", {}).status == 404
    assert Client(app).post("/api/detectors/raiw_vits/analyze", {}).status == 401
    assert any("detector.refused" in str(e) for e in adm.get("/api/audit").json())
