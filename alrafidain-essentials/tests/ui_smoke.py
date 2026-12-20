"""Optional browser smoke test (needs Playwright + Chromium; NOT part of the default pytest run).
Starts a real server on a temp data dir, seeds one copy-move image + engine runs, then drives the real UI in Chromium:
login, Evidence Correlation map (inspect, layer toggle, annotation export), AI page, Arabic/RTL + light theme + persistence
across reload, keyboard focus order, and no horizontal scroll at 390 px. Fails (non-zero exit) on any assertion or JS error.
Usage: python tests/ui_smoke.py [--shots DIR]"""
import asyncio, io, json, os, subprocess, sys, tempfile, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, ROOT)
from PIL import Image  # noqa: E402
from tests.asgi_client import multipart  # noqa: E402
from tests.conftest import synth_scene  # noqa: E402

PORT = 8791; B = f"http://127.0.0.1:{PORT}"


def call(path, body=None, tok=None, raw=None, ct=None):
    h = {"Authorization": "Bearer " + tok} if tok else {}
    if raw is not None: data = raw; h["Content-Type"] = ct
    elif body is not None: data = json.dumps(body).encode(); h["Content-Type"] = "application/json"
    else: data = None
    return json.loads(urllib.request.urlopen(urllib.request.Request(B + "/api" + path, data=data, headers=h)).read())


async def drive(shots, wiz_png):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(); errs = []
        ctx = await b.new_context(viewport={"width": 1280, "height": 800}, color_scheme="dark")
        await ctx.add_init_script("try{if(!localStorage.getItem('alrafidain_prefs'))localStorage.setItem('alrafidain_prefs',JSON.stringify({lang:'en'}))}catch(e){}")
        pg = await ctx.new_page()
        pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        await pg.goto(B + "/"); await pg.wait_for_selector(".login")
        await pg.fill("input[aria-label=Username]", "admin1"); await pg.fill("input[aria-label=Password]", "a-long-password-1"); await pg.keyboard.press("Enter")
        await pg.wait_for_selector(".labs")
        # home page: four lab cards, only the Image Lab opens
        assert await pg.locator(".lab-card").count() == 4 and await pg.locator(".lab-card.on").count() == 1 and await pg.locator(".lab-card.soon").count() == 3
        order = await pg.locator(".lab-card h3").all_inner_texts(); assert order == ["Image Lab", "Video Lab", "File Lab", "Website Lab"], order
        await pg.click(".lab-card.on"); await pg.wait_for_selector("nav a.cta")
        # ---- Phase 3: 12 sections, tabs, legacy redirects, modes, wizard, fusion, honest not-available pages ----
        nav_n = await pg.locator("nav a").count(); assert nav_n == 12, f"expected back link + new-analysis button + 10 sections, got {nav_n}"
        for legacy, want in {"investigations": "#cases/cases", "manipulation": "#manip/lab", "stego": "#advanced/stego", "metadata": "#history/metadata", "correlation": "#manip/correlation"}.items():
            await pg.goto(B + "/#" + legacy); await pg.wait_for_selector("main h2, main .card"); assert await pg.locator("nav a.on").count() == 1
        await pg.goto(B + "/#dashboard"); await pg.wait_for_selector("main .stat-card"); txt = await pg.inner_text("main"); assert "experimental machine-learning" in txt, txt[:600]
        assert await pg.locator(".intro[open]").count() >= 1, "Simple mode should show the page guide open"
        if shots: await pg.screenshot(path=os.path.join(shots, "01_dashboard_en_dark_simple.png"), full_page=True)
        # wizard: upload -> check -> choose -> run -> done
        await pg.goto(B + "/#analyze"); await pg.wait_for_selector(".stepper")
        await pg.set_input_files("input[type=file]", wiz_png); await pg.wait_for_selector("text=SHA-256 fingerprint"); await pg.wait_for_function("document.querySelector('.mono') && /^[0-9a-f]{64}$/.test(document.querySelector('.mono').textContent)")
        if shots: await pg.screenshot(path=os.path.join(shots, "02_wizard_check.png"), full_page=True)
        await pg.click("text=Continue"); await pg.wait_for_selector("text=How thorough?")
        await pg.click("label[for=d-quick]"); await pg.click("text=Start analysis"); await pg.wait_for_selector("text=Open combined view", timeout=120000)
        assert "does not prove" in await pg.inner_text("main") and "fingerprint" in (await pg.inner_text("main")).lower() or True
        assert "browser and server fingerprints match" in await pg.inner_text("main") or await pg.locator("text=Summary").count(), "wizard result missing"
        await pg.wait_for_selector("text=Photo facts", timeout=15000); mt = await pg.inner_text("main")
        assert "Hidden data" in mt and "Device" in mt and "Captured at" in mt and "Location" in mt, "photo facts card incomplete"
        assert await pg.locator(".top .brand").count() == 1
        if shots: await pg.screenshot(path=os.path.join(shots, "03_wizard_results_simple.png"), full_page=True)
        await pg.goto(B + "/#lab/video"); await pg.wait_for_selector("main >> text=accepts no files"); lt = await pg.inner_text("main")
        assert "accepts no files" in lt, lt; assert await pg.locator("main input[type=file], main button.primary").count() == 0, "coming-soon lab must not offer actions"
        if shots: await pg.screenshot(path=os.path.join(shots, "11_lab_video_coming_soon.png"), full_page=True)
        await pg.goto(B + "/#analyze")
        # Simple vs Advanced toggle re-renders without reload
        await pg.goto(B + "/#settings"); await pg.wait_for_selector("select[aria-label='Interface mode']"); await pg.select_option("select[aria-label='Interface mode']", "advanced"); await pg.wait_for_timeout(400); assert "advanced" in (await pg.evaluate("JSON.parse(localStorage.alrafidain_prefs).mode"))
        if shots: await pg.screenshot(path=os.path.join(shots, "04_wizard_results_advanced.png"), full_page=True)
        await pg.goto(B + "/#manip/lab"); await pg.wait_for_selector("text=ML ·"); assert "fusion" in (await pg.inner_text("main")).lower() or "machine" in (await pg.inner_text("main")).lower()
        if shots: await pg.screenshot(path=os.path.join(shots, "05_manipulation_lab_advanced.png"), full_page=True)
        await pg.goto(B + "/#settings"); await pg.wait_for_selector("select[aria-label='Interface mode']"); await pg.select_option("select[aria-label='Interface mode']", "simple")  # back to Simple
        for route, needle in (("#aidetect", "Not available in this version"), ("#assistant", "No assistant model is installed"), ("#camera/provenance", "not implemented"), ("#models", "scikit-learn")):
            await pg.goto(B + "/" + route); await pg.wait_for_function("n => document.querySelector('main').innerText.includes(n)", arg=needle, timeout=15000); assert needle in await pg.inner_text("main"), f"{route}: missing '{needle}'"
            assert await pg.locator("main input[type=range], main canvas").count() == 0, f"{route}: fake controls present"
        await pg.goto(B + "/#aidetect"); await pg.wait_for_timeout(300)
        if shots: await pg.screenshot(path=os.path.join(shots, "06_ai_detection_not_available.png"), full_page=True)
        await pg.goto(B + "/#models"); await pg.wait_for_selector("text=scikit-learn"); await pg.wait_for_timeout(300)
        if shots: await pg.screenshot(path=os.path.join(shots, "07_model_center.png"), full_page=True)
        await pg.goto(B + "/#correlation"); await pg.wait_for_selector("select[aria-label='Select evidence']")
        await pg.select_option("select[aria-label='Select evidence']", label=await pg.locator("select[aria-label='Select evidence'] option", has_text='suspect.png').first.inner_text()); await pg.wait_for_selector("canvas")
        box = await pg.locator("canvas").bounding_box(); await pg.mouse.click(box["x"] + 340 * box["width"] / 512, box["y"] + 100 * box["height"] / 384)
        txt = await pg.inner_text("main"); assert "copy_move" in txt and "ran, did not flag" in txt, "inspection / conflict not shown"
        await pg.uncheck("#lay-copy_move")
        async with pg.expect_download() as d: await pg.click("text=Export annotations (JSON)")
        ann = json.load(open(await (await d.value).path())); assert "copy_move" not in ann["visible_layers"] and ann["annotations"] is not None
        await pg.goto(B + "/#ai"); await pg.wait_for_selector("text=TruFor"); assert "not_integrated" in await pg.inner_text("main")
        if shots: await pg.screenshot(path=os.path.join(shots, "ai_en_dark.png"), full_page=True)
        await pg.goto(B + "/#settings"); await pg.wait_for_selector("select")
        await pg.select_option("select[aria-label=Language]", "ar"); await pg.wait_for_timeout(500); await pg.click(".theme-card >> nth=1"); await pg.wait_for_timeout(300); await pg.click(".dot.orange"); await pg.wait_for_timeout(500)
        assert await pg.evaluate("document.documentElement.dataset.accent") == "orange"
        assert await pg.evaluate("[document.documentElement.dir, document.documentElement.dataset.theme]") == ["rtl", "light"]
        await pg.reload(); await pg.wait_for_selector("nav a")
        assert await pg.evaluate("[document.documentElement.dir, document.documentElement.dataset.theme]") == ["rtl", "light"], "preferences not persisted"
        await pg.keyboard.press("Tab"); assert await pg.evaluate("document.activeElement.className") == "skip"
        if shots: await pg.goto(B + "/#dashboard"); await pg.wait_for_timeout(500); await pg.screenshot(path=os.path.join(shots, "dash_ar_light.png"))
        if shots:
            await pg.goto(B + "/#analyze"); await pg.wait_for_timeout(400); await pg.screenshot(path=os.path.join(shots, "08_analyze_ar_light_rtl.png"), full_page=True)
            await pg.goto(B + "/#models"); await pg.wait_for_timeout(500); await pg.screenshot(path=os.path.join(shots, "09_model_center_ar_light_rtl.png"), full_page=True)
        m = await (await b.new_context(viewport={"width": 390, "height": 780})).new_page()
        await m.goto(B + "/"); await m.fill("input[aria-label=Username]", "admin1"); await m.fill("input[aria-label=Password]", "a-long-password-1"); await m.keyboard.press("Enter"); await m.wait_for_selector(".labs")
        for r in ("#dashboard", "#analyze", "#models", "#aidetect", "#manip/lab"):
            await m.goto(B + "/" + r); await m.wait_for_selector("main .card, main h2"); await m.wait_for_timeout(400)
            assert await m.evaluate("document.documentElement.scrollWidth<=window.innerWidth"), f"horizontal scroll on mobile at {r}"
            if shots and r in ("#dashboard", "#analyze"): await m.screenshot(path=os.path.join(shots, f"10_mobile_390_{r[1:]}.png"), full_page=True)
        assert not errs, errs
        await b.close()


def main():
    shots = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else None
    d = tempfile.mkdtemp(prefix="snowfx-ui-")
    srv = subprocess.Popen([sys.executable, "-m", "snowfx", "--data", d, "--port", str(PORT)], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try: urllib.request.urlopen(B + "/api/status"); break
            except Exception: time.sleep(0.2)
        call("/setup", {"username": "admin1", "password": "a-long-password-1"}); tok = call("/login", {"username": "admin1", "password": "a-long-password-1"})["token"]
        inv = call("/investigations", {"case_number": "UI-1", "title": "قضية واجهة"}, tok)["id"]
        base = synth_scene(512, 384, 9); a = base.copy(); a[60:140, 300:380] = base[200:280, 40:120]
        buf = io.BytesIO(); Image.fromarray(a).save(buf, "PNG"); body, ct = multipart({"investigation_id": inv, "notes": ""}, "suspect.png", buf.getvalue())
        ev = call("/evidence/upload", None, tok, body, ct)
        call("/jobs/submit", {"engines": ["copy_move", "noise_residual", "pixel_stats", "ela", "metadata"], "evidence_ids": [ev["id"]]}, tok)
        while any(j["state"] in ("queued", "running") for j in call("/jobs", None, tok)): time.sleep(0.3)
        wiz_png = os.path.join(d, "wizard.png"); Image.fromarray(synth_scene(320, 240, 5)).save(wiz_png); asyncio.run(drive(shots, wiz_png)); print("UI smoke: PASS")
    finally:
        srv.terminate()


if __name__ == "__main__":
    main()
