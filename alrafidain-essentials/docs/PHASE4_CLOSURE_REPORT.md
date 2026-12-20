# Phase 4 closure report — AI-image detector audit and benchmark specification

Date: 2026-12-19. Git tag `phase4-audit`. **Phase 4 is closed as an audit/specification phase. No detector has been selected, ranked, downloaded, executed or integrated.**

## 1. Outcome
* Candidates (user shortlist): RAIW ViT-S/16 ONNX (GitHub variant) and Community Forensics ViT-S/16 @384 (independent baseline). The RAIW Hugging Face CLIP-L variant is a separate, unevaluated candidate.
* **Neither candidate can be assessed today**: no weight file, licence text, upstream hash or evaluation data is in the session, and the sandbox cannot reach GitHub/Hugging Face. No accuracy, localization, heat-map or provider-attribution claim is made for either. **No detector is selected or ranked; no better/worse statement is made until both have been scored on the same sealed benchmark.**
* Key audit findings (details in `docs/PHASE4_AUDIT.md`): the RAIW GitHub README (ViT-S ONNX + gradient-boosting) and the Hugging Face cards of the same author (CLIP-L + MLP, pickle `.pt` files) describe different systems; the ONNX file is not named in the README; licences are README/metadata claims only; RAIW's metrics are self-reported with unpublished training data; third-party benchmarks show that detector accuracy drops sharply on recent commercial generators.

## 2. Deliverables (all in the repository, committed)
| File | Purpose |
|---|---|
| `docs/PHASE4_AUDIT.md` | Technical audit of RAIW and other detectors |
| `docs/PHASE4_BENCHMARK_PLAN.md` (v4) | Final benchmark specification and acceptance rules |
| `docs/PHASE4_FILE_STATUS.md` | File-by-file status |
| `docs/PHASE4_MISSING_FILES_CHECKLIST.md` | Explicit list of what is still missing |
| `tools/verify_detector_files.py` | Offline manifest/SHA-256 verifier (path-traversal, absolute-path, symlink, schema and hash-format hardening; never loads weights) |
| `detectors_candidates/*.template.json` | Manifest templates, deliberately incomplete |
| `tests/test_verify_detector_files.py` | 54 verifier security tests |

## 3. Final acceptance rule (v4; every value user-approved)
All computed on the sealed split, native originals, at the candidate's documented default threshold, with no re-tuning:
1. **Parent-level FPR**: one-sided exact 95 % Clopper–Pearson upper bound ≤ 2 %.
2. **Cluster-level FPR (cluster ids mandatory)**: same bound ≤ 2 % over independent real clusters; a cluster is a false positive if any native real parent in it is flagged AI. Cluster-bootstrap parent FPR is reported separately and is not an acceptance criterion. Missing/uncertain provenance stays `UNKNOWN`, is excluded from acceptance statistics and is never replaced by invented ids.
3. **Sample size**: ≥ 149 independent real clusters with 0 FP is the mathematical minimum; **target ≥ 300** (tolerates 1 FP cluster).
4. **Unseen generators**: ≥ 3 genuinely unseen generator families (released after the candidate's freeze, not in its sources, distinct families), ≥ 100 AI parents each; **pooled AUC lower 95 % bound ≥ 0.75**; per-generator AUC + interval reported for each; **≥ two-thirds** of generators have a per-generator lower bound > 0.5.
5. **Performance** on the 2-vCPU machine: ≤ 10 s per 12 MP image (P95, warm), ≤ 4 GB peak RSS; cold-load time, median latency and P95 latency reported separately.
6. Licence verified, every file hash equal to the upstream-published SHA-256, no pickle-format weights, offline execution verified.
Independence: derived variants stay with their parent and cluster and never count toward *n*; clustering rules are written to `bench/ai_detect/CLUSTER_RULES.md` and frozen/hashed **before** any split (plan §4.2a).

## 4. Test status (targeted results only)
* `tests/test_verify_detector_files.py`: **54 passed**.
* `tests/test_docs_consistency.py`: **2 passed**.
* These are **targeted test results, not a full-suite pass.** The full project suite was last run at the Phase 3 corrected package (153 passed on scikit-learn 1.9.1) and was **not re-run** for Phase 4 because no product code changed (`git diff phase3-complete..phase4-audit` for `snowfx/`, `models/`, `bench/`, `web/` is empty).

## 5. Project components
Unchanged: Fusion models, classical engines, existing benchmark results, UI, API. Nothing integrated.

## 6. Missing-files checklist (see `docs/PHASE4_MISSING_FILES_CHECKLIST.md`)
**RAIW:** pinned commit + repo ZIP; LICENSE (and base-model licence); `pyproject.toml`; `multi-provider-source-v11.npz`; **the actual ONNX file(s) (name, size, SHA-256, URL)**; upstream-published SHA-256 for each; written resolution of the README-vs-Hugging-Face mismatch; author statement of training freeze/sources.
**Community Forensics:** official `model.safetensors`, `config.json`, README; upstream SHA-256 from the official file pages; code ZIP at a pinned commit + LICENSE; ONNX route (own documented export, or a torch/timm/onnx environment; third-party conversions only if proven byte-identical/numerically equivalent).
**Data:** provenance-verified real photos with reliable cluster ids (≥ 149, target ≥ 300 independent clusters); ≥ 3 unseen generator families × ≥ 100 AI parents; other generators; AI-edited photos with edit masks; stress set; variant list linked by `parent_id`; frozen `CLUSTER_RULES.md`.
**Pending decision:** the concrete unseen-generator list.

## 7. Conditions for leaving this closure
Phase 5 (and any detector work) starts only after the candidate files, licences, upstream hashes and evaluation data above are supplied **and** verified with `tools/verify_detector_files.py` (exit 0), and the cluster rules are frozen. Nothing in this phase authorises downloading, executing or integrating unverified third-party model files.
