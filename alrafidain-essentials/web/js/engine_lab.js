import { api, authBlob } from "./api.js";
import { h, clear, badge, mlBadge, fail, pretty, toast, table, tip } from "./ui.js";
import { state } from "./state.js";
import { t, prefs, isAdvanced } from "./i18n.js";
import { engineName, engineChecks, engineMeaning, statusPlain } from "./help.js";

const HIDDEN = new Set(["other_path", "reference_paths", "other_evidence_id", "reference_evidence_ids"]);
const OPTIONS = { register: ["none", "similarity", "homography"] };
const isMl = (name) => { const e = state.engines.find((x) => x.name === name); return !!e && e.kind === "ml"; };
const kindOf = (name) => (isMl(name) ? h("span", {}, mlBadge()) : null);
// Engine-written text (observations, methodology, limitations) is English only; say so in Arabic mode.
const englishNote = () => (prefs.lang === "ar" ? h("div", { class: "dim eng-note" }, t("Technical text produced by the analysis engine (English only).")) : null);

export function paramInputs(engine) {
  const inputs = {};
  const rows = Object.entries(engine.default_params || {}).filter(([k]) => !HIDDEN.has(k)).map(([k, v]) => {
    const el = typeof v === "boolean" ? h("input", { type: "checkbox", checked: v, id: `p-${engine.name}-${k}` })
      : OPTIONS[k] ? h("select", { id: `p-${engine.name}-${k}` }, OPTIONS[k].map((o) => h("option", { value: o, selected: o === v }, o)))
      : h("input", { type: typeof v === "number" ? "number" : "text", step: "any", value: v, id: `p-${engine.name}-${k}`, style: { width: "100px" } });
    inputs[k] = { el, def: v };
    return h("div", {}, h("label", { for: `p-${engine.name}-${k}` }, k), el);
  });
  const read = () => Object.fromEntries(Object.entries(inputs).map(([k, { el, def }]) =>
    [k, typeof def === "boolean" ? el.checked : typeof def === "number" ? Number(el.value) : el.value]));
  return { node: h("div", { class: "row" }, rows), read, count: rows.length };
}

export async function artifactImg(analysisId, art) {
  const img = h("img", { alt: art.name, loading: "lazy" });
  authBlob(`/analyses/${analysisId}/artifact/${art.path}`).then((u) => (img.src = u)).catch(() => (img.alt = t("unavailable")));
  return h("figure", { class: "art" }, img,
    h("figcaption", { class: "dim", style: { maxWidth: "520px" } }, h("b", {}, art.name), ": ", art.legend, " ",
      h("i", {}, art.scale ? t("Scale: ") + art.scale : ""), art.explanation ? " " + art.explanation : ""));
}

const RANK = { "Anomaly Detected": 0, "Analysis Failed": 1, "Unsupported Input": 2, "Inconclusive": 3, "No Anomaly Detected": 4 };
const cls = (s) => (s === "Anomaly Detected" ? "anom" : s === "No Anomaly Detected" ? "none" : s === "Analysis Failed" ? "fail" : "");

// Simple mode: one plain-language card per tool. Same stored result, fewer technical details; nothing is recomputed.
function simpleResult(analysisId, r) {
  const wrap = h("div", { class: "result simple" });
  const sts = (r.findings || []).map((f) => f.status).sort((a, b) => RANK[a] - RANK[b]);
  const worst = sts[0] || (r.exec_status === "completed" ? "Inconclusive" : "Analysis Failed");
  const counts = {}; sts.forEach((s) => (counts[s] = (counts[s] || 0) + 1));
  const nRegions = r.findings.reduce((n, f) => n + f.regions.length, 0);
  wrap.append(h("div", { class: "finding " + cls(worst) },
    h("div", { class: "row" }, h("b", {}, engineName(r.engine)), kindOf(r.engine), badge(worst)),
    h("p", { class: "plain" }, statusPlain(worst)),
    worst === "Anomaly Detected" ? h("p", { class: "dim" }, engineMeaning(r.engine)) : null,
    nRegions ? h("p", { class: "dim" }, t("{n} area(s) marked on the picture.", { n: nRegions })) : null,
    sts.length > 1 ? h("div", { class: "row dim" }, Object.entries(counts).map(([s, n]) => h("span", {}, badge(s), ` × ${n}`))) : null,
    r.error ? h("div", { class: "notice" }, r.error) : null,
    h("details", {}, h("summary", {}, t("What this tool checks and the tool's own wording")),
      h("p", {}, engineChecks(r.engine)), englishNote(),
      (r.findings || []).map((f) => h("div", { class: "sub" }, badge(f.status), " ", f.observation, f.interpretation ? h("div", { class: "dim" }, f.interpretation) : null, f.caveat ? h("div", { class: "notice" }, f.caveat) : null)))));
  const arts = h("div", {}); wrap.append(arts);
  (r.artifacts || []).forEach(async (a) => arts.append(await artifactImg(analysisId, a)));
  return wrap;
}

function advancedResult(analysisId, r) {
  const wrap = h("div", { class: "result advanced" });
  wrap.append(h("div", { class: "row dim" }, h("b", {}, r.engine + " v" + r.version), kindOf(r.engine), badge2(r.exec_status),
    `${r.processing_seconds}s`, r.peak_memory_mb ? t("peak RSS {mb} MB", { mb: r.peak_memory_mb }) : "",
    h("span", { class: "mono" }, t("evidence") + " " + r.evidence_sha256.slice(0, 16) + "…  " + t("output") + " " + r.output_sha256.slice(0, 16) + "…")));
  if (r.error) wrap.append(h("div", { class: "notice" }, r.error));
  if ((r.findings || []).length) wrap.append(englishNote());
  for (const f of r.findings) {
    wrap.append(h("div", { class: "finding " + cls(f.status) },
      h("div", { class: "row" }, badge(f.status), h("span", { class: "mono" }, f.finding_id)),
      h("div", {}, h("span", { class: "k" }, t("Observation") + " "), f.observation),
      f.interpretation ? h("div", {}, h("span", { class: "k" }, t("Interpretation (not a conclusion)") + " "), f.interpretation) : null,
      f.caveat ? h("div", { class: "notice" }, f.caveat) : null,
      f.regions.length ? h("div", {}, h("span", { class: "k" }, t("Regions x,y,w,h") + " "), f.regions.slice(0, 20).map((g) => `[${g.x},${g.y},${g.w},${g.h}] `)) : null,
      h("details", {}, h("summary", {}, t("Measurements, methodology, limitations, reproducibility")),
        h("div", { class: "k" }, t("Methodology")), h("div", {}, f.methodology),
        h("div", { class: "k" }, t("Measurements")), h("pre", {}, pretty(f.measurements)),
        h("div", { class: "k" }, t("Limitations")), h("ul", {}, f.limitations.map((l) => h("li", {}, l))),
        h("div", { class: "k" }, t("Reproducibility")), h("pre", {}, pretty(f.reproducibility)))));
  }
  const arts = h("div", {}); wrap.append(arts);
  (r.artifacts || []).forEach(async (a) => arts.append(await artifactImg(analysisId, a)));
  wrap.append(h("details", {}, h("summary", {}, t("Raw measurements")), h("pre", {}, pretty(r.raw_measurements))));
  return wrap;
}

export const renderResult = (analysisId, r) => (isAdvanced() ? advancedResult(analysisId, r) : simpleResult(analysisId, r));
const badge2 = (s) => h("span", { class: "badge " + (s === "completed" ? "b-none" : s === "failed" ? "b-fail" : "b-inc") }, t(s));

export async function openAnalysis(id, into) {
  clear(into); into.append(h("div", { class: "dim", role: "status" }, t("loading…")));
  try { const r = await api(`/analyses/${id}`); clear(into); into.append(renderResult(id, r)); } catch (e) { fail(e); }
}

// Reusable lab: pick evidence (multi for batch) + tools, run via queue, live progress, cancel, history.
export function EngineLab({ engines, title, extra }) {
  const root = h("div", {});
  const adv = isAdvanced();
  const all = state.engines.filter((e) => engines.includes(e.name));
  const evSel = h("select", { multiple: true, size: 6, style: { minWidth: "280px" }, id: "lab-ev", "aria-label": t("Evidence") },
    state.evidence.map((e) => h("option", { value: e.id }, `${e.evidence_no}  ${e.original_name}`)));
  const picks = all.map((e) => ({ e, chk: h("input", { type: "checkbox", checked: true, id: "lab-" + e.name }), p: paramInputs(e) }));
  const jobBox = h("div", {}), resBox = h("div", {}), histBox = h("div", {});
  let timer = null;
  const mine = new Set();

  async function run() {
    const ids = [...evSel.selectedOptions].map((o) => +o.value);
    const sel = picks.filter((x) => x.chk.checked);
    if (!ids.length || !sel.length) return toast(t("Select evidence and at least one engine"), true);
    try {
      const params = {}; sel.forEach((x) => (params[x.e.name] = { ...x.p.read(), ...(extra ? extra(x.e.name) : {}) }));
      const jobs = await api("/jobs/submit", { method: "POST", body: { engines: sel.map((x) => x.e.name), evidence_ids: ids, params } });
      jobs.forEach((j) => mine.add(j.id)); poll();
    } catch (e) { fail(e); }
  }
  async function poll() {
    clearTimeout(timer);
    try {
      const jobs = (await api("/jobs")).filter((j) => mine.has(j.id));
      clear(jobBox).append(table([{ label: "Tool", render: (j) => engineName(j.engine) }, { label: "Evidence", render: (j) => j.evidence_id },
        { label: "State", render: (j) => t(j.state) }, { label: "Progress", render: (j) => h("div", { class: "bar", role: "progressbar", "aria-valuenow": Math.round(j.progress * 100), "aria-valuemin": 0, "aria-valuemax": 100 }, h("i", { style: { width: j.progress * 100 + "%" } })) },
        { label: "Stage", key: "message" }, { label: "Error", key: "error" },
        { label: "", render: (j) => ["queued", "running"].includes(j.state) ? h("button", { class: "danger", onclick: () => api(`/jobs/${j.id}/cancel`, { method: "POST" }).then(poll) }, t("Cancel"))
          : j.analysis_id ? h("button", { onclick: () => openAnalysis(j.analysis_id, resBox) }, t("View")) : null }], jobs));
      if (jobs.some((j) => ["queued", "running"].includes(j.state))) timer = setTimeout(poll, 400);
      else { history(); showAll(jobs.filter((j) => j.analysis_id)); }
    } catch (e) { fail(e); }
  }
  async function showAll(done) {
    clear(resBox);
    for (const j of done) {
      const slot = h("div", { class: "slot" }); resBox.append(slot);
      await openAnalysis(j.analysis_id, slot);
    }
  }
  async function history() {
    const ids = [...evSel.selectedOptions].map((o) => +o.value);
    if (ids.length !== 1) return clear(histBox).append(h("div", { class: "dim" }, t("Select one evidence item to see its result history.")));
    const rows = (await api(`/analyses?evidence_id=${ids[0]}`)).filter((a) => engines.includes(a.engine));
    clear(histBox).append(table([{ label: "#", key: "id" }, { label: "Tool", render: (a) => engineName(a.engine) }, { label: "Ver", key: "engine_version" },
      { label: "Exec", render: (a) => t(a.status) }, { label: "When (UTC)", key: "finished_utc" }, { label: "s", key: "seconds" }, { label: "Output hash", render: (a) => a.output_sha256.slice(0, 12), mono: true }],
      rows, { onRow: (a) => openAnalysis(a.id, resBox) }));
  }
  evSel.addEventListener("change", history);
  const toolCard = (x) => h("div", { class: "card tool" },
    h("label", { class: "toolname", for: "lab-" + x.e.name }, x.chk, " ", h("b", {}, engineName(x.e.name)), " ", kindOf(x.e.name), adv ? h("span", { class: "dim" }, ` ${x.e.name} v${x.e.version} — ${x.e.input_requirements}`) : null),
    h("div", { class: "dim" }, engineChecks(x.e.name)),
    adv && x.p.count ? x.p.node : null,
    adv ? h("details", {}, h("summary", { class: "dim" }, t("Known limitations")), englishNote(), h("ul", {}, (x.e.limitations || []).map((l) => h("li", {}, l)))) : null);
  root.append(h("div", { class: "card" }, title ? h("h2", {}, t(title)) : null,
    h("div", { class: "row top-aligned" },
      h("div", {}, h("label", { for: "lab-ev" }, t("Evidence (ctrl/shift = batch)")), evSel),
      h("div", { style: { flex: 1, minWidth: "260px" } }, picks.map(toolCard))),
    h("div", { class: "row" }, h("button", { class: "primary", onclick: run }, t("Run analysis")), tip(t("Runs the ticked tools on the selected pictures. The original file is never changed.")))),
    h("div", { class: "card" }, h("h3", { style: { marginTop: 0 } }, t("Analysis queue")), jobBox),
    h("div", { class: "card" }, h("h3", { style: { marginTop: 0 } }, t("Result")), resBox),
    adv ? h("div", { class: "card" }, h("h3", { style: { marginTop: 0 } }, t("Result history")), histBox) : null);
  history();
  return root;
}
