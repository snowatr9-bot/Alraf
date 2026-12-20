# Feature status

Generated from `snowfx/feature_status.py` (single source of truth; also served at `/api/features`). Do not edit by hand.

States: TESTED, IMPLEMENTED, PARTIAL, PLACEHOLDER, BLOCKED, DISABLED.

## TESTED (23)

| Feature | Note | Tests | Needs |
|---|---|---|---|
| Al-Rafidain Essentials home page (lab cards) | The Image Lab is the first lab of Al-Rafidain Essentials; /api/suite lists the labs. | tests/test_suite.py | - |
| Photo facts card (device, capture time, GPS, hidden-data indicators) | Read-only summary of the existing metadata and steganography engine results; states not_run/not_present/none_detected explicitly; no verdict. | tests/test_photofacts.py | - |
| Engine: ela | Classical (fixed-rule) engine; limits and validation in docs/validation.md and docs/KNOWN_LIMITATIONS.md. A flag is a lead, not proof. | tests/test_regression.py, tests/test_pixel_engines.py, tests/test_jpeg_engines.py | - |
| Engine: copy_move | Classical (fixed-rule) engine; limits and validation in docs/validation.md and docs/KNOWN_LIMITATIONS.md. A flag is a lead, not proof. | tests/test_regression.py, tests/test_pixel_engines.py, tests/test_jpeg_engines.py | - |
| Engine: splicing | Classical (fixed-rule) engine; limits and validation in docs/validation.md and docs/KNOWN_LIMITATIONS.md. A flag is a lead, not proof. | tests/test_regression.py, tests/test_pixel_engines.py, tests/test_jpeg_engines.py | - |
| Engine: resampling | Classical (fixed-rule) engine; limits and validation in docs/validation.md and docs/KNOWN_LIMITATIONS.md. A flag is a lead, not proof. | tests/test_regression.py, tests/test_pixel_engines.py, tests/test_jpeg_engines.py | - |
| Engine: double_jpeg | Classical (fixed-rule) engine; limits and validation in docs/validation.md and docs/KNOWN_LIMITATIONS.md. A flag is a lead, not proof. | tests/test_regression.py, tests/test_pixel_engines.py, tests/test_jpeg_engines.py | - |
| Engine: noise_residual | Classical (fixed-rule) engine; limits and validation in docs/validation.md and docs/KNOWN_LIMITATIONS.md. A flag is a lead, not proof. | tests/test_regression.py, tests/test_pixel_engines.py, tests/test_jpeg_engines.py | - |
| Engine: pixel_stats | Classical (fixed-rule) engine; limits and validation in docs/validation.md and docs/KNOWN_LIMITATIONS.md. A flag is a lead, not proof. | tests/test_regression.py, tests/test_pixel_engines.py, tests/test_jpeg_engines.py | - |
| Engine: cfa | Classical (fixed-rule) engine; limits and validation in docs/validation.md and docs/KNOWN_LIMITATIONS.md. A flag is a lead, not proof. | tests/test_regression.py, tests/test_pixel_engines.py, tests/test_jpeg_engines.py | - |
| Engine: prnu | Classical (fixed-rule) engine; limits and validation in docs/validation.md and docs/KNOWN_LIMITATIONS.md. A flag is a lead, not proof. | tests/test_regression.py, tests/test_pixel_engines.py, tests/test_jpeg_engines.py | - |
| Engine: metadata | Classical (fixed-rule) engine; limits and validation in docs/validation.md and docs/KNOWN_LIMITATIONS.md. A flag is a lead, not proof. | tests/test_regression.py, tests/test_pixel_engines.py, tests/test_jpeg_engines.py | - |
| Engine: steganography | Classical (fixed-rule) engine; limits and validation in docs/validation.md and docs/KNOWN_LIMITATIONS.md. A flag is a lead, not proof. | tests/test_regression.py, tests/test_pixel_engines.py, tests/test_jpeg_engines.py | - |
| Engine: file_structure | Classical (fixed-rule) engine; limits and validation in docs/validation.md and docs/KNOWN_LIMITATIONS.md. A flag is a lead, not proof. | tests/test_regression.py, tests/test_pixel_engines.py, tests/test_jpeg_engines.py | - |
| Engine: compare | Classical (fixed-rule) engine; limits and validation in docs/validation.md and docs/KNOWN_LIMITATIONS.md. A flag is a lead, not proof. | tests/test_regression.py, tests/test_pixel_engines.py, tests/test_jpeg_engines.py | - |
| Evidence store, hashing, chain of custody | Originals stored unchanged and hash-verified; hash-chained audit log. | tests/test_store.py, tests/test_security.py | - |
| Users, roles, login rate limiting | Local accounts only. | tests/test_api.py, tests/test_pass4_security.py | - |
| Background job queue (progress, cancel, recovery after restart) | Interrupted jobs are marked, never silently re-run. | tests/test_compare_jobs.py, tests/test_hardening.py, tests/test_restart.py | - |
| Image upload validation (type, size, pixel budget) | Images only; limits are server settings. | tests/test_security.py, tests/test_pass4_security.py, tests/test_upload_limits.py | - |
| Reports: PDF (English/Arabic) and JSON | Stored results only; ML disclosure included; no single authenticity score. | tests/test_reports.py, tests/test_arabic_pdf.py, tests/test_ml_disclosure.py | - |
| Combined view of tool results | Shows agreement/disagreement; never a verdict. | tests/test_correlation.py | - |
| 12-section UI, Simple/Advanced modes, guided wizard | Playwright/Chromium smoke test on Linux; no screen-reader or Windows browser testing. | tests/ui_smoke.py | - |
| INSTALL/START/STOP/HEALTH/DIAGNOSTICS/TEST (Linux/macOS shell) | start/health/stop/restart/doctor/diagnostics tested with real processes. | tests/test_ops.py | - |

## IMPLEMENTED (3)

| Feature | Note | Tests | Needs |
|---|---|---|---|
| INSTALL/START/STOP/HEALTH/DIAGNOSTICS/TEST (Windows .bat) | Written to mirror the Linux flow; never executed on Windows. | - | A Windows machine to run docs/WINDOWS.md procedure. |
| Docker image / compose | Written, never built (no Docker daemon here). | - | docker build + run test. |
| Free hosting recipe (local-first) | Documented in docs/DEPLOYMENT.md; not deployed or tested on any host. Hosted storage is ephemeral: never use it as permanent evidence storage. | - | A real deployment test. |

## PARTIAL (2)

| Feature | Note | Tests | Needs |
|---|---|---|---|
| Engine: fusion (experimental ML) | Works and is tested, but validated on one old dataset only (CASIA heldout AUC 0.919; chance level on CocoGlide); refuses images >768 px and any scikit-learn other than 1.9.1. Not an AI-image detector. | tests/test_fusion_engine.py, tests/test_sklearn_pin.py, tests/test_ml_disclosure.py | Leakage-free cross-validation re-run; >768 px support (both not started). |
| Arabic interface (RTL) | All UI chrome translated (machine-assisted, no human review); engine finding texts and server error messages are English. | tests/test_ui_localization.py | Human Arabic review; translated engine texts. |

## PLACEHOLDER (8)

| Feature | Note | Tests | Needs |
|---|---|---|---|
| File Lab (Al-Rafidain Essentials) | API contract (/api/labs/file -> 501 coming_soon) and a 'coming soon' page only; accepts no input, produces no results. | tests/test_suite.py | The lab itself is not built. |
| Video Lab (Al-Rafidain Essentials) | API contract (/api/labs/video -> 501 coming_soon) and a 'coming soon' page only; accepts no input, produces no results. | tests/test_suite.py | The lab itself is not built. |
| Website Lab (Al-Rafidain Essentials) | API contract (/api/labs/web -> 501 coming_soon) and a 'coming soon' page only; accepts no input, produces no results. | tests/test_suite.py | The lab itself is not built. |
| AI Image Detection page | States plainly that no detector is available; lists candidates as not verified; no run button, score or heat map. | tests/ui_smoke.py | - |
| C2PA / Content Credentials verification | Page says not implemented; embedded metadata is read by the metadata engine (claims, not verified provenance). | tests/ui_smoke.py | A C2PA validation library and test files. |
| AI Assistant (local language model) | Page says no assistant model is installed; no chat box. | tests/ui_smoke.py | A verified local model. |
| Video analysis | Not implemented: uploads are images only and no video engine exists. There is no video button or page. | tests/test_upload_limits.py | Design and implement video frame extraction and engines. |
| Consensus / conclusion engine (Phase 5) | Not started by decision; no combined verdict exists anywhere. | - | Approval after detector benchmark. |

## BLOCKED (3)

| Feature | Note | Tests | Needs |
|---|---|---|---|
| AI-image detector: RAIW source-classify (ViT-S ONNX) | Adapter contract, file verifier and refusal path exist and are tested; no files, hashes, licence text or benchmark data are available. | tests/test_detectors.py, tests/test_verify_detector_files.py | See docs/PHASE4_MISSING_FILES_CHECKLIST.md |
| AI-image detector: Community Forensics ViT-S | As above. | tests/test_detectors.py | See docs/PHASE4_MISSING_FILES_CHECKLIST.md |
| Third-party manipulation models (TruFor, MVSS-Net, CAT-Net, PSCC-Net) | Catalogued with blockers; none integrated. | tests/test_ai_subsystem.py | PyTorch, verified weights, licence review. |

