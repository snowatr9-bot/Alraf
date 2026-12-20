"""Robustness runner. Safety properties (all enforced and tested):
  * originals are only READ; their SHA-256 is recorded before and re-checked after, a change aborts the run;
  * derived copies are written only to a dedicated workspace directory that must not contain or be inside the sample dir;
  * every derived file is listed in a manifest with the transform name+parameters, seed and the original+derived hashes.
Positive = engine status 'Anomaly Detected'; Inconclusive/failed count as not flagged and are reported separately.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
import time

import numpy as np
from PIL import Image

from ..core.engine import REGISTRY, RunContext
from ..core.models import Status
from .transforms import TRANSFORMS, Transform, encode


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for c in iter(lambda: fh.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def _iou(regs, boxes):
    if not regs or not boxes:
        return None
    W = max([b[0] + b[2] for b in boxes] + [r.x + r.w for r in regs]) + 1
    H = max([b[1] + b[3] for b in boxes] + [r.y + r.h for r in regs]) + 1
    a = np.zeros((H, W), bool); g = np.zeros((H, W), bool)
    for r in regs:
        a[r.y:r.y + r.h, r.x:r.x + r.w] = True
    for b in boxes:
        g[b[1]:b[1] + b[3], b[0]:b[0] + b[2]] = True
    u = (a | g).sum()
    return float((a & g).sum() / u) if u else None


def _check_workspace(workspace: str, sample_files: list[str]):
    ws = os.path.realpath(workspace)
    for f in sample_files:
        d = os.path.realpath(os.path.dirname(f))
        if ws == d or ws.startswith(d + os.sep) or d.startswith(ws + os.sep):
            raise ValueError("workspace must be separate from the directory holding the original samples")


def run_robustness(samples: list[dict], workspace: str | None = None, transforms: list[Transform] | None = None, seed: int = 20260101,
                   progress=None) -> dict:
    """samples: [{engine, file, label(0/1), kind, bboxes(optional list of [x,y,w,h]), params(optional)}]"""
    transforms = transforms or TRANSFORMS
    workspace = workspace or tempfile.mkdtemp(prefix="snowfx-robustness-")
    os.makedirs(workspace, exist_ok=True)
    _check_workspace(workspace, [s["file"] for s in samples])
    orig_hash = {s["file"]: sha256_file(s["file"]) for s in samples}
    manifest, rows = [], []
    for si, s in enumerate(samples):
        eng = REGISTRY[s["engine"]]
        ext = os.path.splitext(s["file"])[1]
        with Image.open(s["file"]) as im:
            arr = np.array(im.convert("RGB"))
        for t in transforms:
            rng = np.random.default_rng(seed + si)
            if t.name == "identity":
                path, dsha, shape = s["file"], orig_hash[s["file"]], arr.shape
            else:
                out = t.fn(arr, rng)
                data, e = encode(np.ascontiguousarray(out), t, ext)
                path = os.path.join(workspace, f"s{si:04d}_{t.name}{e}")
                with open(path, "wb") as fh:
                    fh.write(data)
                dsha, shape = hashlib.sha256(data).hexdigest(), out.shape
                manifest.append({"sample": os.path.basename(s["file"]), "engine": s["engine"], "original_sha256": orig_hash[s["file"]],
                                 "derived_file": os.path.basename(path), "derived_sha256": dsha, "seed": seed + si, "transform": t.describe()})
            boxes = None
            if s.get("bboxes"):
                boxes = [t.bbox_map(b, arr.shape[:2], shape[:2]) if t.bbox_map else b for b in s["bboxes"]]
                boxes = [b for b in boxes if b]
            params = dict(s.get("params") or {})
            if s["engine"] == "prnu":
                continue
            t0 = time.perf_counter()
            r = eng.execute(RunContext(path, dsha, tempfile.mkdtemp(prefix="rob-"), params))
            sts = {f.status for f in r.findings}
            regs = [g for f in r.findings for g in f.regions]
            flagged = Status.ANOMALY in sts
            status = ("anomaly" if flagged else "failed" if (r.exec_status.value == "failed" or Status.FAILED in sts) else
                      "unsupported" if (r.exec_status.value == "unsupported" or Status.UNSUPPORTED in sts) else
                      "inconclusive" if Status.INCONCLUSIVE in sts else "no_anomaly")
            rows.append({"engine": s["engine"], "kind": s["kind"], "label": int(s["label"]), "transform": t.name, "family": t.family, "status": status,
                         "flagged": int(flagged), "iou": _iou(regs, boxes) if (s["label"] and flagged and boxes) else None,
                         "localisable": bool(boxes), "seconds": round(time.perf_counter() - t0, 3)})
        if progress:
            progress((si + 1) / len(samples), s["file"])
    after = {f: sha256_file(f) for f in orig_hash}
    changed = [f for f in orig_hash if orig_hash[f] != after[f]]
    if changed:
        raise RuntimeError(f"ORIGINAL SAMPLE MODIFIED DURING ROBUSTNESS RUN: {changed[:3]}")
    return {"workspace_files": len(manifest), "originals": len(orig_hash), "originals_unchanged": True,
            "seed": seed, "transforms": [t.describe() for t in transforms], "manifest": manifest, "rows": rows,
            "summary": summarize(rows)}


def summarize(rows: list[dict]) -> dict:
    out: dict = {}
    engines = sorted({r["engine"] for r in rows})
    for e in engines:
        er = [r for r in rows if r["engine"] == e]
        base = {"recall": None, "fpr": None}
        per = {}
        for tn in dict.fromkeys(r["transform"] for r in er):
            tr = [r for r in er if r["transform"] == tn]
            pos = [r for r in tr if r["label"]]; neg = [r for r in tr if not r["label"]]
            rec = sum(r["flagged"] for r in pos) / len(pos) if pos else None
            fpr = sum(r["flagged"] for r in neg) / len(neg) if neg else None
            ious = [r["iou"] for r in pos if r["iou"] is not None]
            per[tn] = {"family": tr[0]["family"], "n_pos": len(pos), "n_neg": len(neg), "recall": rec, "fpr": fpr,
                       "inconclusive": sum(1 for r in tr if r["status"] == "inconclusive"), "unsupported": sum(1 for r in tr if r["status"] == "unsupported"),
                       "failed": sum(1 for r in tr if r["status"] == "failed"),
                       "mean_iou_detected": (sum(ious) / len(ious)) if ious else None, "n_iou": len(ious)}
            if tn == "identity":
                base = {"recall": rec, "fpr": fpr, "iou": per[tn]["mean_iou_detected"]}
        for tn, v in per.items():
            v["delta_recall"] = None if v["recall"] is None or base["recall"] is None else round(v["recall"] - base["recall"], 3)
            v["delta_fpr"] = None if v["fpr"] is None or base["fpr"] is None else round(v["fpr"] - base["fpr"], 3)
            v["delta_iou"] = None if v["mean_iou_detected"] is None or base.get("iou") is None else round(v["mean_iou_detected"] - base["iou"], 3)
        out[e] = {"identity": base, "by_transform": per,
                  "by_manipulation": {k: {"n": sum(1 for r in er if r["kind"] == k and r["transform"] == "identity"),
                                          "recall_identity": (lambda xs: sum(x["flagged"] for x in xs) / len(xs) if xs else None)([r for r in er if r["kind"] == k and r["transform"] == "identity" and r["label"]]),
                                          "recall_worst_transform": (lambda d: min(d.items(), key=lambda kv: kv[1]) if d else None)(
                                              {tn: (sum(x["flagged"] for x in xs) / len(xs)) for tn in {r["transform"] for r in er if r["kind"] == k}
                                               for xs in [[r for r in er if r["kind"] == k and r["transform"] == tn and r["label"]]] if xs})}
                                      for k in sorted({r["kind"] for r in er if r["label"]})}}
    return out


def markdown_report(res: dict, title: str = "Robustness report") -> str:
    f = lambda x: "n/a" if x is None else f"{x:.2f}"
    d = lambda x: "n/a" if x is None else f"{x:+.2f}"
    L = [f"# {title}", "",
         f"Originals: {res['originals']} (all re-hashed after the run: **unchanged**). Derived copies: {res['workspace_files']} written only to the test workspace. Seed base: {res['seed']}.",
         "Positive = 'Anomaly Detected'. Inconclusive, unsupported-input and failed runs count as not flagged but are shown in their own columns. Δ = change relative to the untransformed control. "
         "NOTE: for the JPEG-history engines (ela, double_jpeg) a JPEG transformation makes the originally clean control genuinely recompressed, so a higher flag rate there is a correct detection of recompression, not an engine error. "
         "Screenshot is a simulation; real re-photographs were not tested.", ""]
    for e, v in res["summary"].items():
        L += [f"## {e}", f"Control: recall {f(v['identity']['recall'])}, FPR {f(v['identity']['fpr'])}", "",
              "| transform | family | recall | Δrecall | FPR | ΔFPR | inconcl. | unsupp. | failed | mean IoU | ΔIoU |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        for tn, x in v["by_transform"].items():
            L.append(f"| {tn} | {x['family']} | {f(x['recall'])} | {d(x['delta_recall'])} | {f(x['fpr'])} | {d(x['delta_fpr'])} | {x['inconclusive']} | {x['unsupported']} | {x['failed']} | {f(x['mean_iou_detected'])} | {d(x['delta_iou'])} |")
        L += ["", "Per manipulation type (control recall → worst transform):"]
        for k, m in v["by_manipulation"].items():
            w = m["recall_worst_transform"]
            L.append(f"- {k}: control {f(m['recall_identity'])} (n={m['n']}) → worst {w[0]} {f(w[1])}" if w else f"- {k}: control {f(m['recall_identity'])}")
        L.append("")
    return "\n".join(L)
