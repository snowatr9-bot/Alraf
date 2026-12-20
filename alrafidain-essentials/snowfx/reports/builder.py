"""Forensic report generation (JSON + PDF). Everything is read from stored, hash-bound results;
nothing is recomputed or summarised into a score. Observations and interpretations are printed in
separate labelled fields."""
from __future__ import annotations

import hashlib
import json
import os
import platform
import shutil
from datetime import datetime, timezone

from .. import __version__
from ..correlation import correlate
from ..evidence.store import IntegrityError, Store

from .. import disclosure as D

SCOPE_NOTICE = D.TEXT["en"]["scope"]
SCOPE_NOTICE_AR = D.TEXT["ar"]["scope"]
L10N = {
    "en": {"title": "Al-Rafidain Essentials - Image Lab - Technical Report", "case": "Case", "generated": "Generated (UTC)", "scope": "Scope and limitations of this report",
           "audit": "Audit log chain verification", "software": "Software versions", "component": "Component", "version": "Version", "notes": "Analyst notes",
           "evidence": "Evidence", "field": "Field", "value": "Value", "size": "Size (bytes)", "acquired": "Acquired (UTC)", "evnotes": "Notes",
           "custody": "Chain of custody events (application-level)", "utc": "UTC", "event": "Event", "actor": "Actor", "detail": "Detail",
           "classical": D.TEXT["en"]["classical"], "ml": D.TEXT["en"]["ml_title"], "ml_intro": D.TEXT["en"]["ml_intro"], "ml_none": D.TEXT["en"]["ml_no_fusion"], "ml_card": "Model card", "kind": "Component type", "manip": "Manipulation analysis", "finding": "Finding", "status": "Status",
           "obs": "Observation (measured)", "interp": "Interpretation (hedged)", "method": "Methodology", "meas": "Measurements", "regions": "Regions (x,y,w,h)",
           "limits": "Limitations", "caveat": "Caveat", "item": "Item", "content": "Content", "params": "Parameters", "corr": "Cross-engine correlation (not a verdict)",
           "ai": "Third-party pretrained AI detectors (none integrated)", "ai_none": D.TEXT["en"]["ai_none"],
           "repro": "Reproducibility", "repro_t": "Each engine is deterministic: the same evidence bytes (hash above), engine version and parameters produce identical measurements. Re-run the engine from the stored parameters and compare the output hash.",
           "engtext": "Note: engine observation and interpretation texts are produced in English and are not translated.", "scope_text": SCOPE_NOTICE,
           "corr_none": "No overlapping regions were flagged by different engines.", "corr_map": "Correlation map: boxes are regions flagged by individual engines (colour = engine). Overlap is a pointer for inspection, not proof.",
           "conflict": "Engines that analysed the image without flagging this area", "indep": "Independent cue families", "corr_pairs": "Engine pairs sharing a cue", "not_inf": "Engines that could not give an informative result",
           "not_run": "Engines not run", "stale": "Results on different evidence bytes (stale)"},
    "ar": {"title": "أساسيات الرافدين - مختبر الصور - التقرير الفني", "case": "القضية", "generated": "تاريخ الإنشاء (UTC)", "scope": "نطاق التقرير وحدوده",
           "audit": "التحقق من سلسلة سجل التدقيق", "software": "إصدارات البرمجيات", "component": "المكوّن", "version": "الإصدار", "notes": "ملاحظات المحلل",
           "evidence": "الدليل", "field": "الحقل", "value": "القيمة", "size": "الحجم (بايت)", "acquired": "وقت الاستلام (UTC)", "evnotes": "ملاحظات",
           "custody": "أحداث سلسلة الحيازة (على مستوى التطبيق)", "utc": "التوقيت UTC", "event": "الحدث", "actor": "المنفّذ", "detail": "التفاصيل",
           "classical": D.TEXT["ar"]["classical"], "ml": D.TEXT["ar"]["ml_title"], "ml_intro": D.TEXT["ar"]["ml_intro"], "ml_none": D.TEXT["ar"]["ml_no_fusion"], "ml_card": "بطاقة النموذج", "kind": "نوع المكوّن", "manip": "تحليل التلاعب", "finding": "النتيجة", "status": "الحالة",
           "obs": "الملاحظة (مقاسة)", "interp": "التفسير (حذِر)", "method": "المنهجية", "meas": "القياسات", "regions": "المناطق (x,y,w,h)",
           "limits": "القيود", "caveat": "تنبيه", "item": "البند", "content": "المحتوى", "params": "المعاملات", "corr": "الربط بين المحركات (ليس حكماً)",
           "ai": "كواشف الذكاء الاصطناعي الجاهزة من جهة ثالثة (لم يُدمج أي منها)", "ai_none": D.TEXT["ar"]["ai_none"],
           "repro": "قابلية إعادة الإنتاج", "repro_t": "كل محرك حتمي: نفس بايتات الدليل (التجزئة أعلاه) ونفس إصدار المحرك والمعاملات تعطي قياسات متطابقة. أعد تشغيل المحرك بالمعاملات المخزنة وقارن تجزئة المخرجات.",
           "engtext": "ملاحظة: نصوص الملاحظات والتفسيرات الصادرة عن المحركات بالإنجليزية وغير مترجمة.", "scope_text": SCOPE_NOTICE_AR,
           "corr_none": "لم تُحدِّد محركات مختلفة مناطق متداخلة.", "corr_map": "خريطة الربط: المربعات مناطق حدّدها كل محرك (اللون = المحرك). التداخل مؤشر للفحص وليس دليلاً.",
           "conflict": "محركات حلّلت الصورة ولم تُشِر إلى هذه المنطقة", "indep": "عائلات الإشارات المستقلة", "corr_pairs": "أزواج محركات تشترك في إشارة", "not_inf": "محركات لم تعطِ نتيجة مفيدة",
           "not_run": "محركات لم تُشغَّل", "stale": "نتائج على بايتات دليل مختلفة (قديمة)"},
}
FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
SECTIONS = {
    "metadata": "Metadata findings", "file_structure": "File structure", "steganography": "Steganography findings",
    "prnu": "Camera and sensor analysis", "compare": "Image comparison",
}
MANIPULATION = {"ela", "copy_move", "splicing", "resampling", "double_jpeg", "noise_residual", "pixel_stats", "cfa"}


def _software() -> dict:
    import cv2, numpy, scipy, PIL
    try:
        import sklearn
        skl = sklearn.__version__
    except ImportError:
        skl = "not installed"
    return {"snowfx": __version__, "python": platform.python_version(), "numpy": numpy.__version__, "scikit-learn": skl,
            "scipy": scipy.__version__, "opencv": cv2.__version__, "pillow": PIL.__version__,
            "platform": platform.platform()}


def collect(store: Store, user: dict, investigation_id: int, analyst_notes: str = "") -> dict:
    """Gather report content. Requires read access to the investigation, and re-verifies every
    evidence file's SHA-256/SHA-512/size before anything is exported (IntegrityError if one fails)."""
    store.require_access(user, investigation_id, "read", "report")
    inv = next((i for i in store.list_investigations(user) if i["id"] == investigation_id), None)
    if inv is None:
        raise KeyError("investigation not found")
    ev_out = []
    for ev in store.list_evidence(user, investigation_id):
        chk = store.verify_evidence(user, ev["id"])      # logs custody + audit; hashes recomputed from disk
        if not chk["ok"]:
            raise IntegrityError(f"evidence {ev['evidence_no']} failed hash verification; export refused")
        analyses = []
        seen = set()
        for a in store.list_analyses(user, ev["id"]):          # newest first: keep latest per engine
            if a["engine"] in seen:
                continue
            seen.add(a["engine"])
            d = store.analysis_dir / a["result_rel_path"]
            result = json.loads((d / "result.json").read_text(encoding="utf-8"))
            analyses.append({"analysis_id": a["id"], "engine": a["engine"], "analysis_dir": str(d), "result": result})
        corr = correlate({"id": ev["id"], "evidence_no": ev["evidence_no"], "sha256": ev["sha256"]},
                         [dict(a["result"], analysis_id=a["analysis_id"]) for a in analyses])
        ev_out.append({"evidence": ev, "custody": store.custody_events(ev["id"]), "analyses": analyses, "correlation": corr,
                       "ai_results": [],   # AI results (when a model is integrated) are kept in this separate list, never in 'analyses'
                       "evidence_path": store.evidence_path(ev),
                       "integrity_verified_at_export": {"ok": True, "sha256": chk["computed_sha256"],
                                                        "sha512": chk["computed_sha512"]}})
    return {
        "report_generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "scope_notice": SCOPE_NOTICE, "ml_disclosure": {"fusion": D.fusion_card()}, "investigation": inv, "software": _software(),
        "audit_chain": store.verify_audit_chain(), "analyst_notes": analyst_notes, "evidence": ev_out,
    }


def _strip_paths(data: dict) -> dict:
    """Never expose internal server paths in exported reports."""
    out = json.loads(json.dumps(data, default=str))
    for e in out["evidence"]:
        e["evidence"].pop("stored_rel_path", None); e.pop("evidence_path", None)
        for a in e["analyses"]:
            a.pop("analysis_dir", None)
    return out


def write_json(store: Store, user: dict, investigation_id: int, notes: str = "") -> str:
    data = _strip_paths(collect(store, user, investigation_id, notes))
    blob = json.dumps(data, indent=2, sort_keys=True)
    data_hash = hashlib.sha256(blob.encode()).hexdigest()
    path = store.export_dir / f"report-{investigation_id}-{data_hash[:10]}.json"
    path.write_text(blob, encoding="utf-8", newline="\n")
    store.record_export(user, investigation_id, "report-json", str(path))
    return str(path)


_COLORS = ["#d62728", "#1f77b4", "#2ca02c", "#9467bd", "#ff7f0e", "#8c564b", "#e377c2", "#17becf"]


def _render_correlation_map(path: str, corr: dict, out_png: str) -> bool:
    """Original image with one coloured box per flagged region (colour = engine). Pure drawing of stored regions."""
    import cv2
    import numpy as np
    from ..engines.imgutil import load_rgb
    obs = corr["classical"]["observations"]
    if not obs:
        return False
    img = np.ascontiguousarray(load_rgb(path)).copy()
    engines = sorted({o["engine"] for o in obs})
    for o in obs:
        c = _COLORS[engines.index(o["engine"]) % len(_COLORS)].lstrip("#")
        rgb = tuple(int(c[k:k + 2], 16) for k in (0, 2, 4))
        r = o["region"]
        cv2.rectangle(img, (r["x"], r["y"]), (r["x"] + r["w"], r["y"] + r["h"]), rgb, max(2, img.shape[1] // 300))
    for k, e in enumerate(engines):
        c = _COLORS[k % len(_COLORS)].lstrip("#"); rgb = tuple(int(c[j:j + 2], 16) for j in (0, 2, 4))
        cv2.rectangle(img, (6, 6 + k * 22), (22, 20 + k * 22), rgb, -1)
        cv2.putText(img, e, (28, 19 + k * 22), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2, cv2.LINE_AA)
        cv2.putText(img, e, (28, 19 + k * 22), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA)
    from PIL import Image as PI
    PI.fromarray(img).save(out_png)
    return True


def write_pdf(store: Store, user: dict, investigation_id: int, notes: str = "", lang: str = "en") -> str:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT, TA_RIGHT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.pdfmetrics import stringWidth
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer,
                                    Table, TableStyle)
    from xml.sax.saxutils import escape as esc
    from . import arabic

    if lang not in L10N:
        lang = "en"
    T = L10N[lang]
    rtl_doc = lang == "ar"
    for nm, fn in (("SnowSans", "DejaVuSans.ttf"), ("SnowSans-Bold", "DejaVuSans-Bold.ttf")):
        if nm not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(nm, os.path.join(FONT_DIR, fn)))      # embedded (subset) in the PDF

    data = collect(store, user, investigation_id, notes)
    ss = getSampleStyleSheet()
    mk = lambda n, parent, **kw: ParagraphStyle(n, parent=ss[parent], **kw)
    H1, H2, H3 = mk("h1", "Heading1", fontName="SnowSans-Bold"), mk("h2", "Heading2", fontName="SnowSans-Bold"), mk("h3", "Heading3", fontName="SnowSans-Bold")
    B = mk("b", "BodyText", fontName="SnowSans", fontSize=8.5, leading=12)
    mono = mk("m", "BodyText", fontName="SnowSans", fontSize=7, leading=9.5)

    def P(text, style=B, width=None):
        """Paragraph. Text containing Arabic is wrapped by shaped width, shaped, bidi-reordered line by line and set as an
        explicit-line paragraph (alignment follows the text's base direction). Pure Latin text is passed through unchanged."""
        text = str(text)
        if not arabic.has_rtl(text):
            return Paragraph(esc(text), style)
        width = width or 175 * mm
        base = arabic.base_direction(text)
        lines = []
        for para in text.split("\n"):
            cur = ""
            for w in para.split(" "):
                cand = (cur + " " + w) if cur else w
                if cur and stringWidth(arabic.display_line(cand, base), style.fontName, style.fontSize) > width - 1:
                    lines.append(cur); cur = w
                else:
                    cur = cand
            lines.append(cur)
        html = "<br/>".join(esc(arabic.display_line(l, base)) for l in lines)
        return Paragraph(html, ParagraphStyle(style.name + ("R" if base else "L"), parent=style, alignment=TA_RIGHT if base else TA_LEFT))

    def H(text, style):            # headings: same logic, heading style
        return P(text, style, 175 * mm)

    def tbl(rows, widths):
        cells = [[P(c, B, w - 8) for c, w in zip(r, widths)] for r in rows]
        t = Table(cells, colWidths=widths, repeatRows=1)
        t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.3, colors.grey), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dde4ee")), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        return t

    out = store.export_dir / f"report-{investigation_id}-{lang}-{datetime.now(timezone.utc):%Y%m%dT%H%M%S%f}.pdf"
    doc = SimpleDocTemplate(str(out), pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=15 * mm, bottomMargin=15 * mm,
                            title=f"Forensic report {data['investigation']['case_number']}")
    inv = data["investigation"]
    s = [H(T["title"], H1), P(f"{T['case']}: {inv['case_number']} - {inv['title']}"), P(f"{T['generated']}: {data['report_generated_utc']}"),
         Spacer(1, 4 * mm), H(T["scope"], H2), P(T["scope_text"]), Spacer(1, 2 * mm),
         P(f"{T['audit']}: {'OK' if data['audit_chain']['ok'] else 'FAILED'} ({data['audit_chain']['entries']})")]
    if rtl_doc:
        s.append(P(T["engtext"]))
    s += [H(T["software"], H2), tbl([[T["component"], T["version"]]] + [[k, v] for k, v in data["software"].items()], [50 * mm, 125 * mm])]
    if notes:
        s += [H(T["notes"], H2), P(notes)]
    def render_result(a):
        r = a["result"]
        kind_lbl = D.TEXT[lang]["ml_kind"] if D.is_ml(r["engine"]) else D.TEXT[lang]["classical_kind"]
        # brackets around Arabic text mirror confusingly in mixed lines, so Arabic reports use a plain separator
        s.append(P(f"{r['engine']} v{r['version']}  [{r['exec_status']}]  " + (f"[{kind_lbl}]" if lang == "en" else f"|  {kind_lbl}"), H3))
        s.append(P(f"{T['params']}: {json.dumps(r['parameters'], sort_keys=True, default=str)[:400]}", mono))
        s.append(P(f"Evidence hash bound: {r['evidence_sha256'][:16]}...  Output hash: {r['output_sha256'][:16]}...  "
                   f"Time {r['processing_seconds']} s  Started {r['started_utc']}", mono))
        if r.get("error"):
            s.append(P(f"Error: {r['error']}"))
        for f in r["findings"]:
            rows = [[T["finding"], f["finding_id"]], [T["status"], f["status"]], [T["obs"], f["observation"]],
                    [T["interp"], f["interpretation"] or "-"], [T["method"], f["methodology"]],
                    [T["meas"], json.dumps(f["measurements"], sort_keys=True, default=str)[:600]],
                    [T["regions"], "; ".join(f"{g['x']},{g['y']},{g['w']},{g['h']}" for g in f["regions"][:12]) or "-"],
                    [T["limits"], " | ".join(f["limitations"])]]
            if f.get("caveat"):
                rows.append([T["caveat"], f["caveat"]])
            s.append(tbl([[T["item"], T["content"]]] + rows, [38 * mm, 137 * mm]))
            s.append(Spacer(1, 2 * mm))
        for art in r["artifacts"]:
            p = os.path.join(a["analysis_dir"], art["path"])
            if os.path.exists(p):
                from PIL import Image as PI
                w, h = PI.open(p).size
                sc = min(170 * mm / w, 90 * mm / h)
                s.append(KeepTogether([Image(p, w * sc, h * sc), P(f"{art['name']}: {art['legend']} Scale: {art['scale']}")]))

    tmpdir = store.export_dir / f".tmp-{secrets_token()}"
    tmpdir.mkdir()
    try:
        for item in data["evidence"]:
            ev = item["evidence"]
            s += [PageBreak(), H(f"{T['evidence']} {ev['evidence_no']} - {ev['original_name']}", H1),
                  tbl([[T["field"], T["value"]], ["SHA-256", ev["sha256"]], ["SHA-512", ev["sha512"]], [T["size"], ev["size_bytes"]],
                       [T["acquired"], ev["acquired_utc"]], [T["evnotes"], ev["notes"] or "-"]], [35 * mm, 140 * mm]),
                  H(T["custody"], H2),
                  tbl([[T["utc"], T["event"], T["actor"], T["detail"]]] + [[c["ts_utc"], c["event_type"], c["actor"], c["detail"][:140]] for c in item["custody"]],
                      [32 * mm, 32 * mm, 25 * mm, 86 * mm])]
            s.append(H(T["classical"], H1))
            groups: dict[str, list] = {T["manip"]: []}
            for a in item["analyses"]:
                if D.is_ml(a["engine"]):
                    continue            # ML engines get their own labelled section below
                g = T["manip"] if a["engine"] in MANIPULATION else SECTIONS.get(a["engine"], "Other analyses")
                groups.setdefault(g, []).append(a)
            for gname, items in groups.items():
                if not items:
                    continue
                s.append(H(gname, H2))
                for a in items:
                    render_result(a)
            # ---- cross-engine correlation: facts side by side, no verdict
            c = item["correlation"]["classical"]
            s.append(H(T["corr"], H2))
            mp = str(tmpdir / f"map-{ev['id']}.png")
            if c["clusters"] or c["single_engine_observations"]:
                if _render_correlation_map(item["evidence_path"], item["correlation"], mp):
                    from PIL import Image as PI
                    w, h = PI.open(mp).size; sc = min(170 * mm / w, 100 * mm / h)
                    s.append(KeepTogether([Image(mp, w * sc, h * sc), P(T["corr_map"])]))
            if not c["clusters"]:
                s.append(P(T["corr_none"]))
            for cl in c["clusters"]:
                s.append(P(f"{cl['id']}  bbox {cl['bbox']['x']},{cl['bbox']['y']},{cl['bbox']['w']},{cl['bbox']['h']}  engines: {', '.join(cl['engines'])}  "
                           f"{T['indep']}: {cl['independent_cue_families']}"))
                if cl["correlated_engine_pairs"]:
                    s.append(P(f"{T['corr_pairs']}: " + "; ".join(f"{'+'.join(x['engines'])} ({x['why']})" for x in cl["correlated_engine_pairs"]), mono))
                if cl["engines_that_ran_but_did_not_flag"]:
                    s.append(P(f"{T['conflict']}: {', '.join(cl['engines_that_ran_but_did_not_flag'])}"))
                s.append(P(cl["reading"], mono))
            if c["engines_not_informative"]:
                s.append(P(f"{T['not_inf']}: " + "; ".join(f"{k} ({v})" for k, v in c["engines_not_informative"].items())))
            if c["engines_not_run"]:
                s.append(P(f"{T['not_run']}: {', '.join(c['engines_not_run'])}"))
            if c["stale_results"]:
                s.append(P(f"{T['stale']}: {', '.join(c['stale_results'])}"))
            # ---- machine learning (fusion): its own labelled section, never inside the classical sections
            ml_items = [a for a in item["analyses"] if D.is_ml(a["engine"])]
            s.append(H(T["ml"], H2)); s.append(P(T["ml_intro"]))
            if not ml_items:
                s.append(P(T["ml_none"]))
            else:
                card = data["ml_disclosure"]["fusion"]
                rows = [[T["item"], T["content"]], [T["kind"], D.TEXT[lang]["ml_kind"]], ["Algorithm", card["algorithm"]], ["Inputs", card["inputs"]],
                        ["Training data", card["training_data"]], ["Output", card["output"]], ["Applicable range", card["applicable_range"]],
                        ["Calibrated probability", "no"]]
                for v, m in card["models"].items():
                    rows.append([f"Model '{v}'", f"{m['file']}  SHA-256 {m['sha256']}  threshold {m['threshold']}  features {m['n_features']}"])
                h_ = card["heldout_casia1"]
                for v in ("full", "content"):
                    x = h_[v]
                    rows.append([f"CASIA heldout '{v}' (n={h_['n']})", f"AUC {x['auc']}; recall {x['recall']} (95% CI {x['recall_ci95'][0]}-{x['recall_ci95'][1]}); false-positive rate {x['fpr']} (95% CI {x['fpr_ci95'][0]}-{x['fpr_ci95'][1]})"])
                e_ = card["external_test"]
                rows.append([f"External {e_['dataset']} (n={e_['n']})", f"AUC full {e_['full']['auc']} / content {e_['content']['auc']} (chance level): does not detect AI inpainting"])
                rows.append(["Not established", " | ".join(card["not_established"])])
                rows.append(["Independence", card["independence"]])
                s.append(H(T["ml_card"], H3)); s.append(tbl(rows, [38 * mm, 137 * mm]))
                for a in ml_items:
                    render_result(a)
            # ---- AI: separate section, never merged into the classical sections above
            s += [H(T["ai"], H2), P(T["ai_none"] if not item["ai_results"] else "")]
        s += [PageBreak(), H(T["repro"], H1), P(T["repro_t"])]
        doc.build(s)
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)
    store.record_export(user, investigation_id, "report-pdf", str(out))
    return str(out)


def secrets_token() -> str:
    import secrets
    return secrets.token_hex(6)
