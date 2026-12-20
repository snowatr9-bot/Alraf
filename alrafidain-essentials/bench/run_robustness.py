"""Run the robustness framework on the synthetic benchmark samples.
Usage: python bench/run_robustness.py [--per-class 6] [--engines ela,copy_move,...] [--out DIR]
Writes robustness.json (rows + manifest of every derived file with parameters/hashes) and ROBUSTNESS.md."""
import argparse, json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import datasets  # noqa: E402
from snowfx.engines import load_all  # noqa: E402
from snowfx.robustness.runner import markdown_report, run_robustness  # noqa: E402

DEFAULT = ["ela", "copy_move", "splicing", "resampling", "double_jpeg", "noise_residual", "pixel_stats", "cfa", "steganography"]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--per-class", type=int, default=6); ap.add_argument("--engines", default=",".join(DEFAULT))
    ap.add_argument("--out", default=os.path.join(HERE, "results")); a = ap.parse_args()
    load_all(); os.makedirs(a.out, exist_ok=True)
    src = tempfile.mkdtemp(prefix="rob-src-"); datasets.build(src)
    gt = json.load(open(os.path.join(src, "ground_truth.json")))["items"]
    samples = []
    for en in a.engines.split(","):
        for lab in (1, 0):
            for g in [x for x in gt if x["detector"] == en and x["label"] == lab][:a.per_class]:
                samples.append({"engine": en, "file": os.path.join(src, g["file"]), "label": lab, "kind": g["kind"], "bboxes": g.get("bboxes")})
    ws = tempfile.mkdtemp(prefix="rob-ws-")
    res = run_robustness(samples, ws, progress=lambda f, n: print(f"{f:5.0%} {os.path.basename(n)}", flush=True) if int(f * 100) % 10 == 0 else None)
    slim = {k: v for k, v in res.items() if k != "manifest"}; slim["manifest_entries"] = len(res["manifest"])
    json.dump(slim, open(os.path.join(a.out, "robustness.json"), "w"), indent=1)
    json.dump(res["manifest"], open(os.path.join(a.out, "robustness_manifest.json"), "w"), indent=0)
    open(os.path.join(a.out, "ROBUSTNESS.md"), "w", encoding="utf-8").write(markdown_report(res, "Robustness report (synthetic benchmark samples)"))
    print("done", len(res["rows"]), "runs")


if __name__ == "__main__":
    main()
