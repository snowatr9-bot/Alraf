# Validation & benchmarking
Run: `python bench/run_benchmark.py` → `bench/results/results.json` + `RESULTS.md` (each detector in its own process; metrics and
memory come from executed runs). `--update-baseline` rewrites `bench/baseline.json`, which `tests/test_regression.py` enforces.
**What exists**: a deterministic *synthetic* dataset (12 positives + 12 negatives per detector, ground truth in
`ground_truth.json`) covering clean, copy-move (plain/scaled/rotated), splice, local noise, local blur, mixed-quality JPEG paste,
double JPEG, resampling, CFA splice, LSB embedding, corrupted/truncated/trailing-data/extension-mismatch files, metadata edits,
and same/different sensor for PRNU. **What it cannot tell you**: real-world accuracy. Engine thresholds were chosen before this
benchmark, but the unit tests use the same image generator family, so the numbers are optimistic. Sample sizes are tiny
(see Wilson 95% intervals). Known weak result: **ELA has a high false-positive rate** (see RESULTS.md) — use it as a visual aid only.
**Real datasets to acquire and evaluate (not bundled; check each licence/terms at the source)**: CASIA v2 and Columbia Uncompressed
(splicing), CoMoFoD (copy-move), RAISE (uncompressed originals for building manipulations), Dresden Image Database (PRNU/camera
identification), BOSSbase (steganalysis). Put images + a ground-truth JSON in the same schema as `bench/datasets.py` and extend
`run_benchmark.py`. Until that is done, do not quote accuracy figures for real casework.

## Pass 4 additions
* `bench/ela_study.py`: ELA before/after on baseline, dev, blind and real-photograph sets with the protocol in `docs/ELA_STUDY.md`.
* `bench/inpaint_eval.py`: do existing engines detect classical (OpenCV) inpainting? Result in `docs/AUDIT_PASS4.md`.
* `bench/run_robustness.py`: per-engine degradation under 20 transformations, `docs/ROBUSTNESS.md`.
* **Datasets from the brief (CASIA v2, Columbia, CoMoFoD, RAISE, Dresden, BOSSbase): none was available in the build environment (no network), so none was tested and none is claimed.**
  Real-photograph evidence in this release is limited to 8 public sample photographs, used only for ELA. No cross-dataset generalisation, blind third-party test or peak-memory-per-engine study was run.
* Train/tune/blind separation is implemented only for the ELA study (dev vs blind seeds). The older benchmark has no blind split and its thresholds predate it.
