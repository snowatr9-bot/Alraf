import hashlib, json, os, subprocess, sys, pytest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import verify_detector_files as V

H = hashlib.sha256(b"abc").hexdigest()


def mf(tmp, files, raw=None, name="m.json"):
    p = tmp / name; p.write_text(raw if raw is not None else json.dumps({"candidate": "t", "files": files})); return str(p)


@pytest.fixture
def root(tmp_path):
    r = tmp_path / "root"; r.mkdir(); (r / "w.npz").write_bytes(b"abc"); (r / "sub").mkdir(); (r / "sub" / "f.txt").write_bytes(b"abc"); return r


def ent(path, sha=H, role="weights"): return {"path": path, "role": role, "sha256": sha}


def run(tmp_path, root, files):
    return V.verify(mf(tmp_path, files), str(root))


# ---- happy path and basic failures
def test_ok_nested_uppercase_hash(tmp_path, root):
    r = run(tmp_path, root, [ent("w.npz", H.upper()), ent("sub/f.txt", role="data")]); assert r["ok"] and all(f["status"] == "ok" for f in r["files"])


def test_mismatch_missing_nohash_pickle(tmp_path, root):
    assert run(tmp_path, root, [ent("w.npz", "0" * 64)])["files"][0]["status"] == "HASH_MISMATCH"
    assert run(tmp_path, root, [ent("nope.npz")])["files"][0]["status"] == "MISSING"
    assert not run(tmp_path, root, [ent("w.npz", None)])["ok"]
    (root / "w.pt").write_bytes(b"abc"); r = run(tmp_path, root, [ent("w.pt")]); assert not r["ok"] and "UNSAFE_PICKLE" in r["files"][0]["status"]


# ---- path traversal / absolute paths
@pytest.mark.parametrize("bad", ["../x", "sub/../../x", "a/../b", "./w.npz", "sub//f.txt", "/etc/passwd", "C:/Windows/x", "C:x", "\\\\srv\\share\\f", "sub\\f.txt", "w.npz\x00.txt", "sub/", "", "."])
def test_bad_paths_rejected_in_manifest(tmp_path, root, bad):
    with pytest.raises(V.ManifestError): run(tmp_path, root, [ent(bad)])


def test_outside_file_never_read_even_if_hash_matches(tmp_path, root):
    (tmp_path / "outside.bin").write_bytes(b"abc")
    with pytest.raises(V.ManifestError): run(tmp_path, root, [ent("../outside.bin")])
    with pytest.raises(V.ManifestError): run(tmp_path, root, [ent(str(tmp_path / "outside.bin"))])


# ---- symlinks
def test_symlink_file_inside_root_refused(tmp_path, root):
    os.symlink(root / "w.npz", root / "link.npz"); r = run(tmp_path, root, [ent("link.npz")])
    assert not r["ok"] and r["files"][0]["status"] == "SYMLINK_REFUSED" and "sha256" not in r["files"][0]


def test_symlink_file_to_outside_refused(tmp_path, root):
    (tmp_path / "outside.bin").write_bytes(b"abc"); os.symlink(tmp_path / "outside.bin", root / "o.npz")
    r = run(tmp_path, root, [ent("o.npz")]); assert not r["ok"] and r["files"][0]["status"] == "SYMLINK_REFUSED" and "sha256" not in r["files"][0]


def test_symlinked_parent_directory_refused(tmp_path, root):
    out = tmp_path / "outdir"; out.mkdir(); (out / "f.txt").write_bytes(b"abc"); os.symlink(out, root / "dirlink")
    r = run(tmp_path, root, [ent("dirlink/f.txt", role="data")]); assert not r["ok"] and r["files"][0]["status"] == "SYMLINK_REFUSED"


def test_symlinked_root_is_resolved_and_contents_still_checked(tmp_path, root):
    os.symlink(root, tmp_path / "rootlink"); assert V.verify(mf(tmp_path, [ent("w.npz")]), str(tmp_path / "rootlink"))["ok"]


def test_dangling_symlink_refused(tmp_path, root):
    os.symlink(root / "gone", root / "dangle"); assert run(tmp_path, root, [ent("dangle")])["files"][0]["status"] == "SYMLINK_REFUSED"


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="no mkfifo")
def test_fifo_and_directory_not_opened(tmp_path, root):
    os.mkfifo(root / "pipe"); r = run(tmp_path, root, [ent("pipe", role="data"), ent("sub", role="data")])
    assert [f["status"] for f in r["files"]] == ["NOT_A_REGULAR_FILE"] * 2


def test_file_used_as_directory(tmp_path, root):
    assert run(tmp_path, root, [ent("w.npz/x")])["files"][0]["status"] == "NOT_A_DIRECTORY"


# ---- malformed SHA-256
@pytest.mark.parametrize("bad", ["abc", "g" * 64, "0" * 63, "0" * 65, " " + "0" * 63, "0" * 64 + "\n", 123, True, [], {}])
def test_malformed_hash(tmp_path, root, bad):
    with pytest.raises(V.ManifestError): run(tmp_path, root, [ent("w.npz", bad)])


# ---- malformed manifests
@pytest.mark.parametrize("raw", ["", "not json", "[]", "null", '"s"', "{}", '{"candidate": "t"}', '{"candidate": "t", "files": []}', '{"candidate": "t", "files": "x"}', '{"candidate": "", "files": [1]}',
                                 '{"candidate": 5, "files": []}', '{"candidate": "t", "files": [1]}', '{"candidate": "t", "files": [{}]}', '{"candidate": "t", "files": [{"path": "a", "role": "bogus"}]}',
                                 '{"candidate": "t", "files": [{"path": "a", "role": "code"}, {"path": "a", "role": "code"}]}', '{"candidate": "t", "candidate": "u", "files": []}',
                                 '{"candidate": "t", "files": [{"path": "a", "role": "code", "source_url": 5}]}'])
def test_malformed_manifest(tmp_path, root, raw):
    with pytest.raises(V.ManifestError): V.verify(mf(tmp_path, None, raw=raw), str(root))


def test_missing_and_binary_manifest_and_bad_root(tmp_path, root):
    with pytest.raises(V.ManifestError): V.verify(str(tmp_path / "none.json"), str(root))
    (tmp_path / "b.json").write_bytes(b"\xff\xfe\x00"); 
    with pytest.raises(V.ManifestError): V.verify(str(tmp_path / "b.json"), str(root))
    with pytest.raises(V.ManifestError): V.verify(mf(tmp_path, [ent("w.npz")]), str(tmp_path / "nonexistent"))
    with pytest.raises(V.ManifestError): V.verify(mf(tmp_path, [ent("w.npz")]), str(root / "w.npz"))


def test_cli_exit_codes(tmp_path, root):
    py = [sys.executable, os.path.join(ROOT, "tools", "verify_detector_files.py")]
    assert subprocess.run(py + [mf(tmp_path, [ent("w.npz")]), str(root)], capture_output=True).returncode == 0
    assert subprocess.run(py + [mf(tmp_path, [ent("w.npz", "0" * 64)]), str(root)], capture_output=True).returncode == 1
    r = subprocess.run(py + [mf(tmp_path, [ent("../x")]), str(root)], capture_output=True, text=True); assert r.returncode == 2 and "manifest_errors" in r.stdout
    assert subprocess.run(py, capture_output=True).returncode == 2


def test_templates_valid_but_unverifiable_without_files(tmp_path):
    for n in ("raiw_vits_manifest.template.json", "commfor_manifest.template.json"):
        p = os.path.join(ROOT, "detectors_candidates", n); V.load_manifest(p)
        empty = tmp_path / n; empty.mkdir(); assert not V.verify(p, str(empty))["ok"]
