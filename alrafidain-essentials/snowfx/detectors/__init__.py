"""AI-generated-image DETECTOR subsystem (kept separate from manipulation engines and from the 'fusion' engine).

Contract (see docs/DETECTOR_API.md):
  * A detector is usable only when ALL of these hold: its files verify against a manifest whose reference SHA-256 values come from the upstream
    publisher (snowfx.detectors.fileverify, exit 0, no pickle weights), its runtime imports, its adapter has been validated against the documented
    architecture AND it passed the sealed benchmark (docs/PHASE4_BENCHMARK_PLAN.md section 4.5).
  * Until then its state is `not_verified` (or `runtime_unavailable`) and any attempt to run it is refused. Nothing is downloaded, nothing is
    imported from the model folder, no score is ever produced by a stub.
  * Results never contain a heat map unless the adapter declares `localization_verified` (none does).
States: not_verified | runtime_unavailable | ready   (`ready` is unreachable while an adapter has validated=False)
"""
from __future__ import annotations

import importlib.util
import json
import os
from dataclasses import dataclass, field

from .fileverify import ManifestError, verify


class NotVerified(Exception):
    """Raised when a detector is asked to run although it is not verified/validated."""
    def __init__(self, detector_id: str, state: str, reasons: list[str]):
        self.detector_id, self.state, self.reasons = detector_id, state, reasons
        super().__init__(f"{detector_id}: {state}: " + "; ".join(reasons))


@dataclass(frozen=True)
class DetectorSpec:
    id: str
    name: str
    task: str                                  # always "ai_generation_detection" here (never manipulation localisation)
    repo: str
    description: str
    license_claimed: str                       # a claim from a README/model card, not a verified licence
    required_files: tuple[tuple[str, str], ...]  # (file, why it is needed)
    runtime_modules: tuple[str, ...]
    outputs_claimed: str                       # claims by the authors; none is verified by Rafidain
    validated: bool = False                    # True only after adapter validation + sealed benchmark; no adapter has it
    localization_verified: bool = False
    blockers: tuple[str, ...] = field(default_factory=tuple)


DETECTORS: tuple[DetectorSpec, ...] = (
    DetectorSpec(
        id="raiw_vits", name="RAIW source-classify (ViT-S/16 ONNX, GitHub variant)", task="ai_generation_detection",
        repo="https://github.com/wiltodelta/raiw-source-classify",
        description="Claimed: synthetic yes/no probability, provider and version attribution, optional patch map. All claims unverified.",
        license_claimed="Apache-2.0 (README claim; LICENSE not read)",
        required_files=(("LICENSE", "licence text"), ("pyproject.toml", "dependency versions"), ("multi-provider-source-v11.npz", "classifier weights (NumPy, allow_pickle=False)"),
                        ("raiw_vits.onnx", "ViT-S/16 ONNX graph (actual file name still unknown)"), ("raiw_source_classify_at_pinned_commit.zip", "code at a pinned commit")),
        runtime_modules=("onnxruntime", "numpy"),
        outputs_claimed="synthetic_probability; provider/version labels; 24x24 patch map (unverified)",
        blockers=("The ONNX file is not identified; the README and the Hugging Face cards describe different systems (v11 vs v12 inconsistency).",
                  "No upstream-published SHA-256 matched to a supplied file; no adapter validated against the documented architecture.",
                  "No sealed benchmark (parent- and cluster-level FPR, unseen-generator AUC) has been run."),
    ),
    DetectorSpec(
        id="commfor_vits", name="Community Forensics ViT-S/16 @384 (OwensLab official)", task="ai_generation_detection",
        repo="https://huggingface.co/OwensLab/commfor-model-384",
        description="Claimed: real-vs-fake score from a ViT-S trained on thousands of generators (CVPR 2025). Score only; no localisation.",
        license_claimed="MIT (Hugging Face metadata; code/dataset licences not read)",
        required_files=(("model.safetensors", "official weights"), ("config.json", "official config"), ("LICENSE_Community-Forensics.txt", "code licence"),
                        ("Community-Forensics_at_pinned_commit.zip", "official code: architecture and preprocessing")),
        runtime_modules=("onnxruntime", "numpy"),
        outputs_claimed="real/fake score",
        blockers=("Official weights and their upstream SHA-256 are not in this installation; ONNX route (own verified export) not available.",
                  "Architecture/preprocessing code not verified; no adapter validated; no sealed benchmark."),
    ),
)
BY_ID = {d.id: d for d in DETECTORS}


def model_dir(data_dir: str, detector_id: str) -> str:
    return os.path.join(data_dir, "detector_models", detector_id)


def status(spec: DetectorSpec, data_dir: str) -> dict:
    """Availability of one detector. Reads files only to hash them; never imports model code, never downloads."""
    d = model_dir(data_dir, spec.id)
    man = os.path.join(d, "manifest.json")
    reasons: list[str] = []
    files_verified, file_status = False, []
    if not os.path.isfile(man):
        reasons.append("no manifest.json in the detector folder: files not supplied/verified")
    else:
        try:
            rep = verify(man, d)
            files_verified, file_status = rep["ok"], [{"path": f["path"], "status": f["status"]} for f in rep["files"]]
            if not files_verified:
                reasons.append("file verification failed (missing file, missing/incorrect upstream hash, symlink, or pickle-format weights)")
        except ManifestError as e:
            reasons.append("manifest invalid: " + "; ".join(e.errors[:3]))
    runtime_ok = all(importlib.util.find_spec(m) is not None for m in spec.runtime_modules)
    if not spec.validated:
        reasons.append("adapter not validated against the documented architecture and sealed benchmark not passed")
    if not runtime_ok:
        reasons.append("runtime not importable: " + ", ".join(m for m in spec.runtime_modules if importlib.util.find_spec(m) is None))
    if files_verified and runtime_ok and spec.validated:
        state = "ready"
    elif files_verified and not runtime_ok:
        state = "runtime_unavailable"
    else:
        state = "not_verified"
    return {"id": spec.id, "name": spec.name, "task": spec.task, "repo": spec.repo, "description": spec.description, "license_claimed": spec.license_claimed,
            "license_verified": False, "state": state, "reasons": reasons, "blockers": list(spec.blockers), "files_verified": files_verified,
            "required_files": [{"file": f, "why": w} for f, w in spec.required_files], "file_status": file_status, "folder": f"detector_models/{spec.id}/",
            "runtime_modules": list(spec.runtime_modules), "runtime_importable": runtime_ok, "validated": spec.validated,
            "localization_verified": spec.localization_verified, "outputs_claimed": spec.outputs_claimed,
            "note": "Claims are the authors' and unverified here. No score, probability or heat map is produced by Rafidain for this detector."}


def all_status(data_dir: str) -> list[dict]:
    return [status(s, data_dir) for s in DETECTORS]


def analyze(detector_id: str, data_dir: str, image_path: str) -> dict:
    """The only entry point for running a detector. Refuses unless the detector is fully ready; no adapter currently is."""
    spec = BY_ID.get(detector_id)
    if spec is None:
        raise KeyError(detector_id)
    st = status(spec, data_dir)
    if st["state"] != "ready":
        raise NotVerified(detector_id, st["state"], st["reasons"])
    raise NotVerified(detector_id, "not_verified", ["no validated adapter implementation exists in this release"])   # defensive: unreachable while validated=False


def manifest_template(detector_id: str) -> dict:
    spec = BY_ID[detector_id]
    return {"candidate": spec.name, "files": [{"path": f, "role": "weights" if f.endswith((".npz", ".onnx", ".safetensors")) else "license" if "LICENSE" in f else "code" if f.endswith(".zip") else "config",
                                               "sha256": None, "source_url": "UNKNOWN: copy the upstream-published SHA-256 and URL"} for f, _ in spec.required_files]}


__all__ = ["DETECTORS", "BY_ID", "DetectorSpec", "NotVerified", "status", "all_status", "analyze", "model_dir", "manifest_template", "json"]
