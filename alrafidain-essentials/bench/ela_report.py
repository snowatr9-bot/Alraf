"""Render docs tables for the ELA before/after study from bench/results/ela_study/{v1,v2}.json (no hand-typed numbers)."""
import json, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "ela_study")
v1, v2 = (json.load(open(os.path.join(D, f"{n}.json"))) for n in ("v1", "v2"))
f = lambda x, p=3: "n/a" if x is None else (f"{x:.{p}f}")
NAMES = {"base": "BASELINE (Pass 3 'ela' items, same files)", "dev": "DEV (seeds 1000+, used while designing v2)", "blind": "BLIND (seeds 5000+, run once after freeze)", "real": "REAL photographs (scikit-image / scikit-learn samples)"}
out = ["| Set | Engine | n | TP | FP | TN | FN | Precision | Recall (95% CI) | F1 | FPR (95% CI) | FNR | Inconclusive (on positives) | Mean IoU (detected positives) |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for s in ("base", "dev", "blind", "real"):
    for tag, d in (("v1 (Pass 3)", v1), ("v2 (Pass 4)", v2)):
        m = d["sets"][s]["summary"]
        out.append(f"| {NAMES[s]} | {tag} | {m['n']} | {m['tp']} | {m['fp']} | {m['tn']} | {m['fn']} | {f(m['precision'])} | {f(m['recall'])} {tuple(m['recall_ci95'])} | {f(m['f1'])} | {f(m['fpr'])} {tuple(m['fpr_ci95'])} | {f(m['fnr'])} | {m['inconclusive']} ({m['inconclusive_on_positives']}) | {f(m['mean_iou_on_detected_positives'])} |")
out += ["", "### False-alarm breakdown by benign condition (flagged / n)", "", "| Set | Group | v1 flagged | v2 flagged | v2 inconclusive |", "|---|---|---|---|---|"]
for s in ("blind", "real"):
    g1, g2 = v1["sets"][s]["summary"]["by_group"], v2["sets"][s]["summary"]["by_group"]
    for g in sorted(g1):
        out.append(f"| {s} | {g} | {g1[g]['flagged']}/{g1[g]['n']} | {g2[g]['flagged']}/{g2[g]['n']} | {g2[g]['inconclusive']} |")
open(os.path.join(D, "ELA_BEFORE_AFTER.md"), "w").write("\n".join(out) + "\n"); print("\n".join(out))
