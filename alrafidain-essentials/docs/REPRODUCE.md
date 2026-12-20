# Reproducing the Pass 4 results
Environment used: Linux, Python 3.13, `pip install -r requirements-dev.txt` (pinned), 2 CPUs. All generators are seeded; results are deterministic for a given library set.
```
python -m pytest -q                                   # unit/integration (see docs/TEST_REPORT.md)
python tests/hardening/check_api.py                   # handler-level checks (50)
python bench/ela_study.py --set all --engine v1 --json v1.json   # "before" (frozen legacy engine)
python bench/ela_study.py --set all --engine v2 --json v2.json   # "after"
python bench/ela_report.py                            # tables (reads bench/results/ela_study/*.json)
python bench/inpaint_eval.py --json out.json          # classical inpainting vs existing engines
python bench/run_robustness.py --per-class 6          # robustness report (~25 min on 2 CPUs)
python bench/run_benchmark.py                         # full Pass 3 benchmark (+ RESULTS.md)
python tests/ui_smoke.py                              # optional: needs playwright + chromium
```
The REAL set needs `scikit-image` and `scikit-learn` sample images (bundled with those packages; scikit-learn is not in `requirements.txt` - install it only to rerun the real-photo part).

## Note on datasets
The archive omits `bench/results/data/` (88 MB of generated images). `python3 bench/run_benchmark.py` regenerates it deterministically.
