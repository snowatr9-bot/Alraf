# Phase 4 — missing-files checklist (nothing below is in the session; no third-party model file has been downloaded, opened or executed)

## RAIW ViT-S/16 ONNX (GitHub variant)
- [ ] Pinned commit SHA of `wiltodelta/raiw-source-classify` + ZIP of the repo at that commit
- [ ] `LICENSE` (README claims Apache-2.0; text unread) and the licence of the base model `OwensLab/commfor-model-384`
- [ ] `pyproject.toml` (resolved dependency versions)
- [ ] `multi-provider-source-v11.npz` (README-claimed SHA-256 `ff53f60e648ec7501a53f32c4332ac8c1a4d4d2a55fa30fc9be6a9f4d4a31a8b`)
- [ ] **The actual ONNX file(s)** — name, size, SHA-256, URL (the README does not name them)
- [ ] Upstream-published SHA-256 + source URL for every file above
- [ ] Written resolution of README (ViT-S ONNX + HistGB) vs Hugging Face cards (CLIP-L + MLP)
- [ ] Author statement of the training-data freeze date / training sources (needed to decide which generators are "unseen")

## Community Forensics ViT-S/16 @384 (independent baseline)
- [ ] Official `model.safetensors` from `OwensLab/commfor-model-384` (or a copy proven byte-identical)
- [ ] Official `config.json`, README/model card files
- [ ] Upstream SHA-256 for each, copied from the official file pages
- [ ] ZIP of `github.com/JeongsooP/Community-Forensics` at a pinned commit + its `LICENSE`
- [ ] ONNX route: user's own documented export command **or** an environment with `torch`/`timm`/`onnx`; third-party conversions only with proof of byte-identity / numerical equivalence

## Evaluation data
- [ ] Provenance-verified real photographs with **reliable, mandatory cluster ids** (camera/session/scene records): ≥ 149 independent real clusters in the sealed split (**target ≥ 300**), ≈ 1,000+ parents targeted. Unknown provenance stays `UNKNOWN` and does not count.
- [ ] `bench/ai_detect/CLUSTER_RULES.md` (grouping rules, frozen and hashed before the split) — to be written with the user once the data description is known
- [ ] ≥ 3 genuinely unseen generators (distinct model families, released after each candidate's freeze, not in its sources), ≥ 100 AI parents each; other generators; AI-edited photos with edit masks; stress set
- [ ] Derived-variant list (resize, JPEG re-save, screenshot, social re-encode) linked by `parent_id`

## Decisions still pending
- [ ] Concrete unseen-generator list

## Approved acceptance values (plan v4)
Parent-level FPR bound ≤ 2 % **and** cluster-level FPR bound ≤ 2 % (one-sided exact 95 % Clopper–Pearson); pooled unseen-generator AUC lower 95 % bound ≥ 0.75; ≥ 3 unseen generators; ≥ two-thirds with per-generator lower bound > 0.5.

Cluster ids mandatory (never invented). Performance budget approved: ≤ 10 s per 12 MP image (P95, warm), ≤ 4 GB peak RSS, 2-vCPU machine; cold-load, median and P95 reported separately.
