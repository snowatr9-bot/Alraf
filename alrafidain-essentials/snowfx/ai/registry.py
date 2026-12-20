"""Catalogue of candidate local AI forensic models and their *verified* integration state.

Scope: third-party pretrained detectors only (the project's own ML 'fusion' engine is documented in docs/FUSION.md and is not part of this catalogue).
Pass 4 outcome: NO third-party model is integrated. The facts below were collected on 2026-12-16 from the official GitHub pages
and project pages (read through a summariser: the raw LICENSE/README files were not reachable from the build
environment, so licence wording is marked "unverified-text"). The build environment also had no PyTorch and no network
for package installation, so no model could have been executed; none is therefore claimed to work.

State machine reported to the UI (never silently substituted, never faked):
  disabled            - switched off by an administrator (default for every model)
  not_integrated      - no adapter has been written/validated for this model (current state of ALL models)
  runtime_unavailable - an adapter exists but its runtime (e.g. torch) is not importable
  weights_unavailable - an adapter exists but the expected weight file(s) are missing or fail their SHA-256
  ready               - adapter present, runtime importable, weights present and hash-verified
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from dataclasses import asdict, dataclass, field

VERIFIED_ON = "2026-12-16"


@dataclass(frozen=True)
class ModelSpec:
    id: str
    name: str
    paper: str
    repo: str
    purpose: str
    code_license: str                      # as reported; see license_status
    license_status: str                    # "unverified-text" = seen via summary only
    weights_source: str
    weights_redistributable: bool | None   # None = not stated -> we do NOT ship weights
    runtime: str
    cpu_inference: bool | None             # None = not verified
    outputs: str
    maintenance: str
    blockers: tuple[str, ...]
    adapter: str | None = None             # dotted path of a validated adapter; None = not integrated
    weight_files: dict = field(default_factory=dict)   # {relative filename: expected sha256 or None(unknown)}
    runtime_modules: tuple[str, ...] = ("torch",)


MODELS: tuple[ModelSpec, ...] = (
    ModelSpec(
        id="trufor", name="TruFor",
        paper="Guillaro et al., 'TruFor: Leveraging all-round clues for trustworthy image forgery detection and localization', CVPR 2023",
        repo="https://github.com/grip-unina/TruFor",
        purpose="Manipulation localisation map, image-level integrity score and a reliability (confidence) map.",
        code_license="GRIP-UNINA: 'only for informational and nonprofit purposes' (full LICENSE.txt text not read)",
        license_status="unverified-text",
        weights_source="Linked from the official repository (link and checksum not verified here).",
        weights_redistributable=None, runtime="PyTorch (version not verified); SegFormer-B2 + Noiseprint++ backbone",
        cpu_inference=None,
        outputs="localisation map, integrity score, reliability map (these are model scores, not calibrated probabilities)",
        maintenance="112 commits, no releases; training code added 2025-03 per project page",
        blockers=("PyTorch is not installed in the build environment and packages could not be installed, so no real inference was possible.",
                  "Licence is non-profit/informational only: unsuitable for redistribution in this ZIP; commercial or casework use needs the user's own licence review.",
                  "Official weights link/checksum not verified; no weights shipped."),
    ),
    ModelSpec(
        id="mvssnet", name="MVSS-Net / MVSS-Net++",
        paper="Chen, Dong et al., 'Image Manipulation Detection by Multi-View Multi-Scale Supervision', ICCV 2021 (++: TPAMI 2022)",
        repo="https://github.com/dong03/MVSS-Net",
        purpose="Manipulation detection and localisation (edge + noise views).",
        code_license="NOT FOUND on the repository page", license_status="unverified-text",
        weights_source="Baidu Netdisk / Google Drive links in the README; no checksum or weights licence found.",
        weights_redistributable=None, runtime="README environment: Python 3.6, CUDA 10.1, NVIDIA apex; PyTorch version not stated",
        cpu_inference=None, outputs="prediction maps (default threshold 0.5)",
        maintenance="18 commits; last update reported ~2023-04 (appears dormant)",
        blockers=("No licence found: legal terms of use and redistribution are undefined.",
                  "Environment is very old (Python 3.6 / CUDA 10.1 / apex) and incompatible with the target Python 3.13 Windows setup; CPU support not stated.",
                  "No PyTorch in the build environment; no inference executed.",
                  "Published cross-dataset results are weak (e.g. AUC 0.731 on COVER, 0.573 on DEFACTO-12k for CASIAv2-trained weights)."),
    ),
    ModelSpec(
        id="catnet", name="CAT-Net (v1/v2)",
        paper="Kwon et al., 'Learning JPEG Compression Artifacts for Image Manipulation Detection and Localization', IJCV 2022",
        repo="https://github.com/mjkwon2021/CAT-Net",
        purpose="JPEG-artifact-aware splicing (v1) and copy-move (v2) localisation.",
        code_license="README reportedly relaxed to Apache-2.0 (code) / CC-BY-4.0 (weights, datasets); an older snapshot says research-only. HRNet backbone has its own licence.",
        license_status="unverified-text",
        weights_source="Google Drive / Baiduyun (CAT_full_v2.pth.tar ~916 MB reported); no checksum found.",
        weights_redistributable=None, runtime="README: Python 3.6, PyTorch 1.1.0, CUDA 10.0; CPU support not stated",
        cpu_inference=None, outputs="heat maps under output_pred/",
        maintenance="32 commits, no releases",
        blockers=("Licence statements are inconsistent between README snapshots; must be read from the live repository before any redistribution.",
                  "PyTorch 1.1 / Python 3.6 stack is incompatible with Python 3.13; porting would need its own validation.",
                  "Requires JPEG input; non-JPEG evidence would have to be recompressed (which alters the evidence analysed).",
                  "No PyTorch in the build environment; no inference executed."),
    ),
    ModelSpec(
        id="psccnet", name="PSCC-Net",
        paper="Liu et al., 'PSCC-Net: Progressive Spatio-Channel Correlation Network for Image Manipulation Detection and Localization', TCSVT 2022",
        repo="https://github.com/proteus1991/PSCC-Net",
        purpose="Manipulation localisation mask and a forged/authentic label.",
        code_license="MIT (per repository page; full text not read)", license_status="unverified-text",
        weights_source="Reported to be in the repository's checkpoint folder (HRNet.pth, NLCDetection.pth, DetectionHead.pth); no checksum found.",
        weights_redistributable=None, runtime="PyTorch (version not stated); test.py hard-codes torch.device('cuda:0') + DataParallel",
        cpu_inference=False, outputs="mask (optional) and a console label, no confidence score",
        maintenance="9 commits; last update reported ~2023-04 (appears dormant)",
        blockers=("Reference script hard-codes CUDA; a CPU path would be new, unvalidated code.",
                  "Weights licence/redistribution not stated separately from the MIT code licence; not shipped.",
                  "No PyTorch/GPU in the build environment; no inference executed."),
    ),
)
BY_ID = {m.id: m for m in MODELS}


def _config_path(data_dir: str) -> str:
    return os.path.join(data_dir, "ai_config.json")


def load_config(data_dir: str) -> dict:
    try:
        with open(_config_path(data_dir), encoding="utf-8") as fh:
            c = json.load(fh)
        return c if isinstance(c, dict) else {}
    except (OSError, ValueError):
        return {}


def set_enabled(data_dir: str, model_id: str, enabled: bool) -> None:
    if model_id not in BY_ID:
        raise KeyError(model_id)
    c = load_config(data_dir); c.setdefault("enabled", {})[model_id] = bool(enabled)
    os.makedirs(data_dir, exist_ok=True)
    tmp = _config_path(data_dir) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(c, fh, indent=1)
    os.replace(tmp, _config_path(data_dir))


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def status(spec: ModelSpec, data_dir: str) -> dict:
    """Availability of one model. Never downloads anything, never imports the model's runtime beyond find_spec."""
    enabled = bool(load_config(data_dir).get("enabled", {}).get(spec.id, False))
    runtime_ok = all(importlib.util.find_spec(m) is not None for m in spec.runtime_modules)
    wdir = os.path.join(data_dir, "ai_models", spec.id)
    weights = {}
    for fn, expect in spec.weight_files.items():
        p = os.path.join(wdir, fn)
        if not os.path.isfile(p):
            weights[fn] = "missing"
        elif expect is None:
            weights[fn] = "present-hash-unknown"          # cannot be verified -> not 'ready'
        else:
            weights[fn] = "ok" if _sha256(p) == expect else "hash-mismatch"
    if spec.adapter is None:
        state = "not_integrated"
    elif not enabled:
        state = "disabled"
    elif not runtime_ok:
        state = "runtime_unavailable"
    elif not weights or any(v != "ok" for v in weights.values()):
        state = "weights_unavailable"
    else:
        state = "ready"
    d = asdict(spec); d["blockers"] = list(spec.blockers); d["runtime_modules"] = list(spec.runtime_modules)
    d.update({"state": state, "enabled": enabled, "runtime_importable": runtime_ok, "weights": weights, "weights_dir": f"ai_models/{spec.id}/",
              "information_verified_on": VERIFIED_ON,
              "note": "Not a calibrated probability: model scores are reported as the model's own outputs and never merged with classical results."})
    return d


def all_status(data_dir: str) -> list[dict]:
    return [status(m, data_dir) for m in MODELS]
