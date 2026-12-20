"""Do the EXISTING engines already detect classical object removal? (Pass 4, capability B de-duplication study.)

Samples: object-removal by OpenCV inpainting (Telea, Navier-Stokes) of a 40-72 px object-shaped mask on synthetic scenes
and real photographs (scikit-image / scikit-learn sample images), stored as PNG and as JPEG q90, plus the untouched
clean counterpart in the same format (negatives). A positive counts as 'localised' only when a flagged region overlaps
the inpainted mask.  NOT covered (tools unavailable here): content-aware fill (Photoshop), modern generative removal
(diffusion/LaMa style). Those are NOT tested and nothing is claimed about them.
Usage: python bench/inpaint_eval.py [--out DIR] [--json FILE]
"""
import argparse, hashlib, io, json, math, os, sys, tempfile
import cv2, numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
from tests.conftest import synth_scene  # noqa: E402
from snowfx.core.engine import REGISTRY, RunContext  # noqa: E402
from snowfx.core.models import Status  # noqa: E402
from snowfx.engines import load_all  # noqa: E402
import ela_study as ES  # noqa: E402

ENGINES = ["ela", "noise_residual", "pixel_stats", "splicing", "copy_move", "resampling", "cfa", "double_jpeg"]


def scenes():
    out = {f"synth{i}": synth_scene(512, 384, 300 + i) for i in range(10)}
    for k, v in ES.real_images().items():
        if v.shape[0] >= 300:
            out["real_" + k] = v
    return out


def make_mask(shape, i):
    h, w = shape[:2]; rng = np.random.default_rng(i)
    s = int(rng.integers(40, 73)); cx = int(rng.integers(s, w - s)); cy = int(rng.integers(s, h - s))
    m = np.zeros((h, w), np.uint8)
    if i % 2: cv2.ellipse(m, (cx, cy), (s // 2, s // 3), int(rng.integers(0, 180)), 0, 360, 255, -1)
    else: cv2.rectangle(m, (cx - s // 2, cy - s // 2), (cx + s // 2, cy + s // 2), 255, -1)
    return m


def save(arr, path, fmt):
    if fmt == "jpg": Image.fromarray(arr).save(path, "JPEG", quality=90, subsampling=0)
    else: Image.fromarray(arr).save(path)


def run(eng, path):
    sha = hashlib.sha256(open(path, "rb").read()).hexdigest()
    r = eng.execute(RunContext(path, sha, tempfile.mkdtemp(prefix="inp-"), {}))
    sts = {f.status for f in r.findings}; regs = [g for f in r.findings for g in f.regions]
    return Status.ANOMALY in sts, regs


def wilson(k, n, z=1.96):
    if not n: return (None, None)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(max(0, c - m), 3), round(min(1, c + m), 3))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out"); ap.add_argument("--json"); a = ap.parse_args()
    root = a.out or tempfile.mkdtemp(prefix="inpaint-"); os.makedirs(root, exist_ok=True); load_all()
    S = scenes(); items = []
    for n, (name, img) in enumerate(S.items()):
        mask = make_mask(img.shape, n)
        for fmt in ("png", "jpg"):
            p = os.path.join(root, f"{name}_clean.{fmt}"); save(img, p, fmt); items.append(dict(file=p, label=0, method="clean", fmt=fmt, mask=None, scene=name))
            for meth, flag in (("telea", cv2.INPAINT_TELEA), ("ns", cv2.INPAINT_NS)):
                inp = cv2.cvtColor(cv2.inpaint(cv2.cvtColor(img, cv2.COLOR_RGB2BGR), mask, 3, flag), cv2.COLOR_BGR2RGB)
                p = os.path.join(root, f"{name}_{meth}.{fmt}"); save(inp, p, fmt); items.append(dict(file=p, label=1, method=meth, fmt=fmt, mask=mask, scene=name))
    res = {"n_scenes": len(S), "engines": {}, "scope_note": "OpenCV Telea/NS inpainting only. Content-aware fill and generative removal NOT tested."}
    for en in ENGINES:
        eng = REGISTRY[en]; rows = []
        for it in items:
            if en in ("ela", "double_jpeg") and it["fmt"] != "jpg": continue
            flagged, regs = run(eng, it["file"])
            loc = None
            if it["label"] and flagged and regs:
                loc = any(((r.x < (np.where(it["mask"].any(0))[0].max() + 1)) and (r.x + r.w > np.where(it["mask"].any(0))[0].min()) and
                           (r.y < (np.where(it["mask"].any(1))[0].max() + 1)) and (r.y + r.h > np.where(it["mask"].any(1))[0].min())) for r in regs)
            rows.append(dict(label=it["label"], method=it["method"], fmt=it["fmt"], flagged=int(flagged), localised=loc, scene=it["scene"]))
        e = {}
        for fmt in ("png", "jpg"):
            rr = [r for r in rows if r["fmt"] == fmt]
            if not rr: continue
            pos = [r for r in rr if r["label"]]; neg = [r for r in rr if not r["label"]]
            tp = sum(r["flagged"] for r in pos); fp = sum(r["flagged"] for r in neg)
            e[fmt] = {"n_pos": len(pos), "n_neg": len(neg), "tp": tp, "fn": len(pos) - tp, "fp": fp, "tn": len(neg) - fp,
                      "recall": tp / len(pos), "recall_ci95": wilson(tp, len(pos)), "fpr": fp / len(neg), "fpr_ci95": wilson(fp, len(neg)),
                      "localised_hits": sum(1 for r in pos if r["localised"]),
                      "recall_by_method": {m: sum(r["flagged"] for r in pos if r["method"] == m) / max(1, sum(1 for r in pos if r["method"] == m)) for m in ("telea", "ns")}}
        res["engines"][en] = e
        print(en, {k: (round(v["recall"], 2), v["localised_hits"], round(v["fpr"], 2)) for k, v in e.items()}, flush=True)
    if a.json: json.dump(res, open(a.json, "w"), indent=1)


if __name__ == "__main__":
    main()
