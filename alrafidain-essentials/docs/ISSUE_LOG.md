# Unified issue log (final directive, v2.2.0)

Severity: S1 blocks use or hides a failure · S2 wrong/misleading behaviour · S3 gap or hygiene · S4 cosmetic. Status: FIXED, OPEN (known), BLOCKED (needs external input).

| # | Sev | Found in | Issue | Status | How / where |
|---|---|---|---|---|---|
| 1 | S2 | Port check (new `ops.py`) | `SO_REUSEADDR=0` gave a false "port in use" right after a server stopped (TIME_WAIT) on Linux. | FIXED | `snowfx/ops.py` `port_in_use`; `tests/test_ops.py`, `tests/test_restart.py`. |
| 2 | S2 | Phase 4 verifier | `HEX64` regex used `$`, which accepted a trailing newline. | FIXED | `fullmatch` in `snowfx/detectors/fileverify.py`; `tests/test_verify_detector_files.py`. |
| 3 | S3 | API | No dedicated health endpoint (only `/api/status`). | FIXED | `GET /api/health` (200/503). |
| 4 | S3 | Operations | No unified install/start/stop/health/diagnostics/test scripts; start failures gave no reason. | FIXED | `INSTALL/START/STOP/HEALTH/DIAGNOSTICS/TEST` (.bat and .sh), `python -m snowfx doctor|start|stop|health|diagnostics|selftest`. |
| 5 | S2 | Steganography engine | On images smaller than 8×8 the weighted-stego estimator divided by zero (RuntimeWarning) and the engine failed with a reshape error. | FIXED | Pixel LSB tests are skipped with an explicit INCONCLUSIVE finding ("image too small"); `tests/test_engine_failures.py`. |
| 6 | S3 | Detectors | No place or contract for RAIW / Community Forensics. They are NOT integrated. | FIXED (as structure only) | `snowfx/detectors/`, `/api/detectors`, always 409 `not_verified`; `docs/DETECTOR_API.md`. |
| 7 | S3 | Feature honesty | No single list of what is implemented/tested/placeholder/blocked. | FIXED | `snowfx/feature_status.py`, `/api/features`, `docs/FEATURE_STATUS.md` (sync-tested). |
| 8 | S1 | Product | **No video support exists** (and no file or website analysis). Video upload is refused with HTTP 415. | OPEN | Recorded as PLACEHOLDER; Al-Rafidain Essentials Video/File/Website labs are "coming soon" contracts. |
| 9 | S2 | Environment | `requirements.txt` pins Pillow 12.3.0 but the test machine has 13.0.0.post1, so every test ran on the newer Pillow. No network to install the pin. | OPEN | Doctor warns. Re-run the suite with the pinned version on a networked machine. |
| 10 | S2 | Platform | Windows `.bat` scripts and Docker image were never executed. | OPEN | Marked IMPLEMENTED (not TESTED). `docs/WINDOWS.md`. |
| 11 | S1 | Detectors | RAIW and Community Forensics weights/config/code not available or verified (user-reported v11 config vs v12 weights mismatch is unresolved). | BLOCKED | `docs/PHASE4_MISSING_FILES_CHECKLIST.md`. |
| 12 | S3 | Lint | About 40 ruff findings (unused imports/variables) from earlier phases, none functional. | OPEN | Not bulk-edited to avoid regressions in a release pass. |
| 13 | S3 | Feature code | A file handle opened without `with` in a JPEG helper (`q90.jpg` case). | OPEN | No functional impact observed; to clean in a later pass. |
| 14 | S3 | Fusion | Validated on one old dataset only; chance level on CocoGlide; refuses >768 px and scikit-learn ≠ 1.9.1. | OPEN | Disclosed everywhere; not an AI-image detector. |
| 15 | S3 | UI | Arabic text is machine-assisted, not human-reviewed; engine finding texts stay English. | OPEN | `docs/KNOWN_LIMITATIONS.md`. |
| 16 | S2 | Tags | Earlier in Phase 4 I force-moved git tags `phase4-audit` (3×) and `phase3-complete` (1×). | DISCLOSED | `docs/PHASE4_ADDENDUM_1.md`; the tags are now frozen, and this release uses a new tag. |
| 17 | S3 | Feature request | Photo facts (device, capture time, GPS, hidden-data indicators) were scattered across two engines. | FIXED | New read-only card (`snowfx/photofacts.py`); engines NOT duplicated. |
