"""Cross-validate fusion models on the DEV split only (group k-fold: an original and its forgeries stay together)."""
import json, os, sys, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "bench")); import real_eval as R
from sklearn.ensemble import HistGradientBoostingClassifier as HGB
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score, roc_curve
from PIL import Image


def load(which, out, data):
    rows = [json.loads(l) for l in open(os.path.join(out, f"features_{which}.jsonl"))]
    items = {os.path.relpath(i["path"], data).replace(os.sep, "/"): (i, g) for i, g in zip(*(lambda it: (it, R.group_of(it)))(R.load_casia(os.path.join(data, "casia"))))}
    names = sorted({k for r in rows for k in r["f"]})
    X = np.array([[r["f"].get(k, 0.0) for k in names] for r in rows]); y = np.array([r["label"] for r in rows])
    return rows, names, X, y, np.array([items[r["rel"]][1] for r in rows])


def trivial(rows, data):
    out = []
    for r in rows:
        p = os.path.join(data, r["rel"]); im = Image.open(p)
        q = getattr(im, "quantization", {}) or {}
        out.append([os.path.getsize(p), im.size[0], im.size[1], sum(q.get(0, [0]))])
    return np.array(out, float)


def tpr_at(y, s, fpr_t):
    f, t, _ = roc_curve(y, s); return float(t[f <= fpr_t].max())


def models():
    return {"logreg": lambda: make_pipeline(StandardScaler(), LogisticRegression(C=0.3, max_iter=2000)),
            "gboost": lambda: HGB(max_depth=3, learning_rate=0.05, max_iter=200, l2_regularization=1.0, random_state=0)}


def oof(make, X, y, g, k=5):
    s = np.zeros(len(y))
    for tr, te in GroupKFold(k).split(X, y, g):
        m = make().fit(X[tr], y[tr]); s[te] = m.predict_proba(X[te])[:, 1]
    return s


def youden(y, s):
    f, t, th = roc_curve(y, s); return float(th[np.argmax(t - f)])


def summary(y, s):
    th = youden(y, s); pred = s >= th
    return {"auc": round(roc_auc_score(y, s), 3), "tpr_at_fpr5": round(tpr_at(y, s, .05), 3), "tpr_at_fpr10": round(tpr_at(y, s, .10), 3),
            "threshold": round(th, 3), "recall": round(float(pred[y == 1].mean()), 3), "fpr": round(float(pred[y == 0].mean()), 3)}


if __name__ == "__main__":
    out = os.path.join(ROOT, "bench", "results_real"); data = sys.argv[1]
    rows, names, X, y, g = load("dev", out, data)
    res = {"n": len(y), "n_features": len(names)}
    for n, mk in models().items():
        s = oof(mk, X, y, g); res[n] = summary(y, s)
        kinds = np.array([r["kind"] for r in rows])
        res[n]["recall_by_kind"] = {k: round(float((s[(kinds == k)] >= youden(y, s)).mean()), 3) for k in ("copy_move", "splice")}
    T = trivial(rows, data)
    res["trivial_file_properties(size,dims,qtable)"] = summary(y, oof(models()["gboost"], T, y, g))
    ab = [i for i, k in enumerate(names)]
    res["engines_only_no_residual"] = summary(y, oof(models()["gboost"], X[:, [i for i, k in enumerate(names) if not k.startswith("res.")]], y, g))
    res["residual_only"] = summary(y, oof(models()["gboost"], X[:, [i for i, k in enumerate(names) if k.startswith("res.")]], y, g))
    print(json.dumps(res, indent=1))
    json.dump(res, open(os.path.join(out, "fusion_cv_dev.json"), "w"), indent=1)
