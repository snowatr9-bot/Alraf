# Real datasets: what to download and where to put it

None are shipped. CASIA 1.0 was supplied by the user and measured (bench/results_real/); the other sets were not available.

## Layout
    datasets/casia/     Au/  Tp/  Gt/         (file names unchanged; masks end in _gt.png)
    datasets/columbia/  4cam_auth/  4cam_splc/
    datasets/comofod/   001_O.png 001_F.png 001_B.png ...

## Sources and terms (checked by web search, Dec 2026)
| Set | Where | Terms |
|---|---|---|
| CASIA v1 (800 authentic + 921 forged) | images: https://www.kaggle.com/datasets/sophatvathana/casia-dataset ; masks: https://github.com/namtpham/casia1groundtruth | No authoritative licence text found: UNVERIFIED |
| CASIA v2 (corrected masks) | https://github.com/SunnyHaze/CASIA2.0-Corrected-Groundtruth | No authoritative licence text found: treat as UNVERIFIED, research use at your own judgement |
| Columbia Uncompressed Splicing (~383 MB) | request form at https://www.ee.columbia.edu/ln/dvmm/downloads/authsplcuncmp/dlform.html | Terms are accepted on the form; read them there. The related Columbia block set is research-only, no redistribution |
| CoMoFoD | https://www.vcl.fer.hr/comofod/ | Research only, no further distribution: do NOT upload it to any online service |

RAISE, Dresden and BOSSbase have no loader yet.

## Run
    python bench/real_eval.py --split dev
    python bench/real_eval.py --split heldout     # once, after all decisions are frozen

Outputs: bench/results_real/{split.json, report_*.json, REPORT_*.md, heldout_ledger.jsonl}.
The held-out ledger records each use; it does not technically prevent a second run.
The split is 60/40 by source-image group. For Columbia, grouping is per file only, so composites
may share source content across the split. CASIA authentic and forged files differ in format;
check the by_format block before trusting a number. Per-image timeout works on Linux/macOS only.

## Labelling rule (fixed before any real result)
Fewer than 30 authentic or 30 manipulated images: unvalidated. Recall < 0.2, FPR > 0.2, or
recall <= FPR + 0.1: experimental. Otherwise: measured. The labels are not yet wired into engine
metadata or the UI (that needs measurements first).
