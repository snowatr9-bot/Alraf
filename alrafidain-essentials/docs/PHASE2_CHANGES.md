# Phase 2 change list (baseline `baseline-v6-pass5` -> v2.0.1)
Scope: accurate disclosure of the ML `fusion` engine. No engine algorithm, model, weight, threshold, stored result or existing API field changed.

**Modified:** `CHANGELOG.md`, `README.md`, `docs/AI_MODELS.md`, `docs/KNOWN_LIMITATIONS.md`, `docs/STATUS.md`, `docs/TEST_REPORT.md`, `docs/api.md`, `docs/architecture.md`, `docs/user_manual.md`,
`snowfx/__init__.py` (version), `snowfx/ai/registry.py` (docstring), `snowfx/api/app.py` (policy text), `snowfx/correlation.py` (additive fields/text),
`snowfx/engines/fusion.py` (docstring + limitation texts only), `snowfx/jobs/queue.py` (additive `kind`/`disclosure`), `snowfx/reports/builder.py`, `web/js/i18n.js`, `web/js/modules.js`, `web/js/pages2.js`.
**New:** `snowfx/disclosure.py`, `docs/FUSION.md`, `docs/PHASE2_CHANGES.md`, `tests/test_ml_disclosure.py`, `bench/results_real/README_fusion_cv_dev.md`.
**Verified byte-identical to baseline:** `snowfx/learned/models/*` (both model files and manifest), `bench/results_real/*` (all stored results), `bench/results/*`.
