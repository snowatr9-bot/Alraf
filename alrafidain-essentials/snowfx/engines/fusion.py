"""F1: learned fusion of the classical engines' measurements (EXPERIMENTAL).

A MACHINE-LEARNING model (gradient boosting trained on CASIA 1.0, dev split, 1135 images; not a rule-based detector) that reads numeric
measurements of seven classical engines, so it is not independent of them. It gives an image-level score only: no localisation. The image is first re-encoded to JPEG q90
(the same preprocessing used in training, which removes file-saving differences between authentic and tampered
CASIA files). Two variants are reported separately: 'full' (includes compression-history cues) and 'content'.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile

import numpy as np
from PIL import Image

from ..core.engine import BaseEngine, RunContext, UnsupportedInput, register
from ..core.models import Status

MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "learned", "models")
MAX_SIDE = 768
VALIDATION = {"full": "held-out CASIA 1.0 (586 images): detects 88.1% of manipulated, false alarm on 18.0% of authentic",
              "content": "held-out CASIA 1.0 (586 images): detects 60.2% of manipulated, false alarm on 16.5% of authentic"}


def sklearn_check():
    """Return (version, mismatch_note|None). Raises UnsupportedInput on a version other than the one the models were trained with,
    unless the operator explicitly sets SNOW_ALLOW_SKLEARN_MISMATCH=1 (then the mismatch is reported in the result)."""
    import sklearn
    from .. import disclosure as D
    v = sklearn.__version__
    if v == D.SKLEARN_REQUIRED:
        return v, None
    note = f"scikit-learn {v} is installed but the fusion models were trained and validated with {D.SKLEARN_REQUIRED}; scores may be wrong or unstable."
    if os.environ.get(D.SKLEARN_OVERRIDE_ENV) == "1":
        return v, note + f" ({D.SKLEARN_OVERRIDE_ENV}=1 is set: running anyway.)"
    raise UnsupportedInput(note + f" Install scikit-learn=={D.SKLEARN_REQUIRED} (see requirements.txt). The engine refuses to run rather than risk silent errors.")


def load_models(model_dir: str = MODEL_DIR):
    import warnings
    import joblib
    with open(os.path.join(model_dir, "manifest.json"), encoding="utf-8") as fh:
        manifest = json.load(fh)
    out = {}
    for name, m in manifest["models"].items():
        path = os.path.join(model_dir, m["file"])
        with open(path, "rb") as fh:
            blob = fh.read()
        if hashlib.sha256(blob).hexdigest() != m["sha256"]:
            raise UnsupportedInput(f"Model file {m['file']} does not match its recorded SHA-256; refusing to load it.")
        with warnings.catch_warnings():
            try:
                from sklearn.exceptions import InconsistentVersionWarning
                warnings.simplefilter("error", InconsistentVersionWarning)
            except ImportError:
                pass
            try:
                out[name] = joblib.load(path)
            except Warning as w:      # a version-inconsistency warning is a refusal, never silently accepted
                raise UnsupportedInput(f"Model {m['file']} was written by a different scikit-learn version: {w}") from w
    return manifest, out


class FusionEngine(BaseEngine):
    name = "fusion"
    version = "1.0.0"
    input_requirements = f"Raster image, 128 px minimum side, {MAX_SIDE} px maximum side (training range); scikit-learn installed."
    default_params = {}
    limitations = [
        "EXPERIMENTAL. Trained and validated only on CASIA 1.0 (small 384x256 JPEG images, one tampering workflow); behaviour on phone photos, social-media re-saves, screenshots or documents is untested.",
        "EXTERNAL TEST (CocoGlide, 512 real + 512 GLIDE-inpainted, 256x256, frozen model): AUC 0.52 (full) / 0.51 (content), i.e. chance level. It does not detect AI inpainting.",
        "MACHINE-LEARNING component: the decision rule was learned from labelled data (see docs/FUSION.md). It is reported separately from the classical engines and is not independent of them (its inputs are their measurements).",
        "The score is a model output, not a calibrated probability, and the validation rates are measured on one dataset only.",
        "Do not cite bench/results_real/fusion_cv_dev.json (AUC 0.965): it predates JPEG equalisation and is leaky (a file-property baseline scores 0.996). Cite only the heldout and external figures above.",
        "The 'full' variant uses compression-history cues; images that were re-compressed for innocent reasons (messaging apps) may be flagged.",
        "No localisation: it says nothing about where an edit is.",
        "Images larger than 768 px are outside the training range and are reported as Inconclusive.",
    ]

    def _run(self, ctx: RunContext, p):
        try:
            import sklearn  # noqa: F401
        except ImportError as e:
            raise UnsupportedInput("scikit-learn is not installed.") from e
        sk_version, sk_note = sklearn_check()
        from ..learned.features import extract
        with Image.open(ctx.path) as im:
            w, h = im.size
            im = im.convert("RGB")
            M = ("Image re-encoded to JPEG q90 4:4:4, 83 numeric features from 7 classical engines + residual statistics, "
                 "gradient-boosting classifier trained on CASIA 1.0 dev split; thresholds fixed on dev cross-validation.")
            if min(w, h) < 128:
                raise UnsupportedInput("Image smaller than 128x128.")
            if max(w, h) > MAX_SIDE:
                return {"size": [w, h]}, [self.finding(ctx, Status.INCONCLUSIVE,
                    f"Image is {w}x{h}; the model was trained on images up to {MAX_SIDE}px and is not applicable here.",
                    methodology=M, measurements={"size": [w, h], "max_side": MAX_SIDE})]
            ctx.progress(0.1, "re-encoding")
            with tempfile.TemporaryDirectory() as tmp:
                q = os.path.join(tmp, "q90.jpg")
                im.save(q, "JPEG", quality=90, subsampling=0)
                ctx.progress(0.2, "extracting features")
                feats = extract(q)
        manifest, models = load_models()
        names = manifest["features"]
        x = np.array([[feats.get(k, 0.0) for k in names]])
        findings, raw = [], {"size": [w, h], "variants": {}, "sklearn_version": sk_version}
        for v, bundle in models.items():
            score = float(bundle["model"].predict_proba(x[:, bundle["idx"]])[:, 1][0])
            thr = float(bundle["threshold"])
            raw["variants"][v] = {"score": score, "threshold": thr}
            meas = {"variant": v, "score": round(score, 3), "threshold": round(thr, 3), "validation": VALIDATION[v], "sklearn_version": sk_version}
            if sk_note:
                meas["version_warning"] = sk_note
            if score >= thr:
                findings.append(self.finding(ctx, Status.ANOMALY,
                    f"{v}: model score {score:.2f} is at or above the {thr:.2f} threshold.",
                    interpretation="Features resemble those of manipulated CASIA images. This is a statistical resemblance, not proof of tampering.",
                    methodology=M, measurements=meas, params=p))
            else:
                findings.append(self.finding(ctx, Status.NO_ANOMALY,
                    f"{v}: model score {score:.2f} is below the {thr:.2f} threshold.", methodology=M, measurements=meas, params=p))
        ctx.progress(1.0, "done")
        return raw, findings


register(FusionEngine())
