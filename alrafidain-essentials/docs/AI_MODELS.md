# RAFIDAIN AI FORENSICS: model evaluation and offline installation guide

> Scope: this file is about **third-party pretrained AI detectors** (TruFor, MVSS-Net, CAT-Net, PSCC-Net). The project's own ML `fusion` engine is a different thing and is documented in `docs/FUSION.md`.

**Result of the Pass 4 evaluation: no AI model is integrated.** All four candidates were researched; none could be integrated *and validated by real inference* in the
build environment, so none is shipped, none is claimed to work, and the UI/API report every model as `not_integrated` with its exact blockers
(`GET /api/ai/models`, page "AI Forensics"; source of truth: `snowfx/ai/registry.py`). The application is fully functional without them.

## What exists
* `snowfx/ai/` is an isolated package. It is **not** imported by the classical engine registry (tested), so AI failure/absence cannot affect classical analysis, and AI output has no code path into classical results.
* Per-model enable/disable switches (admin only, persisted in `ai_config.json`, audited as `ai.model_switch`).
* An availability state machine: `not_integrated`, `disabled`, `runtime_unavailable`, `weights_unavailable`, `ready`. A model is `ready` only if an adapter exists, its runtime imports, and every weight file matches a **known** SHA-256 (an unknown hash is never "ready"). Tested with a test-only spec; this tests the state machine, not a model.
* The Evidence Correlation output has a separate empty `ai.layers` section so AI heat maps can never be mixed into classical clusters.
* **Not built (deliberately):** adapters/inference runners. Writing code to run models I could not execute would be an unverifiable claim.

## Evidence gathered (checked 2026-12-16; read via GitHub pages / project pages)
Caveat: `raw.githubusercontent.com` was not reachable from the research tool, so licence texts and READMEs were read through page summaries, not as raw files. Licence wording below is therefore **"unverified-text"**: re-read the live LICENSE files before any real use.

| | TruFor | MVSS-Net / ++ | CAT-Net | PSCC-Net |
|---|---|---|---|---|
| Paper | Guillaro et al., CVPR 2023 | Chen/Dong et al., ICCV 2021 (++ TPAMI 2022) | Kwon et al., IJCV 2022 | Liu et al., TCSVT 2022 |
| Repo | grip-unina/TruFor | dong03/MVSS-Net | mjkwon2021/CAT-Net | proteus1991/PSCC-Net |
| Code licence (as reported) | "informational and nonprofit purposes only" (GRIP-UNINA) | **none found** | README reportedly Apache-2.0 code / CC-BY-4.0 weights; older snapshot says research-only; inconsistent | MIT |
| Weights | linked from repo, checksum not seen | Baidu/Google Drive, no checksum/licence | Google Drive/Baidu (~916 MB v2), no checksum | said to be in repo `checkpoint/`, no checksum |
| Redistribute in ZIP? | not permitted/unclear: **no** | unclear: **no** | unclear: **no** | not stated separately: **no** |
| Runtime | PyTorch (version not verified); SegFormer-B2 + Noiseprint++ | Py3.6, CUDA 10.1, apex | Py3.6, PyTorch 1.1.0, CUDA 10.0 | PyTorch; `test.py` hard-codes `cuda:0` |
| CPU inference | not verified (a third-party wrapper defaults to CPU) | not stated | not stated | **no** in reference script |
| Output | localisation map + integrity score + reliability map | prediction map | heat map | mask + console label (no score) |
| Maintenance | 112 commits, training code 2025-03 | 18 commits, ~2023-04 | 32 commits | 9 commits, ~2023-04 |
| Exact commit / weight hash recorded | **no** (not obtainable here) | no | no | no |

## Why nothing was integrated (blockers common to all)
1. The build environment had **no PyTorch and no package network access**, so no inference could be executed. Claiming a model works without running it is prohibited by the project rules.
2. Licences/redistribution are restrictive or undefined for three of four (TruFor non-profit; MVSS-Net none; CAT-Net inconsistent). No weights are shipped.
3. Three of four target Python 3.6-era stacks (or CUDA-only code) incompatible with the Python 3.13 Windows target; porting would need its own validation.
4. Benchmarking "each against the others" for complementary value requires running them on a common licensed dataset (none was available either).

## If you want to integrate a model yourself (offline procedure)
1. Read the live LICENSE and weight terms; confirm your use (casework/commercial) is allowed. Do not redistribute weights unless the licence says so.
2. On an internet-connected machine, create a separate Python environment for the model (do not mix it with the app's), install the official requirements and download the official weights.
3. Compute `sha256sum` of every weight file and record repo commit, weight hashes and package versions in your own manifest. Copy the environment + weights to the offline machine.
4. Put weights in `<data dir>/ai_models/<model id>/` and register the file names **with their SHA-256** in `ModelSpec.weight_files`. Write an adapter that runs the model in a **subprocess** (isolation, timeout, no network), feeding the original evidence through the model's own documented preprocessing (never an ELA map), and returns its raw outputs un-calibrated.
5. Validate on a labelled set (positives, benign edits, clean images), record TP/FP/TN/FN, runtime and memory, and only then set `ModelSpec.adapter`. Until then the state stays `not_integrated`.
6. Rules that still apply: no averaging of incompatible scores; correlated models are not independent votes; show model disagreement; model scores are not probabilities unless calibration is validated.
