"""ELA v2 tests. They exercise the real engine on real (generated) JPEGs; nothing is mocked."""
import io

import numpy as np
from PIL import Image

from snowfx.core.models import Status
from snowfx.engines.ela import ELAEngine, ghost_stack, luminance
from tests.conftest import synth_scene
from tests.helpers import run_engine, statuses

ELA = ELAEngine()


def _jpg(arr, q):
    b = io.BytesIO(); Image.fromarray(arr).save(b, "JPEG", quality=q, subsampling=0); return b.getvalue()


def _rt(arr, q):
    return np.array(Image.open(io.BytesIO(_jpg(arr, q))).convert("RGB"))


def test_regression_degenerate_mad_does_not_flag_clean_jpeg(tmp_path):
    """Pass 3 defect: clean q90 JPEG -> near-zero ELA error -> MAD floor 1e-6 -> z ~ 1e5 -> false 'Anomaly'. Must stay fixed."""
    n_flagged = 0
    for seed in range(100, 108):
        p = tmp_path / f"c{seed}.jpg"; p.write_bytes(_jpg(synth_scene(512, 384, seed), 90))
        n_flagged += Status.ANOMALY in statuses(run_engine(ELA, str(p)))
    assert n_flagged == 0


def test_detects_pasted_region_with_different_history_and_localises_it(tmp_path):
    clean = synth_scene(512, 384, 42); donor = synth_scene(512, 384, 742)
    e = _rt(clean, 70); e[100:228, 150:278] = donor[100:228, 150:278]
    p = tmp_path / "pos.jpg"; p.write_bytes(_jpg(e, 95))
    res = run_engine(ELA, str(p))
    assert Status.ANOMALY in statuses(res)
    regs = [r for f in res.findings for r in f.regions]
    hit = [r for r in regs if r.x < 278 and r.x + r.w > 150 and r.y < 228 and r.y + r.h > 100]
    assert hit, "flagged region must overlap the pasted patch"
    assert res.raw_measurements["regions"][0]["peak_quality"] in range(60, 80)   # ghost peak sits near the earlier quality (70)


def test_non_jpeg_is_inconclusive_not_clean(tmp_path):
    p = tmp_path / "a.png"; Image.fromarray(synth_scene(256, 256, 3)).save(p)
    res = run_engine(ELA, str(p))
    assert statuses(res) == {Status.INCONCLUSIVE}


def test_flat_image_is_inconclusive(tmp_path):
    p = tmp_path / "flat.jpg"; p.write_bytes(_jpg(np.full((256, 256, 3), 128, np.uint8), 90))
    assert statuses(run_engine(ELA, str(p))) == {Status.INCONCLUSIVE}


def test_strip_processing_equals_full_image_processing():
    Y = luminance(synth_scene(320, 272, 5))
    qs = [60, 80]
    a = ghost_stack(Y, qs, 16, strip=16); b = ghost_stack(Y, qs, 16, strip=1024)
    assert np.allclose(a, b)


def test_visualisation_is_separate_and_labelled(tmp_path):
    p = tmp_path / "c.jpg"; p.write_bytes(_jpg(synth_scene(256, 256, 9), 90))
    res = run_engine(ELA, str(p))
    assert any("VISUALISATION ONLY" in (a.legend or "") for a in res.artifacts)
    assert res.parameters["z_threshold"] >= 5 and res.version == "2.0.0"
