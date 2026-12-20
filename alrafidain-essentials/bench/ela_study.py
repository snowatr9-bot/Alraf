"""ELA before/after study (Pass 4).

Protocol (this is what keeps the evaluation honest):
  * DEV   set (seeds 1000..)  - the ONLY set used while designing/tuning ELA v2.
  * BASE  set (Pass 3 'ela' items from bench/datasets.py) - the original baseline, reproduced unchanged.
  * BLIND set (seeds 5000..)  - generated with the same recipes but different seeds and variant grid; evaluated ONCE
                                after ELA v2 was frozen. Never used for tuning.
  * REAL  set - real photographs shipped with scikit-image / scikit-learn (public-domain / CC licensed sample
                images; they are read from the installed packages at run time and are NOT redistributed here).
Positives = a region with a different compression history pasted into a JPEG; ground-truth bounding box is recorded
so localisation IoU can be computed. Negatives include benign operations (re-save at same quality, resize+save,
noisy/saturated content, high quality, non-JPEG) because those are where ELA historically produces false alarms.
Decision rule: positive = engine status 'Anomaly Detected'. 'Inconclusive' counts as NOT flagged and is reported separately.

Usage:  python bench/ela_study.py --set dev|base|blind|real|all [--engine v1|v2] [--out DIR] [--json FILE]
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import io
import json
import math
import os
import sys
import tempfile
import time

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
from tests.conftest import synth_scene  # noqa: E402


def jpeg_bytes(arr, q, sub=0):
    b = io.BytesIO()
    Image.fromarray(arr).save(b, "JPEG", quality=q, subsampling=sub)
    return b.getvalue()


def roundtrip(arr, q):
    return np.array(Image.open(io.BytesIO(jpeg_bytes(arr, q))).convert("RGB"))


def noisy(seed, sigma, w=512, h=384):
    base = synth_scene(w, h, seed).astype(np.float32)
    return np.clip(base + np.random.default_rng(seed + 9000).normal(0, sigma, base.shape), 0, 255).astype(np.uint8)


# ----------------------------------------------------------------------------------------------- dataset builders
def build_synthetic(root, seed0, n, tag):
    """n scenes x (positive + several benign/clean negative variants). Variant grid depends on index only."""
    os.makedirs(root, exist_ok=True)
    items = []
    base_qs, final_qs = [60, 70, 75, 80], [85, 90, 95]
    neg_finals = [75, 85, 90, 95]
    for i in range(n):
        s = seed0 + i
        W, H = 512, 384
        clean = synth_scene(W, H, s)
        bq, fq = base_qs[i % 4], final_qs[(i // 4) % 3]
        # positive: q<bq> base, paste uncompressed region from another scene, final save fq
        sz = [96, 128, 160][i % 3]
        y, x = 40 + (i * 37) % (H - sz - 80), 40 + (i * 53) % (W - sz - 80)
        donor = synth_scene(W, H, s + 700)
        base = roundtrip(clean, bq)
        e = base.copy(); e[y:y + sz, x:x + sz] = donor[y:y + sz, x:x + sz]
        p = os.path.join(root, f"{tag}_pos{i}.jpg"); open(p, "wb").write(jpeg_bytes(e, fq))
        items.append(dict(file=p, label=1, kind=f"paste-uncompressed-into-q{bq}-base-final-q{fq}", bbox=[x, y, sz, sz], group="positive"))
        # negatives (rotating through benign variants)
        v = i % 6
        if v == 0:   arr, kind, grp = clean, f"single-save-q{neg_finals[(i // 6) % 4]}", "clean"
        elif v == 1: arr, kind, grp = roundtrip(clean, 90), "resave-same-q90", "benign-resave"
        elif v == 2: arr, kind, grp = roundtrip(clean, 75), "resave-same-q75", "benign-resave"
        elif v == 3:
            small = np.array(Image.fromarray(clean).resize((410, 307), Image.BICUBIC)); arr, kind, grp = small, "resize0.8-then-save-q90", "benign-resize"
        elif v == 4: arr, kind, grp = noisy(s, 8.0), "noisy-sigma8-save-q90", "noisy"
        else:        arr, kind, grp = np.clip(synth_scene(W, H, s).astype(np.float32) * 1.7 - 60, 0, 255).astype(np.uint8), "high-contrast-saturated-q90", "saturated"
        fq_n = neg_finals[(i // 6) % 4] if v == 0 else 90
        p = os.path.join(root, f"{tag}_neg{i}.jpg"); open(p, "wb").write(jpeg_bytes(arr, fq_n))
        items.append(dict(file=p, label=0, kind=kind, bbox=None, group=grp))
        if i % 6 == 3:   # non-JPEG input: ELA must not pretend to interpret it
            p = os.path.join(root, f"{tag}_png{i}.png"); Image.fromarray(clean).save(p)
            items.append(dict(file=p, label=0, kind="lossless-png-input", bbox=None, group="non-jpeg"))
    return items


def real_images():
    import skimage.data as d
    from sklearn.datasets import load_sample_images
    out = {}
    for n in ("astronaut", "coffee", "chelsea", "rocket", "immunohistochemistry"):
        a = getattr(d, n)()
        out[n] = np.ascontiguousarray(a[..., :3])
    hd = d.hubble_deep_field(); out["hubble_crop"] = np.ascontiguousarray(hd[100:612, 200:840, :3])
    s = load_sample_images()
    for nm, im in zip(s.filenames, s.images):
        out[os.path.basename(nm).split(".")[0] + "_sklearn_jpeg_origin"] = np.ascontiguousarray(im)
    return out


def build_real(root):
    os.makedirs(root, exist_ok=True)
    R = real_images(); names = sorted(R); items = []
    for k, n in enumerate(names):
        a = R[n]
        for fq in (75, 90, 95):
            p = os.path.join(root, f"real_neg_{n}_q{fq}.jpg"); open(p, "wb").write(jpeg_bytes(a, fq))
            items.append(dict(file=p, label=0, kind=f"real-single-save-q{fq}", bbox=None, group="real-clean:" + ("jpeg-origin" if "jpeg_origin" in n else "lossless-origin")))
        p = os.path.join(root, f"real_neg_{n}_resave90.jpg"); open(p, "wb").write(jpeg_bytes(roundtrip(a, 90), 90))
        items.append(dict(file=p, label=0, kind="real-resave-same-q90", bbox=None, group="real-benign-resave"))
    for k, n in enumerate(names):
        host, donorname = R[n], names[(k + 3) % len(names)]
        donor = R[donorname]
        H, W = host.shape[:2]; dh, dw = donor.shape[:2]
        for j, (bq, fq) in enumerate(((65, 90), (75, 95))):
            sz = 128
            y, x = 30 + (k * 41 + j * 97) % (H - sz - 60), 30 + (k * 67 + j * 59) % (W - sz - 60)
            dy, dx = (k * 29 + 11) % max(1, dh - sz), (k * 31 + 5) % max(1, dw - sz)
            e = roundtrip(host, bq); e[y:y + sz, x:x + sz] = donor[dy:dy + sz, dx:dx + sz]
            p = os.path.join(root, f"real_pos_{n}_b{bq}_f{fq}.jpg"); open(p, "wb").write(jpeg_bytes(e, fq))
            items.append(dict(file=p, label=1, kind=f"real-splice-into-q{bq}-base-final-q{fq}", bbox=[x, y, sz, sz], group="real-positive"))
    return items


def build_base(root):
    import datasets
    datasets.build(root)
    gt = json.load(open(os.path.join(root, "ground_truth.json")))["items"]
    items = []
    for g in gt:
        if g["detector"] != "ela":
            continue
        # recipes in bench/datasets.py: region at (x=120+6i, y=100+4i) size 128 for positives
        i = int(os.path.basename(g["file"]).split("pos")[-1].split(".")[0]) if g["label"] else None
        bbox = [120 + 6 * i, 100 + 4 * i, 128, 128] if g["label"] else None
        items.append(dict(file=os.path.join(root, g["file"]), label=g["label"], kind=g["kind"], bbox=bbox, group="positive" if g["label"] else "clean"))
    return items


# ----------------------------------------------------------------------------------------------- engines under test
def load_engine(which):
    if which == "v1":
        mod = importlib.import_module("legacy.ela_v1")
        return mod.ELAEngine()
    from snowfx.engines import load_all
    from snowfx.core.engine import REGISTRY
    load_all()
    return REGISTRY["ela"]


def run_engine(eng, path):
    from snowfx.core.engine import RunContext
    from snowfx.core.models import Status
    sha = hashlib.sha256(open(path, "rb").read()).hexdigest()
    t0 = time.perf_counter()
    r = eng.execute(RunContext(path, sha, tempfile.mkdtemp(prefix="elastudy-"), {}))
    dt = time.perf_counter() - t0
    sts = [f.status for f in r.findings]
    regs = [rg for f in r.findings for rg in f.regions]
    status = "anomaly" if Status.ANOMALY in sts else ("inconclusive" if Status.INCONCLUSIVE in sts else ("failed" if r.exec_status.value != "completed" else "no_anomaly"))
    return status, regs, dt, r


def iou_union(regs, bbox, shape=None):
    if not regs or not bbox:
        return 0.0
    W = max([bbox[0] + bbox[2]] + [r.x + r.w for r in regs]) + 1; H = max([bbox[1] + bbox[3]] + [r.y + r.h for r in regs]) + 1
    a = np.zeros((H, W), bool); b = np.zeros((H, W), bool)
    for r in regs:
        a[r.y:r.y + r.h, r.x:r.x + r.w] = True
    b[bbox[1]:bbox[1] + bbox[3], bbox[0]:bbox[0] + bbox[2]] = True
    u = (a | b).sum()
    return float((a & b).sum() / u) if u else 0.0


def wilson(k, n, z=1.96):
    if n == 0:
        return (None, None)
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(max(0, c - m), 3), round(min(1, c + m), 3))


def evaluate(items, eng):
    rows = []
    for it in items:
        st, regs, dt, r = run_engine(eng, it["file"])
        rows.append({**{k: it[k] for k in ("file", "label", "kind", "group")}, "status": st, "pred": int(st == "anomaly"), "seconds": round(dt, 3),
                     "iou": iou_union(regs, it["bbox"]) if it["label"] and st == "anomaly" else None, "n_regions": len(regs)})
    return rows


def summarize(rows):
    tp = sum(1 for r in rows if r["label"] and r["pred"]); fn = sum(1 for r in rows if r["label"] and not r["pred"])
    fp = sum(1 for r in rows if not r["label"] and r["pred"]); tn = sum(1 for r in rows if not r["label"] and not r["pred"])
    pr = tp / (tp + fp) if tp + fp else None; rc = tp / (tp + fn) if tp + fn else None
    f1 = 2 * pr * rc / (pr + rc) if pr and rc else (0.0 if pr is not None and rc is not None else None)
    ious = [r["iou"] for r in rows if r["iou"] is not None]
    by = {}
    for r in rows:
        g = by.setdefault(r["group"], {"n": 0, "flagged": 0, "inconclusive": 0}); g["n"] += 1; g["flagged"] += r["pred"]; g["inconclusive"] += r["status"] == "inconclusive"
    return {"n": len(rows), "tp": tp, "fp": fp, "tn": tn, "fn": fn, "precision": pr, "recall": rc, "f1": f1,
            "fpr": fp / (fp + tn) if fp + tn else None, "fnr": fn / (fn + tp) if fn + tp else None,
            "recall_ci95": wilson(tp, tp + fn), "fpr_ci95": wilson(fp, fp + tn),
            "inconclusive": sum(1 for r in rows if r["status"] == "inconclusive"),
            "inconclusive_on_positives": sum(1 for r in rows if r["label"] and r["status"] == "inconclusive"),
            "mean_iou_on_detected_positives": (sum(ious) / len(ious)) if ious else None, "by_group": by,
            "mean_seconds": sum(r["seconds"] for r in rows) / max(1, len(rows))}


def fmt(m):
    f = lambda x: "n/a" if x is None else f"{x:.3f}"
    return (f"n={m['n']} TP={m['tp']} FP={m['fp']} TN={m['tn']} FN={m['fn']} P={f(m['precision'])} R={f(m['recall'])}{m['recall_ci95']} "
            f"F1={f(m['f1'])} FPR={f(m['fpr'])}{m['fpr_ci95']} FNR={f(m['fnr'])} inconcl={m['inconclusive']}(pos:{m['inconclusive_on_positives']}) "
            f"IoU={f(m['mean_iou_on_detected_positives'])} s/img={m['mean_seconds']:.2f}")


SETS = {"dev": lambda d: build_synthetic(os.path.join(d, "dev"), 1000, 24, "dev"),
        "blind": lambda d: build_synthetic(os.path.join(d, "blind"), 5000, 36, "blind"),
        "real": lambda d: build_real(os.path.join(d, "real")),
        "base": lambda d: build_base(os.path.join(d, "base"))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", default="dev"); ap.add_argument("--engine", default="v2"); ap.add_argument("--out", default=None)
    ap.add_argument("--json", default=None); ap.add_argument("--misses", action="store_true")
    a = ap.parse_args()
    out = a.out or tempfile.mkdtemp(prefix="elastudy-data-")
    eng = load_engine(a.engine); res = {"engine": a.engine, "engine_version": eng.version, "sets": {}}
    for s in (list(SETS) if a.set == "all" else [a.set]):
        rows = evaluate(SETS[s](out), eng); m = summarize(rows); res["sets"][s] = {"summary": m, "rows": rows}
        print(f"[{a.engine} {eng.version}] {s}: {fmt(m)}")
        for g, v in m["by_group"].items():
            print(f"    {g:34s} n={v['n']:3d} flagged={v['flagged']:3d} inconclusive={v['inconclusive']:3d}")
        if a.misses:
            for r in rows:
                if bool(r["label"]) != bool(r["pred"]):
                    print("    MISS", os.path.basename(r["file"]), r["kind"], r["status"])
    if a.json:
        json.dump(res, open(a.json, "w"), indent=1)


if __name__ == "__main__":
    main()
