# Known limitations and unimplemented items (v2.2.0)

**ML Fusion engine (`fusion`), experimental** (details and numbers: `docs/FUSION.md`)
* It is a trained machine-learning model, not a rule-based engine. Validated on CASIA 1.0 only (heldout n=586: full AUC 0.919, content 0.767; false-positive rate 16–18%).
* External test on CocoGlide AI inpainting: AUC 0.52, i.e. chance level. It does not detect AI-edited images.
* Image-level score only, no localisation; score is not a calibrated probability; not independent of the classical engines (its inputs are their measurements).
* Images larger than 768 px are reported Inconclusive. Phone photographs, social-media re-saves, screenshots and documents are untested.
* `bench/results_real/fusion_cv_dev.json` (AUC 0.965) is leaky and must not be cited. A leakage-free development cross-validation on the equalised features is **not yet done**.
* Exposed in the UI since Phase 3 (Manipulation lab, Comprehensive wizard) with an experimental machine-learning label; it still refuses images > 768 px and requires scikit-learn 1.9.1.

# Pass 4 items

**Not implemented (and why)**
* Third-party pretrained AI detectors: TruFor, MVSS-Net, CAT-Net, PSCC-Net are catalogued but **none is integrated** (no PyTorch/network in the build environment; licences restrictive/unclear; see `docs/AI_MODELS.md`).
* A. Physical scene consistency; C. synthetic-image forensics; D. camera-model attribution; E. document/text authenticity engine: not built (no validated method + labelled data available; reasons in `docs/AUDIT_PASS4.md`).
* B. Inpainting: no dedicated engine; only a measurement of existing engines on OpenCV Telea/NS. **Content-aware fill and generative removal untested.**
* Datasets CASIA v2, Columbia, CoMoFoD, RAISE, Dresden, BOSSbase: not available, not tested. No cross-dataset generalisation result exists.
* UI pages from the brief not present as pages: Physical Scene, Inpainting, Synthetic Image, Camera Model Attribution, Document/Text, Robustness Testing (CLI only), Blind Testing (CLI only), user/permission management beyond create-user. Existing: Dashboard, Cases/Evidence, Manipulation Lab (classical), Evidence Correlation, AI Forensics, Reports, Audit, Settings.
* All UI chrome is translated to Arabic (Phase 3, machine-assisted, unreviewed); **engine finding texts and server error messages are English**.

**Implemented but limited**
* ELA v2: high precision, low recall on real photographs (37.5%, n=16 positives); thresholds tuned on synthetic data only; JPEG only; assumes 8x8 grid alignment (crop/resize/re-photograph break it).
* Robustness framework: transformations are simulations (screenshot is a rescale; real re-photography untested); sample sizes are small (6 per class per engine); CFA/PRNU specifics limited.
* Evidence Correlation: cue-family table is engineering judgement, not measured statistical dependence; spatial overlap is not proof.
* Arabic PDF: own shaping/bidi implementation, verified visually on one document and by unit tests; no Arabic diacritic positioning beyond the font's own marks; not tested in other PDF viewers; right-to-left table column order is not mirrored.
* Batch ≥ 30 images: bounded queue, persistence and cancellation exist from Pass 1 and have tests with small batches; a 30-image batch and peak memory per engine were **not** measured in Pass 4.
* Windows: **unverified** (procedure in `docs/WINDOWS.md`). GPU: irrelevant until an AI model is integrated. Docker: not built or run.

**Security caveats:** application-level tamper evidence only; no TLS, CVE scan, penetration test or report signing.

## Pass 5
- No real-data measurement exists for any engine in this pass; no AI model ran. The harness has not been run on the actual dataset files.

## Pass 5: first real-data run (CASIA 1.0)
- splicing 1.0.1: fixed IndexError (lt.shape[:2] used as tile grid). Synthetic splicing result unchanged (12/0/12/0); baseline version set to 1.0.1.
- Results: bench/results_real/ (dev all 11 engines; held-out all but ELA). Summary: docs/ROUND1_REPORT_AR.md. Measured with a temporary pydantic stand-in.

## Pass 5: fusion engine
- New engine `fusion` 1.0.0 (snowfx/engines/fusion.py, snowfx/learned/): gradient boosting on 83 engine/residual features, CASIA 1.0 dev-trained; held-out: full 88.1% recall / 18.0% FPR, content 60.2% / 16.5%. Needs scikit-learn+joblib (added to requirements). 3 engine tests.
- Six weak classical engines now carry a MEASURED limitation line.

- External CocoGlide test of the frozen fusion models: AUC 0.52/0.51 (chance). See docs/ROUND1_REPORT_AR.md, bench/external_eval.py, bench/results_real/external_cocoglide.json.

## Added in Phase 3
* Engine finding texts and server error messages are English only; Arabic UI text is machine-assisted and not human-reviewed.
* AI Image Detection, Provenance/C2PA and AI Assistant are not available in this version.
* Unclosed `q90.jpg` file handle (ResourceWarning) exists in feature-extraction code (pre-existing).
