# Al-Rafidain Essentials (أساسيات الرافدين)

Local digital-image forensic workstation (v2.2.0): evidence store with hash verification and a
tamper-evident audit log, 13 classical engines (signal-processing/statistical, no trained parameters) plus **one experimental machine-learning engine, `fusion`** (gradient boosting trained on CASIA 1.0; see `docs/FUSION.md`), background analysis queue, Evidence Correlation map
(side-by-side, **no score, no verdict**), an optional and currently empty AI Forensics subsystem, Arabic/English UI and PDF reports,
and benchmark / robustness frameworks. Everything runs locally; nothing is uploaded.
**Read `docs/STATUS.md` and `docs/KNOWN_LIMITATIONS.md` first**: they list exactly what is implemented, tested and what is *not*
(notably: the ML `fusion` engine is experimental, validated on one old dataset only and at chance level on AI inpainting; no third-party pretrained AI detector is integrated; Windows is unverified).

## Install (tested path: local Python)
```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt        # pinned; Python 3.13 was used for all testing
python -m pytest -q                        # see docs/TEST_REPORT.md for the recorded run
python -m snowfx --data ./snowfx-data --port 8000
```
Open http://127.0.0.1:8000 → first visit asks you to create the administrator account.
Optional external tools (auto-detected, never required): `exiftool`, `binwalk`, `zsteg`, `foremost`.
Docker files are in `docker/` but were **not built or run**. Windows: see `docs/WINDOWS.md` (**unverified**; offline install steps included).

## Use
1. *Investigations* → create a case. 2. *Evidence* → drag-and-drop images (hashed SHA-256/512, stored read-only).
3. Analysis labs → select evidence (multi-select = batch), run, watch real progress, cancel if needed.
4. *Evidence Correlation* → map of what each engine flagged, overlaps, conflicts and engines that could not analyse (never a verdict). 5. *Report Generator* → PDF (English or Arabic)/JSON. 6. *Audit Log* → verify the hash chain.
Reports label the `fusion` engine as machine learning, in its own section with its validation figures and limits, never under the classical engines.
Interpretation rules: a finding is an **observation** with a measurement; interpretations are hedged and separate.
"No Anomaly Detected" never means "authentic". No authenticity score exists anywhere.

## Layout
`snowfx/core` engine contract + models · `snowfx/engines` detectors · `snowfx/evidence` store/audit/custody ·
`snowfx/jobs` queue · `snowfx/api` HTTP API · `snowfx/reports` PDF/JSON · `web/` UI (no build step) ·
`migrations/` SQL schema · `bench/` benchmark · `tests/` · `docs/` · `examples/`

## Language, theme, fonts
Settings → theme (dark / light / auto), accent colour (blue / green / purple / orange), language (English / العربية, RTL handled), font. Saved in the browser only.
Engine finding texts are English in both languages.

## Documentation map
`docs/FUSION.md` ML fusion model card · `docs/STATUS.md` status · `docs/AUDIT_PASS4.md` audit + capability de-duplication · `docs/ELA_STUDY.md` ELA before/after · `docs/ROBUSTNESS.md` ·
`docs/AI_MODELS.md` AI model evaluation/offline guide · `docs/WINDOWS.md` · `docs/security.md` · `docs/TEST_REPORT.md` · `docs/BENCHMARK_BEFORE_AFTER.md` ·
`docs/KNOWN_LIMITATIONS.md` · `docs/PHASE2_CHANGES.md` · `docs/REPRODUCE.md` · `CHANGELOG.md` · `REPORT_AR_PASS4.md` (Arabic summary).

## Al-Rafidain Essentials and quick start
The home page shows four lab cards. The **Image Lab** is the only one built; the Video, File and Website labs are "coming soon" API/UI placeholders (see `docs/AL_RAFIDAIN_ESSENTIALS.md`). Start with `INSTALL` then `START` (`.bat` on Windows, `.sh` on Linux) and open http://127.0.0.1:8000. Guides: `docs/INSTALL.md`, `docs/FEATURE_STATUS.md` (what is finished / placeholder / blocked), `docs/ISSUE_LOG.md`, `docs/MODELS_AND_LICENSES.md`, `docs/DEPLOYMENT.md`. No AI-image detector is integrated; video is not supported.
