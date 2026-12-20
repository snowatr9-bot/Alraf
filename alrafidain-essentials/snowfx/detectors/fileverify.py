"""Verify candidate-detector files against a manifest BEFORE any evaluation.

Offline. Reads files only; never imports, loads or executes weights or code.

Manifest (JSON object):
  {"candidate": "<non-empty text>",
   "files": [{"path": "relative/posix/path", "role": "weights|code|license|config|data",
              "sha256": "<64 hex chars>" | null, "source_url": "<text, optional>"}, ...]}

Safety rules enforced for every file:
  * `path` must be a relative POSIX path: no absolute paths, no drive letters/UNC, no backslashes, no NUL, no empty or "." / ".." components,
    no trailing slash (directory entries are not allowed: list files, or supply one archive and hash it).
  * The resolved real path must stay inside the resolved root directory.
  * Symbolic links are refused anywhere on the path (final file or any parent directory inside the root).
  * Only regular files are opened (no FIFOs, devices, directories); the file is opened with O_NOFOLLOW and re-checked with fstat.
  * A file that fails these checks is never opened or hashed.
Exit codes: 0 all verified; 1 verification failed; 2 malformed manifest/usage/root."""
import hashlib, json, os, re, stat, sys

UNSAFE = (".pt", ".pth", ".pkl", ".pickle", ".bin", ".ckpt")
ROLES = ("weights", "code", "license", "config", "data")
HEX64 = re.compile(r"[0-9a-fA-F]{64}")
MAX_MANIFEST_BYTES = 1 << 20


class ManifestError(ValueError):
    def __init__(self, errors):
        self.errors = errors if isinstance(errors, list) else [errors]
        super().__init__("; ".join(self.errors))


def sha256_fd(fd):
    h = hashlib.sha256()
    while True:
        b = os.read(fd, 1 << 20)
        if not b: break
        h.update(b)
    return h.hexdigest()


def _no_dupes(pairs):
    d = {}
    for k, v in pairs:
        if k in d: raise ManifestError(f"duplicate JSON key: {k!r}")
        d[k] = v
    return d


def check_relpath(p):
    """Return None if the manifest path is acceptable, else a reason string."""
    if not isinstance(p, str) or not p: return "path must be a non-empty string"
    if "\x00" in p: return "NUL byte in path"
    if "\\" in p: return "backslash in path (use POSIX '/')"
    if p.startswith("/") or re.match(r"^[A-Za-z]:", p): return "absolute path"
    if p.endswith("/"): return "directory entry not allowed; list files or supply an archive"
    for part in p.split("/"):
        if part in ("", ".", ".."): return f"illegal path component {part!r}"
    return None


def load_manifest(path):
    try:
        if os.path.getsize(path) > MAX_MANIFEST_BYTES: raise ManifestError("manifest larger than 1 MiB")
        with open(path, "r", encoding="utf-8") as f: m = json.load(f, object_pairs_hook=_no_dupes)
    except ManifestError: raise
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e: raise ManifestError(f"cannot read manifest: {type(e).__name__}")
    errs = []
    if not isinstance(m, dict): raise ManifestError("manifest must be a JSON object")
    if not isinstance(m.get("candidate"), str) or not m["candidate"].strip(): errs.append("'candidate' must be a non-empty string")
    files = m.get("files")
    if not isinstance(files, list) or not files: raise ManifestError(errs + ["'files' must be a non-empty list"])
    seen = set()
    for i, e in enumerate(files):
        w = f"files[{i}]"
        if not isinstance(e, dict): errs.append(f"{w}: must be an object"); continue
        r = check_relpath(e.get("path"))
        if r: errs.append(f"{w}.path: {r}")
        elif e["path"] in seen: errs.append(f"{w}.path: duplicate {e['path']!r}")
        else: seen.add(e["path"])
        if e.get("role") not in ROLES: errs.append(f"{w}.role: must be one of {ROLES}")
        h = e.get("sha256")
        if h is not None and (not isinstance(h, str) or not HEX64.fullmatch(h)): errs.append(f"{w}.sha256: must be 64 hex characters or null")
        if "source_url" in e and e["source_url"] is not None and not isinstance(e["source_url"], str): errs.append(f"{w}.source_url: must be a string")
    if errs: raise ManifestError(errs)
    return m


def _open_safely(root_real, rel):
    """Return (fd, None) or (None, reason). Never follows symlinks; stays inside root_real."""
    cur = root_real
    parts = rel.split("/")
    for i, part in enumerate(parts):
        cur = os.path.join(cur, part)
        try: st = os.lstat(cur)
        except FileNotFoundError: return None, "MISSING"
        except OSError: return None, "UNREADABLE"
        if stat.S_ISLNK(st.st_mode): return None, "SYMLINK_REFUSED"
        if i < len(parts) - 1 and not stat.S_ISDIR(st.st_mode): return None, "NOT_A_DIRECTORY"
    real = os.path.realpath(cur)
    if os.path.commonpath([root_real, real]) != root_real or real != cur: return None, "OUTSIDE_ROOT"
    if not stat.S_ISREG(os.lstat(cur).st_mode): return None, "NOT_A_REGULAR_FILE"
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NONBLOCK", 0)
    try: fd = os.open(cur, flags)
    except OSError: return None, "SYMLINK_REFUSED_OR_UNREADABLE"
    if not stat.S_ISREG(os.fstat(fd).st_mode): os.close(fd); return None, "NOT_A_REGULAR_FILE"
    return fd, None


def verify(manifest_path, root):
    m = load_manifest(manifest_path)
    if not os.path.isdir(root): raise ManifestError("root is not an existing directory")
    root_real = os.path.realpath(root); rows, ok = [], True
    for e in m["files"]:
        r = {"path": e["path"], "role": e["role"], "source_url": e.get("source_url"), "status": "ok"}
        fd, why = _open_safely(root_real, e["path"])
        if why: r["status"] = why; ok = False; rows.append(r); continue
        try: r["size"] = os.fstat(fd).st_size; r["sha256"] = sha256_fd(fd)
        finally: os.close(fd)
        ref = e.get("sha256")
        if not ref: r["status"] = "NO_REFERENCE_HASH (recorded only; not trusted until the upstream hash is confirmed)"; ok = False
        elif r["sha256"] != ref.lower(): r["status"] = "HASH_MISMATCH"; ok = False
        if e["role"] == "weights" and e["path"].lower().endswith(UNSAFE):
            r["status"] += " | UNSAFE_PICKLE_FORMAT (refused by Rafidain policy)"; ok = False
        rows.append(r)
    return {"candidate": m["candidate"], "ok": ok, "files": rows}


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        print("usage: verify_detector_files.py manifest.json files_root", file=sys.stderr)
        return 2
    try:
        rep = verify(argv[0], argv[1])
    except ManifestError as e:
        print(json.dumps({"ok": False, "manifest_errors": e.errors}, indent=1))
        return 2
    print(json.dumps(rep, indent=1))
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
