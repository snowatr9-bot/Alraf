"""Documented image transformations used to measure how much each engine degrades.

Every transform is deterministic (explicit seed), declares its parameters, the container format it produces and how a
ground-truth box moves through it. These are SIMULATIONS applied to copies in a test workspace:
  * 'screenshot' is a rescale + lossless re-encode, NOT a real screen capture;
  * a real re-photograph (print/scan/camera-of-screen) cannot be simulated faithfully and is NOT covered.
"""
from __future__ import annotations

import io
from dataclasses import dataclass, field
from typing import Callable

import cv2
import numpy as np
from PIL import Image


@dataclass(frozen=True)
class Transform:
    name: str
    family: str
    params: dict
    fn: Callable[[np.ndarray, np.random.Generator], np.ndarray]
    out_format: str = "same"          # 'same' | 'png' | 'jpeg'
    jpeg_quality: int | None = None
    jpeg_subsampling: int = 2         # PIL: 0=4:4:4, 2=4:2:0 (camera-typical)
    bbox_map: Callable[[list, tuple, tuple], list | None] | None = None   # (bbox, in_shape, out_shape) -> bbox | None

    def describe(self) -> dict:
        return {"name": self.name, "family": self.family, "params": self.params, "out_format": self.out_format,
                "jpeg_quality": self.jpeg_quality, "jpeg_subsampling": self.jpeg_subsampling if self.out_format == "jpeg" else None}


def _same(img, rng):
    return img


def _resize(scale, interp):
    def f(img, rng):
        h, w = img.shape[:2]
        return cv2.resize(img, (max(8, round(w * scale)), max(8, round(h * scale))), interpolation=interp)
    return f


def _scale_box(scale):
    def m(b, ins, outs):
        return [round(b[0] * scale), round(b[1] * scale), round(b[2] * scale), round(b[3] * scale)]
    return m


def _blur(sig):
    return lambda img, rng: cv2.GaussianBlur(img, (0, 0), sig)


def _unsharp(radius, amount):
    def f(img, rng):
        bl = cv2.GaussianBlur(img, (0, 0), radius)
        return np.clip(img.astype(np.float32) + amount * (img.astype(np.float32) - bl.astype(np.float32)), 0, 255).astype(np.uint8)
    return f


def _noise(sig):
    return lambda img, rng: np.clip(img.astype(np.float32) + rng.normal(0, sig, img.shape), 0, 255).astype(np.uint8)


def _gamma(g):
    lut = (255.0 * (np.arange(256) / 255.0) ** g).clip(0, 255).astype(np.uint8)
    return lambda img, rng: lut[img]


def _contrast(alpha, beta):
    return lambda img, rng: np.clip(img.astype(np.float32) * alpha + beta, 0, 255).astype(np.uint8)


def _crop_offset(dx, dy):
    def f(img, rng):
        return img[dy:, dx:]

    def m(b, ins, outs):
        x, y, w, h = b[0] - dx, b[1] - dy, b[2], b[3]
        x2, y2 = max(0, x), max(0, y)
        w2, h2 = min(x + w, outs[1]) - x2, min(y + h, outs[0]) - y2
        return [x2, y2, w2, h2] if w2 * h2 >= 0.5 * w * h else None
    return f, m


def _crop_center(frac):
    def box(shape):
        h, w = shape[:2]; ch, cw = int(h * frac), int(w * frac); return (w - cw) // 2, (h - ch) // 2, cw, ch

    def f(img, rng):
        x, y, cw, ch = box(img.shape); return img[y:y + ch, x:x + cw]

    def m(b, ins, outs):
        x0, y0, cw, ch = box(ins + (3,)) if len(ins) == 2 else box(ins)
        x, y = b[0] - x0, b[1] - y0
        x2, y2 = max(0, x), max(0, y); w2, h2 = min(x + b[2], cw) - x2, min(y + b[3], ch) - y2
        return [x2, y2, w2, h2] if w2 > 0 and h2 > 0 and w2 * h2 >= 0.5 * b[2] * b[3] else None
    return f, m


def _build() -> list[Transform]:
    T = [Transform("identity", "control", {}, _same, "same")]
    for q in (95, 85, 75, 60):
        T.append(Transform(f"jpeg_q{q}", "jpeg_recompression", {"quality": q, "subsampling": "4:2:0"}, _same, "jpeg", q))
    for s, itp, nm in ((0.75, cv2.INTER_CUBIC, "bicubic"), (1.25, cv2.INTER_CUBIC, "bicubic"), (0.5, cv2.INTER_AREA, "area")):
        T.append(Transform(f"resize_{s}", "resize", {"scale": s, "interpolation": nm}, _resize(s, itp), "same", bbox_map=_scale_box(s)))
    for sg in (0.8, 1.5):
        T.append(Transform(f"blur_s{sg}", "blur", {"gaussian_sigma": sg}, _blur(sg)))
    T.append(Transform("sharpen_r1.5_a1.0", "sharpen", {"unsharp_radius": 1.5, "amount": 1.0}, _unsharp(1.5, 1.0)))
    for sg in (2, 5):
        T.append(Transform(f"noise_s{sg}", "added_noise", {"gaussian_sigma": sg}, _noise(sg)))
    for g in (0.8, 1.25):
        T.append(Transform(f"gamma_{g}", "color_gamma", {"gamma": g}, _gamma(g)))
    T.append(Transform("contrast1.2_brightness+10", "color_gamma", {"alpha": 1.2, "beta": 10}, _contrast(1.2, 10)))
    f, m = _crop_offset(13, 13)
    T.append(Transform("crop_offset_13_13", "crop", {"dx": 13, "dy": 13, "note": "shifts the 8x8 grid by 5 px"}, f, "same", bbox_map=m))
    f, m = _crop_center(0.9)
    T.append(Transform("crop_center_90pct", "crop", {"keep_fraction": 0.9}, f, "same", bbox_map=m))
    T.append(Transform("to_png_metadata_stripped", "format_conversion", {"container": "PNG", "metadata": "dropped"}, _same, "png"))
    T.append(Transform("to_jpeg_q100", "format_conversion", {"quality": 100, "subsampling": "4:4:4", "metadata": "dropped"}, _same, "jpeg", 100, 0))
    T.append(Transform("screenshot_sim_0.9_png", "screenshot_simulation", {"scale": 0.9, "note": "simulation: rescale + lossless re-encode; not a real capture"},
                       _resize(0.9, cv2.INTER_AREA), "png", bbox_map=_scale_box(0.9)))
    return T


TRANSFORMS: list[Transform] = _build()
BY_NAME = {t.name: t for t in TRANSFORMS}


def encode(arr: np.ndarray, t: Transform, original_ext: str) -> tuple[bytes, str]:
    """Encode the transformed array. Returns (bytes, extension). Metadata is never copied."""
    fmt = t.out_format
    if fmt == "same":
        fmt = "jpeg" if original_ext.lower() in (".jpg", ".jpeg") else "png"
        q, sub = (90, 0) if fmt == "jpeg" else (None, 0)
    else:
        q, sub = t.jpeg_quality, t.jpeg_subsampling
    b = io.BytesIO()
    if fmt == "jpeg":
        Image.fromarray(arr).save(b, "JPEG", quality=int(q), subsampling=sub)
        return b.getvalue(), ".jpg"
    Image.fromarray(arr).save(b, "PNG")
    return b.getvalue(), ".png"
