# Architecture
```
 Browser (web/, ES modules) ──HTTP/JSON, Bearer token──► Starlette app (snowfx/api/app.py)
                                                          │  roles: viewer < analyst < admin
                              JobManager (thread pool, progress, cancel, batch)  snowfx/jobs/queue.py
                                                          │ verifies evidence SHA-256 BEFORE every run
                         Engine registry (snowfx/core/engine.py)  ──► engines/*.py (independent modules)
                                                          │
                         Store (snowfx/evidence/store.py): SQLite + write-once evidence files
                           tables: users, sessions, investigations, evidence, custody_events, analyses,
                                   exports, audit_log   (migrations/001_initial.sql)
```
**Engine contract** (`BaseEngine`): `name`, `version`, `default_params`, `input_requirements`, `limitations`;
`execute(ctx)` returns an `AnalysisResult` with exec status, processing time, peak RSS, raw measurements,
findings, artifacts (PNG + legend + scale + parameters + sha256), parameters, evidence hash, and an output hash.
**Finding**: id, status (Anomaly Detected / No Anomaly Detected / Inconclusive / Analysis Failed / Unsupported Input),
observation, interpretation (separate, hedged), measurements, regions, methodology, limitations, reproducibility block.
**Integrity**: originals are copied once, chmod read-only, identified by EV-number + hashes; DB triggers refuse
UPDATE/DELETE on evidence, custody and audit rows; audit rows are hash-chained (each entry hashes the previous);
every analysis stores the evidence hash it ran on and the output hash.
**Deviations from the suggested stack** (build environment had no network): Starlette instead of FastAPI/Pydantic-routes,
SQLite instead of PostgreSQL/SQLAlchemy, thread pool instead of Redis workers, vanilla ES-module UI instead of React/TypeScript.
Migrations are plain versioned SQL applied by the store.

## ML component (Pass 5, disclosed in Phase 2)
`snowfx/engines/fusion.py` + `snowfx/learned/` is the only machine-learning engine (gradient boosting, hash-verified pickles). It consumes measurements of the classical engines.
`snowfx/disclosure.py` is the single source of truth for how it is described: report scope notice and ML section (PDF/JSON), `/api/engines` (`kind`, `disclosure`),
the correlation `ml` block, and UI strings. `tests/test_ml_disclosure.py` checks these against the stored evaluation files and the model-file hashes.
Third-party pretrained detectors (`snowfx/ai/`) are a separate category; none is integrated.

## Pass 4 additions
```
snowfx/engines/ela.py        ELA v2: visualisation + JPEG-ghost classification (verdict never from the map)
snowfx/correlation.py        Evidence Correlation: overlaps, cue families, conflicts, stale/failed engines; no score, no verdict
snowfx/ai/registry.py        RAFIDAIN AI FORENSICS catalogue + availability state machine (isolated; not imported by the engine registry)
snowfx/robustness/           transform library + runner (originals read-only, workspace-separated, manifest of every derived file)
snowfx/reports/arabic.py     Arabic joining + bidi reordering (tables derived from Unicode data); fonts in snowfx/reports/fonts/
web/js/i18n.js, pages2.js    language/theme/font preferences; correlation map and AI pages
bench/ela_study.py, inpaint_eval.py, run_robustness.py, legacy/ela_v1.py   studies; v1 kept for before/after
```
Isolation rule (third-party AI detectors): `snowfx.ai` is imported only by the API status endpoints. Classical engines, the job queue and the correlation module have no dependency on it; `correlate()` outputs AI data only in a separate, currently empty, `ai` section.
Technology unchanged: Starlette, SQLite, vanilla JavaScript. One addition: bundled DejaVu Sans fonts (free licence, `LICENSE-DejaVu.txt`) because ReportLab's built-in fonts have no Arabic glyphs.
