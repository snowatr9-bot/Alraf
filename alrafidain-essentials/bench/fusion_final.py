"""Train the final fusion models on DEV (equalised re-encode, JPEG q90 4:4:4) and evaluate ONCE on held-out.
Model family (gradient boosting) and thresholds (Youden on dev out-of-fold scores) were fixed from dev only."""
import hashlib, json, os, sys
from datetime import datetime, timezone
import joblib, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "bench")); import fusion_cv as F
from sklearn.metrics import roc_auc_score

feats, data, out = sys.argv[1], sys.argv[2], os.path.join(ROOT, "bench", "results_real")
rd, names, Xd, yd, gd = F.load("dev", feats, data)
rh, _, _, yh, _ = F.load("heldout", feats, data)
Xh = np.array([[r["f"].get(k, 0.0) for k in names] for r in rh])
comp = lambda k: k.startswith(("double_jpeg.", "ela."))
variants = {"full": [i for i, k in enumerate(names)], "content": [i for i, k in enumerate(names) if not comp(k)]}
mdir = os.path.join(ROOT, "snowfx", "learned", "models"); os.makedirs(mdir, exist_ok=True)
with open(os.path.join(out, "heldout_ledger.jsonl"), "a") as fh:
    fh.write(json.dumps({"utc": datetime.now(timezone.utc).isoformat(), "what": "fusion_final", "images": len(yh)}) + "\n")
report, manifest = {}, {"features": names, "preprocess": "re-encode JPEG quality=90 subsampling=0 (PIL) before feature extraction", "models": {}}
kinds = np.array([r["kind"] for r in rh])
for v, idx in variants.items():
    mk = F.models()["gboost"]
    th = F.youden(yd, F.oof(mk, Xd[:, idx], yd, gd))
    m = mk().fit(Xd[:, idx], yd); s = m.predict_proba(Xh[:, idx])[:, 1]; p = s >= th
    tp, fn = int((p & (yh == 1)).sum()), int((~p & (yh == 1)).sum()); fp, tn = int((p & (yh == 0)).sum()), int((~p & (yh == 0)).sum())
    report[v] = {"threshold": round(th, 3), "auc": round(roc_auc_score(yh, s), 3), "tp": tp, "fn": fn, "fp": fp, "tn": tn,
                 "recall": round(tp / (tp + fn), 3), "recall_ci95": R_ci if (R_ci := F.R.wilson(tp, tp + fn)) else None,
                 "fpr": round(fp / (fp + tn), 3), "fpr_ci95": F.R.wilson(fp, fp + tn), "precision": round(tp / (tp + fp), 3),
                 "recall_by_kind": {k: round(float(p[kinds == k].mean()), 3) for k in ("copy_move", "splice")},
                 "tpr_at_fpr5": round(F.tpr_at(yh, s, .05), 3)}
    path = os.path.join(mdir, f"fusion_{v}.joblib"); joblib.dump({"model": m, "idx": idx, "threshold": th}, path)
    manifest["models"][v] = {"file": os.path.basename(path), "sha256": hashlib.sha256(open(path, "rb").read()).hexdigest(), "threshold": th,
                             "trained_on": "CASIA 1.0 dev split (1135 images)", "n_features": len(idx)}
json.dump(report, open(os.path.join(out, "fusion_heldout.json"), "w"), indent=1)
json.dump(manifest, open(os.path.join(mdir, "manifest.json"), "w"), indent=1)
print(json.dumps(report, indent=1))
