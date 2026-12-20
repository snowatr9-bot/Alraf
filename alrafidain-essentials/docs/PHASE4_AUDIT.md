# Phase 4 — Technical audit of AI-generated-image detectors (audit only; nothing integrated)

Date: 2026-12-19. Scope: feasibility, licences, limitations and benchmark requirements. **No detector was downloaded, run or integrated, and no model, engine, weight or result in the repository was changed.**

## 0. What this audit could and could not verify

| Item | Status |
|---|---|
| Public README / model-card text of RAIW and other candidates | Read via web fetch. These are **secondary reads** (summarised by a fetch tool, some from cached copies dated Nov–Dec 2026). Quotes below are what the pages say, **not** independently confirmed facts. |
| RAIW `LICENSE` file, `pyproject.toml`, `metrics.json` | **Not read**: raw GitHub files and the HF repos named in the RAIW README are not reachable from this session (allow-list). Licence statements are therefore README claims only. |
| Weights download, SHA-256 check, architecture inspection | **Not done.** The sandbox has no route to huggingface.co or GitHub releases (HTTP 403 from the proxy), and pip/npm installs are disabled on this plan. |
| Running any detector on real images | **Not possible here.** `torch`, `torchvision`, `transformers`, `timm`, `open_clip`, `huggingface_hub` are not installed; only `onnxruntime 1.29`, NumPy/SciPy/OpenCV/scikit-learn 1.9.1 are. 2 CPUs, 7 GB RAM. |
| Evaluation of RAIW on real images | **Not performed. No accuracy figure for any detector in this document comes from SNOW.** All numbers are the authors' or third parties' and are labelled as such. |

## 1. RAIW — what is claimed and what is inconsistent

### 1.1 Repository `wiltodelta/raiw-source-classify` (GitHub)
Single author (Victor Kuznetsov), public, 0 stars, 0 forks, 19 commits. README claims:
* Output: provider label over 10 families + `unknown`, a version sub-family, and a binary `synthetic_detected` / `synthetic_probability`. It states it is **not** a SynthID/watermark decoder.
* Architecture: 512-d pixel-forensics features (SRM residuals, DCT comb, spectral, CFA/noise) + a dual-branch ViT-S/16 @ 384 **ONNX** model built on `OwensLab/commfor-model-384` (MIT), run with onnxruntime; Stage-1 NumPy ensemble with HistGradientBoosting; Stage-2 version heads.
* Weights: one 61.38 MB `multi-provider-source-v11.npz` (`allow_pickle=False`), SHA-256 `ff53f60e…31a8b` (as printed in the README), hosted on Hugging Face `wiltodelta/raiw-source-classify` (mirror `wiltodelta/ai-image-detector`) and GitHub Releases.
* Heat map: a 24×24 patch map and `suspicious_regions`, via CLI `--heatmap` / HTTP `?heatmap=true`. ONNX is used internally. No Grad-CAM.
* Licence: "Apache-2.0" (LICENSE file not read). Base ViT: MIT per its HF metadata.
* Reported (self-reported, locked internal splits): 0.30 % real FPR / 97.25 % native recall / 83.70 % after transcoding; 12 unseen families 85.83 % recall; external "AI Detector Arena" 3.92 % real FPR; **WildAIGC-Bench V3 (social/news) 1.72 % FPR but only 19.00 % AI recall**. Training data catalogue is not published. Its named benchmark sources (Rapidata, bitmind, WildAIGC-Bench, AI Detector Arena) also appear to be training/validation sources, so contamination cannot be excluded from outside.

### 1.2 Hugging Face repos — relationship NOT confirmed
* The HF repos **named by the GitHub README** (`wiltodelta/raiw-source-classify`, `wiltodelta/ai-image-detector`) could not be found by search or fetched.
* The HF repos that do exist under the same author (`wiltodelta/raiw-models`, `wiltodelta/raiw-photo-classify`) describe a **different system**: CLIP-L (`openai/clip-vit-large-patch14`) with the last two vision blocks fine-tuned + ridge probe + MLP (both must agree for "DEFINITELY AI"), and a separate 124-d residual provider classifier (heads: openai, google, tc260, meta_muse_image, no_ai). Files are PyTorch `.pt` state dicts plus `.npz`; freeze date 2026-08-31 (raiw-models); no ONNX, no heat map, no `multi-provider-source-v11.npz`, no hashes listed.
* So the GitHub README (ViT-S ONNX + HistGB, 10 providers) and the HF model cards (CLIP-L + MLP, 5 provider heads) **do not describe the same model**. They may be successive generations of one project, but that is an inference, not a verified fact. **Which artefact is "RAIW" must be settled by the user before any evaluation** (see §6).
* Both HF cards say the classifier ships inside the author's package `remove-ai-watermarks` (a watermark-*removal* tool). Not disqualifying, but a forensic-workstation maintainer should know the classifier's author also publishes an evasion tool; it also means the detector could be tuned against that author's own pipeline.
* Self-stated limits (HF): photographs only; receipts/UI/art misclassified; FLUX hold-out 83 %; unknown generators missed; 29.1 % false attribution on meme templates if the provider head is run ungated.

### 1.3 Supply-chain / security notes
* `.pt` files are PyTorch pickles: loading executes arbitrary code unless `weights_only=True` is enforced. SNOW's rule: **no pickle weights from third parties**. ONNX or `.npz` with `allow_pickle=False` / safetensors only, SHA-256 pinned in a manifest, offline load, no auto-download.
* `trust_remote_code=True` (README's transformers path) is not acceptable for SNOW.
* HistGradientBoosting parts: if serialised with scikit-learn pickles they would be tied to a scikit-learn version (cf. our Fusion pin); the README says NumPy-evaluated forests in an `.npz`, which would avoid that, but this must be inspected.

## 2. Candidate comparison (documentation-level only; nothing executed)

| Candidate | Format / runtime | Licence (as stated) | Output | Feasible offline here? | Main limitation / risk |
|---|---|---|---|---|---|
| **RAIW source-classify** (GitHub variant) | ONNX + NumPy, onnxruntime only (already installed) | Apache-2.0 claimed; base ViT MIT | Synthetic prob., provider, version, optional 24×24 map | Yes **if** the npz/onnx files are supplied and hash-verified | Weights/HF relationship unverified; self-reported metrics; 19 % recall on social images; single author, immature repo |
| **RAIW HF variant** (`raiw-models`/`raiw-photo-classify`) | PyTorch pickles, needs torch + CLIP-L | Apache-2.0 for heads; CLIP-L "inherits upstream" (upstream licence not verified here) | AI/not + provider | No (needs torch; pickle risk) | CLIP-L is large; pickle loading; photo-only |
| **Community Forensics** (Park & Owens, CVPR 2025) | ViT-S/16 @384; HF MIT weights; third-party ONNX conversions exist (`onnx-community/…`, MIT, converted by a Space, metrics "unverified") | MIT (weights, per HF); dataset licences vary per source model, not audited | Real/fake score | Yes via ONNX if file supplied; torch version no | Independent benchmark: best mean accuracy of 23 variants (~75–78 %) but 18–24 % on Midjourney v7 / Firefly v4 / Flux; third-party ONNX/"97 % accuracy" claims are unverified |
| **SPAI** (CVPR 2025, any-resolution spectral) | PyTorch | Not stated on project page; repo licence not read | Score 0–1, attention overlay | No (torch) | Authors state failures on screenshots/memes/recompressed images |
| **UnivFD / UniversalFakeDetect** (CLIP ViT-L/14 + linear head) | PyTorch + CLIP | Not stated in README | Score | No (torch) | Trained on ProGAN; weak on modern diffusion in third-party benchmarks; README gives no weight link |
| Others in the 2026 literature (AIDE, Effort, SAFE, DRCT, ForgeLens, Forensic-MoE, OmniAID…) | PyTorch | Not audited | — | No | Not audited; many benchmarks use mid-2024 generators |

Independent evidence (arXiv 2602.07814, Feb 2026 preprint; numbers inconsistent between its abstract and tables): 16 methods / 23 pretrained variants on 12 datasets (~2.6 M images, 291 generators); **no universal winner**; accuracy fell from ~79 % (2020–21 generators) to ~38 % (2024); commercial generators hardest; published numbers "probably overstate real-world performance"; practitioners should validate on their own data. This is the main reason SNOW must measure, not trust, any detector.

## 3. Rules for any later integration (proposed, not implemented)
1. **Separate subsystem**: `snowfx/detectors/` (AI-generation detection), never inside `engines/` (manipulation) and never merged into the manipulation correlation. Separate result type, separate UI section (AI Image Detection), separate report section.
2. No change to Fusion or the 13 classical engines.
3. Every detector ships with a manifest: file names, SHA-256, upstream URL, licence text copy, version, training-data statement, intended input, **measured** operating point from SNOW's own benchmark. Hash mismatch ⇒ refuse.
4. Result schema: score semantics, operating threshold, abstention/"cannot assess" (e.g. small image, screenshot, heavy recompression), model version/hash, runtime library versions. No single "AI / real" verdict without the measured FPR beside it; disagreement between detectors displayed, not averaged.
5. **No heat map unless** the model really produces a spatial output **and** we verify it localises on known test cases; label as "model attention", not tamper location. RAIW's patch map is a claim until run.
6. No ONNX conversion by us, no ONNX claims beyond files actually supplied and loaded.
7. Offline only; no auto-download; no `trust_remote_code`; no pickle.

## 4. Benchmark requirements (to be met before anything is marked "complete")
**Data (must be new to every candidate's training/validation sources, parent-disjoint, SHA-256 listed):**
* Real photographs with known provenance (own cameras / licensed), JPEG native, plus the same images after typical transforms: resize, JPEG re-compression at several qualities, screenshot, social-media style re-encode. Target ≥1,000 real images so a result of 0 false positives still bounds FPR below ~0.3 % (95 %, rule of three). Fewer than ~300 reals cannot distinguish 1 % from 3 % FPR.
* AI images from generators **released after each detector's stated freeze date**, including commercial ones (Midjourney, Firefly, Flux, GPT-image, Imagen/Nano-Banana class) and open diffusion models; per-generator n ≥ 100.
* AI-**edited/inpainted real photos** and fully synthetic photos kept as separate classes (editing belongs to the manipulation side; CASIA/CocoGlide are manipulation sets and are **not** valid AI-generation benchmarks).
* Non-photographic content (screenshots, art, memes) as a separate stress set.
**Protocol:** thresholds frozen on a development split, then one evaluation on a sealed split (as for Fusion); report FPR at the frozen threshold first, then TPR@1 % FPR, AUC, abstention rate, per-generator and per-transform tables, Wilson 95 % intervals, calibration; reproducible script + data manifest committed; runtime/memory on this 2-CPU class machine. Compare candidates on the identical set.
**Pass/fail for integration:** measured FPR on real photos and recall on post-freeze generators published in the UI next to the result; if recall on unseen generators is near chance (as for our Fusion on CocoGlide) the detector is documented as such and not offered as a detector.

## 5. Feasibility summary
* Technically feasible here: only ONNX/NumPy detectors (RAIW GitHub variant; Community Forensics ONNX), and only once the files are supplied.
* Not feasible in this sandbox: anything needing PyTorch/CLIP (RAIW HF variant, SPAI, UnivFD, most 2025–26 research models) — and none can be fetched.
* Not yet evaluable: **every** candidate, because no weights or real evaluation images are in the session.

## 6. Decisions needed from the user to proceed
1. **Which RAIW artefact?** GitHub README variant (ViT-S ONNX, npz v11) or the HF `raiw-models` variant (CLIP-L)? Please provide the exact repo/release URLs, or the files themselves.
2. **Weights and code**: either allow github.com / huggingface.co for this workspace (not possible on the free plan; requires a paid-plan network setting), or attach the files (RAIW npz/onnx + LICENSE + pyproject, Community Forensics ONNX/safetensors + LICENSE) with their SHA-256 from the upstream page.
3. **Evaluation images**: supply (or approve building) a real-photo set with provenance and post-freeze AI images per §4; I cannot create genuine ones, and I will not use synthetic stand-ins for accuracy claims.
4. **Shortlist** to evaluate first: RAIW (chosen variant) + Community Forensics ONNX as the independent baseline; SPAI/UnivFD only if a torch environment is provided.
