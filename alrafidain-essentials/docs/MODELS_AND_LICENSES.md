# Models and third-party licences

Licences below are as published upstream and were **not re-verified offline** in the authoring environment (no network); check the installed package's own LICENSE file before redistributing.

## Models
| Model | Where | Licence/Provenance | State |
|---|---|---|---|
| Fusion (HistGradientBoosting, 2 pickles) | `snowfx/learned/models/` | Trained by this project; SHA-256 manifest checked before loading; requires scikit-learn 1.9.1 | PARTIAL (experimental; not an AI-image detector) |
| RAIW ViT-S/16 ONNX | not present | unverified | BLOCKED (files not supplied) |
| Community Forensics ViT-S | not present | unverified | BLOCKED |
| TruFor, MVSS-Net, CAT-Net, PSCC-Net | not present | see `docs/AI_MODELS.md` (several research-only/unclear) | not integrated |

## Python dependencies (pinned in requirements.txt)
numpy, scipy, scikit-image, scikit-learn, joblib (BSD-3-Clause) · pillow (HPND) · opencv-python-headless (Apache-2.0 / MIT wheel) · starlette, uvicorn, python-multipart (BSD-3-Clause) · pydantic (MIT) · reportlab (BSD).
