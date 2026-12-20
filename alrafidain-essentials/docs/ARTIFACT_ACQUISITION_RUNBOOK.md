# Artifact acquisition runbook (to be run by the user on a machine with internet; nothing here is executed by Rafidain)

This session cannot reach GitHub or Hugging Face, so the user obtains the files. **Rules:** download only; never `pip install`, `import`, `torch.load`, or run any downloaded script/notebook. Do not open `.pt/.pth/.pkl` files in Python. Keep every download in its own new folder. Record, for every file: the exact URL, the retrieval date, and the **SHA-256 printed by the upstream page** (copy it from the page, not from your own download).

## A. RAIW (GitHub variant)
```
mkdir raiw && cd raiw
git clone https://github.com/wiltodelta/raiw-source-classify.git repo     # clones only; do not run anything inside
git -C repo rev-parse HEAD                  > COMMIT_SHA.txt              # pinned commit
git -C repo log -1 --format=%cI             > COMMIT_DATE.txt
(cd repo && git archive --format=zip -o ../raiw_source_classify_at_commit.zip HEAD)   # ZIP at that commit
cp repo/LICENSE repo/pyproject.toml repo/config.json repo/metrics.json .   # whichever exist
pip download raiw-source-classify --no-deps -d wheel                       # downloads the wheel only; does not install
python -m zipfile -l wheel/*.whl > WHEEL_CONTENTS.txt                      # lists what the package bundles (look for *.onnx / *.npz)
```
Then: download `multi-provider-source-v11.npz` and every `*.onnx` that the wheel/README/`infer.py` references from the exact URLs those sources give (Hugging Face repo or GitHub Releases); note the **filename, size and URL of the ONNX file**. If the Hugging Face repos named in the README do not exist, say so in writing (screenshot or page text) — that is itself a finding.
Also save, as text with URL and date, under `evidence/raiw/`: the README, the model card(s), and any statement of **training-data cutoff/freeze date and training sources**.

## B. Community Forensics
```
mkdir commfor && cd commfor
git clone https://huggingface.co/OwensLab/commfor-model-384 hf            # official weights repo (git-lfs needed; or download the three files in the browser)
git -C hf rev-parse HEAD > HF_COMMIT_SHA.txt
git clone https://github.com/JeongsooP/Community-Forensics.git code
git -C code rev-parse HEAD > CODE_COMMIT_SHA.txt
(cd code && git archive --format=zip -o ../Community-Forensics_at_commit.zip HEAD)
```
Needed files: `model.safetensors`, `config.json`, README; the code repo's `LICENSE`. Copy the **SHA-256 shown on each Hugging Face file page** into `upstream_hashes.json` (format below). Save under `evidence/commfor/`: the paper's statement of training data/cutoff (arXiv 2411.04125) and the dataset card. Do **not** use `ethix/…`, `onnx-community/…` or other mirrors unless byte-identity with the official file is shown by SHA-256.

## C. Observed hashes and verification (offline, on any machine)
`upstream_hashes.json` = `{"<relative path>": "<64-hex SHA-256 copied from the upstream page>", …}` (use `null` if the upstream page gives none).
```
python tools/make_observed_manifest.py --candidate "RAIW source-classify" --root raiw --upstream raiw/upstream_hashes.json --out raiw/manifest.json
python tools/verify_detector_files.py raiw/manifest.json raiw          # exit 0 required
```
(same for `commfor`). The tool computes SHA-256 locally and fills the reference hash **only** from `upstream_hashes.json`; weights without an upstream hash cannot verify.
Send back: both folders' `manifest.json`, the verifier output, `COMMIT_SHA.txt` files, `WHEEL_CONTENTS.txt`, the evidence texts, and the model/weight files themselves (or, if too large, the manifests and hashes first — I will request the files only after the hashes and licences are reviewed).

## D. Evaluation data (see plan §4.1–4.2a)
1. Before collecting more data, write `CLUSTER_RULES.md` from `docs/templates/CLUSTER_RULES.template.md`; commit it and record its SHA-256 **before** any split or scoring; never edit it afterwards.
2. Per-image CSV (`data_manifest.csv`): `sha256, filename, category (real|ai_generated|ai_edited|stress), parent_id, variant (native|resize50|…), generator, generator_version, release_date, cluster_id, provenance (verified|UNKNOWN), camera, session, scene, prompt_family, seed_family, split`. Unknown values are written `UNKNOWN`, never guessed. AI-generated and AI-edited rows are never merged.
3. Unseen-generator list: decided only after both candidates' cutoffs/sources are verified from the saved evidence.
