// New in Phase 3: Dashboard, guided New Image Analysis, AI Image Detection Center, Provenance, Image History,
// AI Assistant and Model Center. Pages for tools that are not built yet say so plainly and offer no fake controls.
import { api } from "./api.js";
import { h, clear, fill, badge, mlBadge, fail, toast, table, section, pageIntro, tip } from "./ui.js";
import { state } from "./state.js";
import { t, prefs, setPref, isAdvanced } from "./i18n.js";
import { engineName, engineChecks } from "./help.js";
import { EngineLab, renderResult } from "./engine_lab.js";
import { aiForensics } from "./pages2.js";

const QUICK = ["metadata", "file_structure", "steganography", "ela", "double_jpeg", "copy_move"];
const FULL = ["metadata", "file_structure", "ela", "double_jpeg", "resampling", "copy_move", "splicing", "noise_residual", "pixel_stats", "cfa", "steganography", "fusion"];
const fmtBytes = (n) => (n >= 1048576 ? (n / 1048576).toFixed(1) + " MB" : n >= 1024 ? (n / 1024).toFixed(1) + " KB" : n + " B");
const go = (hash) => { location.hash = hash; };
const chainBadge = (ok) => h("span", { class: "badge " + (ok ? "b-none" : "b-fail") }, (ok ? "● " : "✕ ") + t(ok ? "chain valid" : "CHAIN BROKEN"));

// ------------------------------------------------------------------ Dashboard
export async function dashboard(refresh) {
  const [jobs, an, audit, diag, ai] = await Promise.all([api("/jobs"), api("/analyses"), api("/audit/verify"), api("/diagnostics"), api("/ai/models")]);
  const analysed = new Set(an.map((a) => a.evidence_id)).size;
  const running = jobs.filter((j) => ["queued", "running"].includes(j.state)).length;
  const ml = diag.engines.filter((e) => e.kind === "ml"), classical = diag.engines.length - ml.length;
  const stat = (n, l) => h("div", { class: "card stat-card" }, h("div", { class: "stat" }, n), h("div", { class: "dim" }, t(l)));

  // recent findings: look at the newest completed analyses and list the ones that flagged something
  const recent = an.filter((a) => a.status === "completed").slice(0, 10);
  const detail = await Promise.all(recent.map((a) => api(`/analyses/${a.id}`).then((r) => ({ a, r })).catch(() => null)));
  const flagged = detail.filter(Boolean).filter(({ r }) => (r.findings || []).some((f) => f.status === "Anomaly Detected")).slice(0, 5);

  const warnings = [];
  if (!audit.ok) warnings.push([true, t("The audit log hash chain is BROKEN. Records may have been altered; do not rely on results until this is investigated.")]);
  if (!diag.ml_runtime.ok && !diag.ml_runtime.override_active) warnings.push([true, t("scikit-learn {installed} is installed but {required} is required: the experimental machine-learning tool will refuse to run.", { installed: diag.ml_runtime.installed || t("not installed"), required: diag.ml_runtime.required })]);
  if (!state.investigations.length) warnings.push([false, t("No case exists yet. Start with “New Image Analysis”; a case is created for you.")]);
  diag.notes.forEach((n) => warnings.push([false, n]));
  warnings.push([false, t("The machine-learning tool is experimental and was validated on one old dataset only. Treat its result as a weak hint.")]);
  warnings.push([false, t("No AI-generated-image detector is installed in this version.")]);

  const notice = h("div", { class: "notice" }, t("Findings are technical observations. 'No Anomaly Detected' is never proof of originality, and no authenticity score is computed. Most engines are classical (no trained parameters); the 'fusion' engine is an experimental machine-learning model and is labelled as such. No third-party AI detector is integrated in this build."));
  const guide = prefs.guide === "show" ? h("div", { class: "card guide" },
    h("h3", { style: { marginTop: 0 } }, t("First time here? Three steps")),
    h("ol", {}, h("li", {}, t("Choose “New Image Analysis” and pick a picture.")), h("li", {}, t("Press Start. Rafidain runs several independent tools on a copy of it.")),
      h("li", {}, t("Read each tool’s result. Flags are leads to examine, never proof; no single “fake or real” score is given."))),
    h("button", { onclick: () => setPref("guide", "hide", refresh) }, t("Got it, hide this"))) : null;

  return h("div", {}, h("h2", {}, t("Dashboard")), pageIntro("dashboard"),
    guide,
    h("div", { class: "grid g4" }, stat(analysed, "images analysed"), stat(state.evidence.length, "evidence items"), stat(state.investigations.length, "cases"), stat(running, "jobs in progress")),
    notice,
    h("div", { class: "grid g2" },
      section("Recent analyses", an.length ? table([{ label: "Evidence", key: "evidence_no", mono: true }, { label: "Tool", render: (a) => h("span", {}, engineName(a.engine), " ", a.engine === "fusion" ? mlBadge() : null) },
        { label: "Exec", render: (a) => t(a.status) }, { label: "When (UTC)", key: "finished_utc" }], an.slice(0, 8)) : h("div", { class: "dim" }, t("No analyses yet."))),
      section("Recent findings", flagged.length ? flagged.map(({ a, r }) => h("div", { class: "finding anom" }, h("div", { class: "row" }, badge("Anomaly Detected"), h("b", {}, a.evidence_no), engineName(a.engine)),
        h("div", { class: "dim" }, (r.findings || []).find((f) => f.status === "Anomaly Detected").observation))) : h("div", { class: "dim" }, t("Nothing flagged in the latest analyses.")),
        h("div", { class: "dim" }, t("A flag is a lead to examine, not proof."))),
      section("Tools", h("div", {}, t("{n} classical tools (fixed rules, no trained parameters)", { n: classical })),
        h("div", {}, t("{n} experimental machine-learning tool(s)", { n: ml.length }), " ", ml.map((e) => h("span", {}, mlBadge(), " ", engineName(e.name), " "))),
        h("div", { style: { marginTop: "6px" } }, t("Third-party AI models integrated: {n} of {m} catalogued", { n: ai.models.filter((m) => m.state === "ready").length, m: ai.models.length }), " ",
          h("a", { href: "#models" }, t("Model Center")))),
      section("System status", h("div", { class: "row" }, t("Audit log integrity"), chainBadge(audit.ok), h("span", { class: "dim" }, t("{n} entries", { n: audit.entries }))),
        h("div", { class: "row" }, t("Machine-learning runtime"), h("span", { class: "badge " + (diag.ml_runtime.ok ? "b-none" : "b-fail") }, (diag.ml_runtime.ok ? "● " : "✕ ") + `scikit-learn ${diag.ml_runtime.installed || "—"}`)),
        isAdvanced() ? h("div", { class: "mono dim" }, `snowfx ${diag.software.snowfx} · python ${diag.software.python}`) : null)),
    section("Important warnings", h("ul", { class: "warn-list" }, warnings.map(([bad, m]) => h("li", { class: bad ? "bad" : "" }, (bad ? "✕ " : "ⓘ ") + m)))));
}

// ------------------------------------------------------------------ New Image Analysis (guided)
const W = { stage: "upload", file: null, url: null, info: null, sha: null, depth: "quick", picks: new Set(QUICK), invId: "", ev: null, jobs: [], results: null };
const STEPS = ["Upload", "Check file", "Choose analysis", "Analysis", "Results"];
const STAGE_NO = { upload: 0, check: 1, choose: 2, run: 3, done: 4 };

async function sha256Hex(file) {
  if (!(window.crypto && crypto.subtle)) return null;
  const buf = await crypto.subtle.digest("SHA-256", await file.arrayBuffer());
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

export async function newAnalysis() {
  const box = h("div", {});
  let timer = null;
  const stepper = () => h("ol", { class: "stepper", "aria-label": t("Progress") }, STEPS.map((s, i) => h("li", { class: i < STAGE_NO[W.stage] ? "done" : i === STAGE_NO[W.stage] ? "now" : "", "aria-current": i === STAGE_NO[W.stage] ? "step" : null }, h("span", { class: "n" }, i + 1), " ", t(s))));
  const reset = () => { clearTimeout(timer); if (W.url) URL.revokeObjectURL(W.url); Object.assign(W, { stage: "upload", file: null, url: null, info: null, sha: null, ev: null, jobs: [], results: null }); draw(); };

  async function pick(file) {
    if (!file) return;
    if (W.url) URL.revokeObjectURL(W.url);
    Object.assign(W, { file, url: URL.createObjectURL(file), info: null, sha: null, stage: "check" }); draw();
    const img = new Image(); img.onload = () => { W.info = { w: img.naturalWidth, h: img.naturalHeight }; draw(); }; img.onerror = () => { W.info = { w: 0, h: 0 }; draw(); }; img.src = W.url;
    W.sha = (await sha256Hex(file)) || "unavailable"; draw();
  }

  function upload() {
    const drop = h("div", { class: "drop", tabindex: 0, role: "button", "aria-label": t("Choose a picture"), onkeydown: (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); input.click(); } } },
      h("div", { class: "big-icon", "aria-hidden": "true" }, "🖼"), h("div", {}, t("Drag a picture here, or")), h("button", { class: "primary", onclick: () => input.click() }, t("Choose a picture")),
      h("div", { class: "dim" }, t("Nothing is sent anywhere until you press Start, and it only goes to this computer’s Rafidain server.")));
    const input = h("input", { type: "file", accept: "image/*,.tif,.tiff,.webp,.heic", hidden: true, onchange: (e) => pick(e.target.files[0]) });
    drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("over"); });
    drop.addEventListener("dragleave", () => drop.classList.remove("over"));
    drop.addEventListener("drop", (e) => { e.preventDefault(); drop.classList.remove("over"); pick(e.dataTransfer.files[0]); });
    return h("div", {}, drop, input);
  }

  function check() {
    const f = W.file;
    return h("div", { class: "grid g2" },
      h("div", { class: "card" }, h("img", { class: "preview", src: W.url, alt: t("Preview of the selected picture") })),
      h("div", {}, section("File information", table([{ label: "Property", key: "k" }, { label: "Value", key: "v" }], [
        { k: t("Name"), v: f.name }, { k: t("Size"), v: fmtBytes(f.size) }, { k: t("Type"), v: f.type || t("unknown") },
        { k: t("Dimensions"), v: W.info ? (W.info.w ? `${W.info.w} × ${W.info.h} px` : t("could not be read as a picture")) : "…" }]),
        h("div", { class: "dim" }, t("SHA-256 fingerprint"), tip(t("A fingerprint of the file’s exact bytes. If even one byte changes, the fingerprint changes. Rafidain computes it again on the server and compares."))),
        h("div", { class: "mono" }, W.sha === null ? t("calculating…") : W.sha === "unavailable" ? t("Not available in this browser (the server will still compute it).") : W.sha)),
        h("div", { class: "row" }, h("button", { onclick: reset }, t("Choose another")), h("button", { class: "primary", onclick: () => { W.stage = "choose"; draw(); } }, t("Continue")))));
  }

  function choose() {
    const avail = (list) => list.filter((n) => state.engines.some((e) => e.name === n));
    const setDepth = (d) => { W.depth = d; W.picks = new Set(avail(d === "quick" ? QUICK : FULL)); draw(); };
    const opt = (id, title, text) => h("label", { class: "choice" + (W.depth === id ? " on" : ""), for: "d-" + id }, h("input", { type: "radio", name: "depth", id: "d-" + id, checked: W.depth === id, onchange: () => setDepth(id) }), h("b", {}, t(title)), h("span", { class: "dim" }, t(text)));
    const optional = h("details", {}, h("summary", {}, t("Choose tools yourself (optional)")),
      avail(FULL).map((n) => h("label", { class: "toolpick", for: "tp-" + n }, h("input", { type: "checkbox", id: "tp-" + n, checked: W.picks.has(n), onchange: (e) => { e.target.checked ? W.picks.add(n) : W.picks.delete(n); W.depth = "custom"; draw(); } }),
        " ", h("b", {}, engineName(n)), " ", n === "fusion" ? mlBadge() : null, h("div", { class: "dim" }, engineChecks(n)))));
    if (W.picks.size && W.depth === "custom") optional.open = true;
    const cases = h("select", { id: "case", "aria-label": t("Case"), onchange: (e) => (W.invId = e.target.value) },
      h("option", { value: "" }, t("Create a new case for me")), state.investigations.map((i) => h("option", { value: i.id, selected: String(i.id) === String(W.invId || state.investigationId || "") }, `${i.case_number}: ${i.title}`)));
    if (!W.invId && state.investigationId) W.invId = String(state.investigationId);
    return h("div", {}, section("How thorough?", h("div", { class: "choices" }, opt("quick", "Quick", "A few fast tools: file details, compression history, error levels and copy-paste check. Usually under a minute."),
      opt("full", "Comprehensive", "Every applicable tool, including the experimental machine-learning tool. Takes longer."))), optional,
      section("Where should it be saved?", h("label", { for: "case" }, t("Case")), cases, h("div", { class: "dim" }, t("The original file is stored unchanged with its fingerprint. The tools only work on copies."))),
      h("div", { class: "row" }, h("button", { onclick: () => { W.stage = "check"; draw(); } }, t("Back")),
        h("button", { class: "primary", disabled: !W.picks.size, onclick: start }, t("Start analysis")), h("span", { class: "dim" }, t("{n} tool(s) selected", { n: W.picks.size }))));
  }

  async function start() {
    W.stage = "run"; draw();
    try {
      let inv = +W.invId;
      if (!inv) {
        const d = new Date().toISOString().slice(0, 16).replace("T", " ");
        const r = await api("/investigations", { method: "POST", body: { case_number: "QA-" + d.replace(/[^0-9]/g, "").slice(0, 12), title: t("Quick analysis") + " " + d, description: "" } });
        inv = r.id; W.invId = String(inv);
      }
      state.investigationId = inv;
      const fd = new FormData(); fd.append("investigation_id", inv); fd.append("file", W.file);
      W.ev = await api("/evidence/upload", { method: "POST", form: fd });
      [state.evidence, state.investigations] = await Promise.all([api("/evidence"), api("/investigations")]);
      W.jobs = (await api("/jobs/submit", { method: "POST", body: { engines: [...W.picks], evidence_ids: [W.ev.id] } })).map((j) => j.id);
      poll();
    } catch (e) { fail(e); W.stage = "choose"; draw(); }
  }

  async function poll() {
    clearTimeout(timer);
    try {
      const jobs = (await api("/jobs")).filter((j) => W.jobs.includes(j.id));
      W.live = jobs; draw();
      if (jobs.some((j) => ["queued", "running"].includes(j.state))) timer = setTimeout(poll, 500);
      else {
        const done = jobs.filter((j) => j.analysis_id);
        W.results = await Promise.all(done.map(async (j) => ({ j, r: await api(`/analyses/${j.analysis_id}`) })));
        W.failedJobs = jobs.filter((j) => !j.analysis_id);
        W.stage = "done"; draw();
      }
    } catch (e) { fail(e); }
  }

  function run() {
    const jobs = W.live || [];
    return h("div", {}, W.ev ? section("Evidence stored", h("div", {}, `${W.ev.evidence_no} · ${W.ev.original_name}`),
      h("div", { class: "row" }, t("Fingerprint check"), W.sha && W.sha !== "unavailable" ? h("span", { class: "badge " + (W.sha === W.ev.sha256 ? "b-none" : "b-fail") }, W.sha === W.ev.sha256 ? "● " + t("browser and server fingerprints match") : "✕ " + t("FINGERPRINTS DIFFER")) : h("span", { class: "dim" }, t("server fingerprint recorded"))),
      isAdvanced() ? h("div", { class: "mono" }, "SHA-256 " + W.ev.sha256, h("br"), "SHA-512 " + W.ev.sha512) : null) : h("div", { class: "dim", role: "status" }, t("Saving the original…")),
      section("Analysis in progress", table([{ label: "Tool", render: (j) => engineName(j.engine) }, { label: "State", render: (j) => t(j.state) },
        { label: "Progress", render: (j) => h("div", { class: "bar", role: "progressbar", "aria-valuenow": Math.round(j.progress * 100), "aria-valuemin": 0, "aria-valuemax": 100 }, h("i", { style: { width: j.progress * 100 + "%" } })) },
        { label: "Stage", render: (j) => (isAdvanced() ? j.message : "") }], jobs)),
      h("button", { class: "danger", onclick: async () => { for (const j of jobs) if (["queued", "running"].includes(j.state)) await api(`/jobs/${j.id}/cancel`, { method: "POST" }).catch(() => {}); poll(); } }, t("Cancel")));
  }

  function done() {
    const all = W.results.flatMap(({ r }) => (r.findings || []).map((f) => f.status)); const c = (s) => all.filter((x) => x === s).length;
    const bad = (W.failedJobs || []).length;
    const slot = h("div", {}); const facts = h("div", {}); photoFactsCard(W.ev.id).then((n) => facts.append(n));
    W.results.sort((a, b) => a.j.engine.localeCompare(b.j.engine)).forEach(({ j, r }) => slot.append(renderResult(j.analysis_id, r)));
    return h("div", {}, section("Summary", h("div", { class: "row" }, h("span", {}, badge("Anomaly Detected"), ` × ${c("Anomaly Detected")}`), h("span", {}, badge("No Anomaly Detected"), ` × ${c("No Anomaly Detected")}`),
      h("span", {}, badge("Inconclusive"), ` × ${c("Inconclusive") + c("Unsupported Input") + c("Analysis Failed") + bad}`)),
      h("p", { class: "plain" }, t("{n} tools ran on this picture. Each tool reports separately; Rafidain does not combine them into a single verdict.", { n: W.results.length })),
      h("div", { class: "notice" }, t("“Nothing unusual” does not prove a picture is original, and a flag does not prove editing. Several independent tools agreeing is stronger than one."))),
      facts, slot,
      h("div", { class: "row" }, h("button", { class: "primary", onclick: () => go("#manip/correlation") }, t("Open combined view")), h("button", { onclick: () => go("#reports") }, t("Create a report")), h("button", { onclick: reset }, t("Analyse another picture"))));
  }

  function draw() {
    const body = { upload, check, choose, run, done }[W.stage]();
    fill(box, stepper(), body);
  }
  draw();
  if (W.stage === "run") poll();
  return h("div", {}, h("h2", {}, t("New Image Analysis")), pageIntro("analyze"), box);
}

// ------------------------------------------------------------------ AI Image Detection (honest status page)
export async function aiDetection() {
  const det = await api("/detectors").catch(() => null) || {}, dets = Array.isArray(det.detectors) ? det.detectors : [];
  const eng = state.engines.find((e) => e.name === "fusion"), card = eng && eng.disclosure;
  const planned = ["Images from diffusion models", "Images from GANs", "AI-generated faces", "AI-edited pictures", "Pictures with generated regions", "Mixed real and synthetic pictures"];
  return h("div", {}, h("h2", {}, t("AI Image Detection")), pageIntro("aidetect"),
    h("div", { class: "card status-card" }, h("div", { class: "row" }, h("span", { class: "badge b-unsup" }, "⊘ " + t("Not available in this version")), h("b", {}, t("No AI-generated-image detector is installed."))),
      h("p", {}, t("Rafidain will not show a score or a heat map here until a detector is installed with verified weights, a licence that allows its use, repeatable local inference and measured accuracy. Anything shown without those would be invented.")),
      h("p", { class: "dim" }, t("Nothing is downloaded automatically, and pictures never leave this computer."))),
    section("Candidate detectors (not verified)", h("p", { class: "dim" }, t("These detectors are prepared but cannot run. Each one is refused until its files are verified against the publisher's SHA-256, its code is validated and it passes the sealed benchmark.")),
      dets.map((d) => h("div", { class: "card" }, h("div", { class: "row" }, h("b", {}, d.name), h("span", { class: "badge b-unsup" }, "⊘ " + t(d.state))),
        h("div", { class: "sub" }, t("Required files") + ": " + (d.required_files || []).map((f) => f.file).join(", ")),
        isAdvanced() ? h("ul", {}, (d.reasons || []).map((r) => h("li", { class: "dim" }, r))) : null))),
    section("Planned for this section (not built yet)", h("ul", {}, planned.map((p) => h("li", {}, t(p)))), h("div", { class: "dim" }, t("Each future detector will report separately, with its model version and hash, and disagreement between detectors will be shown, not averaged away."))),
    section("What exists today", h("p", {}, t("The experimental machine-learning tool in Rafidain is not an AI-image detector. When it was tested on AI-edited pictures from outside its training data it performed at chance level, so it must not be used to decide whether a picture is AI-generated.")),
      card ? h("div", { class: "row" }, h("span", { class: "badge b-inc" }, t("Outside test: {name}", { name: card.external_test.dataset })), h("span", {}, t("AUC {v} (0.5 means guessing)", { v: card.external_test.full.auc }))) : null,
      h("a", { href: "#models" }, t("See Model Center"))));
}


// ------------------------------------------------------------------ Photo facts (device / time / place / hidden data)
const PF_BADGE = { found: ["b-inc", "Found in file"], not_present: ["b-inc", "Not present"], not_run: ["b-unsup", "Tool not run"], engine_failed: ["b-fail", "Tool failed"],
  indicators_found: ["b-anom", "Indicators found"], none_detected: ["b-none", "None detected"], inconclusive: ["b-inc", "Inconclusive"] };
export async function photoFactsCard(eid) {
  const box = h("div", { class: "card", "aria-live": "polite" }, h("h3", { style: { marginTop: 0 } }, t("Photo facts")), h("div", { class: "dim", role: "status" }, t("loading…")));
  let f; try { f = await api(`/evidence/${eid}/photo-facts`); } catch (e) { clear(box).append(h("h3", { style: { marginTop: 0 } }, t("Photo facts")), h("div", { class: "notice", role: "alert" }, t("Error: ") + e.message)); return box; }
  const row = (label, d, body) => { const [cls, txt] = PF_BADGE[d.state] || ["b-inc", d.state];
    return h("div", { class: "row", style: { alignItems: "flex-start", margin: "6px 0" } }, h("b", { style: { minWidth: "9em" } }, t(label)), h("span", { class: "badge " + cls }, t(txt)),
      h("span", {}, body, h("div", { class: "dim" }, t(d.note || "")), d.note2 ? h("div", { class: "dim" }, t(d.note2)) : null)); };
  const dv = f.device, ca = f.captured_at, lo = f.location, hd = f.hidden_data;
  clear(box).append(h("h3", { style: { marginTop: 0 } }, t("Photo facts")),
    row("Device", dv, dv.state === "found" ? h("span", { class: "ltr" }, [dv.make, dv.model].filter(Boolean).join(" ") + (dv.lens ? " · " + dv.lens : "") + (dv.software ? " · " + dv.software : "")) : null),
    row("Captured at", ca, ca.state === "found" ? h("span", { class: "ltr" }, ca.time + " (" + ca.source + ")") : null),
    row("Location", lo, lo.state === "found" || lo.state === "inconclusive" ? h("span", {}, h("span", { class: "ltr mono" }, `${lo.latitude}, ${lo.longitude}`),
      lo.map_link ? h("div", {}, h("a", { href: lo.map_link, target: "_blank", rel: "noopener noreferrer" }, t("Open in a map (contacts an external site)"))) : null) : null),
    row("Hidden data", hd, hd.items && hd.items.length ? h("ul", {}, hd.items.map((i) => h("li", { class: "ltr" }, i.kind + ": " + i.detail))) : null),
    h("div", { class: "dim" }, t("These are claims made by the file and results of the tools that ran. This card gives no verdict about authenticity.")));
  return box;
}
export async function photoFactsPage() {
  const sel = h("select", { "aria-label": t("Evidence") }, h("option", { value: "" }, t("— choose evidence —")), (state.evidence || []).map((e) => h("option", { value: e.id }, `${e.evidence_no} · ${e.original_name}`)));
  const slot = h("div", {}); sel.addEventListener("change", async () => { clear(slot); if (sel.value) slot.append(await photoFactsCard(+sel.value)); });
  return h("div", {}, h("h2", {}, t("Photo facts")), h("p", { class: "dim" }, t("Camera, capture time, GPS position and hidden-data indicators, taken from the results of the Metadata and Steganography tools. Run those tools first; this page never re-analyses the picture.")), sel, slot);
}

// ------------------------------------------------------------------ Provenance (honest status page)
export async function provenance() {
  return h("div", {}, h("h2", {}, t("Provenance and Content Credentials")),
    h("div", { class: "card status-card" }, h("div", { class: "row" }, h("span", { class: "badge b-unsup" }, "⊘ " + t("Not available in this version")), h("b", {}, t("C2PA Content Credentials and watermark verification are not implemented yet."))),
      h("p", {}, t("When added, Rafidain will report one of: verified, invalid, missing, unsupported or inconclusive. A missing credential never means a picture is authentic or fake.")),
      h("p", { class: "dim" }, t("What Rafidain can read today is the picture’s embedded metadata (Image History → Metadata). Metadata is what the file claims; it is not verified provenance."))),
    h("a", { href: "#history/metadata" }, t("Open metadata analysis")));
}

// ------------------------------------------------------------------ Image History (labs)
export const historyLab = () => EngineLab({ title: "Compression and resizing history", engines: ["double_jpeg", "resampling"] });

// ------------------------------------------------------------------ AI Assistant (honest status page)
export async function assistant() {
  return h("div", {}, h("h2", {}, t("AI Assistant")), pageIntro("assistant"),
    h("div", { class: "card status-card" }, h("div", { class: "row" }, h("span", { class: "badge b-unsup" }, "⊘ " + t("Not available in this version")), h("b", {}, t("No assistant model is installed."))),
      h("p", {}, t("Nothing is generated or summarised here. Every explanation you see in Rafidain comes from fixed texts written for each tool, not from a language model.")),
      h("p", { class: "dim" }, t("If an assistant is added later it will run on this computer, will not be able to change measurements, and will be clearly labelled."))));
}

// ------------------------------------------------------------------ Model Center
export async function modelCenter() {
  const diag = await api("/diagnostics"), eng = state.engines.find((e) => e.name === "fusion"), card = eng && eng.disclosure, rt = diag.ml_runtime;
  const adv = isAdvanced();
  const pct = (x) => (x * 100).toFixed(0) + "%";
  const fusion = !card ? null : h("div", { class: "card" }, h("h3", { style: { marginTop: 0 } }, t("Built-in machine-learning tool"), " ", mlBadge()),
    h("p", {}, engineChecks("fusion")),
    h("div", { class: "row" }, t("Runtime check"), h("span", { class: "badge " + (rt.ok ? "b-none" : "b-fail") }, (rt.ok ? "● " : "✕ ") + `scikit-learn ${rt.installed || t("not installed")}`),
      h("span", { class: "dim" }, t("required {v}", { v: rt.required }))),
    rt.ok ? null : h("div", { class: "notice" }, t("The tool refuses to run on any other scikit-learn version, because the model could silently give different scores. Install the required version.")),
    h("p", { class: "plain" }, t("Tested on {n} held-out pictures from one old dataset: AUC {a}, but it wrongly flagged about {f} of untouched pictures. On AI-edited pictures from another source it was at chance level (AUC {e}).", { n: card.heldout_casia1.n, a: card.heldout_casia1.full.auc, f: pct(card.heldout_casia1.full.fpr), e: card.external_test.full.auc })),
    h("div", { class: "notice" }, t("These figures come from old, small datasets and are not real-world accuracy.")),
    adv ? h("div", {}, h("h4", {}, t("Model files")), table([{ label: "Variant", key: "v" }, { label: "File", key: "file", mono: true }, { label: "SHA-256", key: "sha", mono: true }, { label: "Threshold", key: "thr" }],
      Object.entries(card.models).map(([v, m]) => ({ v, file: m.file, sha: m.sha256, thr: m.threshold }))),
      h("h4", {}, t("Not established")), h("ul", {}, card.not_established.map((x) => h("li", {}, x))), h("div", { class: "dim" }, card.independence)) : null);
  const catalogue = await aiForensics();
  return h("div", {}, h("h2", {}, t("Model Center")), pageIntro("models"), fusion,
    h("div", { class: "notice" }, t("Models are never downloaded automatically. Analysis runs on this computer and pictures are never uploaded to an outside service.")), catalogue);
}
