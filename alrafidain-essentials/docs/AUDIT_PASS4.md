# Pass 4 audit: PASS 3 inventory, documentation-vs-code differences, capability de-duplication

Audited tree: `snow-forensics-x-pass3.zip` as received, then executed (not only read). Environment: Linux, Python 3.13, 2 CPUs, real numpy/scipy/OpenCV/Pillow/Starlette/pytest.

## 1. Baseline before any change (Phase 2)
* `python -m pytest -q`: **97 passed, 1 failed** (first run of the suite against *real* Starlette/pytest; Pass 2/3 had only run it with stand-ins). The failure was a test-helper bug in
  `tests/hardening/check_api.py` (`FileResponse` has no `.content`): fixed in the test; no application defect.
* ELA benchmark reproduced exactly (TP=9 FP=10 TN=2 FN=3, FPR 83.3%, precision 0.474).

## 2. Engine inventory (actual code, after Pass 4)
| Engine | Version | Parameters | Input requirement |
|---|---|---|---|
| `cfa` | 1.0.0 | 4 | Decodable image >= 128x128; meaningful only for unresized, lightly compressed camera outpu |
| `compare` | 1.0.0 | 4 | params |
| `copy_move` | 1.0.0 | 13 | Decodable raster image at least 96x96 |
| `double_jpeg` | 1.0.0 | 4 | Baseline/extended-sequential Huffman JPEG |
| `ela` | 2.0.0 | 13 | JPEG image (decodable raster) |
| `file_structure` | 1.0.0 | 0 | Any file |
| `metadata` | 1.0.0 | 2 | Any image file; richest for JPEG/TIFF/PNG/WebP with EXIF/XMP/IPTC |
| `noise_residual` | 1.0.0 | 3 | Decodable raster image at least 128x128 |
| `pixel_stats` | 1.0.0 | 4 | Decodable raster image at least 128x128 |
| `prnu` | 1.0.0 | 3 | Test image plus (for any camera comparison) >= min_references reference images of identica |
| `resampling` | 1.0.0 | 3 | Decodable raster image at least 128x128 |
| `splicing` | 1.0.0 | 3 | Decodable raster image at least 128x128 |
| `steganography` | 1.0.0 | 4 | Any image |

Only `ela` changed in Pass 4 (v1.0.0 → 2.0.0). All 13 remain registered and are exercised by the test suite and by `/api/diagnostics/selftest`. Every engine result records engine/version, parameters, evidence SHA-256, timestamps and limitations (`EngineResult`).

## 3. API, UI, evidence, jobs, reports (as found)
* API (Starlette): 31 routes after Pass 4 (Pass 3: 28): auth, users, investigations + members, evidence (upload/verify/custody/preview), engines, jobs (submit/cancel, persisted in SQLite), analyses + artifacts, reports/exports, audit (+verify), diagnostics.
* Evidence: SHA-256 + SHA-512, write-once originals, per-investigation ACL, custody events, hash-chained audit with DB triggers, re-verification before analysis/preview/download/report.
* UI: vanilla JS, 15 pages in Pass 3; Pass 4 adds Evidence Correlation, AI Forensics, language/theme/font settings.
* Reports: JSON + PDF.

## 4. Documentation vs code: differences found
| Claim in Pass 3 docs | Reality |
|---|---|
| "All tests passed" (STATUS, Pass 3) | Passed only against sandbox stand-ins; first real run had 1 failure (test helper) |
| "No AI/ML is used anywhere" in PDF scope notice and dashboard banner | True for classical engines; wording would have been wrong once an AI subsystem exists. Reworded in UI and PDF |
| "Jobs are in-memory" (STATUS table) | Superseded by Pass 1 (persisted); the table was stale |
| "ELA: visual aid only" but engine produced Anomaly verdicts | v1 issued verdicts from a degenerate statistic; fixed in v2 |
| PDF "Arabic supported" (REPORT_AR) | Helvetica has no Arabic glyphs; Arabic text was not renderable. Fixed (see CHANGELOG) |
| `tests/hardening/check_api.py` docstring: stand-ins | Updated; real Starlette now |
| README/STATUS version "1.0.0" | Package now declares `__version__ = 2.0.0` |

## 5. Capability de-duplication for Section 5 of the brief (decisions)
| Requested capability | Already in PASS 3? | Decision | Reason |
|---|---|---|---|
| A. Physical scene consistency | Only a Lab-colour continuity cue inside `splicing`; no lighting-direction/shadow/reflection analysis | **Not implemented** | Needs validated methods (occluding-contour normals, shadow segmentation) and labelled composites; a heuristic here would give unvalidated claims, which the brief forbids. Future work |
| B. Inpainting / object removal | Partially covered by `noise_residual`, `pixel_stats`, `splicing`, `copy_move` (not designed for it) | **No new engine; measured overlap instead** (table below) | Existing engines already respond partly; a duplicate would have to beat them measurably and content-aware / generative removal could not be generated here |
| C. Synthetic-image forensics | No | **Not implemented** | Needs trained detectors and multi-generator datasets (none available; no network). Frequency heuristics without cross-generator validation would mislead |
| D. Camera model attribution | `prnu` (individual sensor, explicitly refuses model classification), `cfa` (demosaicing consistency) | **Not implemented** | Needs a labelled multi-camera reference set (e.g. Dresden); none available. Distinct from PRNU, but unverifiable here |
| E. Text/document image authenticity | No dedicated engine; region noise/ELA/splicing apply generically | **Not implemented** | No labelled tampered-document data for validation (OCR itself is available in the sandbox but not in the Windows deliverable). Not duplicated, just not done |
| F. Adversarial robustness testing | No | **Implemented** (`snowfx/robustness`, `bench/run_robustness.py`) | See docs/ROBUSTNESS.md |

### Capability B measurement: do existing engines detect classical inpainting?
`bench/inpaint_eval.py`: OpenCV Telea and Navier-Stokes removal of one 40-72 px object-shaped area on 18 scenes (10 synthetic + real photographs); 18 clean controls per format; 36 inpainted per format. **Content-aware fill and generative removal were NOT tested** (tools unavailable); nothing is claimed about them.

| Engine | Format | Recall (inpainted flagged) 95% CI | Localised on the removed area | FPR on clean images 95% CI |
|---|---|---|---|---|
| ela | JPG | 2/36 = 0.06 (0.015, 0.181) | 0/36 | 1/18 = 0.06 (0.01, 0.258) |
| noise_residual | PNG | 25/36 = 0.69 (0.531, 0.82) | 20/36 | 3/18 = 0.17 (0.058, 0.392) |
| noise_residual | JPG | 10/36 = 0.28 (0.158, 0.44) | 4/36 | 3/18 = 0.17 (0.058, 0.392) |
| pixel_stats | PNG | 19/36 = 0.53 (0.37, 0.68) | 9/36 | 6/18 = 0.33 (0.163, 0.563) |
| pixel_stats | JPG | 19/36 = 0.53 (0.37, 0.68) | 9/36 | 6/18 = 0.33 (0.163, 0.563) |
| splicing | PNG | 14/36 = 0.39 (0.248, 0.551) | 6/36 | 5/18 = 0.28 (0.125, 0.509) |
| splicing | JPG | 12/36 = 0.33 (0.202, 0.497) | 2/36 | 5/18 = 0.28 (0.125, 0.509) |
| copy_move | PNG | 6/36 = 0.17 (0.079, 0.319) | 0/36 | 3/18 = 0.17 (0.058, 0.392) |
| copy_move | JPG | 4/36 = 0.11 (0.044, 0.253) | 0/36 | 2/18 = 0.11 (0.031, 0.328) |
| resampling | PNG | 0/36 = 0.00 (0, 0.096) | 0/36 | 0/18 = 0.00 (0, 0.176) |
| resampling | JPG | 0/36 = 0.00 (0, 0.096) | 0/36 | 0/18 = 0.00 (0, 0.176) |
| cfa | PNG | 0/36 = 0.00 (0, 0.096) | 0/36 | 0/18 = 0.00 (0, 0.176) |
| cfa | JPG | 0/36 = 0.00 (0, 0.096) | 0/36 | 0/18 = 0.00 (0, 0.176) |
| double_jpeg | JPG | 0/36 = 0.00 (0, 0.096) | 0/36 | 0/18 = 0.00 (0, 0.176) |

Reading: `noise_residual` and `pixel_stats` respond to flat, smooth fills, but with substantial false-positive rates on this small control set, partial localisation, and much weaker results after JPEG q90. Resampling, CFA, double-JPEG and ELA see nothing, as expected (removal leaves no such trace). Samples are small; intervals are wide. A removal that matches local noise/texture statistics leaves no dependable trace for these engines.

## 6. Tests that exercise real implementations
Pass 4 suite: no mocks of engines; API tests use a real ASGI client and real Starlette; reports build real PDFs; browser smoke test drives real Chromium. The only test-only fabricated object is the `ModelSpec` used to test the AI availability state machine (labelled as such).

## 7. Missing / incomplete / misleading items that remain
See `docs/KNOWN_LIMITATIONS.md`.
