"""Single source of truth for how machine-learning components are disclosed (reports, API, UI, docs tests).

Rafidain has two kinds of analysis components:
  * classical engines: hand-written signal-processing / statistical rules (no trained parameters);
  * ML engines: components whose decision rule was learned from labelled data. Currently only ``fusion``
    (gradient boosting on 83 numeric features taken from classical engines + residual statistics).
Third-party pretrained deep-learning detectors (the ``snowfx.ai`` catalogue) are a separate, third category; none is integrated.

Numbers below are copies of stored evaluation files and are cross-checked against them by tests/test_ml_disclosure.py.
Nothing here is computed at report time except the model-file hashes, which are read from the shipped manifest.
"""
from __future__ import annotations

import json
import os

MODEL_DIR = os.path.join(os.path.dirname(__file__), "learned", "models")
# The fusion pickles were written by this exact scikit-learn version (verified from the pickles themselves: state["_sklearn_version"]).
# Other versions can load them with a warning and still give wrong or unstable scores, so the engine refuses them (see engines/fusion.py).
SKLEARN_REQUIRED = "1.9.1"
SKLEARN_OVERRIDE_ENV = "SNOW_ALLOW_SKLEARN_MISMATCH"
ML_ENGINES = ("fusion",)
ML_FAMILY = {"fusion": "learned-fusion-of-classical-features"}

# Measured on CASIA 1.0 heldout (586 images, 319 manipulated / 267 authentic), frozen model, evaluated once.
HELDOUT = {"n": 586, "n_manipulated": 319, "n_authentic": 267,
           "full": {"auc": 0.919, "recall": 0.881, "recall_ci95": (0.841, 0.912), "fpr": 0.180, "fpr_ci95": (0.138, 0.230)},
           "content": {"auc": 0.767, "recall": 0.602, "recall_ci95": (0.547, 0.654), "fpr": 0.165, "fpr_ci95": (0.125, 0.214)}}
# External test (CocoGlide: 512 authentic + 512 GLIDE-inpainted, 256x256), frozen model, never used for training or thresholds.
EXTERNAL = {"dataset": "CocoGlide", "n": 1024, "full": {"auc": 0.518, "recall": 0.014, "fpr": 0.018},
            "content": {"auc": 0.514, "recall": 0.070, "fpr": 0.055}}

TEXT = {
    "en": {
        "scope": ("Application-level integrity controls only (SHA-256/512 verification, write-once storage, hash-chained audit log). "
                  "This report is not a legally certified chain-of-custody record and makes no claim of legal admissibility. "
                  "'No Anomaly Detected' never establishes that an image is original. "
                  "Most engines are classical signal-processing/statistical methods with no trained parameters. "
                  "The 'fusion' engine is the exception: it is an EXPERIMENTAL machine-learning model (gradient boosting trained on CASIA 1.0). "
                  "Where it was run, it is reported in its own section with its validation figures and limits; it is not independent of the classical engines "
                  "(its inputs are their measurements). No third-party pretrained deep-learning detector is integrated, so no such results appear here."),
        "ml_title": "Machine-learning analysis (experimental, separate from classical engines)",
        "ml_intro": ("The 'fusion' engine is a trained model, not a rule-based detector. It reads 83 numeric measurements derived from seven classical engines "
                     "plus residual statistics of the image re-encoded to JPEG q90, and outputs an image-level score. It does not localise edits. "
                     "Its score is not a probability and is not calibrated."),
        "ml_no_fusion": "The machine-learning 'fusion' engine was not run on this evidence.",
        "ai_none": ("No third-party pretrained AI-detector results: none is integrated in this build (see docs/AI_MODELS.md). "
                    "The experimental machine-learning fusion engine, if run, is reported in its own section above."),
        "classical": "Classical forensic analysis (rule/statistics-based, no trained parameters)",
        "ml_kind": "machine learning (experimental)", "classical_kind": "classical",
        "ui_notice": ("Findings are technical observations. 'No Anomaly Detected' is never proof of originality, and no authenticity score is computed. "
                      "Most engines are classical (no trained parameters); the 'fusion' engine is an experimental machine-learning model and is labelled as such. "
                      "No third-party AI detector is integrated in this build."),
        "ui_ai_layers": "None available: no third-party AI detector is integrated. The experimental ML 'fusion' engine gives an image-level score only and has no map.",
    },
    "ar": {
        "scope": ("ضوابط سلامة على مستوى التطبيق فقط (التحقق من SHA-256/SHA-512، تخزين لا يُعدَّل، سجل تدقيق مترابط بالتجزئة). "
                  "هذا التقرير ليس سجل حيازة معتمداً قانونياً ولا يدّعي قبولاً قضائياً. عبارة «لم يُكتشف شذوذ» لا تثبت أن الصورة أصلية. "
                  "معظم المحركات طرق كلاسيكية لمعالجة الإشارة والإحصاء دون معاملات مُدرَّبة. "
                  "محرك «الدمج» (fusion) استثناء: هو نموذج تعلّم آلي تجريبي (تعزيز تدرّجي دُرّب على CASIA 1.0). "
                  "وعند تشغيله يُعرض في قسم مستقل مع أرقام التحقق وحدوده، وهو ليس مستقلاً عن المحركات الكلاسيكية لأن مدخلاته قياساتها. "
                  "لم يُدمج أي كاشف تعلّم عميق جاهز من جهة ثالثة، لذلك لا تظهر نتائج منه هنا."),
        "ml_title": "تحليل التعلّم الآلي (تجريبي، منفصل عن المحركات الكلاسيكية)",
        "ml_intro": ("محرك «الدمج» نموذج مُدرَّب وليس كاشفاً قائماً على قواعد. يقرأ ٨٣ قياساً رقمياً مشتقاً من سبعة محركات كلاسيكية "
                     "إضافة إلى إحصاءات بقايا الصورة بعد إعادة ترميزها JPEG بجودة ٩٠، ويُخرج درجة للصورة كلها. لا يحدّد موضع التعديل. "
                     "درجته ليست احتمالاً وغير معايَرة."),
        "ml_no_fusion": "لم يُشغَّل محرك «الدمج» للتعلّم الآلي على هذا الدليل.",
        "ai_none": ("لا توجد نتائج من كواشف ذكاء اصطناعي جاهزة من جهة ثالثة: لم يُدمج أي منها في هذا الإصدار (انظر docs/AI_MODELS.md). "
                    "ويُعرض محرك الدمج التجريبي للتعلّم الآلي، إن شُغّل، في قسمه المستقل أعلاه."),
        "classical": "التحليل الجنائي الكلاسيكي (قائم على قواعد وإحصاء، دون معاملات مُدرَّبة)",
        "ml_kind": "تعلّم آلي (تجريبي)", "classical_kind": "كلاسيكي",
        "ui_notice": ("النتائج ملاحظات تقنية. عبارة «لم يُكتشف شذوذ» ليست دليلاً على الأصالة ولا تُحسب أي درجة أصالة. "
                      "معظم المحركات كلاسيكية (دون معاملات مُدرَّبة)؛ أما محرك «الدمج» فهو نموذج تعلّم آلي تجريبي ويُوسَم بذلك. "
                      "لم يُدمج أي كاشف ذكاء اصطناعي من جهة ثالثة في هذا الإصدار."),
        "ui_ai_layers": "لا يوجد: لم يُدمج أي كاشف ذكاء اصطناعي من جهة ثالثة. محرك «الدمج» التجريبي يعطي درجة للصورة كلها فقط ولا خريطة له.",
    },
}


def sklearn_status() -> dict:
    """Runtime check shown in the Model Center and diagnostics (read-only; no model is loaded)."""
    try:
        import sklearn
        v = sklearn.__version__
    except ImportError:
        v = None
    return {"required": SKLEARN_REQUIRED, "installed": v, "ok": v == SKLEARN_REQUIRED,
            "override_env": SKLEARN_OVERRIDE_ENV, "override_active": os.environ.get(SKLEARN_OVERRIDE_ENV) == "1"}


def is_ml(engine: str) -> bool:
    return engine in ML_ENGINES


def kind_of(engine: str) -> str:
    return "ml" if is_ml(engine) else "classical"


def fusion_card() -> dict:
    """Model card for the fusion engine. Hashes/thresholds come from the shipped manifest (never invented)."""
    try:
        with open(os.path.join(MODEL_DIR, "manifest.json"), encoding="utf-8") as fh:
            man = json.load(fh)
        models = {k: {"file": v["file"], "sha256": v["sha256"], "threshold": round(v["threshold"], 4), "n_features": v["n_features"],
                      "trained_on": v["trained_on"]} for k, v in man["models"].items()}
        n_features = len(man["features"]); pre = man.get("preprocess", "")
    except (OSError, ValueError, KeyError):
        models, n_features, pre = {}, None, ""
    return {
        "engine": "fusion", "kind": "ml", "status": "experimental",
        "algorithm": "scikit-learn HistGradientBoostingClassifier (max_depth=3, 200 iterations), two variants: 'full' and 'content'",
        "inputs": f"{n_features} numeric features from 7 classical engines + residual statistics; image first re-encoded: {pre}",
        "training_data": "CASIA 1.0 development split, 1135 images (group-aware split: an original and its forgeries never cross dev/heldout)",
        "models": models,
        "score_is_calibrated_probability": False,
        "output": "image-level score and threshold decision; no localisation",
        "applicable_range": "128-768 px on the long side; larger images are reported Inconclusive",
        "heldout_casia1": HELDOUT, "external_test": EXTERNAL,
        "not_established": ["Performance on phone photographs, social-media re-saves, screenshots, documents or images above 768 px.",
                            "Detection of AI-inpainted content (external test is at chance level).",
                            "Any real-world accuracy: the figures are from one old dataset and must not be quoted as such.",
                            "Leakage-free dev cross-validation: bench/results_real/fusion_cv_dev.json (AUC 0.965) predates JPEG equalisation "
                            "and is shown to be leaky (file-property baseline AUC 0.996); do not cite it."],
        "independence": "Inputs are measurements of the classical engines, so its agreement with them is not independent corroboration.",
    }
