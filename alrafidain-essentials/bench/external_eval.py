"""One-shot external test of the FROZEN fusion models on CocoGlide (never used for training or threshold choice).
python bench/external_eval.py --data /path/to/CocoGlide --work /tmp/cg_eq --seconds 270   (resumable; scores once complete)"""
import argparse, csv, json, os, sys, time
from datetime import datetime, timezone
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "bench"))
import real_eval as R
from PIL import Image

ap = argparse.ArgumentParser(); ap.add_argument("--data", required=True); ap.add_argument("--work", required=True)
ap.add_argument("--seconds", type=int, default=270); a = ap.parse_args()
rows = list(csv.DictReader(open(os.path.join(a.data, "table.csv"), encoding="utf-8")))
items = [(r["real"], 0) for r in rows] + [(r["fake"], 1) for r in rows]
os.makedirs(a.work, exist_ok=True)
fpath = os.path.join(a.work, "features.jsonl"); done = set()
if os.path.exists(fpath):
    for l in open(fpath):
        try: done.add(json.loads(l)["rel"])
        except ValueError: pass
from snowfx.learned.features import extract
t0 = time.time()
with open(fpath, "a") as fh:
    for rel, y in items:
        if rel in done: continue
        if time.time() - t0 > a.seconds: break
        q = os.path.join(a.work, "q.jpg")
        Image.open(os.path.join(a.data, rel)).convert("RGB").save(q, "JPEG", quality=90, subsampling=0)
        fh.write(json.dumps({"rel": rel, "label": y, "f": extract(q)}) + "\n"); fh.flush(); done.add(rel)
left = len(items) - len(done); print("remaining", left)
if left: sys.exit(0)

import joblib
from sklearn.metrics import roc_auc_score
man = json.load(open(os.path.join(ROOT, "snowfx", "learned", "models", "manifest.json")))
recs = [json.loads(l) for l in open(fpath)]
X = np.array([[r["f"].get(k, 0.0) for k in man["features"]] for r in recs]); y = np.array([r["label"] for r in recs])
with open(os.path.join(ROOT, "bench", "results_real", "heldout_ledger.jsonl"), "a") as fh:
    fh.write(json.dumps({"utc": datetime.now(timezone.utc).isoformat(), "what": "external_cocoglide_frozen_models", "images": len(y)}) + "\n")
out = {}
for v, m in man["models"].items():
    b = joblib.load(os.path.join(ROOT, "snowfx", "learned", "models", m["file"]))
    s = b["model"].predict_proba(X[:, b["idx"]])[:, 1]; p = s >= b["threshold"]
    tp, fn, fp, tn = int((p & (y == 1)).sum()), int((~p & (y == 1)).sum()), int((p & (y == 0)).sum()), int((~p & (y == 0)).sum())
    out[v] = {"threshold": round(b["threshold"], 3), "auc": round(roc_auc_score(y, s), 3), "tp": tp, "fn": fn, "fp": fp, "tn": tn,
              "recall": round(tp / (tp + fn), 3), "recall_ci95": R.wilson(tp, tp + fn), "fpr": round(fp / (fp + tn), 3), "fpr_ci95": R.wilson(fp, fp + tn),
              "score_median_real": round(float(np.median(s[y == 0])), 3), "score_median_fake": round(float(np.median(s[y == 1])), 3)}
json.dump(out, open(os.path.join(ROOT, "bench", "results_real", "external_cocoglide.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
