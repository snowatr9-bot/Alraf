"""Al-Rafidain Essentials command line.

  python -m snowfx start|stop|health|doctor|diagnostics|selftest|version   (operations; see --help of each)
  python -m snowfx serve [--data DIR --port N ...]                          (run the server in the foreground)
  python -m snowfx --data ./snowfx-data --port 8000                         (legacy form: same as 'serve')
"""
import argparse
import json
import sys

from . import ops

COMMANDS = ("serve", "start", "stop", "health", "doctor", "diagnostics", "selftest", "version")


def _common(ap: argparse.ArgumentParser) -> None:
    ap.add_argument("--data", default="./snowfx-data", help="data directory (evidence, DB, exports, logs)")
    ap.add_argument("--host", default="127.0.0.1", help="bind address (use 0.0.0.0 only behind TLS/proxy)")
    ap.add_argument("--port", type=int, default=8000)


def _serve(a) -> int:
    rep = ops.preflight(a.data, a.host, a.port)
    fails = [c for c in rep["checks"] if c["level"] == "fail"]
    if fails:                                                   # say WHY instead of exiting silently
        print("Al-Rafidain Essentials cannot start:\n" + ops.format_preflight({"level": "fail", "checks": fails}), file=sys.stderr)
        return 1
    for c in rep["checks"]:
        if c["level"] == "warn":
            print(f"WARNING: {c['title']} - {c['fix']}", file=sys.stderr)
    import uvicorn

    from .api.app import create_app
    print(f"Al-Rafidain Essentials v{ops.__version__} -> http://{a.host}:{a.port}   (data: {a.data})", flush=True)
    try:
        uvicorn.run(create_app(a.data, a.workers, a.max_upload_mb * 1024 * 1024), host=a.host, port=a.port, log_level="info")
    except Exception as e:                                      # noqa: BLE001 - report any start-up failure with its reason
        print(f"Al-Rafidain Essentials stopped: {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = argv[0] if argv and argv[0] in COMMANDS else "serve"
    rest = argv[1:] if argv and argv[0] in COMMANDS else argv
    ap = argparse.ArgumentParser(prog=f"snowfx {cmd}", description=__doc__ if cmd == "serve" else None)
    _common(ap)
    if cmd in ("serve", "start"):
        ap.add_argument("--workers", type=int, default=2, help="concurrent analysis workers")
        ap.add_argument("--max-upload-mb", type=int, default=512)
    if cmd == "diagnostics":
        ap.add_argument("--out", help="write the report to this JSON file")
        ap.add_argument("--no-selftest", action="store_true")
    a = ap.parse_args(rest)
    if cmd == "serve":
        return _serve(a)
    if cmd == "start":
        code, msg = ops.start(a.data, a.host, a.port, a.workers, a.max_upload_mb)
        print(msg)
        return code
    if cmd == "stop":
        code, msg = ops.stop(a.data)
        print(msg)
        return code
    if cmd == "health":
        h = ops.health(a.host, a.port)
        print(json.dumps(h, indent=1))
        return 0 if h.get("ok") else 1
    if cmd == "doctor":
        rep = ops.preflight(a.data, a.host, a.port)
        print(ops.format_preflight(rep))
        return 0 if rep["level"] != "fail" else 1
    if cmd == "diagnostics":
        rep = ops.diagnostics(a.data, a.host, a.port, not a.no_selftest)
        text = json.dumps(rep, indent=1, ensure_ascii=False)
        if a.out:
            with open(a.out, "w", encoding="utf-8") as f:
                f.write(text)
            print(f"Diagnostics written to {a.out}")
        else:
            print(text)
        bad = [e for e in rep.get("engine_selftest", []) if e["exec_status"] == "failed"]
        return 1 if rep["preflight"]["level"] == "fail" or bad else 0
    if cmd == "selftest":
        res = ops.selftest_engines()
        for r in res:
            print(f"{r['engine']:<16} {r['exec_status']:<10} {r.get('error') or r.get('note') or ''}")
        return 1 if any(r["exec_status"] == "failed" for r in res) else 0
    print(ops.__version__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
