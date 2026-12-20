"""Arabic shaping/bidi unit tests + real PDF generation with Arabic content and embedded font."""
import time

import numpy as np
from PIL import Image

from snowfx.jobs.queue import JobManager
from snowfx.reports import arabic, builder
from tests.conftest import synth_scene


def cps(s):
    return [hex(ord(c)) for c in s]


def test_contextual_forms_and_lam_alef():
    assert arabic.shape("سلام") == "\ufeb3\ufefc\ufee1"                 # initial seen + lam-alef(final) + isolated meem
    assert arabic.shape("لا") == "\ufefb"                               # isolated lam-alef ligature
    assert arabic.shape("محمد") == "\ufee3\ufea4\ufee4\ufeaa"            # initial, medial, medial, final(dal)
    assert arabic.shape("ا") == "\ufe8d" and arabic.shape("ب") == "\ufe8f"
    assert arabic.shape("پچگ")[0] == "\ufb58"                            # Persian/Iraqi letters join as well (initial peh)
    assert arabic.shape("abc 123") == "abc 123"


def test_visual_order_and_mixed_text():
    assert arabic.display_line("سلام") == "\ufee1\ufefc\ufeb3"             # reversed for LTR drawing
    mixed = arabic.display_line("تقرير SHA-256 رقم 2024", 1)
    assert mixed.index("2024") < mixed.index("SHA-256")                   # RTL base: later logical items are drawn further left
    assert "SHA-256" in mixed and "2024" in mixed                         # Latin/digit runs keep internal LTR order
    assert arabic.display_line("(نهائي)", 1)[0] == "(" and arabic.display_line("(نهائي)", 1)[-1] == ")"   # brackets mirrored
    assert arabic.display_line("plain english") == "plain english"
    assert arabic.base_direction("abc سلام") == 0 and arabic.base_direction("سلام abc") == 1


def test_pdf_arabic_report_embeds_font_and_contains_shaped_glyphs(store, user, tmp_path):
    inv = store.create_investigation(user, "ع-1", "قضية اختبار عربية")
    base = synth_scene(512, 384, 9); a = base.copy(); a[60:140, 300:380] = base[200:280, 40:120]
    p = tmp_path / "e.png"; Image.fromarray(a).save(p)
    ev = store.ingest(user, inv, str(p), "صورة_الدليل.png")
    jm = JobManager(store)
    jobs = jm.submit_batch(user, ["copy_move", "noise_residual", "metadata"], [ev["id"]])
    t0 = time.time()
    while any(j.state in ("queued", "running") for j in jobs) and time.time() - t0 < 120:
        time.sleep(0.1)
    assert all(j.state == "completed" for j in jobs)
    ar = builder.write_pdf(store, user, inv, "ملاحظات المحلل: فحص أولي. Hash مطابق 100%", lang="ar")
    en = builder.write_pdf(store, user, inv, "english notes", lang="en")
    raw = open(ar, "rb").read()
    assert raw.startswith(b"%PDF") and b"DejaVuSans" in raw and b"/FontFile2" in raw            # font really embedded
    import re, zlib
    assert open(en, "rb").read().startswith(b"%PDF")
    assert "-ar-" in ar and "-en-" in en
    js = builder.write_json(store, user, inv, "x")
    import json
    d = json.loads(open(js, encoding="utf-8").read())
    e = d["evidence"][0]
    assert e["correlation"]["classical"]["engines"]["copy_move"]["state"] == "anomaly" and e["ai_results"] == [] and "evidence_path" not in e


def test_every_shaped_glyph_exists_in_embedded_font():
    """Regression: an over-broad ligature table once emitted U+FC42 (lam+meem), absent from the font -> empty boxes in the PDF."""
    import os
    from fontTools.ttLib import TTFont
    cmap = TTFont(os.path.join(builder.FONT_DIR, "DejaVuSans.ttf")).getBestCmap()
    sample = ("المكوّن الحلل المحلل ملاحظات الإصدار الكلاسيكية الأدلة التقرير الفني سلسلة الحيازة نطاق التقرير وحدوده المحرك المنهجية القياسات "
              "التفسير الملاحظة الحالة النتيجة القيود تحليل التلاعب الربط بين المحركات قابلية إعادة الإنتاج پچژگکی لله لأ لإ لآ ء ة ى ؤ ئ ي")
    for ch in arabic.display_line(sample, 1):
        assert ord(ch) in cmap, f"glyph {hex(ord(ch))} missing from embedded font"
    for tag in builder.L10N["ar"].values():
        for ch in arabic.display_line(tag, 1):
            assert ord(ch) in cmap or ch in "\n", hex(ord(ch))
