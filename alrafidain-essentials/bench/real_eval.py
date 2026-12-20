"""Evaluate the classical engines on REAL datasets placed under datasets/ (see docs/REAL_DATA.md).

  python bench/real_eval.py --split dev            # tuning allowed on this split only
  python bench/real_eval.py --split heldout        # final measurement; every use is logged

Positive = the engine emits 'Anomaly Detected'. Inconclusive / Unsupported / Failed are counted
and reported separately (they also count as "not flagged" in recall/FPR).
"""
import argparse, contextlib, hashlib, json, math, os, re, signal, sys, tempfile, time
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
EXT = (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp")
SEED = "snowfx-real-v1"
HELDOUT_PERCENT = 40
ENGINES = ["ela", "copy_move", "splicing", "resampling", "double_jpeg", "noise_residual", "pixel_stats",
           "cfa", "steganography", "file_structure", "metadata", "prnu"]
NOT_EVALUABLE = {"prnu": "needs >= 5 reference images from the same camera; these datasets are not organised that way"}


def walk(root):
    for d, dirs, files in os.walk(root):
        dirs.sort()
        for f in sorted(files):
            if f.lower().endswith(EXT) and not f.startswith("._") and "__MACOSX" not in d:
                yield os.path.join(d, f)


def item(ds, path, label, kind, keys, mask=None):
    return {"dataset": ds, "path": path, "label": label, "kind": kind, "keys": keys, "mask": mask}


def load_casia(root):
    """CASIA v1 (Sp_) and v2 (Tp_): Au_<cat>_<num>; <Sp|Tp>_<D|S>_..._<cat><num>_<cat><num>_<id>; masks <stem>_gt.png."""
    files = list(walk(root))
    masks = {os.path.splitext(os.path.basename(p))[0][:-3]: p for p in files
             if os.path.splitext(p)[0].lower().endswith("_gt")}
    out = []
    for p in files:
        stem = os.path.splitext(os.path.basename(p))[0]
        if stem.lower().endswith("_gt"):
            continue
        if stem.startswith("Au_"):
            parts = stem.split("_")
            out.append(item("casia", p, 0, "authentic", ["".join(parts[1:3])]))
        elif stem.startswith(("Tp_", "Sp_")):
            src = re.findall(r"(?<=_)([a-z]{3}\d{4,5})(?=_)", stem)
            kind = "copy_move" if stem[3] == "S" else "splice"
            out.append(item("casia", p, 1, kind, src or [stem], masks.get(stem)))
    return out


def load_columbia(root):
    out = []
    for p in walk(root):
        d = os.path.dirname(p).lower()
        if "edgemask" in d:
            continue          # edge masks are not filled region masks: no IoU for Columbia
        if "splc" in d:
            out.append(item("columbia", p, 1, "splice", [os.path.basename(p)]))
        elif "auth" in d:
            out.append(item("columbia", p, 0, "authentic", [os.path.basename(p)]))
    return out


def load_comofod(root):
    """001_O (original), 001_F (forged), 001_B (binary mask). Post-processed variants are skipped."""
    files = {os.path.splitext(os.path.basename(p))[0]: p for p in walk(root)}
    out = []
    for stem, p in sorted(files.items()):
        m = re.fullmatch(r"(\d+)_([OF])", stem)
        if m:
            forged = m[2] == "F"
            out.append(item("comofod", p, int(forged), "copy_move" if forged else "authentic", [m[1]],
                            files.get(m[1] + "_B") if forged else None))
    return out


LOADERS = {"casia": load_casia, "columbia": load_columbia, "comofod": load_comofod}


def group_of(items):
    """Union-find over source ids, so an original and its forgeries never cross the split."""
    parent = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for it in items:
        ks = [f"{it['dataset']}:{k}" for k in it["keys"]]
        for k in ks[1:]:
            a, b = find(ks[0]), find(k)
            parent[max(a, b)] = min(a, b)
    return [find(f"{it['dataset']}:{it['keys'][0]}") for it in items]


def freeze_split(items, root, split_file):
    """Assignments are written once. New files inherit their group's split; groups that would
    bridge dev and heldout are marked 'excluded' instead of leaking."""
    old = json.load(open(split_file)) if os.path.exists(split_file) else {}
    groups = group_of(items)
    rel = [os.path.relpath(i["path"], root).replace(os.sep, "/") for i in items]
    known = {}
    for r, g in zip(rel, groups):
        if r in old:
            known.setdefault(g, set()).add(old[r])
    for r, g in zip(rel, groups):
        if r not in old:
            s = known.get(g, set())
            if not s:
                h = int(hashlib.sha256(f"{SEED}:{g}".encode()).hexdigest(), 16) % 100
                old[r] = "heldout" if h < HELDOUT_PERCENT else "dev"
            else:
                old[r] = s.pop() if len(s) == 1 else "excluded"
                s.add(old[r])
    os.makedirs(os.path.dirname(split_file), exist_ok=True)
    json.dump(old, open(split_file, "w"), indent=1, sort_keys=True)
    return [old[r] for r in rel], rel


def wilson(k, n, z=1.96):
    if n == 0:
        return None
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - m), 3), round(min(1.0, c + m), 3)]


def metrics(rows):
    tp = sum(r["label"] and r["flag"] for r in rows); fn = sum(r["label"] and not r["flag"] for r in rows)
    fp = sum(not r["label"] and r["flag"] for r in rows); tn = sum(not r["label"] and not r["flag"] for r in rows)
    div = lambda a, b: round(a / b, 3) if b else None
    ious = [r["iou"] for r in rows if r.get("iou") is not None and r["flag"]]
    return {"n": len(rows), "tp": tp, "fp": fp, "tn": tn, "fn": fn, "precision": div(tp, tp + fp),
            "recall": div(tp, tp + fn), "recall_ci95": wilson(tp, tp + fn), "f1": div(2 * tp, 2 * tp + fp + fn),
            "fpr": div(fp, fp + tn), "fpr_ci95": wilson(fp, fp + tn), "fnr": div(fn, tp + fn),
            "undecided": sum(r["undecided"] for r in rows),
            "mean_iou_detected": div(sum(ious), len(ious)), "n_iou": len(ious)}


def reliability(m, min_n=30):
    """Labelling rule, fixed before any real result was seen."""
    pos, neg = m["tp"] + m["fn"], m["fp"] + m["tn"]
    if pos < min_n or neg < min_n:
        return "unvalidated (too few images)"
    if m["recall"] < 0.2 or m["fpr"] > 0.2 or m["recall"] <= m["fpr"] + 0.1:
        return "experimental"
    return "measured"


def iou(mask_path, regions, image_path):
    import numpy as np
    from PIL import Image
    with Image.open(image_path) as im:
        size = im.size
    with Image.open(mask_path) as mk:
        if mk.size != size:
            return None
        truth = np.asarray(mk.convert("L")) > 127
    pred = np.zeros_like(truth)
    for r in regions:
        pred[max(r.y, 0):r.y + r.h, max(r.x, 0):r.x + r.w] = True
    union = (truth | pred).sum()
    return float((truth & pred).sum() / union) if union else None


@contextlib.contextmanager
def time_limit(seconds):
    if not hasattr(signal, "SIGALRM"):   # Windows: no per-image timeout
        yield
        return

    def boom(*_):
        raise TimeoutError
    signal.signal(signal.SIGALRM, boom); signal.alarm(seconds)
    try:
        yield
    finally:
        signal.alarm(0)


def run_one(engine, it, timeout):
    from snowfx.core.engine import RunContext
    from snowfx.core.models import Status
    sha = hashlib.sha256(open(it["path"], "rb").read()).hexdigest()
    t0 = time.perf_counter()
    with tempfile.TemporaryDirectory() as tmp:
        try:
            with time_limit(timeout):
                res = engine.execute(RunContext(it["path"], sha, tmp, {"original_name": os.path.basename(it["path"])}))
            findings = res.findings
        except TimeoutError:
            findings = []
    st = {f.status for f in findings}
    flag = Status.ANOMALY in st
    regions = [r for f in findings if f.status == Status.ANOMALY for r in f.regions]
    return {"sha256": sha, "flag": flag, "undecided": not flag and Status.NO_ANOMALY not in st,
            "statuses": sorted(s.value for s in st), "seconds": round(time.perf_counter() - t0, 3),
            "iou": iou(it["mask"], regions, it["path"]) if it["mask"] else None}


def sample(items, limit):
    """Deterministic, content-blind subsample per dataset and label."""
    if not limit:
        return items
    out, count = [], {}
    for it in sorted(items, key=lambda i: hashlib.sha256((SEED + i["rel"]).encode()).hexdigest()):
        k = (it["dataset"], it["label"])
        if count.get(k, 0) < limit:
            out.append(it); count[k] = count.get(k, 0) + 1
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.join(ROOT, "datasets"))
    ap.add_argument("--out", default=os.path.join(ROOT, "bench", "results_real"))
    ap.add_argument("--split", choices=["dev", "heldout"], default="dev")
    ap.add_argument("--engines", nargs="*", default=ENGINES)
    ap.add_argument("--limit", type=int, default=0, help="max images per dataset and class (0 = all)")
    ap.add_argument("--timeout", type=int, default=120)
    a = ap.parse_args(argv)

    items = []
    for name, loader in LOADERS.items():
        d = os.path.join(a.data, name)
        if os.path.isdir(d):
            found = loader(d)
            print(f"{name}: {sum(i['label'] == 0 for i in found)} authentic, {sum(i['label'] for i in found)} manipulated")
            items += found
    if not items:
        print(f"No real data found under {a.data}. See docs/REAL_DATA.md. Nothing was evaluated.")
        return 2
    splits, rels = freeze_split(items, a.data, os.path.join(a.out, "split.json"))
    for it, s, r in zip(items, splits, rels):
        it["split"], it["rel"] = s, r
    chosen = sample([i for i in items if i["split"] == a.split], a.limit)
    if a.split == "heldout":
        with open(os.path.join(a.out, "heldout_ledger.jsonl"), "a") as fh:
            fh.write(json.dumps({"utc": datetime.now(timezone.utc).isoformat(), "engines": a.engines,
                                 "images": len(chosen), "limit": a.limit}) + "\n")

    from snowfx.core.engine import REGISTRY
    from snowfx.engines import load_all
    load_all()
    report = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "split": a.split,
              "limit": a.limit, "engines": {}}
    for name in a.engines:
        if name in NOT_EVALUABLE:
            report["engines"][name] = {"status": "not evaluated", "reason": NOT_EVALUABLE[name]}
            continue
        eng = REGISTRY[name]
        cache_path = os.path.join(a.out, f"rows_{a.split}_{name}_{eng.version}.jsonl")
        cache = {}
        if os.path.exists(cache_path):
            for line in open(cache_path):
                with contextlib.suppress(ValueError):
                    row = json.loads(line); cache[(row["rel"], row["sha256"])] = row
        rows = []
        with open(cache_path, "a") as fh:
            for n, it in enumerate(chosen, 1):
                sha = hashlib.sha256(open(it["path"], "rb").read()).hexdigest()
                row = cache.get((it["rel"], sha))
                if row is None:
                    row = {**run_one(eng, it, a.timeout), **{k: it[k] for k in ("rel", "dataset", "label", "kind")}}
                    fh.write(json.dumps(row) + "\n"); fh.flush()
                rows.append(row)
                if n % 25 == 0 or n == len(chosen):
                    print(f"{name} {n}/{len(chosen)}", flush=True)
        entry = {"version": eng.version, "datasets": {}}
        for ds in sorted({r["dataset"] for r in rows}):
            sub = [r for r in rows if r["dataset"] == ds]
            m = metrics(sub)
            ext = lambda r: os.path.splitext(r["rel"])[1].lower()
            entry["datasets"][ds] = {
                **m, "reliability": reliability(m),
                "flag_rate_by_kind": {k: round(sum(r["flag"] for r in g) / len(g), 3) for k in sorted({r["kind"] for r in sub})
                                      for g in [[r for r in sub if r["kind"] == k]]},
                # exposes format bias (e.g. authentic mostly JPEG, forged mostly TIFF)
                "by_format": {e: metrics([r for r in sub if ext(r) == e]) for e in sorted({ext(r) for r in sub})},
                "failures": [{"file": r["rel"], "label": r["label"], "statuses": r["statuses"]}
                             for r in sub if bool(r["label"]) != bool(r["flag"])][:40]}
        report["engines"][name] = entry
    path = os.path.join(a.out, f"report_{a.split}.json")
    json.dump(report, open(path, "w"), indent=1)
    md = [f"# Real-data results, split = {a.split}", "",
          "| Engine | Dataset | n | TP | FP | TN | FN | Precision | Recall (95% CI) | F1 | FPR (95% CI) | FNR | Undecided | IoU | Label |",
          "|" + "---|" * 15]
    for name, e in report["engines"].items():
        for ds, m in e.get("datasets", {}).items():
            md.append("| " + " | ".join(str(x) for x in [name, ds, m["n"], m["tp"], m["fp"], m["tn"], m["fn"], m["precision"],
                      f"{m['recall']} {m['recall_ci95']}", m["f1"], f"{m['fpr']} {m['fpr_ci95']}", m["fnr"],
                      m["undecided"], m["mean_iou_detected"], m["reliability"]]) + " |")
        if "reason" in e:
            md.append(f"\n{name}: not evaluated ({e['reason']}).\n")
    open(os.path.join(a.out, f"REPORT_{a.split}.md"), "w").write("\n".join(md) + "\n")
    print("written", path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
