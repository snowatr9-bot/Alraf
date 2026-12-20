"""Arabic localization completeness (static analysis of the JS sources; needs node).
Every user-facing literal passed to t("...") or used as a table column label must have an Arabic entry,
placeholders must match, and the help texts must cover every engine."""
import json, os, re, shutil, subprocess, pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = os.path.join(ROOT, "web", "js")
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")

# Strings produced from variables (job/model/engine states, section names) that a literal scan cannot see.
DYNAMIC = ["queued", "running", "completed", "failed", "cancelled", "unsupported", "interrupted", "not_integrated", "disabled", "runtime_unavailable", "weights_unavailable", "ready",
           "Anomaly Detected", "No Anomaly Detected", "Inconclusive", "Analysis Failed", "Unsupported Input", "Simple", "Advanced", "Interface mode",
           "Dashboard", "New Image Analysis", "AI Image Detection", "Manipulation Detection", "Camera & Source Analysis", "Image History Analysis", "Advanced Forensics",
           "Evidence & Cases", "Reports", "AI Assistant", "Model Center", "Settings", "not_verified", "ready",
           "Upload", "Check file", "Choose analysis", "Analysis", "Results", "images analysed", "cases", "evidence items", "jobs in progress",
           "Images from diffusion models", "Images from GANs", "AI-generated faces", "AI-edited pictures", "Pictures with generated regions", "Mixed real and synthetic pictures"]


def _ar():
    out = subprocess.run(["node", "--input-type=module", "-e", f'import {{AR}} from "file://{JS}/locale_ar.js"; console.log(JSON.stringify(AR));'], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def _literals():
    keys = {}
    for f in sorted(os.listdir(JS)):
        if not f.endswith(".js") or f.startswith("locale_"): continue
        src = open(os.path.join(JS, f), encoding="utf-8").read()
        for rx in (r'\bt\(\s*"((?:[^"\\]|\\.)*)"', r'\blabel:\s*"((?:[^"\\]|\\.)*)"', r'\bsection\(\s*"((?:[^"\\]|\\.)*)"'):
            for m in re.finditer(rx, src):
                k = json.loads('"' + m.group(1) + '"')
                if k: keys.setdefault(k, f)
    return keys


def test_every_literal_has_arabic():
    ar = _ar(); missing = sorted(k for k in _literals() if k not in ar)
    assert not missing, f"{len(missing)} UI strings lack Arabic: {missing[:10]}"


def test_dynamic_keys_have_arabic():
    ar = _ar(); assert not [k for k in DYNAMIC if k not in ar]


def test_placeholders_match():
    ar = _ar(); bad = []
    for k, v in ar.items():
        if sorted(re.findall(r"\{(\w+)\}", k)) != sorted(re.findall(r"\{(\w+)\}", v)): bad.append(k)
    assert not bad, bad[:5]


def test_arabic_actually_arabic():
    ar = _ar(); allow = {"#", "SHA-256", "UTC", "ID", "EV no"}
    bad = [k for k, v in _literals().items() if k in ar and ar[k] == k and k not in allow and re.search(r"[A-Za-z]{4,}", k) and not re.search(r"[؀-ۿ]", ar[k])]
    assert not bad, f"untranslated (identity) entries: {bad[:10]}"


def test_help_covers_all_engines():
    from snowfx.engines import load_all
    names = set(load_all())
    stub = 'globalThis.window={matchMedia:()=>({matches:false})};globalThis.document={documentElement:{dataset:{},setAttribute(){},lang:"",dir:""}};'
    out = subprocess.run(["node", "--input-type=module", "-e", stub + f'const {{ENGINE_HELP}} = await import("file://{JS}/help.js"); console.log(JSON.stringify(Object.keys(ENGINE_HELP)));'], capture_output=True, text=True, check=True).stdout
    assert names <= set(json.loads(out)), names - set(json.loads(out))


def test_all_js_parse():
    for f in os.listdir(JS):
        if f.endswith(".js"): subprocess.run(["node", "--check", os.path.join(JS, f)], check=True)


def test_no_obviously_unwrapped_english_literals():
    """Heuristic: h("tag", props, "English sentence") must go through t(). 'English' (language name) is the one allowed exception."""
    rx = re.compile(r'h\("(?:h2|h3|h4|button|summary|label|p|span|div|b|th|option)", (?:\{[^{}]*\}|null), "([A-Z][a-z]+[^"]{2,})"')
    bad = []
    for f in sorted(os.listdir(JS)):
        if f.endswith(".js") and not f.startswith("locale_"):
            bad += [f"{f}: {m.group(1)}" for m in rx.finditer(open(os.path.join(JS, f), encoding="utf-8").read()) if m.group(1) != "English"]
    assert not bad, bad[:10]
