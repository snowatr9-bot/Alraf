from pathlib import Path
from snowfx import feature_status as FS
from snowfx.engines import load_all

ROOT = Path(__file__).resolve().parents[1]


def test_doc_in_sync():
    assert (ROOT / "docs/FEATURE_STATUS.md").read_text(encoding="utf-8").strip() == FS.render_markdown().strip(), \
        "regenerate: python -m snowfx.feature_status > docs/FEATURE_STATUS.md"


def test_states_valid_and_unique():
    ids = [f["id"] for f in FS.FEATURES]
    assert len(ids) == len(set(ids))
    assert all(f["state"] in FS.STATES for f in FS.FEATURES)


def test_tested_features_reference_existing_tests():
    for f in FS.FEATURES:
        for t in f["tests"]:
            assert (ROOT / t).exists(), (f["id"], t)
        if f["state"] == "TESTED":
            assert f["tests"], f["id"]
        if f["state"] in ("BLOCKED", "PLACEHOLDER"):
            assert f["needs"] or f["note"], f["id"]


def test_engines_listed_exist_in_registry():
    for e in FS.ENGINES:
        assert e in load_all(), e
