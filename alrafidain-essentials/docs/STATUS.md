# Implementation & test status (v2.2.0; Phase 3 UI/localization/sklearn guard, 2026-12-19; Phase 2 ML-disclosure correction retained)
**Phase 2 correction.** Earlier text in this file and in the README/reports claimed that no machine learning was used anywhere. That became false when the `fusion` engine was added in Pass 5.
Accurate statement: 13 engines are classical (no trained parameters); **`fusion` is an experimental machine-learning engine** (gradient boosting trained on CASIA 1.0;
model card `docs/FUSION.md`). No third-party pretrained AI detector is integrated. Full test suite on this version: see `docs/TEST_REPORT.md` (Phase 3 section). `fusion` is exposed in the UI (Manipulation lab and Comprehensive wizard) with an experimental ML label.

| Area | Status | Notes |
|---|---|---|
| ML Fusion engine (`fusion`) | Implemented, 3 engine tests + Phase 2 disclosure tests; **EXPERIMENTAL** | Heldout CASIA 1.0: full AUC 0.919 / content 0.767 (n=586, one evaluation). External CocoGlide: AUC 0.52 (chance). Not real-world accuracy. Images > 768 px: Inconclusive. Not exposed in UI labs (API/queue only). Leakage-free dev cross-validation not yet run. `docs/FUSION.md` |
| Report/API/UI disclosure of ML | Done in Phase 2, tested | PDF/JSON separate ML section + model card; `/api/engines` `kind`; correlation `ml` block; UI notice + Type column; EN/AR |

Pass 4 status table (still accurate except where it denies any machine learning; see the correction above):
Verified by execution on Linux, Python 3.13, with the real pinned dependencies (first time the suite ran against real Starlette/pytest). Exact commands and results: `docs/TEST_REPORT.md`.
**Not verified:** Windows, GPU, Docker, any AI model inference, any real third-party dataset (CASIA/Columbia/CoMoFoD/RAISE/Dresden/BOSSbase).

| Area | Status | Notes |
|---|---|---|
| 12 other classical engines (copy-move, splicing, resampling, double JPEG, noise, pixel stats, CFA, PRNU, metadata, stego, file structure, compare) | Unchanged from Pass 3, tests pass | Same limitations as listed in the historical table below |
| ELA | **Rewritten (v2.0.0)**, tested, before/after measured | High precision, low recall on real photographs (37.5%). `docs/ELA_STUDY.md` |
| Evidence Correlation | New, tested (logic + API + browser) | Overlaps, cue families, conflicts, failed/stale engines. No score or verdict by design |
| AI Forensics (TruFor, MVSS-Net, CAT-Net, PSCC-Net) | Catalogue + availability state machine + admin switch only | **No model integrated; no inference ever run.** Blockers in `docs/AI_MODELS.md` |
| Robustness / anti-evasion framework | New, tested, executed | 20 transformations + control on synthetic samples; `docs/ROBUSTNESS.md`. Re-photograph not simulated |
| Inpainting (B) | Measurement of existing engines only | OpenCV Telea/NS; content-aware fill and generative removal untested |
| Physical scene (A), synthetic images (C), camera model (D), document text (E) | **Not implemented** | Reasons in `docs/AUDIT_PASS4.md` |
| Arabic PDF | Implemented, unit-tested, visually checked | Own shaping/bidi + embedded DejaVu; rendered page inspected |
| UI Arabic/English, RTL, themes, fonts, a11y | Implemented; headless-Chromium smoke test passes | UI chrome of all 12 sections translated (machine-assisted, no human review); engine finding texts and server errors English |
| Batch / queue / recovery | Pass 1-3 implementation, existing tests pass | 30-image batch and per-engine peak memory not measured in Pass 4 |
| Security | Re-audited, new tests (`tests/test_pass4_security.py`) | Application-level tamper evidence only; no TLS/CVE scan/pentest |
| Windows deployment | **Unverified** | Procedure in `docs/WINDOWS.md` |
| Real datasets / blind third-party test | **Not done** | Not available offline |

Known limitations: `docs/KNOWN_LIMITATIONS.md`. Audit and de-duplication decisions: `docs/AUDIT_PASS4.md`.

---
# Historical status (Pass 1-3). Superseded where it conflicts with the table above
# Implementation & test status (verified by execution on 2026-11-26)
Suite: 91 tests passed in the earlier recorded run (`python -m pytest -q`, 85 s, Python 3.13); the current tree collects 95 and the full suite has NOT been re-run since Pass 2 (no pytest/starlette/pydantic in the sandbox); benchmark executed (`bench/results/RESULTS.md`);
UI exercised end-to-end in headless Chromium (setup, upload, verify, batch analysis, viewer overlay, bit-planes, compare, PDF, self-test,
audit) with zero console errors — that browser run was a manual script, **not** part of the automated suite.

| Area | Status | Notes |
|---|---|---|
| A1 ELA | Implemented, tested | **Weak**: 83% FPR on synthetic clean images (benchmark). Visual aid only. |
| A2 Copy-move | Implemented, tested | SIFT+RANSAC similarity and block-DCT shift voting; rotation/scale via SIFT. **Zernike moments not implemented.** |
| A3 Splicing | Implemented, tested | Blur, Lab colour/illumination, JPEG blocking, edge-boundary cues as separate findings. Noise cue in A6, compression cue in A5/A1. |
| A4 Resampling | Implemented, tested | Gallagher periodicity; global (and tile) spectra. Integer 2x upscales not detectable. |
| A5 Double JPEG | Implemented, tested | Real quantised DCT coefficients, histogram periodicity, grid-offset (cropping) detection. Baseline JPEG only. |
| A6 Noise residual | Implemented, tested | Immerkaer estimator + intensity-regressed outlier regions. |
| A7 CFA | Implemented, tested | Checkerboard modulation of |Laplacian(G)|, data-derived null; phase-shift and resized-patch detection. Validated on synthetic bilinear Bayer data only; reports Inconclusive on JPEG/resized input. |
| A8 Extras | Partly | Entropy, edge density, blur, channel correlation, texture. **Chromatic aberration not implemented** (needs lens calibration). |
| B PRNU | Implemented, tested | Adaptive-Wiener residual (**not** the wavelet denoiser: PyWavelets unavailable), PCE statistic, ≥5 same-size references required, no fingerprint invented, never claims camera identity. No scale/crop search; no model classification. Threshold 60 from literature, not locally validated. |
| C Metadata | Implemented, tested | **ExifTool not installed here → native parser** (fewer tags, no MakerNotes); backend is stated in output. Timeline, GPS plot, timestamp consistency, editing-software and removal indicators, A-vs-B diff, raw export. |
| D Steganography | Implemented, tested | LSB chi-square, WS estimate, bit planes, JSteg-style DCT chi-square, container/trailing/embedded-signature checks, quarantine carving. zsteg/binwalk/foremost wrappers exist but were **not exercised** (tools absent). |
| E File structure | Implemented, tested | JPEG/PNG/TIFF/WebP/BMP/GIF checks. **HEIC/RAW: unsupported** (no decoder). |
| F Comparison lab | Implemented, tested | Synced zoom/pan, alpha overlay, difference blend, coordinate/pixel/region stats (UI); SSIM/PSNR/histograms and ORB+RANSAC registration with recorded matrix (server). |
| G Visualisation | Implemented | Every image is an engine artifact with legend/scale/parameters. DCT-coefficient and frequency-domain views exist only where an engine emits them. |
| H Evidence/custody/audit | Implemented, tested | SHA-256/512, read-only originals, EV numbers, custody + access + export logs, DB triggers + hash-chained audit, verification before every job. |
| Findings framework | Implemented, tested | Five statuses, observation vs interpretation, no combined score. |
| Reports | Implemented, tested | JSON + PDF with images; viewed visually. No signing/encryption of reports. |
| API / auth / jobs | Implemented, tested | Roles, throttle, queue with real progress, cancel, batch. Jobs are in-memory. |
| UI (15 modules) | Implemented, browser-tested manually | Vanilla JS, no React/TS. No accessibility audit beyond labels/focus styles; no mobile testing beyond CSS breakpoints. |
| Benchmark & regression | Implemented, executed | **Synthetic data only**; see docs/validation.md. |
| Docker / Compose | Written, **NOT built or run** | |
| PostgreSQL, Redis, SQLAlchemy, FastAPI, React | **Not used** | Environment had no network; SQLite/Starlette/threads instead. |
| Tiled/streaming for very large images | Partial | Several engines work in tiles; no systematic memory budget; large images load fully. |
| Dependency CVE review, pen-test, TLS | **Not done** | |

## Acceptance criteria honestly assessed
Met: real analysis in all engines; original evidence unchanged and verified; reproducible (deterministic, hash-bound); reports contain stored results;
security/unit/integration tests pass; benchmark from real executions; installation documented; no machine learning at that time (superseded: the ML fusion engine was added in Pass 5, see `docs/FUSION.md`).
**Not fully met**: validation on real-world datasets; Zernike/chromatic aberration/HEIC/RAW; the specified technology stack; Docker verification;
automated UI tests; external-tool integrations beyond ExifTool-absent fallback.

---
## Update 2026-11-28 (remediation pass 1) — read this before trusting the table above
The table above describes the earlier build. Since then: atomic first-admin setup, fully immutable evidence rows,
investigation-level authorization, persisted/recoverable/de-duplicated/bounded jobs, hardened uploads (64 MP budget),
hash re-verification before download/preview/export, persistent login throttling are **implemented**
(details and verification in `security.md`). Their checkers (`tests/hardening/`, wired into `tests/test_hardening.py`)
passed 111/111 **as plain scripts with sandbox stand-ins**; the full pytest suite and real Starlette were **not run**
because the environment had no network. Docker, engine improvements (ELA etc.), real-data validation, report signing and UI changes are **not started**.


## Pass 2 (fixes only, no engine removed)
- tests/hardening/check_api.py: reads real Starlette response bodies (`.body` bytes) instead of non-existent `.content`.
- tests/test_compare_jobs.py::test_tampered_evidence_refused: asserts the generic API error (`RuntimeError`) and checks the 'hash mismatch' detail in the audit trail, matching the security design.
- Not verified here: full pytest run, real Starlette ASGI run, Docker, TLS, CVE scan.

## Pass 3 (bug fixes)
Fixed: Windows import crash (`resource`), missing UTF-8 encodings, analysis-record overwrite on repeat runs, orphan evidence
directory blocking ingest, export name `_` wildcard, PDF name collision, audit-chain cross-process race, compare
"pixel-identical" wording under a threshold, work dir left after failed job, unbounded chunked upload body,
report/preview/self-test blocking the event loop. Tests: `tests/test_pass3_fixes.py`.
Test runs used local stand-ins for pytest, pydantic, starlette and scikit-image (no network): all test files passed this way.
NOT verified: real dependencies, a real server, Windows, Docker.

## Pass 5 (Round 1, incomplete)
- Added real-data evaluation harness (bench/real_eval.py), 4 harness tests, docs/REAL_DATA.md. No engine or UI change. No real-data result: no dataset available. See docs/ROUND1_REPORT_AR.md.

## Pass 5: first real-data run (CASIA 1.0)
- splicing 1.0.1: fixed IndexError (lt.shape[:2] used as tile grid). Synthetic splicing result unchanged (12/0/12/0); baseline version set to 1.0.1.
- Results: bench/results_real/ (dev all 11 engines; held-out all but ELA). Summary: docs/ROUND1_REPORT_AR.md. Measured with a temporary pydantic stand-in.

## Pass 5: fusion engine
- New engine `fusion` 1.0.0 (snowfx/engines/fusion.py, snowfx/learned/): gradient boosting on 83 engine/residual features, CASIA 1.0 dev-trained; held-out: full 88.1% recall / 18.0% FPR, content 60.2% / 16.5%. Needs scikit-learn+joblib (added to requirements). 3 engine tests.
- Six weak classical engines now carry a MEASURED limitation line.

- External CocoGlide test of the frozen fusion models: AUC 0.52/0.51 (chance). See docs/ROUND1_REPORT_AR.md, bench/external_eval.py, bench/results_real/external_cocoglide.json.

## Phase 3 (2.1.0)
Done and tested: 12-section UI, Simple/Advanced modes, guided wizard, Arabic UI chrome, sklearn guard. Not implemented (by design, later phases): AI detectors incl. RAIW, consensus engine, C2PA, assistant.
