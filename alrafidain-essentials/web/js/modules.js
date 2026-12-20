import { api, authBlob, download, session } from "./api.js";
import { h, clear, fill, badge, fail, toast, table, pretty, section, short } from "./ui.js";
import { state } from "./state.js";
import { t, prefs, setPref, FONT_OPTIONS } from "./i18n.js";
import { Viewer, loadImage, channelCanvas } from "./viewer.js";
import { EngineLab, openAnalysis, artifactImg } from "./engine_lab.js";
import { pageIntro } from "./ui.js";
import { engineName } from "./help.js";

const evOptions = (sel) => state.evidence.map((e) => h("option", { value: e.id, selected: e.id === sel }, `${e.evidence_no}  ${e.original_name}`));
const evSelect = (opts = {}) => h("select", { "aria-label": opts.label || t("Evidence"), ...opts }, h("option", { value: "" }, t("— select evidence —")), evOptions());
const COLORS = { ela: "#ff7b72", copy_move: "#ffb26b", splicing: "#d2a8ff", resampling: "#79c0ff", double_jpeg: "#56d364", noise_residual: "#f2cc60", pixel_stats: "#ff9bce", cfa: "#a5d6ff", compare: "#ffffff" };

const badge2 = (ok) => h("span", { class: "badge " + (ok ? "b-none" : "b-fail") }, (ok ? "● " : "✕ ") + t(ok ? "chain valid" : "CHAIN BROKEN"));

// ------------------------------------------------------------ 2 Investigations
export async function investigations(refresh) {
  const cn = h("input", { placeholder: t("Case number") }), ti = h("input", { placeholder: t("Title") }), de = h("input", { placeholder: t("Description"), style: { width: "260px" } });
  const create = async () => { try { const r = await api("/investigations", { method: "POST", body: { case_number: cn.value, title: ti.value, description: de.value } }); state.investigationId = r.id; toast(t("Investigation created")); await refresh(); } catch (e) { fail(e); } };
  return h("div", {}, h("h2", {}, t("Investigation Manager")),
    section(t("New investigation"), h("div", { class: "row" }, cn, ti, de, h("button", { class: "primary", onclick: create }, t("Create")))),
    section(t("Investigations"), table([{ label: "ID", key: "id" }, { label: "Case", key: "case_number" }, { label: "Title", key: "title" }, { label: "Evidence", key: "evidence_count" }, { label: "Created (UTC)", key: "created_utc" }],
      state.investigations, { onRow: (r) => { state.investigationId = r.id; refresh(); }, selected: (r) => r.id === state.investigationId })));
}

// ------------------------------------------------------------ 3 Evidence manager
export async function evidence(refresh) {
  const list = h("div", {}), cust = h("div", {}), log = h("div", {});
  const q = h("input", { placeholder: t("Search name / EV no / hash"), style: { width: "260px" } });
  async function upload(files) {
    if (!state.investigationId) return toast("Select or create an investigation first", true);
    for (const f of files) {
      const fd = new FormData(); fd.append("investigation_id", state.investigationId); fd.append("file", f);
      try { const ev = await api("/evidence/upload", { method: "POST", form: fd }); log.append(h("div", {}, `✔ ${f.name} → ${ev.evidence_no}  sha256 ${ev.sha256}`)); }
      catch (e) { log.append(h("div", { style: { color: "var(--bad)" } }, `✘ ${f.name}: ${e.message}`)); }
    }
    await refresh();
  }
  const drop = h("div", { class: "drop", tabindex: 0 }, t("Drag & drop evidence here, or "), h("label", { style: { display: "inline", textTransform: "none", color: "var(--accent)", cursor: "pointer" } }, t("browse"),
    h("input", { type: "file", multiple: true, hidden: true, onchange: (e) => upload([...e.target.files]) })));
  drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("over"); });
  drop.addEventListener("dragleave", () => drop.classList.remove("over"));
  drop.addEventListener("drop", (e) => { e.preventDefault(); drop.classList.remove("over"); upload([...e.dataTransfer.files]); });
  async function show() {
    const rows = state.evidence.filter((e) => !q.value || (e.original_name + e.evidence_no + e.sha256).toLowerCase().includes(q.value.toLowerCase()));
    clear(list).append(table([{ label: "EV no", key: "evidence_no", mono: true }, { label: "Name", key: "original_name" }, { label: "Bytes", key: "size_bytes" },
      { label: "SHA-256", render: (e) => e.sha256, mono: true }, { label: "Acquired (UTC)", key: "acquired_utc" },
      { label: "", render: (e) => h("div", { class: "row" },
        h("button", { onclick: async (ev) => { ev.stopPropagation(); try { const v = await api(`/evidence/${e.id}/verify`, { method: "POST" }); toast(v.ok ? t("Integrity verified: hashes match") : t("INTEGRITY FAILURE"), !v.ok); custody(e); } catch (x) { fail(x); } } }, t("Verify")),
        h("button", { onclick: (ev) => { ev.stopPropagation(); download(`/evidence/${e.id}/preview?raw=1`, e.original_name).catch(fail); } }, t("Original"))) }],
      rows, { onRow: custody }));
  }
  async function custody(e) {
    const ev = await api(`/evidence/${e.id}/custody`);
    clear(cust).append(h("h3", {}, t("Chain of custody — {no}", { no: e.evidence_no })), h("div", { class: "dim" }, t("Application-level record; not a certified legal chain-of-custody.")),
      table([{ label: "UTC", key: "ts_utc" }, { label: "Event", key: "event_type" }, { label: "Actor", key: "actor" }, { label: "Detail", key: "detail", mono: true }], ev));
  }
  q.addEventListener("input", show); show();
  return h("div", {}, h("h2", {}, t("Evidence Manager")), h("div", { class: "dim" }, state.investigationId ? t("Active investigation id {id}", { id: state.investigationId }) : t("No active investigation")),
    section(null, drop, log), section(t("Evidence"), h("div", { class: "row" }, q), list), section(null, cust));
}

// ------------------------------------------------------------ 4 Forensic viewer
export async function viewer() {
  const v = new Viewer({ height: 560 }); const sel = evSelect(), chan = h("select", {}, ["rgb", "r", "g", "b"].map((m) => h("option", { value: m }, m === "rgb" ? t("Full colour") : t("{c} channel", { c: m.toUpperCase() }))));
  const ov = h("div", { class: "row" }); let img = null, regions = [];
  async function load() {
    if (!sel.value) return; img = await loadImage(await authBlob(`/evidence/${sel.value}/preview`));
    const an = (await api(`/analyses?evidence_id=${sel.value}`)); const seen = new Set(); regions = [];
    for (const a of an) { if (seen.has(a.engine)) continue; seen.add(a.engine); const r = await api(`/analyses/${a.id}`);
      const rs = r.findings.flatMap((f) => f.regions.map((g) => ({ ...g, color: COLORS[a.engine] || "#fff", engine: a.engine, label: `${a.engine}:${g.label || ""}` }))); if (rs.length) regions.push({ engine: a.engine, rs, on: true }); }
    fill(ov, h("span", { class: "k" }, t("Overlays:")), regions.length ? regions.map((g) => h("label", { style: { display: "inline", textTransform: "none", color: COLORS[g.engine] } }, h("input", { type: "checkbox", checked: true, onchange: (e) => { g.on = e.target.checked; paint(); } }), ` ${g.engine} (${g.rs.length})`)) : h("span", { class: "dim" }, t("no regions in stored findings")));
    v.info = `${img.naturalWidth}x${img.naturalHeight}`; paint();
  }
  const paint = () => { if (img) v.setLayers([{ src: channelCanvas(img, chan.value) }], regions.filter((g) => g.on).flatMap((g) => g.rs)); };
  sel.addEventListener("change", load); chan.addEventListener("change", paint);
  return h("div", {}, h("h2", {}, t("Image Forensic Viewer")), h("div", { class: "row" }, sel, chan, h("button", { onclick: () => v.fit() || v.draw() }, t("Fit"))), ov, v.el,
    h("div", { class: "dim" }, t("Wheel = zoom · drag = pan · Shift+drag = region statistics · double-click = reset. Views are canvas working copies; the stored original is never modified. Overlays are regions from stored engine findings.")));
}

// ------------------------------------------------------------ 5/6/9 labs
export const manipulation = () => EngineLab({ title: t("Manipulation Detection Lab"), engines: ["ela", "copy_move", "splicing", "noise_residual", "pixel_stats", "cfa", "fusion"] });
export const structure = () => EngineLab({ title: t("File Structure Inspector"), engines: ["file_structure"] });

export async function camera() {
  const refs = h("select", { multiple: true, size: 8, style: { minWidth: "300px" } }, state.evidence.map((e) => h("option", { value: e.id }, `${e.evidence_no}  ${e.original_name}`)));
  return h("div", {}, h("div", { class: "notice" }, t("Without ≥5 same-resolution reference images from the candidate camera, no fingerprint is created and the result is Inconclusive. A correlation means 'sensor-consistent with the supplied references' only — it does not identify a camera or an author.")),
    section(t("Reference images (candidate camera)"), h("div", {}, refs)),
    EngineLab({ title: t("Camera Forensics Lab"), engines: ["prnu"], extra: () => ({ reference_evidence_ids: [...refs.selectedOptions].map((o) => +o.value) }) }));
}

// ------------------------------------------------------------ 7 Metadata intelligence
export async function metadata() {
  const A = evSelect(), B = evSelect(), out = h("div", {});
  async function latest(id) { const an = (await api(`/analyses?evidence_id=${id}`)).find((a) => a.engine === "metadata"); return an ? api(`/analyses/${an.id}`) : null; }
  function gpsSvg(g) {
    const NS = "http://www.w3.org/2000/svg", s = document.createElementNS(NS, "svg"); s.setAttribute("viewBox", "0 0 360 180"); s.setAttribute("width", "360"); s.setAttribute("role", "img");
    s.setAttribute("aria-label", `GPS position ${g.latitude}, ${g.longitude}`);
    const mk = (n, a) => { const e = document.createElementNS(NS, n); for (const k in a) e.setAttribute(k, a[k]); s.append(e); return e; };
    mk("rect", { width: 360, height: 180, fill: "#0f141b", stroke: "#2a3441" });
    for (let x = 0; x <= 360; x += 30) mk("line", { x1: x, y1: 0, x2: x, y2: 180, stroke: "#1f2a37" });
    for (let y = 0; y <= 180; y += 30) mk("line", { x1: 0, y1: y, x2: 360, y2: y, stroke: "#1f2a37" });
    mk("line", { x1: 180, y1: 0, x2: 180, y2: 180, stroke: "#334" }); mk("line", { x1: 0, y1: 90, x2: 360, y2: 90, stroke: "#334" });
    mk("circle", { cx: g.longitude + 180, cy: 90 - g.latitude, r: 4, fill: "#e5534b" }); return s;
  }
  async function show() {
    clear(out); if (!A.value) return; const ra = await latest(A.value);
    if (!ra) return out.append(h("div", { class: "notice" }, t("No metadata analysis yet for this evidence. Run it below first.")));
    const m = ra.raw_measurements;
    out.append(h("div", { class: "notice" }, t("Backend: {b}. Metadata is claimed data, not verified fact; filesystem times are never treated as capture time.", { b: m.backend })));
    const tl = [...(m.timeline || [])].sort((a, b) => (a.time > b.time ? 1 : -1));
    out.append(section(t("Timeline (embedded timestamps only)"), tl.length ? table([{ label: "Time", key: "time", mono: true }, { label: "Event", key: "label" }, { label: "Source", key: "source" }], tl) : h("div", { class: "dim" }, t("no embedded timestamps"))));
    const g = m.gps; out.append(section("GPS", g && g.latitude != null ? h("div", {}, gpsSvg(g), h("div", { class: "mono" }, `lat ${g.latitude}  lon ${g.longitude}  alt ${g.altitude ?? "n/a"}  in-range:${g.valid_range}`)) : h("div", { class: "dim" }, t("no GPS tags"))));
    out.append(section(t("Findings"), ra.findings.map((f) => h("div", { class: "finding" }, badge(f.status), " ", f.observation, f.interpretation ? h("div", { class: "dim" }, f.interpretation) : null))));
    out.append(section(t("All tags"), table([{ label: "Tag", key: "k", mono: true }, { label: "Value", key: "v" }], Object.entries(m.flat || {}).map(([k, v]) => ({ k, v: String(v).slice(0, 300) })))));
    if (B.value) { const rb = await latest(B.value); if (!rb) out.append(h("div", { class: "notice" }, t("Evidence B has no metadata analysis.")));
      else { const fa = m.flat || {}, fb = rb.raw_measurements.flat || {}; const keys = [...new Set([...Object.keys(fa), ...Object.keys(fb)])].sort();
        out.append(section(t("Comparison A vs B (differing tags)"), table([{ label: "Tag", key: "k", mono: true }, { label: "A", key: "a" }, { label: "B", key: "b" }], keys.filter((k) => String(fa[k]) !== String(fb[k])).map((k) => ({ k, a: fa[k] ?? "—", b: fb[k] ?? "—" }))))); } }
    out.append(h("div", {}, h("button", { onclick: () => { const u = URL.createObjectURL(new Blob([JSON.stringify(m, null, 2)], { type: "application/json" })); const a = h("a", { href: u, download: "metadata-raw.json" }); a.click(); } }, t("Export raw metadata JSON"))));
  }
  A.addEventListener("change", show); B.addEventListener("change", show);
  return h("div", {}, h("h2", {}, t("Metadata Intelligence")), h("div", { class: "row" }, h("span", { class: "k" }, "A"), A, h("span", { class: "k" }, t("compare with B")), B, h("button", { onclick: show }, t("Reload"))), out,
    EngineLab({ engines: ["metadata"] }));
}

// ------------------------------------------------------------ 8 Steganography
export async function stego() {
  const v = new Viewer({ height: 420 }), sel = evSelect(), ch = h("select", {}, ["r", "g", "b"].map((c) => h("option", { value: c }, c.toUpperCase()))),
    bit = h("input", { type: "range", min: 0, max: 7, value: 0 }), lab = h("span", { class: "mono" }, "bit 0 (LSB)"); let img = null;
  const paint = () => { if (!img) return; lab.textContent = `bit ${bit.value}${bit.value === "0" ? " (LSB)" : ""}`; v.setLayers([{ src: channelCanvas(img, `bit:${ch.value}:${bit.value}`) }]); };
  sel.addEventListener("change", async () => { if (sel.value) { img = await loadImage(await authBlob(`/evidence/${sel.value}/preview`)); paint(); } });
  ch.addEventListener("change", paint); bit.addEventListener("input", paint);
  return h("div", {}, h("h2", {}, t("Steganography Lab")),
    section(t("Bit-plane visualization (computed from decoded pixels of a working copy)"), h("div", { class: "row" }, sel, ch, bit, lab), v.el,
      h("div", { class: "dim" }, t("White = bit set. Random-looking LSB planes are normal for noisy camera images and are not proof of hidden data."))),
    EngineLab({ title: t("Statistical and structural hidden-data analysis"), engines: ["steganography"] }));
}

// ------------------------------------------------------------ 10 Comparison lab
export async function compare() {
  const A = evSelect(), B = evSelect(), mode = h("select", {}, [["side", t("Side by side (synced)")], ["overlay", t("Alpha overlay")], ["diff", t("Difference")]].map(([v, t]) => h("option", { value: v }, t))),
    alpha = h("input", { type: "range", min: 0, max: 100, value: 50 }), gain = h("input", { type: "range", min: 1, max: 20, value: 1 }),
    chan = h("select", {}, ["rgb", "r", "g", "b"].map((m) => h("option", { value: m }, m.toUpperCase())));
  const va = new Viewer({ height: 420 }), vb = new Viewer({ height: 420 }); let ia = null, ib = null, syncing = false;
  const link = (src, dst) => { src.onView = (vw) => { if (!syncing) { syncing = true; dst.setView(vw, true); syncing = false; } }; };
  link(va, vb); link(vb, va);
  const box = h("div", { class: "grid g2" }, va.el, vb.el);
  async function load() {
    if (A.value) ia = await loadImage(await authBlob(`/evidence/${A.value}/preview`)); if (B.value) ib = await loadImage(await authBlob(`/evidence/${B.value}/preview`)); paint();
  }
  function paint() {
    if (!ia) return; const a = channelCanvas(ia, chan.value), b = ib ? channelCanvas(ib, chan.value) : null;
    box.style.gridTemplateColumns = mode.value === "side" ? "" : "1fr"; vb.el.style.display = mode.value === "side" ? "" : "none";
    va.canvas.style.filter = mode.value === "diff" ? `brightness(${gain.value})` : "";
    if (mode.value === "side") { va.setLayers([{ src: a }]); if (b) vb.setLayers([{ src: b }]); }
    else if (b) va.setLayers([{ src: a }, mode.value === "overlay" ? { src: b, alpha: alpha.value / 100 } : { src: b, blend: "difference" }]);
    else va.setLayers([{ src: a }]);
  }
  [A, B].forEach((s) => s.addEventListener("change", load)); [mode, alpha, gain, chan].forEach((c) => c.addEventListener("input", paint));
  return h("div", {}, h("h2", {}, t("Image Comparison Lab")),
    h("div", { class: "row" }, h("span", { class: "k" }, "A"), A, h("span", { class: "k" }, "B"), B, mode, chan, h("span", { class: "k" }, t("alpha")), alpha, h("span", { class: "k" }, t("diff gain")), gain), box,
    h("div", { class: "dim" }, t("Viewer blending is a display-side working copy. Quantitative SSIM/PSNR/histograms and registration (ORB+RANSAC with the recorded transform matrix) are computed and stored by the server engine below. Evidence A is selected in the engine panel; set B here.")),
    EngineLab({ title: t("Server-side measurements (stored, hash-bound)"), engines: ["compare"], extra: () => ({ other_evidence_id: +B.value || 0 }) }));
}

// ------------------------------------------------------------ 11 Visualization workspace
export async function visualization() {
  const sel = evSelect(), list = h("div", {}), board = h("div", { class: "grid g2" });
  async function pin(a, art) {
    const card = h("div", { class: "card" },
      h("div", { class: "row" }, h("b", {}, `${a.engine} · ${art.name}`), h("button", { onclick: () => card.remove() }, t("Remove"))),
      await artifactImg(a.id, art),
      h("div", { class: "mono dim" }, t("params") + " " + JSON.stringify(art.parameters) + "  sha256 " + short(art.sha256, 16)));
    board.append(card);
  }
  sel.addEventListener("change", async () => {
    clear(list);
    if (!sel.value) return;
    const an = await api(`/analyses?evidence_id=${sel.value}`);
    for (const a of an) {
      const r = await api(`/analyses/${a.id}`);
      if (!(r.artifacts || []).length) continue;
      list.append(h("div", { class: "row" }, h("b", {}, `#${a.id} ${a.engine}`),
        (r.artifacts || []).map((art) => h("button", { onclick: () => pin(a, art) }, art.name))));
    }
    if (!list.children.length) list.append(h("div", { class: "dim" }, t("No visual outputs recorded for this evidence. Run an analysis first.")));
  });
  return h("div", {}, h("h2", {}, t("Visualization Workspace")),
    h("div", { class: "dim" }, t("Every image here was produced by an engine from real measurements; legend, scale and parameters are shown with it.")),
    h("div", { class: "row" }, sel), list, board);
}

// ------------------------------------------------------------ 12 Reports
export async function reports() {
  const inv = h("select", {}, state.investigations.map((i) => h("option", { value: i.id, selected: i.id === state.investigationId }, `${i.case_number} — ${i.title}`))),
    notes = h("textarea", { rows: 5, style: { width: "100%" }, placeholder: t("Analyst notes (included verbatim)") }), list = h("div", {});
  async function refresh() { const ex = await api("/exports"); clear(list).append(table([{ label: "File", key: "name", mono: true }, { label: "Bytes", key: "bytes" }, { label: "", render: (f) => h("button", { onclick: () => download(`/exports/${f.name}`, f.name).catch(fail) }, "Download") }], ex)); }
  const lang = h("select", { "aria-label": t("Report language (PDF)") }, h("option", { value: "en", selected: prefs.lang === "en" }, "English"), h("option", { value: "ar", selected: prefs.lang === "ar" }, "العربية"));
  const gen = (kind) => async () => { try { toast(t("Generating…")); const r = await api("/reports", { method: "POST", body: { investigation_id: +inv.value, kind, notes: notes.value, lang: lang.value } }); toast(t("Created ") + r.file); refresh(); } catch (e) { fail(e); } };
  refresh();
  return h("div", {}, h("h2", {}, t("Report Generator")),
    section(null, h("label", {}, t("Investigation")), inv, h("label", {}, t("Analyst notes")), notes, h("label", {}, t("Report language (PDF)")), lang,
      h("div", { class: "row", style: { marginTop: "8px" } }, h("button", { class: "primary", onclick: gen("pdf") }, t("Generate PDF")), h("button", { onclick: gen("json") }, t("Generate JSON"))),
      h("div", { class: "dim" }, t("Reports contain stored results only: hashes, parameters, versions, measurements, findings (observation separated from interpretation), visuals, custody events and limitations. Each export is hashed and logged."))),
    section(t("Exports"), list));
}

// ------------------------------------------------------------ 13 Audit
export async function audit() {
  const q = h("input", { placeholder: t("Filter action / actor / detail"), style: { width: "280px" } }), box = h("div", {}), st = h("span", {});
  async function load() { const rows = await api("/audit?limit=500&q=" + encodeURIComponent(q.value)); clear(box).append(table([{ label: "#", key: "seq" }, { label: "UTC", key: "ts_utc" }, { label: "Actor", key: "actor" }, { label: "Action", key: "action" }, { label: "Detail", key: "detail", mono: true }, { label: "Entry hash", render: (r) => short(r.entry_hash, 14), mono: true }], rows)); }
  const verify = async () => { const v = await api("/audit/verify"); clear(st).append(badge2(v.ok), ` ${t("{n} entries", { n: v.entries })}${v.ok ? "" : " — " + t("first bad seq {s}", { s: v.first_bad_seq })}`); };
  q.addEventListener("input", load); load(); verify();
  return h("div", {}, h("h2", {}, t("Audit Log")), h("div", { class: "row" }, q, h("button", { onclick: verify }, t("Verify hash chain")), st), box);
}

// ------------------------------------------------------------ 14 Settings
export async function settings(refresh) {
  const u = h("input", { placeholder: t("username") }), p = h("input", { type: "password", placeholder: t("password (≥10 chars)") }), r = h("select", {}, ["analyst", "viewer", "admin"].map((x) => h("option", {}, x)));
  const d = await api("/diagnostics");
  const again = () => (refresh ? refresh() : location.reload());
  const mkSel = (label, key, opts) => h("div", {}, h("label", {}, t(label)), h("select", { "aria-label": t(label), onchange: (e) => setPref(key, e.target.value, again) }, opts.map(([v, l]) => h("option", { value: v, selected: prefs[key] === v }, t(l)))));
  const themeCard = (v, label) => h("button", { class: "theme-card", type: "button", "aria-pressed": String(prefs.theme === v), onclick: () => setPref("theme", v, again) },
    h("span", { class: "mini " + (v === "system" ? "auto" : v) }, h("i", { class: "s" }), h("i", { class: "m" }, h("b"), h("b"))), h("span", {}, t(label)));
  const dot = (v, label) => h("button", { class: "dot " + v, type: "button", "aria-pressed": String(prefs.accent === v), "aria-label": t(label), title: t(label), onclick: () => setPref("accent", v, again) });
  return h("div", {}, h("h2", {}, t("Settings")),
    section(t("Appearance"), h("label", {}, t("Theme")), h("div", { class: "pick", role: "group", "aria-label": t("Theme") }, themeCard("dark", "Dark"), themeCard("light", "Light"), themeCard("system", "Auto")),
      h("label", {}, t("Accent colour")), h("div", { class: "dots", role: "group", "aria-label": t("Accent colour") }, dot("blue", "Blue"), dot("green", "Green"), dot("purple", "Purple"), dot("orange", "Orange")),
      h("div", { class: "row" }, mkSel("Language", "lang", [["en", "English"], ["ar", "العربية"]]), mkSel("Font", "font", Object.entries(FONT_OPTIONS))),
      h("div", { class: "dim" }, t("Saved in this browser only."))),
    section(t("Interface mode"), h("div", { class: "row" }, mkSel("Interface mode", "mode", [["simple", "Simple"], ["advanced", "Advanced"]])),
      h("div", { class: "dim" }, t("Simple mode explains results in plain language. Advanced mode adds raw measurements, scores and parameters. Switching only changes what is shown, never the analysis.")),
      h("div", { class: "row" }, h("button", { onclick: () => setPref("guide", "show", () => { location.hash = "#dashboard"; }) }, t("Show the first-use guide again")))),
    section(t("Session"), h("div", {}, t("Signed in as {user} ({role})", { user: state.user.username, role: state.user.role })), h("button", { onclick: async () => { await api("/logout", { method: "POST" }); session.set(null); location.reload(); } }, t("Log out"))),
    section(t("Server limits (set at deployment)"), h("div", {}, t("Max upload: {mb} MB", { mb: (d.limits.max_upload_bytes / 1048576).toFixed(0) })), h("div", { class: "dim" }, t("Configured via environment/CLI at start-up; not editable at run time."))),
    state.user.role === "admin" ? section(t("Create user"), h("div", { class: "row" }, u, p, r, h("button", { class: "primary", onclick: async () => { try { await api("/users", { method: "POST", body: { username: u.value, password: p.value, role: r.value } }); toast("User created"); u.value = p.value = ""; } catch (e) { fail(e); } } }, t("Create")))) : null);
}

// ------------------------------------------------------------ 15 Diagnostics
export async function diagnostics() {
  const d = await api("/diagnostics"), out = h("div", {});
  const run = async () => { clear(out).append(t("running…")); try { const r = await api("/diagnostics/selftest", { method: "POST" }); clear(out).append(table([{ label: "Engine", key: "engine" }, { label: "Exec", key: "exec_status" }, { label: "Statuses", render: (x) => x.statuses.join(", ") }, { label: "s", key: "seconds" }, { label: "Error", key: "error" }], r)); } catch (e) { fail(e); } };
  return h("div", {}, h("h2", {}, t("Engine Diagnostics")),
    section(t("Software"), table([{ label: "Component", key: "k" }, { label: "Version", key: "v" }], Object.entries(d.software || {}).map(([k, v]) => ({ k, v })))),
    section(t("External tools"), table([{ label: "Tool", key: "k" }, { label: "Available", key: "v" }], Object.entries(d.external_tools_available || {}).map(([k, v]) => ({ k, v: v ? t("yes") : t("no") }))), h("div", { class: "dim" }, t("Unavailable tools are never simulated: the native implementation is used or the feature is reported unavailable."))),
    section("Engines", table([{ label: "Engine", key: "name" }, { label: "Version", key: "version" }, { label: "Requires", key: "input_requirements" }], d.engines)),
    section(t("Self-test"), h("button", { class: "primary", onclick: run }, t("Run all engines on a built-in synthetic image")), out));
}
