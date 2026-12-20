"""Fusion must run on the exact pinned scikit-learn (1.9.1) and refuse anything else instead of warning and continuing."""
import os
import re
import warnings

import pytest

from snowfx import disclosure as D
from tests.test_fusion_engine import _img, _run

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_pin_installed_version_and_pickles_all_agree():
    import joblib, sklearn
    with open(os.path.join(ROOT, "requirements.txt")) as fh:
        pin = re.search(r"^scikit-learn==([\d.]+)", fh.read(), re.M).group(1)
    assert pin == D.SKLEARN_REQUIRED == sklearn.__version__, (pin, D.SKLEARN_REQUIRED, sklearn.__version__)
    for v in ("full", "content"):
        m = joblib.load(os.path.join(D.MODEL_DIR, f"fusion_{v}.joblib"))["model"]
        assert m.__getstate__()["_sklearn_version"] == pin          # the pickles themselves record the training version


def test_models_load_and_score_with_warnings_as_errors(tmp_path):
    with warnings.catch_warnings():
        for cat in (UserWarning, FutureWarning, DeprecationWarning):      # includes sklearn InconsistentVersionWarning
            warnings.simplefilter("error", cat)
        from snowfx.engines.fusion import load_models
        load_models()
    r = _run(_img(tmp_path, (384, 256)), tmp_path)
    assert r.error in (None, "") and r.raw_measurements["sklearn_version"] == D.SKLEARN_REQUIRED
    assert all("version_warning" not in f.measurements for f in r.findings)


def test_other_sklearn_version_is_refused(tmp_path, monkeypatch):
    import sklearn
    monkeypatch.setattr(sklearn, "__version__", "1.8.0")
    monkeypatch.delenv(D.SKLEARN_OVERRIDE_ENV, raising=False)
    r = _run(_img(tmp_path, (384, 256)), tmp_path)
    assert r.exec_status.value == "unsupported" and "1.8.0" in r.error and "1.9.1" in r.error


def test_explicit_override_runs_but_reports_the_mismatch(tmp_path, monkeypatch):
    import sklearn
    monkeypatch.setattr(sklearn, "__version__", "1.8.0")
    monkeypatch.setenv(D.SKLEARN_OVERRIDE_ENV, "1")
    r = _run(_img(tmp_path, (384, 256)), tmp_path)
    assert r.exec_status.value == "completed" and all("1.8.0" in f.measurements["version_warning"] for f in r.findings)
