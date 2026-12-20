# Phase 4 — Access report, candidate comparison, files required, reproducible benchmark plan

Status: **BLOCKED on file access. Nothing downloaded, run or integrated.** Shortlist (user-approved): RAIW ViT-S/16 ONNX (GitHub variant) and Community Forensics ViT-S/16 @384 as independent baseline. The RAIW Hugging Face CLIP-L variant is a separate candidate, not evaluated.

## 1. What I could and could not obtain

| Required item | Result |
|---|---|
| RAIW repo URL | `https://github.com/wiltodelta/raiw-source-classify` (README read; page capture dated 2026-12-14; Releases section empty, no tags visible, latest commit date not shown). |
| RAIW weight URL | **Not obtained.** README names `multi-provider-source-v11.npz` (61.38 MB, README-claimed SHA-256 `ff53f60e648ec7501a53f32c4332ac8c1a4d4d2a55fa30fc9be6a9f4d4a31a8b`) on HF `wiltodelta/raiw-source-classify` and GitHub Releases, but no direct URL; the HF repo is not reachable/findable, the GitHub Releases listing is empty. The **ONNX file of the dual-branch ViT-S/16** is not named anywhere I could read, so it is unknown whether it is inside the npz, fetched separately from `OwensLab/commfor-model-384`, or in the pip package. |
| RAIW licence | README says Apache-2.0; LICENSE text **not read**. Unverified. |
| RAIW dependencies | README: `raiw-source-classify` standalone needs NumPy + onnxruntime (CPU), no PyTorch; `pyproject.toml` **not read**, versions unknown. |
| Community Forensics official repo | HF `OwensLab/commfor-model-384` (license metadata `mit`; `config.json` read: `input_size 384`, `model_size small`, `patch_size 16`, `freeze_backbone false`, `device cuda`, pushed with `PytorchModelHubMixin`) and code repo `github.com/JeongsooP/Community-Forensics` (**fetch refused**, not read). Paper: arXiv 2411.04125 (CVPR 2025). |
| Community Forensics weight file + SHA-256 | **Not obtained for the official repo.** A search result for the third-party repo `ethix/comm-forensics` showed a 347 MB `model.safetensors` with SHA-256 `ebbca308…f12429`, but that repo is **not** official, its relationship to OwensLab is not stated, and its size does not match a ViT-S (≈87 MB for the AI-Without-Borders ViT-S file). **It must not be used** until proven byte-identical to the official file. |
| Third-party ONNX conversion | `onnx-community/CommunityForensics-DeepfakeDet-ViT-ONNX` (MIT, auto-converted by a Space from `buildborderless/CommunityForensics-DeepfakeDet-ViT`; its own metrics are labelled "unverified"). Conversion provenance is therefore weak; the official PyTorch→ONNX route (or our own verified export, if torch is provided) is preferable. |
| CPU/RAM measurements | **Not possible without the files.** Machine only: 2 vCPU, 7 GB RAM, Python 3.13, onnxruntime 1.29.0, NumPy 2.5.3, SciPy 1.18.1, OpenCV 5.0.0, scikit-learn 1.9.1; no torch/transformers/timm. A ViT-S/16 @384 has 576 tokens, so CPU latency is plausible but is a **measurement to be taken**, not a claim (RAIW's README states 336 ms median on its CPU; unverified). |
| Network | huggingface.co / github.com unreachable from the shell; web fetch only for pages surfaced by search. Free plan cannot enable hosts. (A shell probe of github/pypi was also blocked by the safety check and was not retried.) |

## 2. Candidate comparison (documentation-level; nothing executed)

| Aspect | RAIW ViT-S/16 ONNX (GitHub) | Community Forensics ViT-S/16 @384 |
|---|---|---|
| Task | Synthetic yes/no + provider + version sub-family + patch map (claimed) | Real vs fake score |
| Provenance of weights | Single author, unpublished training catalogue; HF/GitHub link claims unverified | Academic (Park & Owens, CVPR 2025), official HF repo by authors, public dataset |
| Reported performance | Self-reported only; 19 % recall on social/news benchmark; sealed numbers not reproducible | Best of 23 variants in a third-party preprint (~75–78 % mean accuracy) but 18–24 % on recent commercial generators; preprint numbers inconsistent |
| Runtime | onnxruntime + NumPy (installed here) | PyTorch model; ONNX needed for offline-CPU path (conversion provenance must be verified) |
| Extras that would need separate proof | Heatmap, provider attribution, version sub-family | None claimed (score only) |
| Licence | Apache-2.0 claimed, unverified; includes MIT base | MIT per HF metadata; code licence + dataset licences unverified |
| Main risk | Immature, possible training/benchmark contamination, README↔HF mismatch | Older generator coverage; weak on newest commercial models; threshold semantics undocumented |
| Verdict today | **Cannot be assessed** | **Cannot be assessed** |

No ranking can be given: neither candidate has been run, and published numbers are not comparable across different test sets.

## 3. Exact files the user must supply (stop condition)
Place in two folders; I will run `tools/verify_detector_files.py` against the manifests in `detectors_candidates/` before touching anything.

**A. RAIW (folder `raiw/`)**
1. The **pinned commit SHA** of `wiltodelta/raiw-source-classify` and a ZIP of the repo at that commit (all of `raiw_source_classify/`, `infer.py`, `pyproject.toml`, `LICENSE`, `config.json`, `metrics.json`).
2. `multi-provider-source-v11.npz` plus the **ONNX file(s)** the package loads (tell me their names/URLs, or run `pip download raiw-source-classify` and send the wheel, which shows what the package bundles or fetches).
3. The SHA-256 of each file **as printed on the upstream page** (not computed from your download only) and the URL each came from.
4. Output of `pip show onnxruntime numpy` / the resolved dependency list from `pyproject.toml` (I can read it from item 1).

**B. Community Forensics (folder `commfor/`)**
1. From the **official** HF repo `OwensLab/commfor-model-384`: `model.safetensors`, `config.json`, `README.md`, and the file page's SHA-256 (Files and versions → file → "SHA256").
2. ZIP of `github.com/JeongsooP/Community-Forensics` at a pinned commit, including its `LICENSE` and the model/preprocessing code (needed to reproduce the architecture and input pipeline).
3. If you want the ONNX route: either (a) an ONNX file **you** exported from item B1 with the exact command used, or (b) tell me to wait for a PyTorch environment; I will not use the `onnx-community` / `ethix` conversions unless their weights are shown to be byte-equivalent to B1 (I can check by loading both and comparing tensors if torch is available, or by hashing the safetensors if the file is unchanged).

**C. Environment (optional but decisive):** a session with `torch`, `torchvision`, `timm`, `onnx` installed would allow verified architecture inspection and an official→ONNX export for Community Forensics; without it, Community Forensics can only be evaluated through a supplied ONNX file.

**D. Evaluation images (see §4).**

## 4. Reproducible benchmark plan (specification v4.1; not executed; all thresholds below are pre-registered and may only be changed by the user before any sealed run)

### 4.1 Categories (kept separate in every table; never pooled)
1. *Real photographs, provenance-verified* (own/licensed cameras; camera, capture date and original file kept; JPEG native).
2. *Fully AI-generated images from known generators* (≥100 per generator; prompts, generator, version, date recorded).
3. *Unseen-generator set*: generators released after each candidate's stated training freeze (unknown freeze date ⇒ only clearly newer generators count as unseen, and the claim is recorded as "unseen as far as documented").
4. *AI-edited real photographs* (inpainting, generative fill, outpainting), own class **(confirmed: AI-generated and AI-edited images are always separate evaluation categories, in every table, statistic and acceptance rule)**; also run through the existing manipulation engines separately. Never pooled with category 2.
5. *Stress set*: screenshots, memes, art, images <256 px (abstention behaviour only; not used in acceptance).
Anything in a candidate's declared training/benchmark sources (Rapidata, bitmind, WildAIGC-Bench, AI Detector Arena, Community Forensics train/eval, GenImage, …) is excluded. CASIA/CocoGlide are manipulation sets and are not used.

### 4.2 Units of independence (parents) and variants
* **Parent** = one original captured photograph (category 1) or one original generation (categories 2–4). Every derived image (resize 50 %/25 %, JPEG re-save Q90/75/50, screenshot-style PNG, social-style re-encode) carries its `parent_id` and **always stays in the parent's split and the parent's cluster**. A parent and all its variants are never separated between development and sealed splits.
* **Derived variants are not independent samples.** They are never added to *n* when computing any confidence interval or acceptance statistic, and never counted as extra real images.
* Where known, parents are additionally grouped into **clusters** (same camera body + same session/scene/photographer; for AI images, same prompt/seed family). Splits are made by cluster, so near-duplicate scenes cannot straddle dev/sealed.
* **Primary score of a parent = the native (unmodified) original.** Variants are scored separately for robustness tables only.

### 4.2a Cluster construction rules (written down and frozen BEFORE any split or scoring)
* A file `bench/ai_detect/CLUSTER_RULES.md` is written, committed and its SHA-256 recorded in the data manifest **before** the dataset is split. It may not change afterwards; a change creates a new, separate benchmark.
* **Real photographs:** two parents are in the same cluster if they share any of: the same camera body (serial/EXIF body id where reliable, else the photographer's declaration), the same capture session (same photographer and outing/day/location as declared), the same scene/subject (burst, near-duplicates, same place from the same session), or the same derivation source. Cluster ids come from capture records or photographer declarations, never inferred by a model.
* **AI-generated images:** same cluster if they share a prompt family (same prompt or prompt template/seed family), the same seed family, or the same conditioning/source image; each generator version is recorded.
* **Unknown provenance stays unknown:** missing/uncertain fields are recorded as `UNKNOWN`, not guessed, not split into singleton clusters, and not merged by similarity. Any parent with an `UNKNOWN` field that the rules need is `UNKNOWN`-cluster (see rule 1c).
* The split (development vs sealed) assigns whole clusters; the assignment script and seed are committed with the rules file before any detector is run.

### 4.3 Reported FPR quantities (reported separately, never merged)
| Quantity | Definition | n for the interval |
|---|---|---|
| **Parent-level FPR (primary)** | fraction of real parents whose *native original* is flagged AI at the candidate's documented default threshold | number of real parents in the sealed split |
| **Per-transformation FPR** | for each transform T separately: fraction of real parents whose T-variant is flagged | number of real parents (one image per parent per T) |
| **Cluster-level FPR (acceptance, when cluster ids exist)** | a real *cluster* is a false-positive cluster if **any native real parent in it is flagged AI** at the documented default threshold; FPR = false-positive clusters / real clusters | number of real clusters in the sealed split (clusters are the independent units) |
| **Parent-level FPR, cluster-bootstrap interval (reported only)** | the parent-level FPR with its percentile interval from resampling clusters | clusters resampled |
| **Parent-any FPR (informational)** | fraction of real parents for which *any* variant is flagged | number of real parents |
No table may report an FPR whose denominator is the number of images across variants.

### 4.4 Statistics (exact definitions)
* **Interval for any proportion** (FPR, TPR): exact Clopper–Pearson. The **one-sided 95 % upper bound** (α = 0.05) is `Beta⁻¹(0.95; k+1, n−k)` (`scipy.stats.beta.ppf`), 1.0 if k = n. Two-sided 95 % Clopper–Pearson (α/2 = 0.025 each side) is shown in tables for descriptive intervals; Wilson is not used for acceptance.
* **Cluster-level FPR** (when cluster ids exist): the same exact one-sided 95 % Clopper–Pearson upper bound, computed with *n = number of independent real clusters* and *k = number of false-positive clusters* (a cluster is a false positive if any native real parent in it is flagged AI). This is an **acceptance** statistic.
* **Cluster bootstrap** (when cluster ids exist): parent-level FPR recomputed by resampling clusters with replacement (B = 10,000, fixed seed recorded, percentile 95 % one-sided upper bound). **Reported only; it is not an acceptance statistic and is not substituted for the cluster-level Clopper–Pearson bound.** Parent-level FPR, cluster-level FPR and the cluster-bootstrap result are three separate rows in every report.
* **Unseen-generator AUC**: positives = AI parents from category 3 (one native image per generation); negatives = sealed real parents (native). Scores are used as emitted by the candidate (RAIW `synthetic_probability`; Community Forensics real/fake score) with no re-calibration. AUC is the Mann–Whitney statistic with ties counted as ½. Its 95 % interval is a **stratified parent/cluster bootstrap** (resample real clusters and AI clusters separately, B = 10,000, seed recorded, percentile method; lower bound = 2.5th percentile). The **pooled** AUC (all unseen generators) and **each generator's own AUC** (that generator's AI parents vs. the same sealed real negatives) are each reported with their own interval, in separate rows.
* **The unseen-generator list is finalized only after** each candidate's training-data cutoff and documented training sources have been verified from primary evidence (README/model card/paper/author statement, URL and retrieval date saved under `bench/ai_detect/evidence/`); until then every generator is "unseen status unverified". **What counts as genuinely unseen:** a generator qualifies only if (i) its public release date is after the candidate's documented training-data freeze, (ii) it is not in the candidate's documented training or benchmark sources, and (iii) it is a distinct model family (different vendor/base model, not another checkpoint/fine-tune of an already counted generator). Where a candidate's freeze date or training catalogue is undocumented (currently RAIW GitHub variant), unseen status must first be established in writing by the user from the author's statement; otherwise that generator is reported as "seen status unknown" and does not count toward the minimum.
* Dev-split numbers are never used to compute acceptance statistics; thresholds are not tuned on the sealed split.

### 4.5 Acceptance rule (unambiguous; v4, all values user-approved)
A candidate is eligible for a **later** integration proposal only if **all** hold on the sealed split, computed from the frozen configuration at the candidate's *documented default threshold* (no re-tuning):
1. **Real-photo false positives (all at the candidate's documented default threshold, native originals):**
   a. **Parent-level FPR:** one-sided 95 % Clopper–Pearson upper bound ≤ 2 %.
   b. **Cluster-level FPR (cluster ids are MANDATORY):** one-sided 95 % Clopper–Pearson upper bound ≤ 2 % over independent real clusters, a cluster being a false positive if any native real parent in it is flagged AI. **Both a and b must hold.** The cluster-bootstrap parent-level result is reported next to them but is not an acceptance criterion.
   c. **Reliable cluster ids are a precondition of eligibility.** A real parent whose camera/session/scene provenance is missing or uncertain keeps the explicit cluster id `UNKNOWN`; it is **never** given an arbitrary or per-image id to make it look independent. `UNKNOWN` parents are **excluded from the acceptance statistics and from the cluster count**, but every report must still state their **count, their percentage of all real parents, and their separate evaluation results** (parent-level FPR with its interval and per-transformation FPR, in rows labelled `UNKNOWN provenance — not used for acceptance`). If fewer than the required independent real clusters remain, the candidate cannot be declared eligible.
   d. **Sample size:** at least **149** independent real clusters with 0 false-positive clusters are mathematically required for rule 1b; the **target is ≥ 300** independent real clusters (tolerating at most 1 false-positive cluster).
2. **Unseen generators:**
   a. **At least three genuinely unseen generators** (definition in §4.4) in the sealed split, each with ≥ 100 AI parents.
   b. **Pooled unseen-generator AUC: lower 95 % bound ≥ 0.75** (approved).
   c. **Per-generator AUC with its own 95 % interval reported for every unseen generator; at least two-thirds of the unseen generators (rounded up; 2 of 3, 3 of 4, 4 of 5 …) must have a per-generator lower 95 % bound > 0.5.**
3. Licence verified for use and redistribution; every file hash matches the upstream-published SHA-256; no pickle-format weights; offline execution verified (§5).
4. **Performance budget (approved):** ≤ 10 s per 12 MP image and ≤ 4 GB peak RSS, measured on the 2-vCPU machine. **Cold-load time, median latency and P95 latency are reported as three separate numbers**; the 10 s limit applies to the P95 per-image latency (warm) and the cold-load time is stated separately, never folded into the latency.
Otherwise the result is a documented negative result and the detector is not offered. Meeting these rules would justify using the detector only within the measured conditions; it is not a claim of general accuracy.

**Minimum sample sizes** (exact Clopper–Pearson, one-sided 95 %, computed with scipy). The same table applies to *parents* (rule 1a) and to *independent real clusters* (rule 1b): the rule needs at least **149 units with 0 false positives**. Maximum false-positive units tolerated: n = 150 → 0; 200 → 0; **300 → 1; 500 → 4; 1,000 → 12; 2,000 → 29.** Because clusters are fewer than parents, **the number of sealed real *clusters* is the binding constraint**: e.g. 1,000 sealed parents in only 120 clusters can never satisfy rule 1b. The sealed split therefore needs ≥ 149 independent real clusters (target ≥ 300) *and* the corresponding parents; `UNKNOWN`-provenance parents do not count. Unseen-generator side: ≥ 3 generators × ≥ 100 AI parents.

### 4.6 Other metrics, measurements and reproducibility
* TPR per generator and per transform (parent-level, same CIs); TPR at the default threshold; abstention rate; score distributions; per-transform degradation; for RAIW additionally provider-attribution confusion matrix only for generators it claims, and "unknown" handling.
* **Heat-map/localization test (RAIW only):** on AI-edited photos with ground-truth edit masks, report IoU/pointing-game of the 24×24 map vs. a centre-bias and a random-map baseline; if not clearly better it is documented as not a localization.
* **Resource measurements:** cold-load time, median/p95 latency over 100 images at 1, 4, 12 MP, peak RSS, onnxruntime thread settings, determinism (3 runs identical).
* **Data manifest:** per-image SHA-256, category, generator, transform, parent_id, cluster_id, split; split assignment script and its seed committed *before* scoring. Raw per-image scores CSV, `pip freeze`, CPU model and the verified file manifest (§5) committed under `bench/ai_detect/`; nothing under `bench/results*` is touched.
* **Same-dataset rule:** both candidates are scored on the identical sealed split; **no statement that either detector is better is made until both have been evaluated on it**, and then only as a comparison of the intervals above, not of point estimates.

## 5. Candidate gates (unchanged; each must be passed *before* the model is run)
**RAIW (GitHub ViT-S/16 ONNX variant)**
1. The actual ONNX file(s) the package loads are identified by name, size and SHA-256, with the URL they came from.
2. Provenance verified: upstream-published hash equals the supplied file's hash (`tools/verify_detector_files.py` exit 0); pinned commit SHA recorded; the HF-repo/GitHub inconsistency (audit §1.2) resolved in writing.
3. Weights matched to the documented architecture: ONNX graph inspected (input shape 384×384 tiles, 68-d output as documented, op set, onnxruntime-loadable) and the NumPy stage's tensor shapes checked against the README; any mismatch ⇒ stop.
4. Licence text read from the supplied LICENSE and from the base-model repo; `pyproject.toml` dependencies resolved; offline execution verified (no network, only manifest files opened).
**Community Forensics**
1. Official weights from `OwensLab/commfor-model-384` (or a copy shown to be byte-identical by SHA-256 to the official file); the third-party `ethix/…` and `onnx-community/…` copies are not eligible unless byte-identical (an ONNX re-export is a different file: it is eligible only with a documented conversion command and a numerical-equivalence test against the official PyTorch model on a fixed image set).
2. Official code at a pinned commit provides the architecture and preprocessing; weights are loaded into it without missing/unexpected keys.
3. Licence read (weights MIT per HF metadata; code licence and dataset terms from the GitHub repo); offline execution verified.

## 6. Tooling (no product behaviour change)
* `tools/verify_detector_files.py` (hardened, v2) — offline manifest/SHA-256 verifier: validates manifest structure and SHA-256 format, rejects absolute/`..`/backslash/NUL paths, keeps every file inside the resolved root, refuses symlinks (file or any parent), opens only regular files with `O_NOFOLLOW`, refuses missing files/reference hashes/mismatches/pickle-format weights, never loads weights. Exit codes 0/1/2. 54 tests in `tests/test_verify_detector_files.py` (security tests; not a full-suite result).
* `detectors_candidates/*.template.json` — manifests with every unknown left `null`/UNKNOWN rather than guessed.
