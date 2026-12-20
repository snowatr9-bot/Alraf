"""Evidence Correlation: logic tests on controlled engine-result dicts + an end-to-end API test on real engine runs."""
import io
import time

import numpy as np
from PIL import Image

from snowfx.api.app import create_app
from snowfx.correlation import correlate
from tests.asgi_client import Client, multipart
from tests.conftest import synth_scene

EV = {"id": 1, "evidence_no": "EV-1", "sha256": "a" * 64}


def R(engine, status, regions=(), sha="a" * 64, aid=1, exec_status="completed", obs="o"):
    return {"engine": engine, "version": "1", "exec_status": exec_status, "evidence_sha256": sha, "parameters": {"p": 1}, "analysis_id": aid,
            "raw_measurements": {"image_size": [400, 300]}, "limitations": [],
            "findings": [{"finding_id": f"{engine}-1", "status": status, "observation": obs,
                          "regions": [dict(x=a, y=b, w=c, h=d, label="r") for a, b, c, d in regions]}]}


def test_overlap_cluster_marks_correlated_cues_and_shows_disagreement():
    out = correlate(EV, [R("ela", "Anomaly Detected", [(100, 100, 80, 80)]), R("double_jpeg", "Anomaly Detected", [(110, 105, 80, 80)]),
                         R("copy_move", "No Anomaly Detected"), R("noise_residual", "Inconclusive", obs="too flat"),
                         R("pixel_stats", "Anomaly Detected", [(300, 20, 40, 40)])])
    c = out["classical"]
    assert len(c["clusters"]) == 1 and c["clusters"][0]["engines"] == ["double_jpeg", "ela"]
    cl = c["clusters"][0]
    assert cl["independent_cue_families"] == 1                                   # same JPEG-history family: NOT counted as two independent cues
    assert cl["correlated_engine_pairs"][0]["engines"] == ["double_jpeg", "ela"]
    assert "copy_move" in cl["engines_that_ran_but_did_not_flag"]                # disagreement is shown, not hidden
    assert "noise_residual" not in cl["engines_that_ran_but_did_not_flag"]       # inconclusive is not a disagreement
    assert c["engines_not_informative"] == {"noise_residual": "too flat"}
    assert [s["engine"] for s in c["single_engine_observations"]] == ["pixel_stats"]
    assert "ai" in out and out["ai"]["layers"] == []
    flat = str(out).lower()
    assert "score" not in {k for k in out} and "verdict" not in {k for k in out}


def test_independent_families_counted_and_stale_results_flagged():
    out = correlate(EV, [R("copy_move", "Anomaly Detected", [(50, 50, 60, 60)]), R("noise_residual", "Anomaly Detected", [(55, 55, 60, 60)]),
                         R("ela", "No Anomaly Detected", sha="b" * 64)])
    cl = out["classical"]["clusters"][0]
    assert cl["independent_cue_families"] == 2 and cl["correlated_engine_pairs"] == []
    assert out["classical"]["stale_results"] == ["ela"]
    assert "ela" not in cl["engines_that_ran_but_did_not_flag"]                  # a stale run on other bytes is not evidence of disagreement


def test_failed_engine_is_listed_and_not_run_engines_reported():
    out = correlate(EV, [R("ela", "Analysis Failed", exec_status="failed")])
    assert out["classical"]["engines"]["ela"]["state"] == "failed" and "copy_move" in out["classical"]["engines_not_run"]


def _png(arr):
    b = io.BytesIO(); Image.fromarray(arr).save(b, "PNG"); return b.getvalue()


def test_api_correlation_end_to_end_and_case_isolation(tmp_path):
    app = create_app(str(tmp_path / "d"), workers=2); anon = Client(app)
    anon.post("/api/setup", {"username": "admin1", "password": "a-long-password-1"})
    adm = Client(app, anon.post("/api/login", {"username": "admin1", "password": "a-long-password-1"}).json()["token"])
    base = synth_scene(512, 384, 9); a = base.copy(); a[60:140, 300:380] = base[200:280, 40:120]     # copy-move
    inv = adm.post("/api/investigations", {"case_number": "K-1", "title": "corr"}).json()["id"]
    body, ct = multipart({"investigation_id": inv, "notes": ""}, "x.png", _png(a))
    ev = adm.post("/api/evidence/upload", raw=body, ctype=ct).json()
    adm.post("/api/jobs/submit", {"engines": ["copy_move", "noise_residual", "ela"], "evidence_ids": [ev["id"]]})
    t0 = time.time()
    while time.time() - t0 < 120 and any(j["state"] in ("queued", "running") for j in adm.get("/api/jobs").json()):
        time.sleep(0.2)
    r = adm.get(f"/api/correlation/{ev['id']}")
    assert r.status == 200
    out = r.json(); c = out["classical"]
    assert set(c["engines"]) == {"copy_move", "noise_residual", "ela"} and c["engines"]["copy_move"]["state"] == "anomaly"
    assert c["engines"]["ela"]["state"] == "inconclusive"                        # PNG: ELA does not pretend to know
    assert out["evidence"]["sha256"] == ev["sha256"] and out["ai"]["layers"] == []
    # another user with no access to the case gets the same 404 as for a non-existent item
    assert adm.post("/api/users", {"username": "other1", "password": "another-long-pass", "role": "analyst"}).status == 200
    ot = Client(app, anon.post("/api/login", {"username": "other1", "password": "another-long-pass"}).json()["token"])
    assert ot.get(f"/api/correlation/{ev['id']}").status == 404 and adm.get("/api/correlation/99999").status == 404
    assert any(e["action"] == "correlation.view" for e in adm.get("/api/audit").json())
