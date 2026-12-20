// DOM helpers. All dynamic content goes through textContent / text nodes (never innerHTML).
import { t, isAdvanced } from "./i18n.js";
import { pageHelp } from "./help.js";
export function h(tag, props, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v == null || v === false) continue;
    if (k === "class") e.className = v;
    else if (k === "style" && typeof v === "object") Object.assign(e.style, v);
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (k === "value") e.value = v;
    else if (v === true) e.setAttribute(k, "");
    else e.setAttribute(k, v);
  }
  for (const c of kids.flat(Infinity)) if (c != null && c !== false) e.append(c.nodeType ? c : document.createTextNode(String(c)));
  return e;
}
export const clear = (el) => { while (el.firstChild) el.removeChild(el.firstChild); return el; };

// Replace children, flattening arrays (native append() would stringify arrays).
export function fill(el, ...kids) {
  clear(el);
  for (const c of kids.flat(Infinity)) if (c != null && c !== false) el.append(c.nodeType ? c : document.createTextNode(String(c)));
  return el;
}

export function toast(msg, err = false) {
  const t = h("div", { class: "toast" + (err ? " err" : ""), role: "status" }, msg);
  document.body.append(t); setTimeout(() => t.remove(), err ? 7000 : 3500);
}
export const fail = (e) => toast(e.message || String(e), true);

const BADGE = { "Anomaly Detected": "b-anom", "No Anomaly Detected": "b-none", "Inconclusive": "b-inc",
  "Analysis Failed": "b-fail", "Unsupported Input": "b-unsup" };
// Status is never conveyed by colour alone: every badge carries a text label and a symbol.
const SYM = { "Anomaly Detected": "▲ ", "No Anomaly Detected": "● ", "Inconclusive": "◆ ", "Analysis Failed": "✕ ", "Unsupported Input": "⊘ " };
export const badge = (s) => h("span", { class: "badge " + (BADGE[s] || "b-inc") }, (SYM[s] || "") + t(s));
export const mlBadge = () => h("span", { class: "badge b-ml", title: t("Machine learning (experimental)") }, "ML · " + t("experimental"));

export function table(cols, rows, { onRow, selected } = {}) {
  return h("table", {}, h("thead", {}, h("tr", {}, cols.map((c) => h("th", {}, c.label ? t(c.label) : "")))),
    h("tbody", {}, rows.map((r) => h("tr", { class: (onRow ? "click " : "") + (selected && selected(r) ? "sel" : ""),
      onclick: onRow ? () => onRow(r) : null, tabindex: onRow ? "0" : null,
      onkeydown: onRow ? (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onRow(r); } } : null }, cols.map((c) => h("td", { class: c.mono ? "mono" : "" }, c.render ? c.render(r) : r[c.key] ?? ""))))));
}
export const pretty = (o) => JSON.stringify(o, null, 1);
export const short = (s, n = 12) => (s || "").slice(0, n);

export function section(title, ...kids) { return h("div", { class: "card" }, title ? h("h3", { style: { marginTop: 0 } }, t(title)) : null, kids); }

// Short "what it does / what to upload / what it means" panel. Collapsed by default so pages stay clean; the person opens it when needed.
export function pageIntro(id) {
  const p = pageHelp(id); if (!p) return null;
  const d = h("details", { class: "intro" }, h("summary", {}, "ⓘ " + t("About this page")),
    h("dl", {}, h("dt", {}, t("What it does")), h("dd", {}, p.what), h("dt", {}, t("What to upload")), h("dd", {}, p.upload), h("dt", {}, t("What the result means")), h("dd", {}, p.meaning)));
  return d;
}
// Small inline help: a button that reveals a sentence (keyboard and screen-reader friendly).
export function tip(text) {
  const box = h("span", { class: "tipbox", hidden: true, role: "note" }, text);
  const b = h("button", { class: "tip", type: "button", "aria-expanded": "false", "aria-label": t("Help"), onclick: () => { box.hidden = !box.hidden; b.setAttribute("aria-expanded", String(!box.hidden)); } }, "?");
  return h("span", { class: "tipwrap" }, b, box);
}

// Brand mark: two rivers (الرافدين). Static SVG built with createElementNS, no dynamic content.
export function logo() {
  const NS = "http://www.w3.org/2000/svg", svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", "0 0 32 32"); svg.setAttribute("aria-hidden", "true"); svg.setAttribute("fill", "none");
  for (const d of ["M3 11c4-5 6 5 10 0s6 5 10 0 5 2 6 1", "M3 21c4-5 6 5 10 0s6 5 10 0 5 2 6 1"]) {
    const p = document.createElementNS(NS, "path"); p.setAttribute("d", d); p.setAttribute("stroke", "currentColor");
    p.setAttribute("stroke-width", "2.6"); p.setAttribute("stroke-linecap", "round"); p.setAttribute("stroke-linejoin", "round"); svg.append(p);
  }
  return svg;
}
