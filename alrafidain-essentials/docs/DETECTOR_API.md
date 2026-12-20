# External AI-image detector adapter contract

Status: **structure only. No detector is integrated, downloaded, run or ranked.** RAIW (ViT-S/16 ONNX) and Community Forensics (ViT-S) are registered as candidates and report `not_verified`.

## Where files go
`<data dir>/detector_models/<detector_id>/` containing the weights, the config and `manifest.json` (template: `GET /api/detectors` → `manifest_template`; ids: `raiw_vits`, `commfor_vits`). Every file must match a publisher SHA-256 and be verified with `python -m snowfx.detectors.fileverify`. Required files per detector: `docs/PHASE4_MISSING_FILES_CHECKLIST.md`.

## States (never merged)
`not_verified` (default) → `runtime_unavailable` (files verified, runtime import fails) → `ready` (files verified + runtime imports + adapter validated + sealed benchmark passed per `docs/PHASE4_BENCHMARK_PLAN.md`). While `validated=False` in code, `ready` is unreachable.

## HTTP contract
* `GET /api/detectors` → list of `{id, name, state, required_files, reasons, validated, localization_verified}`.
* `POST /api/detectors/{id}/analyze` → currently always **409** with `{state: "not_verified", reasons: [...]}` and an audit entry `detector.refused`. No score, no label, no heat map is ever returned.

## Adapter interface (to be implemented only after verification)
Input: evidence id (original bytes, hash-checked). Output: `{detector, version, weights_sha256, config_sha256, state, score?, calibration?, localization?, limits[]}`. A detector result is stored and shown separately; it is never averaged into classical engines or Fusion, and a weak score is never a verdict.

## Compatibility rule
If the config version does not match the weights version (e.g. v11 config with v12 weights) the detector stays `not_verified`; do not "fix" it by editing the config.
