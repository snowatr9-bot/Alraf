#!/usr/bin/env python3
"""Build a manifest of OBSERVED files for tools/verify_detector_files.py. Offline; reads bytes only; never loads or executes anything.
Reference hashes come ONLY from --upstream (a JSON map {relative path: 64-hex SHA-256 copied from the upstream page, or null}); the locally computed hash is never used as the reference.
Symlinks, special files and paths outside --root are skipped and reported."""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verify_detector_files as V

ROLE_BY_EXT = {".npz": "weights", ".onnx": "weights", ".safetensors": "weights", ".pt": "weights", ".pth": "weights", ".pkl": "weights", ".bin": "weights", ".ckpt": "weights",
               ".py": "code", ".zip": "code", ".whl": "code", ".json": "config", ".toml": "config", ".md": "config", ".txt": "config", ".yaml": "config", ".yml": "config"}


def build(root, candidate, upstream):
    if not os.path.isdir(root): raise V.ManifestError("root is not an existing directory")
    root_real = os.path.realpath(root); up = upstream or {}; files, skipped = [], []
    for dp, dn, fn in os.walk(root_real, followlinks=False):
        dn[:] = sorted(d for d in dn if not os.path.islink(os.path.join(dp, d)) and d != ".git")
        for f in sorted(fn):
            rel = os.path.relpath(os.path.join(dp, f), root_real).replace(os.sep, "/")
            if V.check_relpath(rel): skipped.append((rel, "unsafe path")); continue
            fd, why = V._open_safely(root_real, rel)
            if why: skipped.append((rel, why)); continue
            os.close(fd); low = f.lower()
            role = "license" if low.startswith("license") or low.startswith("licence") else ROLE_BY_EXT.get(os.path.splitext(low)[1], "data")
            ref = up.get(rel)
            if ref is not None and (not isinstance(ref, str) or not V.HEX64.fullmatch(ref)): raise V.ManifestError(f"upstream hash for {rel!r} is not 64 hex characters")
            files.append({"path": rel, "role": role, "sha256": ref.lower() if ref else None, "source_url": (up.get("_urls", {}) or {}).get(rel, "UNKNOWN")})
    unknown = sorted(k for k in up if k != "_urls" and k not in {e["path"] for e in files})
    return {"candidate": candidate, "files": files}, skipped, unknown


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--candidate", required=True); ap.add_argument("--root", required=True); ap.add_argument("--upstream"); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    try:
        up = json.load(open(a.upstream, encoding="utf-8")) if a.upstream else {}
        if not isinstance(up, dict): raise V.ManifestError("upstream file must be a JSON object")
        m, skipped, unknown = build(a.root, a.candidate, up)
        if not m["files"]: raise V.ManifestError("no files found under root")
    except (V.ManifestError, OSError, json.JSONDecodeError) as e: print("error:", e, file=sys.stderr); sys.exit(2)
    json.dump(m, open(a.out, "w", encoding="utf-8"), indent=1)
    for rel, why in skipped: print(f"SKIPPED {rel}: {why}", file=sys.stderr)
    for rel in unknown: print(f"WARNING upstream hash given for a file that is not present: {rel}", file=sys.stderr)
    print(f"wrote {a.out}: {len(m['files'])} files, {sum(1 for e in m['files'] if not e['sha256'])} without upstream hash")
