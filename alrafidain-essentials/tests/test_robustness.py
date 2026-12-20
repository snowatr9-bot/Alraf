"""Robustness framework tests: real transforms, real engine runs, pristine-original guarantees."""
import hashlib
import json
import os

import numpy as np
import pytest
from PIL import Image

from snowfx.engines import load_all
from snowfx.robustness.runner import run_robustness, sha256_file
from snowfx.robustness.transforms import BY_NAME, TRANSFORMS
from tests.conftest import synth_scene

load_all()


def _sample(tmp_path, seed=7):
    d = tmp_path / "orig"; d.mkdir()
    base = synth_scene(320, 256, seed); a = base.copy(); a[60:120, 150:210] = base[130:190, 30:90]
    pos, neg = str(d / "pos.png"), str(d / "neg.png")
    Image.fromarray(a).save(pos); Image.fromarray(base).save(neg)
    return [{"engine": "copy_move", "file": pos, "label": 1, "kind": "copy", "bboxes": [[30, 130, 60, 60], [150, 60, 60, 60]]},
            {"engine": "copy_move", "file": neg, "label": 0, "kind": "clean"}]


def test_run_keeps_originals_pristine_and_records_every_transformation(tmp_path):
    s = _sample(tmp_path); before = {x["file"]: sha256_file(x["file"]) for x in s}
    ts = [BY_NAME[n] for n in ("identity", "jpeg_q75", "resize_0.75", "crop_offset_13_13", "noise_s5")]
    res = run_robustness(s, str(tmp_path / "ws"), ts)
    assert res["originals_unchanged"] and before == {x["file"]: sha256_file(x["file"]) for x in s}
    assert len(res["manifest"]) == 2 * 4                       # identity makes no copy
    for m in res["manifest"]:
        p = tmp_path / "ws" / m["derived_file"]
        assert hashlib.sha256(p.read_bytes()).hexdigest() == m["derived_sha256"]
        assert m["transform"]["params"] is not None and m["original_sha256"] in before.values() and m["seed"] >= 20260101
    ident = res["summary"]["copy_move"]["by_transform"]["identity"]
    assert ident["recall"] == 1.0 and ident["fpr"] == 0.0 and ident["delta_recall"] == 0.0


def test_workspace_inside_sample_dir_is_refused(tmp_path):
    s = _sample(tmp_path)
    with pytest.raises(ValueError):
        run_robustness(s, os.path.dirname(s[0]["file"]), [BY_NAME["identity"]])


def test_transforms_are_deterministic_and_bboxes_follow_geometry():
    img = synth_scene(200, 160, 3)
    a = BY_NAME["noise_s5"].fn(img, np.random.default_rng(1)); b = BY_NAME["noise_s5"].fn(img, np.random.default_rng(1))
    assert np.array_equal(a, b)
    assert BY_NAME["resize_0.5"].bbox_map([40, 20, 80, 60], img.shape[:2], (80, 100)) == [20, 10, 40, 30]
    assert BY_NAME["crop_offset_13_13"].bbox_map([0, 0, 40, 40], img.shape[:2], (147, 187)) is None   # 27x27 of 40x40 left (<50%)
    assert BY_NAME["crop_offset_13_13"].bbox_map([5, 5, 40, 40], img.shape[:2], (147, 187)) == [0, 0, 32, 32]
    assert len({t.name for t in TRANSFORMS}) == len(TRANSFORMS) and all(t.params is not None for t in TRANSFORMS)
