import { api, session } from "./api.js";
import { h, clear, fill, fail, logo } from "./ui.js";
import { state } from "./state.js";
import * as M from "./modules.js";
import * as P2 from "./pages2.js";
import { t, prefs, setPref } from "./i18n.js";

import * as S from "./sections.js";
import { pageIntro } from "./ui.js";

const root = document.getElementById("app");
// Program name: Arabic name when the UI is Arabic, English name otherwise.
const NAME = { ar: "أساسيات الرافدين", en: "Al-Rafidain Essentials" };
const brandName = () => NAME[prefs.lang];
const brandNode = () => { document.title = brandName(); return h("a", { class: "brand", href: "#home" }, logo(), h("span", {}, brandName())); };
// 12 sections; each has tabs [id, label, loader]. Hash form: #section/tab
const SECTIONS = [
  ["dashboard", "Dashboard", [["home", "Dashboard", S.dashboard]]],
  ["analyze", "New Image Analysis", [["new", "New Image Analysis", S.newAnalysis]]],
  ["aidetect", "AI Image Detection", [["center", "AI Image Detection", S.aiDetection]]],
  ["manip", "Manipulation Detection", [["lab", "Manipulation Detection Lab", M.manipulation], ["correlation", "Combined view of tool results", P2.correlation]]],
  ["camera", "Camera & Source Analysis", [["prnu", "Camera Forensics", M.camera], ["provenance", "Provenance", S.provenance]]],
  ["history", "Image History Analysis", [["facts", "Photo facts", S.photoFactsPage], ["jpeg", "Compression and resizing history", S.historyLab], ["metadata", "Metadata Intelligence", M.metadata], ["structure", "File Structure", M.structure]]],
  ["advanced", "Advanced Forensics", [["viewer", "Forensic Viewer", M.viewer], ["stego", "Steganography Lab", M.stego], ["compare", "Comparison Lab", M.compare], ["visualization", "Visualization", M.visualization], ["diagnostics", "Diagnostics", M.diagnostics]]],
  ["cases", "Evidence & Cases", [["cases", "Investigations", M.investigations], ["evidence", "Evidence", M.evidence], ["audit", "Audit Log", M.audit]]],
  ["reports", "Reports", [["main", "Report Generator", M.reports]]],
  ["assistant", "AI Assistant", [["main", "AI Assistant", S.assistant]]],
  ["models", "Model Center", [["main", "Model Center", S.modelCenter]]],
  ["settings", "Settings", [["main", "Settings", M.settings]]],
];
const LEGACY = { dashboard: "dashboard/home", investigations: "cases/cases", evidence: "cases/evidence", viewer: "advanced/viewer", manipulation: "manip/lab", camera: "camera/prnu",
  metadata: "history/metadata", stego: "advanced/stego", structure: "history/structure", compare: "advanced/compare", visualization: "advanced/visualization", correlation: "manip/correlation",
  ai: "models", audit: "cases/audit", diagnostics: "advanced/diagnostics" };
const INTRO_ID = { "manip/lab": "manip", "manip/correlation": "manip", "camera/prnu": "camera", "camera/provenance": "camera", "reports/main": "reports", "settings/main": "settings", "dashboard/home": "dashboard" };
export function resolveHash(hash) {
  let x = (hash || "").replace(/^#/, "") || "dashboard"; if (LEGACY[x]) x = LEGACY[x];
  const [sid, tid] = x.split("/"); const sec = SECTIONS.find((s) => s[0] === sid) || SECTIONS[0];
  const tab = sec[2].find((q) => q[0] === tid) || sec[2][0]; return [sec, tab];
}

async function loadState() {
  [state.investigations, state.evidence, state.engines] = await Promise.all([api("/investigations"), api("/evidence"), api("/engines")]);
  if (!state.investigationId && state.investigations.length) state.investigationId = state.investigations[0].id;
}


// Sidebar of the Image Lab: [group title, section ids]. New Image Analysis is the primary button above the groups.
const GROUPS = [
  [null, ["dashboard"]],
  ["Analysis", ["manip", "aidetect", "camera", "history", "advanced"]],
  ["Cases and reports", ["cases", "reports"]],
  ["Tools", ["assistant", "models"]],
];
const FALLBACK_LABS = [
  { id: "image", name: "Image Lab", name_ar: "مختبر الصور", state: "available" },
  { id: "video", name: "Video Lab", name_ar: "مختبر الفيديو", state: "coming_soon" },
  { id: "file", name: "File Lab", name_ar: "مختبر الملفات", state: "coming_soon" },
  { id: "web", name: "Website Lab", name_ar: "مختبر المواقع", state: "coming_soon" },
];
let labsCache = null;
async function getLabs() {
  if (labsCache) return labsCache;
  try { labsCache = (await fetch("/api/suite").then((r) => r.json())).labs; } catch (e) { return FALLBACK_LABS; }
  return labsCache;
}
const labName = (l) => (prefs.lang === "ar" ? l.name_ar : l.name);

const langBtn = (again) => h("button", { class: "ghost", "aria-label": "Language / اللغة", onclick: () => setPref("lang", prefs.lang === "ar" ? "en" : "ar", again) }, prefs.lang === "ar" ? "English" : "العربية");

function authScreen(needsSetup) {
  const u = h("input", { autocomplete: "username", "aria-label": "Username" }), p = h("input", { type: "password", autocomplete: needsSetup ? "new-password" : "current-password", "aria-label": "Password" });
  const go = async () => {
    try {
      if (needsSetup) await api("/setup", { method: "POST", body: { username: u.value, password: p.value } });
      const r = await api("/login", { method: "POST", body: { username: u.value, password: p.value } });
      session.set(r.token); location.reload();
    } catch (e) { fail(e); }
  };
  p.addEventListener("keydown", (e) => e.key === "Enter" && go());
  clear(root).append(h("div", { class: "login card" }, brandNode(),
    h("div", { class: "dim" }, needsSetup ? t("First run: create the administrator account.") : t("Sign in")), h("label", {}, t("Username")), u, h("label", {}, t("Password (≥10 characters)")), p,
    h("div", { class: "row" }, h("button", { class: "primary", onclick: go }, needsSetup ? t("Create admin & sign in") : t("Sign in")), langBtn(() => authScreen(needsSetup)))));
}

function homePage(labs) {
  const card = (l) => {
    const on = l.state === "available";
    return h("a", { class: "lab-card " + (on ? "on" : "soon"), href: on ? "#dashboard" : "#lab/" + l.id },
      h("h3", {}, labName(l)),
      h("p", {}, on ? t("Check photos for edits, camera source, hidden data and file history.") : ""),
      on ? h("span", { class: "open" }, t("Open")) : h("span", { class: "badge b-unsup" }, "⊘ " + t("Coming soon")));
  };
  return h("div", { class: "home" }, h("h1", {}, t("Welcome, {name}", { name: state.user.username })),
    h("p", { class: "sub" }, t("Each lab is a separate workspace. Only the Image Lab is open for now.")),
    h("div", { class: "labs", role: "list", "aria-label": t("Choose a lab") }, labs.map((l) => h("div", { role: "listitem", style: { display: "contents" } }, card(l)))));
}

function soonPage(l, id) {
  return h("div", { class: "soon-page" }, h("h2", {}, l ? labName(l) : id), h("p", {}, h("span", { class: "badge b-unsup" }, "⊘ " + t("Coming soon"))),
    h("p", { class: "dim" }, t("This lab is not built yet. It accepts no files and produces no results.")));
}

async function shell() {
  await loadState();
  const nav = h("nav", {}), main = h("main", {}), jobs = h("span", { class: "jobs" }), invSel = h("select", { "aria-label": t("Active investigation") });
  const fillInv = () => { fill(invSel, h("option", { value: "" }, t("— no investigation —")), state.investigations.map((i) => h("option", { value: i.id, selected: i.id === state.investigationId }, `${i.case_number}: ${i.title}`))); };
  fillInv(); invSel.addEventListener("change", () => { state.investigationId = +invSel.value || null; route(); });
  const menuBtn = h("button", { class: "menu-btn", "aria-label": t("Menu"), onclick: () => box.classList.toggle("open") }, "☰");
  const gear = h("button", { class: "icon-btn", "aria-label": t("Settings"), title: t("Settings"), onclick: () => { location.hash = "#settings"; } }, "⚙");
  const top = h("div", { class: "top" });
  const box = h("div", { class: "shell" }, top, nav, main, h("div", { class: "scrim", onclick: () => box.classList.remove("open") }));
  clear(root).append(box);
  main.id = "main"; main.tabIndex = -1;
  const refresh = async () => { await loadState(); fillInv(); route(); };
  const drawTop = (lab) => fill(top, menuBtn, brandNode(), h("span", { class: "spacer" }), lab ? invSel : null, jobs, langBtn(() => route()), gear,
    h("span", { class: "user ltr" }, `${state.user.username} · ${state.user.role}`),
    h("button", { class: "ghost logout", onclick: async () => { await api("/logout", { method: "POST" }); session.set(null); location.reload(); } }, t("Log out")));
  const backLink = () => h("a", { class: "back-link", href: "#home" }, brandName());

  async function route() {
    box.classList.remove("open");
    const labs = await getLabs(), hash = location.hash.replace(/^#/, "");
    const lm = hash.match(/^lab\/(file|video|web)$/);
    nav.setAttribute("aria-label", t("Navigation")); clear(main);
    if (!hash || hash === "home") { box.classList.add("nonav"); drawTop(false); gear.classList.remove("on"); main.append(homePage(labs)); return; }
    if (lm) { box.classList.add("nonav"); drawTop(false); gear.classList.remove("on"); main.append(backLink(), soonPage(labs.find((l) => l.id === lm[1]), lm[1])); return; }
    const [sec, tab] = resolveHash(location.hash), isSettings = sec[0] === "settings";
    box.classList.toggle("nonav", isSettings); drawTop(!isSettings); gear.classList.toggle("on", isSettings); invSel.setAttribute("aria-label", t("Active investigation")); fillInv();
    const image = labs.find((l) => l.id === "image") || FALLBACK_LABS[0];
    fill(nav, h("a", { class: "back", href: "#home" }, brandName()), h("div", { class: "lab-title" }, labName(image)),
      h("a", { class: "cta" + (sec[0] === "analyze" ? " on" : ""), href: "#analyze", "aria-current": sec[0] === "analyze" ? "page" : null }, "＋ " + t("New Image Analysis")),
      GROUPS.map(([title, ids]) => [title ? h("h6", {}, t(title)) : null,
        ids.map((id) => h("a", { class: id === sec[0] ? "on" : "", href: "#" + id, "aria-current": id === sec[0] ? "page" : null }, t(SECTIONS.find((q) => q[0] === id)[1])))]));
    if (isSettings) main.append(backLink());
    if (sec[2].length > 1) main.append(h("div", { class: "tabs", role: "tablist", "aria-label": t(sec[1]) }, sec[2].map((q) => h("a", { class: "tab" + (q[0] === tab[0] ? " on" : ""), role: "tab", "aria-selected": String(q[0] === tab[0]), href: `#${sec[0]}/${q[0]}` }, t(q[1])))));
    const body = h("div", {}, h("div", { class: "dim", role: "status" }, t("loading…"))); main.append(body);
    try {
      const node = await tab[2](refresh); clear(body).append(node);
      const iid = INTRO_ID[sec[0] + "/" + tab[0]]; if (iid && !node.querySelector(".intro")) { const p = pageIntro(iid); if (p) node.insertBefore(p, node.children[1] || null); }
    } catch (e) { console.error(e && e.stack || e); clear(body).append(h("div", { class: "notice", role: "alert" }, t("Error: ") + e.message)); }
  }
  window.addEventListener("hashchange", () => loadState().then(() => { fillInv(); route(); }));
  route();
  setInterval(async () => { try { const j = await api("/jobs"); const n = j.filter((x) => ["queued", "running"].includes(x.state)).length; jobs.textContent = n ? "⏳ " + t("{n} job(s) running", { n }) : ""; } catch (e) {} }, 2500);
}

(async function start() {
  try {
    const st = await fetch("/api/status").then((r) => r.json());
    if (st.needs_setup) return authScreen(true);
    if (!session.token) return authScreen(false);
    try { state.user = await api("/me"); } catch (e) { session.set(null); return authScreen(false); }
    await shell();
  } catch (e) { root.textContent = t("Server unreachable: ") + e.message; }
})();
