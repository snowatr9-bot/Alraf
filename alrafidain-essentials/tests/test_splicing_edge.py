"""Regression (Pass 5): a flagged cluster touching the right edge crashed when tiles-across < tile size."""
import numpy as np
from PIL import Image

from snowfx.core.engine import RunContext
from snowfx.engines.splicing import SplicingEngine


def test_cluster_on_right_edge_does_not_crash(tmp_path):
    a = np.random.default_rng(0).normal(120, 4, (256, 384, 3))
    a[64:192, 320:384, 0] += 90
    p = str(tmp_path / "edge.png")
    Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(p)
    res = SplicingEngine().execute(RunContext(p, "0" * 64, str(tmp_path / "out")))
    assert res.error in (None, "")
    assert res.raw_measurements["tiles"] == [8, 12]
