"""Extract fusion features for every dataset image (resumable, parallel). Usage: python bench/extract_features.py --which dev"""
import argparse, json, os, sys
from multiprocessing import Pool
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "bench"))
import real_eval as R


def work(a):
    from snowfx.learned.features import extract
    return a[0], extract(a[1])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True); ap.add_argument("--which", choices=["dev", "heldout"], required=True)
    ap.add_argument("--out", default=os.path.join(ROOT, "bench", "results_real")); ap.add_argument("--seconds", type=int, default=270)
    a = ap.parse_args()
    items = R.load_casia(os.path.join(a.data, "casia"))
    splits, rels = R.freeze_split(items, a.data, os.path.join(a.out, "split.json"))
    todo = [(r, i["path"], i["label"], i["kind"]) for i, s, r in zip(items, splits, rels) if s == a.which]
    f = os.path.join(a.out, f"features_{a.which}.jsonl")
    done = set()
    if os.path.exists(f):
        for l in open(f):
            try: done.add(json.loads(l)["rel"])
            except ValueError: pass
    todo = [t for t in todo if t[0] not in done]
    import time; t0 = time.time()
    meta = {t[0]: t for t in todo}
    with open(f, "a") as fh, Pool(os.cpu_count()) as pool:
        for rel, feats in pool.imap_unordered(work, [(t[0], t[1]) for t in todo], chunksize=2):
            fh.write(json.dumps({"rel": rel, "label": meta[rel][2], "kind": meta[rel][3], "f": feats}) + "\n"); fh.flush()
            if time.time() - t0 > a.seconds:
                pool.terminate(); break
    left = len(todo) - sum(1 for _ in open(f)) + len(done)
    print(a.which, "remaining", max(left, 0))
