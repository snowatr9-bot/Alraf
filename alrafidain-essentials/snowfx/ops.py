"""Operations layer: pre-flight checks, start/stop, health, diagnostics.

Everything here is local and offline. Nothing contacts a remote host; "health" only talks to the loopback server.
Each check returns a level: ok | warn | fail, a human-readable title/detail and (for warn/fail) the exact fix.
"""
from __future__ import annotations

import hashlib
import importlib.metadata as md
import json
import os
import platform
import re
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from . import __version__

ROOT = Path(__file__).resolve().parent.parent
MIN_PY = (3, 11)
TESTED_PY = (3, 13)
LOG_MAX_BYTES = 10 * 1024 * 1024
MIN_FREE_MB = 1024


def _chk(cid: str, level: str, title: str, detail: str = "", fix: str = "") -> dict:
    return {"id": cid, "level": level, "title": title, "detail": detail, "fix": fix}


# --------------------------------------------------------------- requirements
def parse_requirements(path: Path | None = None) -> list[tuple[str, str, str]]:
    """[(name, operator, version-or-range)] from requirements.txt (comments and -r lines ignored)."""
    path = path or ROOT / "requirements.txt"
    out = []
    if not path.is_file():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line or line.startswith("-"):
            continue
        m = re.match(r"^([A-Za-z0-9_.\-]+)\s*(==|>=|<=|~=|>|<)\s*([^\s,;]+)(?:\s*,\s*(.+))?$", line)
        if m:
            out.append((m.group(1), m.group(2), m.group(3) + (("," + m.group(4)) if m.group(4) else "")))
    return out


def check_python() -> dict:
    v = sys.version_info[:2]
    if v < MIN_PY:
        return _chk("python", "fail", f"Python {v[0]}.{v[1]} is too old", f"Python {MIN_PY[0]}.{MIN_PY[1]}+ is required (tested on {TESTED_PY[0]}.{TESTED_PY[1]}).",
                    "Install Python 3.13 (64-bit) from python.org and tick 'Add Python to PATH'.")
    if v != TESTED_PY:
        return _chk("python", "warn", f"Python {v[0]}.{v[1]} is not the tested version", f"All testing was done on Python {TESTED_PY[0]}.{TESTED_PY[1]}.",
                    "Use Python 3.13 for the tested configuration.")
    return _chk("python", "ok", f"Python {platform.python_version()}")


def check_dependencies(req: list[tuple[str, str, str]] | None = None) -> list[dict]:
    out = []
    for name, op, ver in (req if req is not None else parse_requirements()):
        try:
            have = md.version(name)
        except md.PackageNotFoundError:
            out.append(_chk(f"dep:{name}", "fail", f"Missing package: {name}", f"{name}{op}{ver} is required but not installed.",
                            "Run INSTALL (or: python -m pip install -r requirements.txt)."))
            continue
        if op == "==" and have != ver:
            critical = name == "scikit-learn"
            out.append(_chk(f"dep:{name}", "warn", f"{name} {have} installed, {ver} pinned",
                            ("The experimental 'fusion' tool will refuse to run on any other scikit-learn version. " if critical else "Not the tested version. ")
                            + "Results were validated only with the pinned version.", f"python -m pip install {name}=={ver}"))
        else:
            out.append(_chk(f"dep:{name}", "ok", f"{name} {have}"))
    return out


def check_data_dir(data_dir: str) -> list[dict]:
    out = []
    p = Path(data_dir)
    try:
        p.mkdir(parents=True, exist_ok=True)
        probe = p / ".write-test"
        probe.write_text("ok")
        probe.unlink()
        out.append(_chk("data_dir", "ok", f"Data folder writable: {p.resolve()}"))
    except OSError as e:
        out.append(_chk("data_dir", "fail", "Data folder is not writable", f"{p}: {e.strerror or e}", "Choose a folder you can write to (--data PATH) or fix its permissions."))
        return out
    for sub in ("logs", "tmp", "exports"):
        (p / sub).mkdir(exist_ok=True)
    free = shutil.disk_usage(p).free // (1024 * 1024)
    out.append(_chk("disk", "ok" if free >= MIN_FREE_MB else "warn", f"Free disk space: {free} MB",
                    "" if free >= MIN_FREE_MB else f"Less than {MIN_FREE_MB} MB free: large evidence files may fail to store.", "" if free >= MIN_FREE_MB else "Free some disk space."))
    return out


def check_models() -> list[dict]:
    """Fusion model files must exist and match the SHA-256 recorded in their manifest (checked here without unpickling anything)."""
    d = ROOT / "snowfx" / "learned" / "models"
    man = d / "manifest.json"
    if not man.is_file():
        return [_chk("models", "warn", "Fusion model manifest missing", str(man), "Re-extract the project ZIP; the fusion tool will be unavailable until then.")]
    try:
        m = json.loads(man.read_text(encoding="utf-8"))
        bad = []
        for key, meta in (m.get("models") or {}).items():
            f = d / meta.get("file", f"fusion_{key}.joblib")
            if not f.is_file():
                bad.append(f"{f.name}: missing")
            elif hashlib.sha256(f.read_bytes()).hexdigest() != meta.get("sha256"):
                bad.append(f"{f.name}: SHA-256 mismatch")
        if bad:
            return [_chk("models", "fail", "Fusion model files are damaged or missing", "; ".join(bad), "Re-extract the original project ZIP. Do not edit model files.")]
        return [_chk("models", "ok", "Fusion model files present and hash-verified")]
    except (OSError, ValueError, AttributeError) as e:
        return [_chk("models", "warn", "Cannot read model manifest", str(e), "Re-extract the project ZIP.")]


def port_in_use(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if os.name != "nt":                       # same as uvicorn: a port in TIME_WAIT right after STOP is usable (on Windows REUSEADDR would hide a real conflict)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind((host, port))
            return False
        except OSError:
            return True


def check_port(host: str, port: int) -> dict:
    if not port_in_use(host, port):
        return _chk("port", "ok", f"Port {port} is free")
    h = health(host, port, timeout=2)
    if h.get("ok") and h.get("service") == "snowfx":
        return _chk("port", "warn", f"Rafidain is already running on port {port}", f"version {h.get('version')}", "Use STOP first, or open the existing instance.")
    return _chk("port", "fail", f"Port {port} is already used by another program", "", f"Start with another port (e.g. START --port {port + 1}) or close the other program.")


def check_files() -> list[dict]:
    need = ["web/index.html", "web/js/main.js", "web/css/app.css", "migrations", "snowfx/learned/models/manifest.json"]
    miss = [n for n in need if not (ROOT / n).exists()]
    if miss:
        return [_chk("files", "fail", "Project files are missing", ", ".join(miss), "Re-extract the complete project ZIP.")]
    return [_chk("files", "ok", "Required project files present")]


def preflight(data_dir: str, host: str = "127.0.0.1", port: int | None = None) -> dict:
    checks = [check_python()] + check_dependencies() + check_files() + check_data_dir(data_dir) + check_models()
    if port is not None:
        checks.append(check_port(host, port))
    worst = "fail" if any(c["level"] == "fail" for c in checks) else "warn" if any(c["level"] == "warn" for c in checks) else "ok"
    return {"level": worst, "checks": checks}


def format_preflight(rep: dict, quiet_ok: bool = False) -> str:
    sym = {"ok": "[ OK ]", "warn": "[WARN]", "fail": "[FAIL]"}
    lines = []
    for c in rep["checks"]:
        if c["level"] == "ok" and quiet_ok:
            continue
        lines.append(f"{sym[c['level']]} {c['title']}")
        if c["detail"]:
            lines.append(f"       {c['detail']}")
        if c["fix"] and c["level"] != "ok":
            lines.append(f"       -> {c['fix']}")
    lines.append(f"Overall: {rep['level'].upper()}")
    return "\n".join(lines)


# --------------------------------------------------------------- process control
def paths(data_dir: str) -> dict:
    d = Path(data_dir)
    return {"pid": d / "snowfx.pid", "log": d / "logs" / "snowfx.log"}


def read_pidfile(data_dir: str) -> dict | None:
    p = paths(data_dir)["pid"]
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True).stdout
        return str(pid) in out
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    try:                                            # zombie (exited, not yet reaped) counts as not alive
        return Path(f"/proc/{pid}/stat").read_text().split(")")[-1].split()[0] != "Z"
    except OSError:
        return True


def health(host: str = "127.0.0.1", port: int = 8000, timeout: float = 3) -> dict:
    url = f"http://{host}:{port}/api/health"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:           # loopback only; never a remote host
            body = json.loads(r.read().decode("utf-8"))
            body["http_status"] = r.status
            return body
    except urllib.error.HTTPError as e:
        return {"ok": False, "error": f"HTTP {e.code}"}
    except (urllib.error.URLError, OSError, ValueError) as e:
        return {"ok": False, "error": str(getattr(e, "reason", e))}


def _rotate_log(log: Path) -> None:
    try:
        if log.is_file() and log.stat().st_size > LOG_MAX_BYTES:
            old = log.with_suffix(".log.1")
            if old.exists():
                old.unlink()
            log.rename(old)
    except OSError:
        pass


def tail(path: Path, n: int = 30) -> str:
    try:
        return "\n".join(path.read_text(encoding="utf-8", errors="replace").splitlines()[-n:])
    except OSError:
        return ""


def start(data_dir: str, host: str, port: int, workers: int, max_upload_mb: int, wait: float = 25) -> tuple[int, str]:
    """Start the server detached. Returns (exit_code, message). Never fails silently: the reason and the log tail are returned."""
    rep = preflight(data_dir, host, port)
    fails = [c for c in rep["checks"] if c["level"] == "fail"]
    if fails:
        return 1, "Cannot start:\n" + format_preflight({"level": "fail", "checks": fails})
    pf = read_pidfile(data_dir)
    if pf and pid_alive(int(pf.get("pid", 0))) and health(host, int(pf.get("port", port)), 2).get("ok"):
        return 0, f"Already running (pid {pf['pid']}) at http://{pf.get('host', host)}:{pf.get('port', port)}"
    pp = paths(data_dir)
    _rotate_log(pp["log"])
    cmd = [sys.executable, "-m", "snowfx", "serve", "--data", data_dir, "--host", host, "--port", str(port), "--workers", str(workers), "--max-upload-mb", str(max_upload_mb)]
    kw: dict = {}
    if os.name == "nt":
        kw["creationflags"] = 0x00000008 | 0x00000200            # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    else:
        kw["start_new_session"] = True
    with open(pp["log"], "ab") as lf:
        lf.write(f"\n--- start {datetime.now(timezone.utc).isoformat(timespec='seconds')} v{__version__} ---\n".encode())
        lf.flush()
        proc = subprocess.Popen(cmd, cwd=str(ROOT), stdin=subprocess.DEVNULL, stdout=lf, stderr=subprocess.STDOUT, **kw)
    pp["pid"].write_text(json.dumps({"pid": proc.pid, "host": host, "port": port, "started": time.time(), "version": __version__}), encoding="utf-8")
    deadline = time.time() + wait
    while time.time() < deadline:
        if proc.poll() is not None:
            pp["pid"].unlink(missing_ok=True)
            return 1, f"The server exited during start-up (code {proc.returncode}). Last log lines:\n{tail(pp['log'])}\nLog: {pp['log']}"
        if health(host, port, 1).get("ok"):
            return 0, f"Started (pid {proc.pid}) at http://{host}:{port}\nLog: {pp['log']}"
        time.sleep(0.4)
    return 1, f"The server did not answer within {int(wait)} s (still running as pid {proc.pid}). Last log lines:\n{tail(pp['log'])}"


def stop(data_dir: str, grace: float = 10) -> tuple[int, str]:
    pf = read_pidfile(data_dir)
    if not pf:
        return 0, "Not running (no PID file)."
    pid = int(pf.get("pid", 0))
    pp = paths(data_dir)["pid"]
    if not pid_alive(pid):
        pp.unlink(missing_ok=True)
        return 0, "Not running (stale PID file removed)."
    if not health(pf.get("host", "127.0.0.1"), int(pf.get("port", 8000)), 2).get("ok"):
        # Never kill a PID we cannot confirm is our server (the PID could have been reused by another program).
        return 1, f"PID {pid} does not answer as a Rafidain server; not stopping it. Remove {pp} if it is stale."
    try:
        os.kill(pid, signal.SIGTERM)
    except OSError as e:
        return 1, f"Could not stop pid {pid}: {e}"
    t0 = time.time()
    while time.time() - t0 < grace:
        if not pid_alive(pid):
            pp.unlink(missing_ok=True)
            return 0, f"Stopped (pid {pid})."
        time.sleep(0.25)
    if os.name != "nt":
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
        time.sleep(0.5)
    if pid_alive(pid):
        return 1, f"pid {pid} did not stop."
    pp.unlink(missing_ok=True)
    return 0, f"Stopped (pid {pid}, forced)."


# --------------------------------------------------------------- diagnostics
def selftest_engines() -> list[dict]:
    """Run every engine in-process on a deterministic synthetic image (offline). Real outcomes only."""
    import tempfile

    import numpy as np
    from PIL import Image

    from .core.engine import REGISTRY, RunContext
    from .engines import load_all
    load_all()
    rng = np.random.default_rng(0)
    arr = rng.normal(128, 30, (256, 256, 3)).clip(0, 255).astype("uint8")
    out = []
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "selftest.jpg")
        Image.fromarray(arr).save(p, quality=90)
        sha = hashlib.sha256(open(p, "rb").read()).hexdigest()
        for name, eng in REGISTRY.items():
            if name in ("compare", "prnu"):
                out.append({"engine": name, "exec_status": "skipped", "note": "needs two images / reference set"})
                continue
            r = eng.execute(RunContext(p, sha, os.path.join(d, name), {}))
            out.append({"engine": name, "exec_status": r.exec_status.value, "seconds": r.processing_seconds, "error": r.error})
    return out


def diagnostics(data_dir: str, host: str, port: int, with_selftest: bool = True) -> dict:
    """A support bundle without any evidence content, passwords or tokens."""
    rep = {
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "snowfx_version": __version__,
        "python": platform.python_version(), "platform": platform.platform(), "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
        "preflight": preflight(data_dir, host, port),
        "server_health": health(host, port, 2),
        "log_tail": tail(paths(data_dir)["log"], 60),
    }
    try:
        rep["packages"] = {n: md.version(n) for n, _, _ in parse_requirements()}
    except Exception as e:                                                    # diagnostics must never crash
        rep["packages_error"] = str(e)
    if with_selftest:
        try:
            rep["engine_selftest"] = selftest_engines()
        except Exception as e:
            rep["engine_selftest_error"] = f"{type(e).__name__}: {e}"
    return rep
