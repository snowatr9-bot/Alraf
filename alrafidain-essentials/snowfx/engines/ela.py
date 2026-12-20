"""A1: Error Level Analysis (v2) - visualisation kept separate from classification.

v1 (Pass 3) classified on a *single-quality* ELA map using a z-score with a 1e-6 MAD floor. On clean JPEGs saved at the
recompression quality the map is almost exactly zero (mean error ~0.02 grey levels), the MAD collapsed to the floor and
any non-zero block scored z ~ 1e5. That is a degenerate statistic, not a threshold problem (see docs/ELA_STUDY.md).

v2 therefore separates two things:

* VISUALISATION (``ela_heatmap``): classic ELA map, kept for human inspection. It is never used for the verdict.
* CLASSIFICATION: JPEG-ghost analysis (Farid 2009 idea). The luminance channel is recompressed at a grid of qualities;
  per 16x16 block the squared recompression error E_q(b) is compared with what the block's *texture and brightness*
  predict (robust regression of log E_q on local variance and mean). A region with a different compression history
  shows a compact departure from that expectation. Flags require (a) an absolute effect size, (b) a
  variance floor on the residual scale (no division by ~0), (c) compact area, (d) a narrow-peak profile across qualities
  (broad all-quality offsets indicate texture-model misfit, not a ghost). The engine reports Inconclusive when the image is not JPEG, too flat/saturated, or the departure is not
  localised (a global difference is not region evidence).

Limits: JPEG input only; assumes the 8x8 grid is aligned with the last compression (a crop breaks this - see the
double-JPEG engine's offset search); resized images, heavy filtering and very low qualities reduce sensitivity.
"""
from __future__ import annotations

import io

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

from ..core.engine import BaseEngine, RunContext, register
from ..core.models import Region, Status
from .imgutil import is_jpeg, load_rgb, sniff_format
from .jpegcoef import decode_coefficients, estimate_quality


def jet(v: np.ndarray) -> np.ndarray:
    """Map [0,1] float to an RGB heatmap (OpenCV JET)."""
    g = (np.clip(v, 0, 1) * 255).astype(np.uint8)
    return cv2.cvtColor(cv2.applyColorMap(g, cv2.COLORMAP_JET), cv2.COLOR_BGR2RGB)


def luminance(rgb: np.ndarray) -> np.ndarray:
    return np.clip(np.rint(0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]), 0, 255).astype(np.uint8)


def ghost_stack(Y: np.ndarray, qualities, B: int, strip: int = 1024) -> np.ndarray:
    """Mean squared recompression error per BxB block for each quality: shape (nq, hb, wb).
    Grayscale JPEG has no chroma subsampling, and 8x8 DCT blocks are independent, so processing row strips whose
    height is a multiple of 16 is exactly equivalent to processing the full image (bounded memory)."""
    h, w = Y.shape
    hb, wb = h // B, w // B
    out = np.zeros((len(qualities), hb, wb), np.float64)
    strip = max(B, (strip // 16) * 16)
    for r0 in range(0, hb * B, strip):
        r1 = min(r0 + strip, hb * B)
        piece = Y[r0:r1, :wb * B]
        for qi, q in enumerate(qualities):
            buf = io.BytesIO()
            Image.fromarray(piece, "L").save(buf, "JPEG", quality=int(q))
            rec = np.array(Image.open(io.BytesIO(buf.getvalue())).convert("L"))
            d = (piece.astype(np.float32) - rec.astype(np.float32)) ** 2
            out[qi, r0 // B:r1 // B] = d.reshape((r1 - r0) // B, B, wb, B).mean(axis=(1, 3))
    return out


def block_covariates(Y: np.ndarray, B: int):
    h, w = Y.shape
    hb, wb = h // B, w // B
    t = Y[:hb * B, :wb * B].astype(np.float32)
    v = t.reshape(hb, B, wb, B)
    mean = v.mean(axis=(1, 3))
    var = v.var(axis=(1, 3))
    sat = ((v <= 2) | (v >= 253)).mean(axis=(1, 3))
    return mean, var, sat


def robust_fit(X: np.ndarray, y: np.ndarray, iters: int = 6):
    """Huber IRLS; returns coefficients."""
    w = np.ones(len(y))
    beta = np.zeros(X.shape[1])
    for _ in range(iters):
        sw = np.sqrt(w)
        beta, *_ = np.linalg.lstsq(X * sw[:, None], y * sw, rcond=None)
        r = y - X @ beta
        s = max(1.4826 * np.median(np.abs(r - np.median(r))), 1e-3)
        c = 1.345 * s
        w = np.where(np.abs(r) <= c, 1.0, c / np.maximum(np.abs(r), 1e-9))
    return beta


class ELAEngine(BaseEngine):
    name = "ela"
    version = "2.0.0"
    input_requirements = "JPEG image (decodable raster). Non-JPEG input yields Inconclusive; the heat map is still drawn."
    default_params = {
        "viz_quality": "auto",          # quality for the classic ELA visualisation (never used for the verdict)
        "block": 16,
        "qualities": [40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 95],
        "z_threshold": 5.0,             # residual / robust scale
        "min_effect_log": 0.60,         # |log-ratio of error vs expectation| >= 0.60  (factor ~1.8x)
        "scale_floor_log": 0.20,        # floor of the robust residual scale (prevents division by ~0)
        "min_region_blocks": 12,
        "min_persist_qualities": 1,     # qualities at which a block must depart (a ghost is a NARROW peak at the earlier quality)
        "max_broad_fraction": 0.5,      # reject if the departure is present at more than this fraction of qualities (broad = texture misfit)
        "min_variance": 6.0,            # blocks flatter than this (grey^2) carry no ELA information
        "max_saturation": 0.10,
        "min_valid_fraction": 0.25,
        "max_flagged_fraction": 0.35,   # a "departure" covering more than this is global, not a region
    }
    limitations = [
        "MEASURED (CASIA 1.0, dev split, ELA 2.0.0): flags 5.5% of manipulated images and 1.9% of authentic ones. Weak as a standalone detector; use only as a visual aid.",
        "ELA/ghost analysis is heuristic: texture, edges, saturation, resizing and filtering all change recompression error.",
        "Sensitivity depends on the earlier compression quality and on the final save quality; a region whose history "
        "does not differ measurably from the rest cannot be found.",
        "JPEG input only; a crop (8x8 grid shift), resize or re-photograph invalidates the grid assumption.",
        "Departures are reported as regions with effect sizes, never as proof of manipulation. Benign operations "
        "(local filtering, pasting content that shares the same history) can produce or hide them.",
        "Threshold defaults were set on synthetic development data only; real-photo performance is reported in docs/ELA_STUDY.md.",
    ]

    def _run(self, ctx: RunContext, p):
        rgb = load_rgb(ctx.path)
        h, w = rgb.shape[:2]
        fmt = sniff_format(ctx.path)[0]
        B = int(p["block"])
        src_q = None
        if is_jpeg(ctx.path):
            try:
                jd = decode_coefficients(ctx.path)
                src_q = estimate_quality(jd.qtables[jd.components[0].tq])["quality"]
            except Exception:                                    # noqa: BLE001 - quality is informational only
                src_q = None

        # ---------------- visualisation (never used for the verdict)
        ctx.progress(0.05, "classic ELA visualisation")
        vq = int(p["viz_quality"]) if p["viz_quality"] != "auto" else (75 if src_q is None or src_q >= 85 else max(40, src_q - 15))
        buf = io.BytesIO()
        Image.fromarray(rgb).save(buf, "JPEG", quality=vq, subsampling=0)
        re = np.array(Image.open(io.BytesIO(buf.getvalue())).convert("RGB"))
        err = np.abs(rgb.astype(np.int16) - re.astype(np.int16)).max(axis=2).astype(np.float32)
        mx = float(err.max()) or 1.0
        art_map = ctx.save_png("ela_heatmap", jet(err / mx), legend="VISUALISATION ONLY. JET colormap: blue=0 error, red=scale max.",
                               scale=f"0 .. {mx:.1f} grey levels (max abs channel difference after recompression at q{vq})",
                               parameters={"viz_quality": vq},
                               explanation="Classic ELA map. It is not used for the finding; the verdict comes from the multi-quality ghost analysis.")
        raw = {"image_size": [w, h], "format": fmt, "source_jpeg_quality_estimate": src_q, "viz_quality": vq,
               "viz_mean_error": float(err.mean()), "viz_max_error": mx}
        M = (f"Luminance recompressed at qualities {p['qualities'][0]}..{p['qualities'][-1]}; per {B}px block log squared error is "
             f"regressed (Huber) on log local variance and mean; residuals with |r|>= {p['min_effect_log']} and "
             f">{p['z_threshold']} robust SD (scale floor {p['scale_floor_log']}) at >={p['min_persist_qualities']} quality(ies) "
             f"but not at more than {p['max_broad_fraction']:.0%} of qualities (ghosts are narrow peaks), and compact, are reported.")
        meas = {"source_quality_estimate": src_q, "viz_quality": vq, "image_size": [w, h]}

        if fmt != "jpeg":
            ctx.progress(1.0, "done")
            return raw, [self.finding(ctx, Status.INCONCLUSIVE,
                f"Source is {fmt.upper()} (lossless or non-JPEG); ELA has no defined compression-history meaning. "
                "The heat map is shown for visual inspection only.", methodology=M, measurements=meas,
                artifacts=[art_map.name], params=p)]
        if h < 4 * B or w < 4 * B:
            return raw, [self.finding(ctx, Status.INCONCLUSIVE, "Image too small for block statistics.", methodology=M,
                                      measurements=meas, artifacts=[art_map.name], params=p)]

        # ---------------- classification: JPEG ghost stack
        qs = [int(q) for q in p["qualities"]]
        Y = luminance(rgb)
        ctx.progress(0.15, "multi-quality recompression")
        E = ghost_stack(Y, qs, B)                                  # (nq, hb, wb)
        ctx.check_cancel()
        mean, var, sat = block_covariates(Y, B)
        hb, wb = mean.shape
        valid = (var >= float(p["min_variance"])) & (sat <= float(p["max_saturation"]))
        vf = float(valid.mean())
        raw.update({"block_grid": [wb, hb], "valid_block_fraction": vf, "qualities": qs})
        meas.update({"valid_block_fraction": round(vf, 4)})
        if vf < float(p["min_valid_fraction"]):
            return raw, [self.finding(ctx, Status.INCONCLUSIVE,
                f"Only {vf:.0%} of blocks are textured and unsaturated enough for ELA statistics.",
                interpretation="Flat or saturated content produces near-zero recompression error regardless of history.",
                methodology=M, measurements=meas, artifacts=[art_map.name], params=p)]

        lv = np.log1p(var)
        Xall = np.stack([np.ones_like(lv), lv, lv ** 2, mean / 255.0, (mean / 255.0) ** 2], -1)
        Xv = Xall[valid]
        R = np.zeros_like(E)                                       # standardised residual maps
        Rlog = np.zeros_like(E)
        for qi in range(len(qs)):
            ctx.progress(0.4 + 0.3 * qi / len(qs), f"residuals q{qs[qi]}")
            y = np.log(E[qi][valid] + 0.02)
            beta = robust_fit(Xv, y)
            res = np.zeros((hb, wb))
            res[valid] = y - Xv @ beta
            rv = res[valid]
            scale = max(1.4826 * float(np.median(np.abs(rv - np.median(rv)))), float(p["scale_floor_log"]))
            Rlog[qi] = res
            R[qi] = res / scale

        thr, eff = float(p["z_threshold"]), float(p["min_effect_log"])
        min_blocks, persist = int(p["min_region_blocks"]), int(p["min_persist_qualities"])
        regions, rinfo = [], []
        flagged_union = np.zeros((hb, wb), bool)
        ghost_map = np.zeros((hb, wb), np.float32)
        for sign, tag in ((-1, "lower-than-expected"), (1, "higher-than-expected")):
            hit = np.stack([(valid & (sign * Rlog[qi] >= eff) & (sign * R[qi] >= thr)) for qi in range(len(qs))])
            # compact + persistent: a block must be hit at >= `persist` consecutive qualities
            run = np.zeros_like(hit[0], dtype=int); best = np.zeros_like(run)
            for qi in range(len(qs)):
                run = np.where(hit[qi], run + 1, 0); best = np.maximum(best, run)
            broad = hit.mean(axis=0) > float(p["max_broad_fraction"])    # departure at most qualities: model misfit, not a ghost peak
            cand = (best >= persist) & ~broad
            cand = ndimage.binary_opening(cand, structure=np.ones((2, 2)))
            lab, n = ndimage.label(cand)
            for i in range(1, n + 1):
                m = lab == i
                if int(m.sum()) < min_blocks:
                    continue
                ys, xs = np.where(m)
                peak_qi = int(np.argmax([np.median(sign * Rlog[qi][m]) for qi in range(len(qs))]))
                r = Region(x=int(xs.min() * B), y=int(ys.min() * B), w=int((xs.max() - xs.min() + 1) * B),
                           h=int((ys.max() - ys.min() + 1) * B), label=f"ghost-{tag}-{len(regions) + 1}")
                regions.append(r); flagged_union |= m
                ghost_map[m] = np.maximum(ghost_map[m], sign * Rlog[peak_qi][m].astype(np.float32))
                rinfo.append({"blocks": int(m.sum()), "direction": tag, "peak_quality": qs[peak_qi],
                              "median_log_ratio": float(np.median(sign * Rlog[peak_qi][m]) * sign),
                              "approx_error_ratio_vs_expected": float(np.exp(np.median(Rlog[peak_qi][m]))),
                              "max_robust_z": float(np.max(sign * R[peak_qi][m])), "region": r.model_dump()})
        frac = float(flagged_union.sum() / max(1, valid.sum()))
        raw.update({"regions": rinfo, "flagged_fraction_of_valid": frac})
        meas.update({"flagged_regions": len(regions), "flagged_fraction_of_valid": round(frac, 4)})
        ctx.progress(0.85, "visual outputs")

        overlay = rgb.copy()
        for r in regions:
            cv2.rectangle(overlay, (r.x, r.y), (r.x + r.w, r.y + r.h), (255, 0, 0), 2)
        gm = cv2.resize(jet(np.clip(ghost_map / max(eff * 3, 1e-6), 0, 1)), (wb * B, hb * B), interpolation=cv2.INTER_NEAREST)
        art_g = ctx.save_png("ghost_departure_map", gm,
                             legend="Ghost-peak departures (any direction), JET: blue=none, red=strong. Valid blocks only.",
                             scale=f"|log error ratio vs texture-expected| from 0 to {eff * 3:.2f}",
                             parameters={"min_effect_log": eff, "z_threshold": thr, "qualities": qs},
                             explanation="Where recompression error departs from what the block's texture and brightness predict.")
        art_ov = ctx.save_png("ghost_regions", overlay, legend="Red rectangles: compact ghost-peak regions.",
                              scale=f"|r|>={eff} and z>{thr} at >= {persist} quality, <= {p['max_broad_fraction']:.0%} of qualities, >= {min_blocks} blocks",
                              parameters={"block": B})
        arts = [art_map.name, art_g.name, art_ov.name]

        if regions and frac > float(p["max_flagged_fraction"]):
            return raw, [self.finding(ctx, Status.INCONCLUSIVE,
                f"Departures cover {frac:.0%} of valid blocks: a global or content-driven difference, not a localised region.",
                interpretation="Conflicting or wide-spread behaviour is reported as inconclusive rather than as a manipulation indicator.",
                methodology=M, measurements=meas, artifacts=arts, params=p)]
        if regions:
            return raw, [self.finding(ctx, Status.ANOMALY,
                f"{len(regions)} compact region(s) show a ghost-peak recompression-error departure from the "
                f"texture-expected level (effect >= {np.exp(eff):.1f}x).",
                interpretation="Consistent with a differing compression history in those regions, but also with local "
                               "filtering or content the texture model does not capture. Corroborate with double-JPEG, noise "
                               "and copy-move engines; absence of corroboration is not exculpatory either.",
                methodology=M, measurements={**meas, "regions": rinfo}, regions=regions, artifacts=arts, params=p)]
        return raw, [self.finding(ctx, Status.NO_ANOMALY,
            "No compact ghost-peak departure from the texture-expected recompression error.",
            interpretation="Not evidence of authenticity: regions whose history matches their surroundings are invisible to this method.",
            methodology=M, measurements=meas, artifacts=arts, params=p)]


register(ELAEngine())
