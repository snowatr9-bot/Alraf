"""Operations layer: pre-flight, start/stop/health, failure reporting. Uses real subprocesses on loopback only."""
import json, os, socket, subprocess, sys

import pytest

from snowfx import ops

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); return s.getsockname()[1]


def cli(*a, **kw):
    return subprocess.run([sys.executable, "-m", "snowfx", *a], cwd=ROOT, capture_output=True, text=True, timeout=90, **kw)


def test_parse_requirements_and_dependency_checks(tmp_path):
    f = tmp_path / "r.txt"; f.write_text("numpy==0.0.1  # x\n-r other.txt\n# c\nnotapackage-xyz==1.0\nstarlette>=0.1,<99\n")
    req = ops.parse_requirements(f); assert [r[0] for r in req] == ["numpy", "notapackage-xyz", "starlette"]
    by = {c["id"]: c for c in ops.check_dependencies(req)}
    assert by["dep:numpy"]["level"] == "warn" and "pip install numpy==0.0.1" in by["dep:numpy"]["fix"]
    assert by["dep:notapackage-xyz"]["level"] == "fail" and "INSTALL" in by["dep:notapackage-xyz"]["fix"]   # names the missing package + the fix
    assert by["dep:starlette"]["level"] == "ok"


def test_sklearn_mismatch_warning_mentions_fusion(monkeypatch):
    monkeypatch.setattr(ops.md, "version", lambda n: "1.8.0")
    c = ops.check_dependencies([("scikit-learn", "==", "1.9.1")])[0]
    assert c["level"] == "warn" and "fusion" in c["detail"]


def test_python_too_old(monkeypatch):
    class V(tuple):
        major, minor = 3, 9
    monkeypatch.setattr(ops.sys, "version_info", V((3, 9, 0)))
    c = ops.check_python(); assert c["level"] == "fail" and "3.13" in c["fix"]


def test_data_dir_not_writable_is_reported(tmp_path):
    f = tmp_path / "afile"; f.write_text("x")
    out = ops.check_data_dir(str(f / "sub"))                       # parent is a file -> cannot create
    assert out[0]["level"] == "fail" and out[0]["fix"]


def test_models_check_detects_tampering(monkeypatch, tmp_path):
    d = tmp_path / "snowfx" / "learned" / "models"; d.mkdir(parents=True)
    (d / "fusion_full.joblib").write_bytes(b"x"); (d / "manifest.json").write_text(json.dumps({"models": {"full": {"file": "fusion_full.joblib", "sha256": "0" * 64}}}))
    monkeypatch.setattr(ops, "ROOT", tmp_path)
    c = ops.check_models()[0]; assert c["level"] == "fail" and "mismatch" in c["detail"]
    assert ops.check_models.__doc__ and ops.preflight  # smoke


def test_real_models_ok():
    assert ops.check_models()[0]["level"] == "ok"


def test_port_in_use_by_foreign_program_is_fail():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); s.listen(); port = s.getsockname()[1]
    try:
        c = ops.check_port("127.0.0.1", port); assert c["level"] == "fail" and "another program" in c["title"] and "--port" in c["fix"]
        r = cli("start", "--data", str(os.path.join(ROOT, "snowfx-data-test-unused")), "--port", str(port)); assert r.returncode == 1 and "already used" in r.stdout
    finally:
        s.close()
        import shutil; shutil.rmtree(os.path.join(ROOT, "snowfx-data-test-unused"), ignore_errors=True)


def test_start_health_stop_restart_cycle(tmp_path):
    port = free_port(); d = str(tmp_path / "data")
    r = cli("start", "--data", d, "--port", str(port)); assert r.returncode == 0, r.stdout + r.stderr
    try:
        h = ops.health("127.0.0.1", port); assert h["ok"] and h["service"] == "snowfx" and h["database"] == "ok" and h["engines"] >= 14
        assert "evidence" not in json.dumps(h).lower()                       # minimal public probe
        r2 = cli("start", "--data", d, "--port", str(port)); assert r2.returncode == 0 and "Already running" in r2.stdout
        assert cli("health", "--port", str(port)).returncode == 0
    finally:
        s = cli("stop", "--data", d)
    assert s.returncode == 0 and "Stopped" in s.stdout
    assert not ops.health("127.0.0.1", port, 1)["ok"] and not os.path.exists(os.path.join(d, "snowfx.pid"))
    assert os.path.getsize(os.path.join(d, "logs", "snowfx.log")) > 0
    r3 = cli("start", "--data", d, "--port", str(port)); assert r3.returncode == 0                # restart on the same data dir
    try:
        assert ops.health("127.0.0.1", port)["ok"]
    finally:
        cli("stop", "--data", d)


def test_stop_when_not_running_and_stale_pidfile(tmp_path):
    d = str(tmp_path); assert ops.stop(d)[0] == 0
    (tmp_path / "snowfx.pid").write_text(json.dumps({"pid": 2 ** 22 - 3, "port": free_port()}))
    code, msg = ops.stop(d); assert code == 0 and "stale" in msg and not (tmp_path / "snowfx.pid").exists()


def test_stop_refuses_to_kill_unconfirmed_pid(tmp_path):
    p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        (tmp_path / "snowfx.pid").write_text(json.dumps({"pid": p.pid, "host": "127.0.0.1", "port": free_port()}))
        code, msg = ops.stop(str(tmp_path)); assert code == 1 and "not stopping" in msg and p.poll() is None
    finally:
        p.kill(); p.wait()


def test_startup_failure_reports_reason(tmp_path):
    f = tmp_path / "f"; f.write_text("x")
    r = cli("start", "--data", str(f / "d"), "--port", str(free_port())); assert r.returncode == 1 and "not writable" in r.stdout


def test_legacy_invocation_still_parses():
    r = cli("--help"); assert r.returncode == 0 and "--port" in r.stdout


def test_doctor_selftest_diagnostics(tmp_path):
    assert cli("doctor", "--data", str(tmp_path)).returncode in (0, 1)
    r = cli("selftest"); assert r.returncode == 0 and "ela" in r.stdout and "fusion" in r.stdout, r.stdout + r.stderr
    out = tmp_path / "diag.json"; r = cli("diagnostics", "--data", str(tmp_path), "--out", str(out)); assert r.returncode == 0, r.stdout + r.stderr
    d = json.loads(out.read_text()); assert {"preflight", "engine_selftest", "packages", "snowfx_version"} <= set(d)
    assert not any(k in json.dumps(d).lower() for k in ("password", "token", "cookie"))
