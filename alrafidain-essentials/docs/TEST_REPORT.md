# Test report — Pass 4 (v2.0.0)

Environment: Linux, Python 3.13, 2 CPUs, no PyTorch, no network. Windows, GPU and Docker were NOT available and NOT tested.

| Command | Result |
|---|---|
| `python3 -m pytest -q -p no:cacheprovider` | **122 passed**, 0 failed (134 s) |
| `python3 tests/hardening/check_api.py` | **50 passed, 0 failed** |
| `python3 tests/ui_smoke.py` (Playwright/Chromium, optional) | **PASS** ("UI smoke: PASS") (no JS errors, RTL/theme persistence, skip link, no horizontal scroll at 390 px, correlation map, AI page shows `not_integrated`) |
| `python3 bench/run_benchmark.py --update-baseline` | ran; only the ELA baseline changed (TP9/FP10/TN2/FN3 → TP12/FP0/TN12/FN0, v1.0.0 → v2.0.0). All other detectors are identical to Pass 3. |

Pass 3 had 97 tests passing plus 1 failure caused by a test helper reading `.content` on a real `FileResponse`; that helper was fixed (not an app bug).

Not tested: Windows, GPU, Docker, offline-installer behaviour, any real AI model inference (none is integrated), public datasets (CASIA, Columbia, CoMoFoD, RAISE, Dresden, BOSSbase — none were available).

## Pass 5
Ran: the 4 functions in tests/test_real_eval.py, called directly (pytest not installed): 4 passed.
Ran: bench/real_eval.py on generated plumbing images with a temporary pydantic stand-in (not shipped): 11 engines executed, prnu skipped. Numbers discarded.
NOT run: the 122 existing tests and 50 hardening checks (pytest, starlette, pydantic missing, no network).

## Pass 5: first real-data run (CASIA 1.0)
- splicing 1.0.1: fixed IndexError (lt.shape[:2] used as tile grid). Synthetic splicing result unchanged (12/0/12/0); baseline version set to 1.0.1.
- Results: bench/results_real/ (dev all 11 engines; held-out all but ELA). Summary: docs/ROUND1_REPORT_AR.md. Measured with a temporary pydantic stand-in.

Ran directly (pytest absent): tests/test_fusion_engine.py 3 passed, tests/test_real_eval.py 5 passed. Not run: 122 existing tests, 50 hardening checks, UI.

## Phase 2 (v2.0.1), 2026-12-18. Linux, Python 3.13.18, real pinned dependencies
| Command | Result |
|---|---|
| `python3 -m pytest -q -p no:cacheprovider` | **140 passed** (131 baseline + 9 new in `tests/test_ml_disclosure.py`), 0 failed, 132 s |
| `python3 tests/hardening/check_api.py` | 50 passed, 0 failed |
| `python3 tests/ui_smoke.py` (Playwright/Chromium) | PASS |
| `python3 bench/run_benchmark.py` | ran; detector counts consistent with the stored baseline (`tests/test_regression.py` passes). Its output overwrote `bench/results/*` with new timings, which were restored from the baseline so stored results are unchanged |
| EN and AR PDFs generated with `copy_move` + `fusion` results | built; ML section and model card inspected visually (page images) and via `pdftotext` |
| Byte comparison against the Phase 1 manifest | models, weights, `bench/results*` identical |
New tests check: disclosure numbers equal the stored evaluation JSON; model-card hashes equal the real file hashes and the frozen baseline hashes; no "no AI/ML" claims in code/UI/current docs; UI strings
and Arabic translations match the shared text; `/api/engines` marks only fusion as `ml`; the English PDF has the ML section after the classical section, with model hash and figures; the Arabic PDF builds
with embedded font and every new Arabic glyph exists in it; JSON/correlation disclose ML and preserve all results.
Not tested: Windows, Docker, other PDF viewers, a screen-reader pass, human review of the Arabic wording.

## Phase 3 (v2.1.0), 2026-12-19. Linux, Python 3.13, scikit-learn 1.9.1 (pinned, verified installed)
* Full suite: **153 passed** (log: `docs/test_logs/phase3_full_suite.txt`; a reviewer on scikit-learn != 1.9.1 cannot reproduce the Fusion tests by design). Hardening `check_api.py`: 50/50. UI smoke (Playwright/Chromium): PASS (12 sections, legacy redirects, wizard upload to results, Simple/Advanced toggle, fusion in lab, not-available pages, AR RTL, mobile 390px no horizontal scroll).
* sklearn: pin == installed == pickle version; models load with no warnings; mismatch refused; override reported (`tests/test_sklearn_pin.py`).
* Localization: every `t()` literal, table label and section title has Arabic; placeholders match (`tests/test_ui_localization.py`).
* Not tested: Windows/Docker, screen readers, native-Arabic review.

## Final completion (v2.2.0), 2026-12-20. Linux, Python 3.13, scikit-learn 1.9.1, **Pillow 13.0.0.post1 (pin is 12.3.0; not installable offline)**
* `pytest tests`: **343 passed** (earlier baseline in this pass: 209 passed; the Phase 3 result above is kept for comparison).
* `tests/ui_smoke.py` (Chromium): PASS, including suite bar, photo facts card and the coming-soon lab page.
* Not tested: Windows scripts, Docker image, screen readers, a real pip install, video (unsupported).
* `tests/hardening/check_api.py`: 50 passed, 0 failed.
