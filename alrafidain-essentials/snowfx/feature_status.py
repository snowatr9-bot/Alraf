"""Single source of truth for what is and is not finished (served at /api/features, rendered into docs/FEATURE_STATUS.md).

State vocabulary (never merged):
  TESTED       implemented AND covered by automated tests that were run (Linux unless stated)
  IMPLEMENTED  implemented but NOT tested in this environment (e.g. Windows scripts, Docker image)
  PARTIAL      works for part of the scope; the gap is stated
  PLACEHOLDER  structure/page exists but the capability does not; the UI says "not available"
  BLOCKED      cannot be completed without external files/permissions listed in `needs`
  DISABLED     present but switched off by default
"""
from __future__ import annotations

STATES = ("TESTED", "IMPLEMENTED", "PARTIAL", "PLACEHOLDER", "BLOCKED", "DISABLED")

ENGINES = ["ela", "copy_move", "splicing", "resampling", "double_jpeg", "noise_residual", "pixel_stats", "cfa", "prnu", "metadata", "steganography", "file_structure", "compare"]


def _f(id, name, state, note, tests=(), needs=""):
    return {"id": id, "name": name, "state": state, "note": note, "tests": list(tests), "needs": needs}


FEATURES = [
    _f("suite.rafidain", "Al-Rafidain Essentials home page (lab cards)", "TESTED", "The Image Lab is the first lab of Al-Rafidain Essentials; /api/suite lists the labs.", ["tests/test_suite.py"]),
    *[_f(f"lab.{i}", f"{n} (Al-Rafidain Essentials)", "PLACEHOLDER", "API contract (/api/labs/%s -> 501 coming_soon) and a 'coming soon' page only; accepts no input, produces no results." % i, ["tests/test_suite.py"], "The lab itself is not built.")
      for i, n in (("file", "File Lab"), ("video", "Video Lab"), ("web", "Website Lab"))],
    _f("image.photofacts", "Photo facts card (device, capture time, GPS, hidden-data indicators)", "TESTED", "Read-only summary of the existing metadata and steganography engine results; states not_run/not_present/none_detected explicitly; no verdict.", ["tests/test_photofacts.py"]),
    *[_f(f"engine.{e}", f"Engine: {e}", "TESTED", "Classical (fixed-rule) engine; limits and validation in docs/validation.md and docs/KNOWN_LIMITATIONS.md. A flag is a lead, not proof.",
         ["tests/test_regression.py", "tests/test_pixel_engines.py", "tests/test_jpeg_engines.py"]) for e in ENGINES],
    _f("engine.fusion", "Engine: fusion (experimental ML)", "PARTIAL",
       "Works and is tested, but validated on one old dataset only (CASIA heldout AUC 0.919; chance level on CocoGlide); refuses images >768 px and any scikit-learn other than 1.9.1. Not an AI-image detector.",
       ["tests/test_fusion_engine.py", "tests/test_sklearn_pin.py", "tests/test_ml_disclosure.py"], "Leakage-free cross-validation re-run; >768 px support (both not started)."),
    _f("core.evidence", "Evidence store, hashing, chain of custody", "TESTED", "Originals stored unchanged and hash-verified; hash-chained audit log.", ["tests/test_store.py", "tests/test_security.py"]),
    _f("core.auth", "Users, roles, login rate limiting", "TESTED", "Local accounts only.", ["tests/test_api.py", "tests/test_pass4_security.py"]),
    _f("core.jobs", "Background job queue (progress, cancel, recovery after restart)", "TESTED", "Interrupted jobs are marked, never silently re-run.", ["tests/test_compare_jobs.py", "tests/test_hardening.py", "tests/test_restart.py"]),
    _f("core.upload", "Image upload validation (type, size, pixel budget)", "TESTED", "Images only; limits are server settings.", ["tests/test_security.py", "tests/test_pass4_security.py", "tests/test_upload_limits.py"]),
    _f("core.reports", "Reports: PDF (English/Arabic) and JSON", "TESTED", "Stored results only; ML disclosure included; no single authenticity score.", ["tests/test_reports.py", "tests/test_arabic_pdf.py", "tests/test_ml_disclosure.py"]),
    _f("core.correlation", "Combined view of tool results", "TESTED", "Shows agreement/disagreement; never a verdict.", ["tests/test_correlation.py"]),
    _f("ui.sections", "12-section UI, Simple/Advanced modes, guided wizard", "TESTED", "Playwright/Chromium smoke test on Linux; no screen-reader or Windows browser testing.", ["tests/ui_smoke.py"]),
    _f("ui.arabic", "Arabic interface (RTL)", "PARTIAL", "All UI chrome translated (machine-assisted, no human review); engine finding texts and server error messages are English.", ["tests/test_ui_localization.py"], "Human Arabic review; translated engine texts."),
    _f("ops.scripts_linux", "INSTALL/START/STOP/HEALTH/DIAGNOSTICS/TEST (Linux/macOS shell)", "TESTED", "start/health/stop/restart/doctor/diagnostics tested with real processes.", ["tests/test_ops.py"]),
    _f("ops.scripts_windows", "INSTALL/START/STOP/HEALTH/DIAGNOSTICS/TEST (Windows .bat)", "IMPLEMENTED", "Written to mirror the Linux flow; never executed on Windows.", [], "A Windows machine to run docs/WINDOWS.md procedure."),
    _f("ops.docker", "Docker image / compose", "IMPLEMENTED", "Written, never built (no Docker daemon here).", [], "docker build + run test."),
    _f("deploy.free", "Free hosting recipe (local-first)", "IMPLEMENTED", "Documented in docs/DEPLOYMENT.md; not deployed or tested on any host. Hosted storage is ephemeral: never use it as permanent evidence storage.", [], "A real deployment test."),
    _f("detectors.raiw_vits", "AI-image detector: RAIW source-classify (ViT-S ONNX)", "BLOCKED", "Adapter contract, file verifier and refusal path exist and are tested; no files, hashes, licence text or benchmark data are available.", ["tests/test_detectors.py", "tests/test_verify_detector_files.py"],
       "See docs/PHASE4_MISSING_FILES_CHECKLIST.md"),
    _f("detectors.commfor_vits", "AI-image detector: Community Forensics ViT-S", "BLOCKED", "As above.", ["tests/test_detectors.py"], "See docs/PHASE4_MISSING_FILES_CHECKLIST.md"),
    _f("models.third_party_manipulation", "Third-party manipulation models (TruFor, MVSS-Net, CAT-Net, PSCC-Net)", "BLOCKED", "Catalogued with blockers; none integrated.", ["tests/test_ai_subsystem.py"], "PyTorch, verified weights, licence review."),
    _f("ui.ai_detection_page", "AI Image Detection page", "PLACEHOLDER", "States plainly that no detector is available; lists candidates as not verified; no run button, score or heat map.", ["tests/ui_smoke.py"]),
    _f("provenance.c2pa", "C2PA / Content Credentials verification", "PLACEHOLDER", "Page says not implemented; embedded metadata is read by the metadata engine (claims, not verified provenance).", ["tests/ui_smoke.py"], "A C2PA validation library and test files."),
    _f("assistant", "AI Assistant (local language model)", "PLACEHOLDER", "Page says no assistant model is installed; no chat box.", ["tests/ui_smoke.py"], "A verified local model."),
    _f("video", "Video analysis", "PLACEHOLDER", "Not implemented: uploads are images only and no video engine exists. There is no video button or page.", ["tests/test_upload_limits.py"], "Design and implement video frame extraction and engines."),
    _f("consensus", "Consensus / conclusion engine (Phase 5)", "PLACEHOLDER", "Not started by decision; no combined verdict exists anywhere.", [], "Approval after detector benchmark."),
]


def render_markdown() -> str:
    """Render docs/FEATURE_STATUS.md. Regenerate with: python -m snowfx.feature_status > docs/FEATURE_STATUS.md"""
    out = ["# Feature status", "", "Generated from `snowfx/feature_status.py` (single source of truth; also served at `/api/features`). Do not edit by hand.", "",
           "States: " + ", ".join(STATES) + ".", ""]
    for st in STATES:
        rows = [f for f in FEATURES if f["state"] == st]
        if not rows:
            continue
        out += [f"## {st} ({len(rows)})", "", "| Feature | Note | Tests | Needs |", "|---|---|---|---|"]
        for f in rows:
            esc = lambda s: str(s).replace("|", "\\|")
            out.append(f"| {esc(f['name'])} | {esc(f['note'])} | {esc(', '.join(f['tests']) or '-')} | {esc(f['needs'] or '-')} |")
        out.append("")
    return "\n".join(out)


if __name__ == "__main__":
    print(render_markdown())
