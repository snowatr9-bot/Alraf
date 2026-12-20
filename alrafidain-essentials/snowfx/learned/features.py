"""Numeric feature vector for the learned fusion model (Pass 5).

Built from the raw measurements of the classical engines plus a few residual statistics.
Deliberately EXCLUDED: JPEG quantisation tables / quality estimates, metadata and file-structure
fields. Those separate CASIA's authentic from tampered files by how the files were saved, not by
what was edited, and a model trained on them would learn the dataset, not forgery.
"""
from __future__ import annotations

import tempfile

import cv2
import numpy as np
from scipy import stats

from ..core.engine import REGISTRY, RunContext
from ..engines import load_all

ENGINES = ("ela", "copy_move", "double_jpeg", "noise_residual", "pixel_stats", "resampling", "splicing")


def _g(d, *keys, default=0.0):
    for k in keys:
        if not isinstance(d, dict) or k not in d:
            return default
        d = d[k]
    return d if isinstance(d, (int, float)) and np.isfinite(d) else default


def _engine_features(name: str, raw: dict) -> dict:
    f = {}
    if name == "ela":
        f = {"flagged_frac": _g(raw, "flagged_fraction_of_valid"), "mean_err": _g(raw, "viz_mean_error"),
             "max_err": _g(raw, "viz_max_error"), "n_regions": len(raw.get("regions", []))}
    elif name == "copy_move":
        s, b = raw.get("sift", {}), raw.get("block", {})
        cl = s.get("verified_clusters", []) if isinstance(s, dict) else []
        f = {"kp": _g(s, "keypoints"), "pairs": _g(s, "candidate_pairs"), "matches": _g(s, "directed_matches"),
             "clusters": len(cl), "max_inl": max([c.get("inliers", 0) for c in cl], default=0),
             "cov": _g(b, "covered_area_fraction"), "shifts": len(b.get("candidate_shifts", [])) if isinstance(b, dict) else 0,
             "lattice": float(bool(_g(b, "lattice_like"))), "repet": float(bool(_g(b, "repetitive_texture_suspected")))}
    elif name == "double_jpeg":
        pf = raw.get("per_frequency", {}) or {}
        r = [v.get("periodicity_ratio", 0) for v in pf.values() if isinstance(v, dict)]
        f = {"per_max": max(r, default=0), "per_mean": float(np.mean(r)) if r else 0.0,
             "per_n_hi": float(sum(x > 3 for x in r)), "blocks": _g(raw, "block_count")}
    elif name == "noise_residual":
        sm, smin, smax = _g(raw, "sigma_median"), _g(raw, "sigma_min"), _g(raw, "sigma_max")
        f = {"sig_med": sm, "range_ratio": smax / (smin + 1e-6), "max_ratio": smax / (sm + 1e-6),
             "rscale": _g(raw, "robust_scale_of_residual"), "n_regions": len(raw.get("regions", []))}
    elif name == "pixel_stats":
        f = {"entropy": _g(raw, "entropy_mean")}
        for k, m in (raw.get("maps") or {}).items():
            f[f"{k}_zmax"], f[f"{k}_zmin"] = _g(m, "z_max"), _g(m, "z_min")
            f[f"{k}_n"] = len(m.get("clusters", [])) if isinstance(m, dict) else 0
    elif name == "resampling":
        f = {"gx": _g(raw, "global_x", "ratio"), "gy": _g(raw, "global_y", "ratio"), "tmax": _g(raw, "tile_stat_max"),
             "tmed": _g(raw, "tile_stat_median"), "flag": _g(raw, "flagged_tiles")}
    elif name == "splicing":
        for k, m in (raw.get("features") or {}).items():
            f[f"{k}_zmax"], f[f"{k}_zmin"] = _g(m, "z_max"), _g(m, "z_min")
            f[f"{k}_n"] = len(m.get("clusters", [])); f[f"{k}_bstep"] = max(m.get("boundary_steps", []) or [0.0])
            f[f"{k}_het"] = float(bool(m.get("heterogeneous")))
    return {f"{name}.{k}": float(v) for k, v in f.items()}


def _residual_features(path: str) -> dict:
    g = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    if g is None:
        return {}
    g = g.astype(np.float32)
    out = {}
    kernels = {"h": np.array([[1, -1]], np.float32), "v": np.array([[1], [-1]], np.float32),
               "lap": np.array([[0, 1, 0], [1, -4, 1], [0, 1, 0]], np.float32)}
    for n, k in kernels.items():
        r = cv2.filter2D(g, -1, k)
        t = 32
        ny, nx = r.shape[0] // t, r.shape[1] // t
        sd = r[:ny * t, :nx * t].reshape(ny, t, nx, t).std(axis=(1, 3)).ravel()
        out[f"res.{n}_std"] = float(r.std()); out[f"res.{n}_kurt"] = float(stats.kurtosis(r.ravel()))
        out[f"res.{n}_tilecv"] = float(sd.std() / (sd.mean() + 1e-6)); out[f"res.{n}_tilemaxr"] = float(sd.max() / (np.median(sd) + 1e-6))
    return out


def extract(path: str) -> dict:
    load_all()
    feats = {}
    with tempfile.TemporaryDirectory() as tmp:
        for name in ENGINES:
            try:
                res = REGISTRY[name].execute(RunContext(path, "0" * 64, tmp, {}))
                feats.update(_engine_features(name, res.raw_measurements or {}))
            except Exception:  # an engine failure leaves its features absent -> filled with 0 by the caller
                pass
    feats.update(_residual_features(path))
    return feats
