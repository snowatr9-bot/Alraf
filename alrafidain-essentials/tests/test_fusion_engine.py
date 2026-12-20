import json
import os
import shutil

import numpy as np
import pytest
from PIL import Image

from snowfx.core.engine import RunContext
from snowfx.core.models import Status


def _img(tmp_path, size, name="a.jpg"):
    a = np.random.default_rng(1).normal(120, 30, (size[1], size[0], 3)).clip(0, 255).astype(np.uint8)
    p = str(tmp_path / name); Image.fromarray(a).save(p, quality=80); return p


def _run(p, tmp_path):
    from snowfx.engines import load_all
    from snowfx.core.engine import REGISTRY
    load_all()
    return REGISTRY["fusion"].execute(RunContext(p, "0" * 64, str(tmp_path / "out")))


def test_scores_small_image(tmp_path):
    r = _run(_img(tmp_path, (384, 256)), tmp_path)
    assert r.error in (None, "") and {f.measurements["variant"] for f in r.findings} == {"full", "content"}
    assert all(f.status in (Status.ANOMALY, Status.NO_ANOMALY) for f in r.findings)
    assert all(f.regions == [] for f in r.findings)


def test_large_image_is_inconclusive(tmp_path):
    r = _run(_img(tmp_path, (1600, 1200)), tmp_path)
    assert [f.status for f in r.findings] == [Status.INCONCLUSIVE]


def test_tampered_model_file_is_refused(tmp_path, monkeypatch):
    from snowfx.engines import fusion
    d = tmp_path / "m"; shutil.copytree(fusion.MODEL_DIR, d)
    with open(d / "fusion_full.joblib", "ab") as fh:
        fh.write(b"x")
    with pytest.raises(Exception, match="SHA-256"):
        fusion.load_models(str(d))
