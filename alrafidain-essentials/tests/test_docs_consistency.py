"""Docs must agree with the code on version and on Fusion's UI exposure."""
import os, re
import snowfx

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rd = lambda p: open(os.path.join(ROOT, p), encoding="utf-8").read()


def test_version_consistent():
    v = snowfx.__version__
    assert f"(v{v}" in rd("README.md").split("\n")[2]
    assert f"v{v}" in rd("docs/STATUS.md").split("\n")[0]
    assert f"v{v}" in rd("docs/KNOWN_LIMITATIONS.md").split("\n")[0]
    assert rd("CHANGELOG.md").split("\n")[2].startswith(f"## {v}")


def test_no_stale_fusion_ui_claims():
    for f in ("docs/FUSION.md", "docs/STATUS.md", "docs/KNOWN_LIMITATIONS.md", "README.md", "docs/user_manual.md"):
        t = rd(f).lower()
        assert not re.search(r"not (yet )?exposed in the ui|ui exposure planned|exposure planned", t), f
        assert "**not yet**: reachable" not in t, f
