# Phase 4 — file-by-file status (what exists, what is still missing)

Legend: **MISSING** = not in the session, must be supplied. **CLAIMED** = a web page says it, nothing verified locally. **READ** = page text read (secondary read, not a local file). Nothing below has a verified local file or a locally computed hash: no candidate file is in this session.

## A. RAIW ViT-S/16 ONNX (GitHub variant)
| # | Required item | Status | What is known / what is needed |
|---|---|---|---|
| A1 | Pinned commit SHA + repo ZIP (`raiw_source_classify/`, `infer.py`, `config.json`, `metrics.json`) | **MISSING** | Repo URL `https://github.com/wiltodelta/raiw-source-classify` READ (19 commits, 0 releases visible). Commit SHA unknown. |
| A2 | `LICENSE` text | **MISSING** | Apache-2.0 CLAIMED in README; text not read. |
| A3 | `pyproject.toml` (dependency versions) | **MISSING** | README: standalone needs NumPy + onnxruntime CPU; versions unknown. |
| A4 | `multi-provider-source-v11.npz` | **MISSING** | README CLAIMS 61.38 MB, SHA-256 `ff53f60e648ec7501a53f32c4332ac8c1a4d4d2a55fa30fc9be6a9f4d4a31a8b`, `allow_pickle=False`. No direct URL; GitHub Releases empty; HF repos named by README not reachable. Upstream-page hash must be re-confirmed by the user. |
| A5 | **The actual ONNX file(s)** (dual-branch ViT-S/16 @384, 68-d output) | **MISSING, not even named** | README does not name the file or say whether it is inside the npz, in the pip wheel, or fetched from `OwensLab/commfor-model-384`. Must be identified (name, size, SHA-256, URL). |
| A6 | Upstream-published SHA-256 for A4/A5 with source URL | **MISSING** | Only the A4 README hash exists. |
| A7 | Resolution of README (ViT-S ONNX + HistGB, 10 providers) vs HF cards (CLIP-L + MLP, 5 provider heads) | **OPEN** | Different systems; the GitHub variant is the one under evaluation; the HF CLIP-L variant stays a separate, unevaluated candidate. |
| A8 | Offline execution evidence | **NOT POSSIBLE YET** | Needs A1–A6. |

## B. Community Forensics ViT-S/16 @384 (independent baseline)
| # | Required item | Status | What is known / what is needed |
|---|---|---|---|
| B1 | Official `model.safetensors` from `OwensLab/commfor-model-384` | **MISSING** | Repo READ (license metadata `mit`). File size and SHA-256 not obtained. (Third-party `ethix/comm-forensics` shows 347 MB / `ebbca308…f12429`: **not official, not usable**.) |
| B2 | Official `config.json` | **READ** (116 bytes: `input_size 384`, `model_size small`, `patch_size 16`, `freeze_backbone false`, `device cuda`); local file **MISSING**. |
| B3 | Official README / model card file | **MISSING** (page READ: no architecture, preprocessing or limitations stated). |
| B4 | Upstream SHA-256 of B1–B3 from the official file pages | **MISSING** |
| B5 | Code ZIP of `github.com/JeongsooP/Community-Forensics` at a pinned commit + its `LICENSE` | **MISSING** | Page fetch was refused; architecture/preprocessing/licence of the code unverified. |
| B6 | Paper details (architecture, preprocessing, decision threshold) | **CLAIMED** | arXiv 2411.04125 / CVPR 2025; threshold semantics not read. |
| B7 | ONNX route | **MISSING** | Only third-party conversions exist (`onnx-community/…`, `buildborderless` lineage); ineligible unless byte-identical or numerically proven equivalent (plan §5). Needs either the user's own documented export or a torch/timm/onnx environment. |
| B8 | Offline execution evidence | **NOT POSSIBLE YET** | Needs B1–B5. |

## C. Environment and data
| # | Item | Status |
|---|---|---|
| C1 | `onnxruntime` 1.29.0, NumPy 2.5.3, SciPy 1.18.1, OpenCV 5.0.0, scikit-learn 1.9.1 | **PRESENT** |
| C2 | `torch`, `torchvision`, `timm`, `onnx`, `transformers` | **MISSING** (needed only for verified architecture inspection/export of Community Forensics) |
| C3 | Provenance-verified real photographs: sealed split needs **≥ 149 independent real clusters (≥ 300 recommended) and the parents in them** (hard minimum for the ≤ 2 % rules; clusters are the binding unit); ≥ 1,000 parents targeted | **MISSING** |
| C4 | AI images: **≥ 3 genuinely unseen generators (distinct model families, release after the candidate's freeze, not in its sources), ≥ 100 AI parents each**, plus other generators, AI-edited photos with edit masks, stress set (plan §4.1) | **MISSING** |
| C5 | **Mandatory** reliable cluster ids (camera body + session/scene/photographer for real; prompt/seed family for AI); unknown stays `UNKNOWN`; frozen `CLUSTER_RULES.md` | **MISSING** |
| C6 | Pre-registered values | **ALL APPROVED**: pooled AUC lower bound ≥ 0.75; ≥ 3 unseen generator families; ≥ 100 AI parents each; ≥ two-thirds with per-generator lower bound > 0.5; parent- and cluster-level FPR bounds ≤ 2 %; ≥ 149 (target ≥ 300) real clusters; ≤ 10 s per 12 MP image, ≤ 4 GB RSS on 2 vCPU. **Still pending:** the concrete unseen-generator list |

## D. Tooling delivered (this repository)
| File | Status |
|---|---|
| `tools/verify_detector_files.py` | Done, hardened; 54 security tests pass (targeted tests only, not a full-suite result) |
| `detectors_candidates/raiw_vits_manifest.template.json`, `commfor_manifest.template.json` | Valid, deliberately incomplete (unknowns are `null`/`UNKNOWN_*`); verifier reports them as not verifiable until files exist |
| `docs/PHASE4_AUDIT.md`, `docs/PHASE4_BENCHMARK_PLAN.md` (v4), this file | Done |
| Benchmark runner `bench/ai_detect/` | **Not written** (requires candidate files and data to be testable; writing untested scoring code first would be premature) |
