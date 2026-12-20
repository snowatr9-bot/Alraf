"""Phase 2: the ML 'fusion' engine must be disclosed accurately everywhere (reports, API, UI strings, docs)."""
import hashlib
import json
import os
import re
import subprocess
import time

import pytest
from PIL import Image

from snowfx import disclosure as D
from snowfx.jobs.queue import JobManager
from snowfx.reports import builder
from tests.conftest import synth_scene

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
read = lambda *p: open(os.path.join(ROOT, *p), encoding="utf-8").read()
FORBIDDEN = [r"use no AI/?ML", r"\(no AI/ML\)", r"\(no AI\)", r"no AI/ML", r"بدون ذكاء اصطناعي\)", r"تجريبي.*لا تستخدم الذكاء الاصطناعي"]


def test_numbers_match_stored_evaluation_files():
    h = json.load(open(os.path.join(ROOT, "bench/results_real/fusion_heldout.json")))
    for v in ("full", "content"):
        assert D.HELDOUT[v]["auc"] == h[v]["auc"] and D.HELDOUT[v]["recall"] == h[v]["recall"] and D.HELDOUT[v]["fpr"] == h[v]["fpr"]
        assert list(D.HELDOUT[v]["recall_ci95"]) == h[v]["recall_ci95"] and list(D.HELDOUT[v]["fpr_ci95"]) == h[v]["fpr_ci95"]
        assert h[v]["tp"] + h[v]["fn"] == D.HELDOUT["n_manipulated"] and h[v]["fp"] + h[v]["tn"] == D.HELDOUT["n_authentic"]
    e = json.load(open(os.path.join(ROOT, "bench/results_real/external_cocoglide.json")))
    for v in ("full", "content"):
        assert D.EXTERNAL[v]["auc"] == e[v]["auc"] and D.EXTERNAL[v]["recall"] == e[v]["recall"] and D.EXTERNAL[v]["fpr"] == e[v]["fpr"]
        assert e[v]["tp"] + e[v]["fn"] + e[v]["fp"] + e[v]["tn"] == D.EXTERNAL["n"]


def test_model_card_hashes_are_the_real_file_hashes_and_models_unchanged():
    card = D.fusion_card()
    assert set(card["models"]) == {"full", "content"} and card["score_is_calibrated_probability"] is False
    for v, m in card["models"].items():
        blob = open(os.path.join(D.MODEL_DIR, m["file"]), "rb").read()
        assert hashlib.sha256(blob).hexdigest() == m["sha256"]
    # the frozen baseline hashes (Phase 1 restore point): models must not have been replaced
    assert card["models"]["full"]["sha256"] == "bfb8007580c32d61413482f94a129904c107f1e5002767bd5f1a2d1fedae732c"
    assert card["models"]["content"]["sha256"] == "a4cf9c76c4095a3ae1702a57ad339d3476ba4d8820a106b1bcc0d6af6a5dfb36"


def test_scope_notices_disclose_ml_in_both_languages():
    assert "machine-learning" in builder.SCOPE_NOTICE and "fusion" in builder.SCOPE_NOTICE and "EXPERIMENTAL" in builder.SCOPE_NOTICE
    assert "التعلّم الآلي" in builder.SCOPE_NOTICE_AR or "تعلّم آلي" in builder.SCOPE_NOTICE_AR
    assert "fusion" in builder.SCOPE_NOTICE_AR
    for lang in ("en", "ar"):
        for k, v in builder.L10N[lang].items():
            for pat in FORBIDDEN:
                assert not re.search(pat, str(v)), (lang, k, pat)


def test_no_stale_no_ml_claims_in_code_ui_or_current_docs():
    files = ["README.md", "docs/STATUS.md", "docs/KNOWN_LIMITATIONS.md", "docs/architecture.md", "docs/api.md", "docs/user_manual.md",
             "docs/AI_MODELS.md", "docs/FUSION.md", "web/js/modules.js", "web/js/pages2.js", "web/js/i18n.js", "web/js/locale_ar.js", "web/js/sections.js", "web/js/help.js",
             "snowfx/ai/registry.py", "snowfx/ai/__init__.py", "snowfx/correlation.py", "snowfx/api/app.py", "snowfx/reports/builder.py"]
    for f in files:
        txt = read(*f.split("/"))
        for pat in FORBIDDEN + [r"13 classical forensic engines", r"Classical engines use no"]:
            assert not re.search(pat, txt), (f, pat)


def test_ui_strings_match_shared_text_and_have_arabic():
    i18n, modules, pages2 = read("web/js/i18n.js") + read("web/js/locale_ar.js") + read("web/js/locale_ar_more.js"), read("web/js/modules.js"), read("web/js/pages2.js")
    for key in ("ui_notice", "ui_ai_layers"):
        en, ar = D.TEXT["en"][key], D.TEXT["ar"][key]
        for js in (i18n,):
            assert json.dumps(en, ensure_ascii=False)[1:-1] in i18n and json.dumps(ar, ensure_ascii=False)[1:-1] in i18n
    assert json.dumps(D.TEXT["en"]["ui_notice"], ensure_ascii=False)[1:-1] in read("web/js/sections.js")
    assert json.dumps(D.TEXT["en"]["ui_ai_layers"], ensure_ascii=False)[1:-1] in pages2
    for k in ("Type", "Machine learning (experimental)", "Classical"):
        assert f'"{k}":' in i18n


def test_engines_api_marks_fusion_as_ml(store, user):
    jm = JobManager(store)
    eng = {e["name"]: e for e in jm.engines()}
    assert eng["fusion"]["kind"] == "ml" and eng["fusion"]["disclosure"]["status"] == "experimental"
    assert all(e["kind"] == "classical" and e["disclosure"] is None for n, e in eng.items() if n != "fusion")
    assert any("MACHINE-LEARNING" in x for x in eng["fusion"]["limitations"])
    assert any("fusion_cv_dev" in x for x in eng["fusion"]["limitations"])


@pytest.fixture
def investigation(store, user, tmp_path):
    inv = store.create_investigation(user, "ML-1", "ml disclosure")
    p = tmp_path / "e.jpg"; Image.fromarray(synth_scene(384, 256, 4)).save(p, quality=85)
    ev = store.ingest(user, inv, str(p), "e.jpg")
    jm = JobManager(store)
    jobs = jm.submit_batch(user, ["copy_move", "fusion"], [ev["id"]])
    t0 = time.time()
    while any(j.state in ("queued", "running") for j in jobs) and time.time() - t0 < 200:
        time.sleep(0.2)
    assert all(j.state == "completed" for j in jobs), [(j.engine, j.state) for j in jobs]
    return inv


def _text(pdf):
    return subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True, check=True).stdout


@pytest.mark.skipif(subprocess.run(["which", "pdftotext"], capture_output=True).returncode != 0, reason="pdftotext unavailable")
def test_english_pdf_has_separate_ml_section_and_no_no_ml_claim(store, user, investigation):
    t = re.sub(r"\s+", " ", _text(builder.write_pdf(store, user, investigation, "n", lang="en")))
    assert "Machine-learning analysis (experimental" in t and "Model card" in t and "bfb8007580c32d61413482f94a129904c107f1e5002767bd5f1a2d1fedae732c" in t
    assert "machine learning (experimental)" in t and "[classical]" in t
    assert "AUC 0.919" in t and "chance level" in t and "Calibrated probability no" in t
    assert "no AI/ML" not in t and "no AI)" not in t
    assert t.index("Classical forensic analysis") < t.index("copy_move v") < t.index("Machine-learning analysis") < t.index("fusion v1.0.0")   # fusion not under classical


@pytest.mark.skipif(subprocess.run(["which", "pdftotext"], capture_output=True).returncode != 0, reason="pdftotext unavailable")
def test_arabic_pdf_builds_with_ml_section(store, user, investigation):
    pdf = builder.write_pdf(store, user, investigation, "ملاحظة", lang="ar")
    raw = open(pdf, "rb").read()
    assert raw.startswith(b"%PDF") and b"/FontFile2" in raw
    t = _text(pdf)
    assert "bfb8007580c32d61413482f94a129904c107f1e5002767bd5f1a2d1fedae732c" in t.replace(" ", "").replace("\n", "")
    from snowfx.reports import arabic
    from fontTools.ttLib import TTFont
    cmap = TTFont(os.path.join(builder.FONT_DIR, "DejaVuSans.ttf")).getBestCmap()
    for lang_text in D.TEXT["ar"].values():
        for ch in arabic.display_line(lang_text, 1):
            assert ord(ch) in cmap or ch == "\n", hex(ord(ch))


def test_json_report_and_correlation_disclose_ml(store, user, investigation):
    d = json.loads(open(builder.write_json(store, user, investigation, "x"), encoding="utf-8").read())
    assert d["ml_disclosure"]["fusion"]["status"] == "experimental" and "machine-learning" in d["scope_notice"]
    e = d["evidence"][0]
    assert {a["engine"] for a in e["analyses"]} == {"copy_move", "fusion"}          # results preserved, nothing removed
    c = e["correlation"]
    assert c["classical"]["engines"]["fusion"]["kind"] == "ml" and c["classical"]["engines"]["copy_move"]["kind"] == "classical"
    assert c["ml"]["engines"] == ["fusion"] and c["ai"]["layers"] == [] and e["ai_results"] == []
    assert any("fusion" in x for x in c["limitations"])
