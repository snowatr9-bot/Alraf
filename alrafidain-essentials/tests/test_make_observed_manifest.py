import hashlib, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import make_observed_manifest as M, verify_detector_files as V
import pytest

H = hashlib.sha256(b"abc").hexdigest()


def test_reference_hash_only_from_upstream(tmp_path):
    r = tmp_path / "r"; r.mkdir(); (r / "w.onnx").write_bytes(b"abc"); (r / "LICENSE").write_bytes(b"x"); (r / "a.py").write_bytes(b"y")
    m, skipped, unknown = M.build(str(r), "t", {"w.onnx": H, "gone.bin": H})
    by = {e["path"]: e for e in m["files"]}
    assert by["w.onnx"]["sha256"] == H and by["LICENSE"]["sha256"] is None and by["LICENSE"]["role"] == "license" and by["a.py"]["role"] == "code" and unknown == ["gone.bin"]
    (tmp_path / "m.json").write_text(json.dumps(m)); rep = V.verify(str(tmp_path / "m.json"), str(r))
    assert not rep["ok"]  # LICENSE / a.py have no upstream hash => cannot verify
    assert {f["path"]: f["status"] for f in rep["files"]}["w.onnx"] == "ok"


def test_symlinks_and_bad_upstream_hash(tmp_path):
    r = tmp_path / "r"; r.mkdir(); (r / "f").write_bytes(b"abc"); os.symlink(r / "f", r / "link"); os.symlink(tmp_path, r / "dl")
    m, skipped, _ = M.build(str(r), "t", {}); assert [e["path"] for e in m["files"]] == ["f"] and any(w == "SYMLINK_REFUSED" for _, w in skipped)
    with pytest.raises(V.ManifestError): M.build(str(r), "t", {"f": "xyz"})
    with pytest.raises(V.ManifestError): M.build(str(tmp_path / "none"), "t", {})
