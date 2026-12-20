# Changelog

## 2.2.0 (Final completion), 2026-12-20
**Added**
* Renamed the program to Al-Rafidain Essentials (أساسيات الرافدين). New home page with four lab cards (Image, Video, File, Website); the last three are empty "coming soon" pages. New layout: top bar, grouped sidebar with a primary New Image Analysis button, drawer on phones. Settings now has a live theme picker (dark / light / auto) and accent colours (blue, green, purple, orange). Simple/Advanced mode moved to Settings; page intro panels are collapsed by default.
* Al-Rafidain Essentials (أساسيات الرافدين): lab cards home page, `/api/suite`, `/api/labs/{file,video,web}` (501 `coming_soon`, no input accepted, no results). Image Lab = this project, unchanged.
* Photo facts card (device, capture time, GPS with optional click-only map link, hidden-data indicators) built from the existing metadata + steganography results; `/api/evidence/{id}/photo-facts`. Steganography added to the Quick set.
* Operations: `INSTALL/START/STOP/HEALTH/DIAGNOSTICS/TEST` (.bat/.sh), `python -m snowfx doctor|start|stop|health|diagnostics|selftest`, preflight with reasons, rotating log, PID file; `GET /api/health`.
* Detector adapter structure (`snowfx/detectors`, `/api/detectors`; always `not_verified`; no detector integrated), `snowfx/feature_status.py` + `/api/features` + `docs/FEATURE_STATUS.md`.
* Docs: ISSUE_LOG, DETECTOR_API, DEPLOYMENT, AL_RAFIDAIN_ESSENTIALS, MODELS_AND_LICENSES, INSTALL.
* Tests: ops, detectors, upload limits (video refused), restart/interrupted jobs, engine failures on hostile input, feature status, photo facts, suite.
**Changed**
* Rebranded: every user-visible "SNOW" is now "Rafidain" (English UI/reports) or "الرافدين" (Arabic UI/reports). Internal identifiers (python package `snowfx`, `SNOW_*`/`SNOWFX_*` environment variables, `snowfx-data` folder, storage keys) are unchanged for compatibility.
**Fixed**
* Port check false positive (TIME_WAIT); steganography crash on images < 8x8 (now explicit INCONCLUSIVE).
**Not done / unchanged**: no video/file/website analysis; no AI-image detector integrated; Windows scripts and Docker untested; Pillow 13 used in tests vs 12.3.0 pin. See `docs/ISSUE_LOG.md`.

## 2.1.0 (Phase 3), 2026-12-19
**Changed**
* UI restructured into 12 sections (Dashboard, New Image Analysis, AI Image Detection, Manipulation Detection, Camera & Source, Image History, Advanced Forensics, Evidence & Cases, Reports, AI Assistant, Model Center, Settings) with in-section tabs (`#section/tab`); all old hashes redirect.
* Simple (default) and Advanced modes (toggle in top bar and Settings); same stored results, different detail. Page guides, "?" tips, first-use guide. Status badges carry a symbol, never colour alone.
* Guided 5-step New Image Analysis (upload, check with browser-vs-server SHA-256, choose Quick/Comprehensive, run with cancel, results with no combined verdict).
* Fusion (ML) now selectable in the Manipulation lab, labelled experimental; resampling / double-JPEG moved to Image History.
* Arabic localization completed for all UI chrome (`locale_ar*.js`); engine-written finding texts and server errors remain English (flagged in Arabic mode).
* Fusion refuses to run unless scikit-learn == 1.9.1 (override: `SNOW_ALLOW_SKLEARN_MISMATCH=1`, recorded in the result). `/api/diagnostics` reports `ml_runtime`.
**Added**
* AI Image Detection, Provenance (C2PA) and AI Assistant pages are honest "not available in this version" status pages (no fake controls).
* Model Center: fusion model card, runtime check, validation figures, third-party catalogue.
* Corrected package: stale Fusion-UI and version statements fixed in README, STATUS, FUSION, KNOWN_LIMITATIONS; `test_docs_consistency.py` added.
* Tests: `test_sklearn_pin.py`, `test_ui_localization.py`; extended `ui_smoke.py` (sections, redirects, wizard, modes, fusion lab, mobile 390px, screenshots).
**Known remaining**
* Arabic text is machine-assisted, no human review. Engine/server texts English only. AI detectors (Phase 4), consensus (Phase 5), C2PA, assistant not implemented. No >768 px fusion support; no leakage-free CV yet. Pre-existing unclosed `q90.jpg` handle (ResourceWarning) in feature code is unfixed. Untested: Windows, Docker, screen readers.

## 2.0.0 (Pass 4), 2026-12-17
**Changed**
* ELA engine rewritten (1.0.0 → 2.0.0): classification by multi-quality JPEG-ghost analysis with texture-regressed residuals and Inconclusive states; map is visualisation only. FPR 83% → 0% on the baseline set, 40% → 0% on a blind synthetic set, 47% → 6% on real photographs, **at a recall cost on real photographs (75% → 37.5%)**. See `docs/ELA_STUDY.md`.
* PDF reports: embedded DejaVu fonts, Arabic shaping + bidi (own implementation), `lang=ar|en`, cross-engine correlation section with rendered map, separate (empty) AI section, wording updated (no longer "no AI anywhere").
* UI: Arabic/English with RTL, dark/light/system themes, font choice, persisted; keyboard-accessible tables, skip link, ARIA labels, focus styles, mobile layout checks.
* Package version 2.0.0.
**Added**
* `snowfx/correlation.py` + `GET /api/correlation/{id}` + interactive Evidence Correlation map (layers, inspection, annotation export).
* `snowfx/ai/` AI Forensics catalogue/state machine + `/api/ai/models` (no model integrated; blockers documented).
* `snowfx/robustness/` + `bench/run_robustness.py` (20 documented transformations plus an untransformed control, manifest, per-engine report).
* `bench/ela_study.py`, `bench/inpaint_eval.py`, `bench/legacy/ela_v1.py`, ground-truth boxes in `bench/datasets.py` (files unchanged).
* Tests: ELA v2, correlation, AI subsystem, robustness, Arabic/PDF, Pass 4 security, browser smoke test (optional).
**Fixed**
* `tests/hardening/check_api.py` read non-existent `.content` on real `FileResponse`.
* Arabic ligature table bug (over-broad lam ligatures produced missing glyphs) found by rendering and covered by a regression test.
**Not done** (see `docs/KNOWN_LIMITATIONS.md`): AI model integration, capabilities A, C, D, E, real-dataset benchmarks, Windows verification.

## 1.x (Pass 1-3)
See `docs/STATUS.md` history.

## Pass 5
- Added bench/real_eval.py, tests/test_real_eval.py, docs/REAL_DATA.md, docs/ROUND1_REPORT_AR.md.
- Added CASIA v1 naming (Sp_) to the real-data loader, 1 test (5 harness tests pass).

## Pass 5: first real-data run (CASIA 1.0)
- splicing 1.0.1: fixed IndexError (lt.shape[:2] used as tile grid). Synthetic splicing result unchanged (12/0/12/0); baseline version set to 1.0.1.
- Results: bench/results_real/ (dev all 11 engines; held-out all but ELA). Summary: docs/ROUND1_REPORT_AR.md. Measured with a temporary pydantic stand-in.

## Pass 5: fusion engine
- New engine `fusion` 1.0.0 (snowfx/engines/fusion.py, snowfx/learned/): gradient boosting on 83 engine/residual features, CASIA 1.0 dev-trained; held-out: full 88.1% recall / 18.0% FPR, content 60.2% / 16.5%. Needs scikit-learn+joblib (added to requirements). 3 engine tests.
- Six weak classical engines now carry a MEASURED limitation line.

- External CocoGlide test of the frozen fusion models: AUC 0.52/0.51 (chance). See docs/ROUND1_REPORT_AR.md, bench/external_eval.py, bench/results_real/external_cocoglide.json.

## 2.0.1 (Phase 2: accurate ML disclosure), 2026-12-18
Documentation, report and metadata correction only. **No engine algorithm, model file, weight, threshold, stored result or existing API field was changed or removed.**
**Why:** the README, PDF scope notice, report heading, UI notice and Arabic strings said the engines use no AI/ML, but the `fusion` engine (added in Pass 5) is a trained machine-learning model.
**Changed**
* `snowfx/disclosure.py` (new): single source of truth for the ML disclosure texts (EN/AR), the fusion model card (hashes read from the shipped manifest) and the stored evaluation figures.
* PDF/JSON reports: scope notice rewritten (EN/AR); "Classical forensic analysis (no AI)" heading replaced; `fusion` moved out of the classical sections into its own "Machine-learning analysis (experimental)" section with a model card (algorithm, inputs, model SHA-256, heldout and CocoGlide figures, what is not established); each result is labelled classical / machine learning; JSON gains top-level `ml_disclosure`. The "AI" section now says it covers third-party pretrained detectors, none integrated.
* `/api/engines`: additive `kind` and `disclosure` fields. Correlation output: additive `kind` per engine, `ml` block, extra limitation (fusion is not independent of the engines it reads).
* `fusion` engine: limitation texts only (ML component, not independent, do-not-cite warning for the leaky dev CV file). Scoring code untouched.
* UI: notice text, AI-layers text, "Type" column in the engines table; Arabic translations for all new/changed strings.
* Docs: new `docs/FUSION.md` (model card and status), README/STATUS/KNOWN_LIMITATIONS/architecture/api/user_manual/AI_MODELS corrected; `docs/PHASE2_CHANGES.md`; `bench/results_real/README_fusion_cv_dev.md` flags the leaky file (the file itself is unchanged).
* Package version 2.0.1.
**Added** `tests/test_ml_disclosure.py` (9 tests).
**Not done in this phase (by design):** UI exposure of `fusion`, equalised cross-validation, >768 px support, Arabic coverage of other pages (later phases).
