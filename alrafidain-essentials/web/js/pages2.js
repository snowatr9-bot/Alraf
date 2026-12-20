// Pass 4 pages: Evidence Correlation map and AI Forensics status. DOM is built with textContent only.
import { api, authBlob, download } from "./api.js";
import { h, clear, fill, fail, toast, badge, section, table } from "./ui.js";
import { state } from "./state.js";
import { t } from "./i18n.js";

const COLORS = ["#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4", "#00a5a5", "#d2a000", "#808080", "#f032e6", "#008080"];

export async function correlation() {
  const evs = state.evidence.filter((e) => !state.investigationId || e.investigation_id === state.investigationId);
  const sel = h("select", { "aria-label": t("Select evidence") }, h("option", { value: "" }, "— " + t("Select evidence") + " —"), evs.map((e) => h("option", { value: e.id }, `${e.evidence_no} · ${e.original_name}`)));
  const body = h("div", {});
  const run = async () => {
    clear(body); if (!sel.value) return;
    try { body.append(await view(+sel.value)); } catch (e) { fail(e); }
  };
  sel.addEventListener("change", run);
  return h("div", {}, h("h2", {}, t("Combined view of tool results")), h("div", { class: "notice" }, t("This view places each engine's own findings side by side. It does not combine them into a score or verdict: overlap is a pointer for inspection, correlated engines are not independent evidence, and an engine that ran without flagging an area is shown as a conflict, not ignored.")),
    section(null, h("label", {}, t("Evidence item")), sel), body);
}

async function view(eid) {
  const [data, imgUrl] = await Promise.all([api(`/correlation/${eid}`), authBlob(`/evidence/${eid}/preview`)]);
  const c = data.classical, engines = Object.keys(c.engines).sort();
  const colorOf = (e) => COLORS[engines.indexOf(e) % COLORS.length];
  const visible = new Set(engines.filter((e) => c.engines[e].n_regions > 0));
  const img = new Image(); await new Promise((res, rej) => { img.onload = res; img.onerror = rej; img.src = imgUrl; });
  const canvas = h("canvas", { tabindex: 0, role: "img", "aria-label": t("Evidence Correlation") + " — " + t("Region inspection") });
  canvas.width = img.naturalWidth; canvas.height = img.naturalHeight;
  const sx = data.image_size ? img.naturalWidth / data.image_size[0] : 1, sy = data.image_size ? img.naturalHeight / data.image_size[1] : 1;
  const info = h("div", {}, h("div", { class: "dim" }, t("Click a box on the map to inspect it.")));
  let picked = null, showClusters = true;
  const draw = () => {
    const g = canvas.getContext("2d"); g.drawImage(img, 0, 0);
    g.lineWidth = Math.max(2, canvas.width / 320);
    for (const o of c.observations) {
      if (!visible.has(o.engine)) continue;
      const r = o.region; g.strokeStyle = colorOf(o.engine); g.setLineDash(picked === o.id ? [] : [6, 4]);
      g.strokeRect(r.x * sx, r.y * sy, r.w * sx, r.h * sy);
      if (picked === o.id) { g.fillStyle = colorOf(o.engine) + "44"; g.fillRect(r.x * sx, r.y * sy, r.w * sx, r.h * sy); }
    }
    g.setLineDash([]);
    if (showClusters) for (const cl of c.clusters) { const b = cl.bbox; g.strokeStyle = "#ffffff"; g.lineWidth = Math.max(1, canvas.width / 600); g.setLineDash([2, 3]); g.strokeRect(b.x * sx - 3, b.y * sy - 3, b.w * sx + 6, b.h * sy + 6); }
    g.setLineDash([]);
  };
  const inspect = (hits) => {
    if (!hits.length) return fill(info, h("div", { class: "dim" }, t("Click a box on the map to inspect it.")));
    fill(info, hits.map((o) => h("div", { class: "finding" }, h("div", {}, h("span", { class: "sw", style: { background: colorOf(o.engine) } }), " ", h("b", {}, `${o.engine} v${o.engine_version}`), " ", badge(o.status)),
      h("div", { class: "mono ltr" }, `x=${o.region.x} y=${o.region.y} w=${o.region.w} h=${o.region.h} · analysis #${o.analysis_id}`),
      h("div", {}, o.observation), h("details", {}, h("summary", {}, t("parameters")), h("pre", {}, JSON.stringify(o.parameters, null, 1))))));
  };
  const hitTest = (ev) => {
    const b = canvas.getBoundingClientRect(), x = (ev.clientX - b.left) * canvas.width / b.width / sx, y = (ev.clientY - b.top) * canvas.height / b.height / sy;
    const hits = c.observations.filter((o) => visible.has(o.engine) && x >= o.region.x && x <= o.region.x + o.region.w && y >= o.region.y && y <= o.region.y + o.region.h);
    picked = hits.length ? hits[0].id : null; draw(); inspect(hits);
  };
  canvas.addEventListener("click", hitTest);
  canvas.addEventListener("keydown", (e) => {   // keyboard: cycle through visible observations
    if (e.key !== "Enter" && e.key !== " ") return; e.preventDefault();
    const vis = c.observations.filter((o) => visible.has(o.engine)); if (!vis.length) return;
    const i = vis.findIndex((o) => o.id === picked); const o = vis[(i + 1) % vis.length]; picked = o.id; draw(); inspect([o]);
  });
  const layers = h("div", { role: "group", "aria-label": t("Layers (per engine)") }, engines.map((e) => {
    const st = c.engines[e], id = "lay-" + e, cb = h("input", { type: "checkbox", id, checked: visible.has(e), disabled: st.n_regions === 0 });
    cb.addEventListener("change", () => { cb.checked ? visible.add(e) : visible.delete(e); picked = null; draw(); });
    return h("div", { class: "layer" }, cb, h("span", { class: "sw", style: { background: colorOf(e) } }),
      h("label", { for: id }, `${e} v${st.version} `), h("span", { class: "dim" }, `(${t(st.state)}${st.stale ? ", " + t("stale") : ""}; ${st.n_regions ? st.n_regions + " " + t("regions") : t("no regions")})`));
  }));
  const clTog = h("input", { type: "checkbox", id: "lay-cl", checked: true }); clTog.addEventListener("change", () => { showClusters = clTog.checked; draw(); });
  const exportBtn = h("button", { onclick: () => {
    const ann = { evidence: data.evidence, exported_from: "Rafidain Evidence Correlation (no verdict, no score)", visible_layers: [...visible],
      annotations: c.observations.filter((o) => visible.has(o.engine)).map((o) => ({ id: o.id, engine: o.engine, engine_version: o.engine_version, analysis_id: o.analysis_id, region: o.region, status: o.status, observation: o.observation, parameters: o.parameters })),
      clusters: c.clusters, limitations: data.limitations };
    const a = h("a", { href: URL.createObjectURL(new Blob([JSON.stringify(ann, null, 2)], { type: "application/json" })), download: `annotations-${data.evidence.evidence_no}.json` }); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); toast(t("Exported"));
  } }, t("Export annotations (JSON)"));
  const notInf = Object.entries(c.engines_not_informative);
  draw();
  return h("div", { class: "grid g2" },
    h("div", {}, h("div", { class: "mapwrap" }, canvas), h("div", { class: "mono ltr dim", style: { marginTop: "6px" } }, `SHA-256 ${data.evidence.sha256}`)),
    h("div", {}, section(t("Layers (per engine)"), layers, h("div", { class: "layer" }, clTog, h("label", { for: "lay-cl" }, t("Clusters of overlapping regions"))), exportBtn),
      section(t("Region inspection"), info),
      section(t("Clusters of overlapping regions"), c.clusters.length ? c.clusters.map((cl) => h("div", { class: "finding" }, h("b", {}, cl.id), ` ${cl.engines.join(" + ")} — ${t("families")}: ${cl.independent_cue_families}`, h("div", { class: "dim" }, cl.reading),
        cl.correlated_engine_pairs.length ? h("div", {}, "⚠ " + cl.correlated_engine_pairs.map((p) => `${p.engines.join("+")}: ${p.why}`).join("; ")) : null,
        cl.engines_that_ran_but_did_not_flag.length ? h("div", {}, "⚡ " + cl.engines_that_ran_but_did_not_flag.join(", ") + " — " + t("ran, did not flag")) : null)) : h("div", { class: "dim" }, t("No overlapping regions from different engines."))),
      notInf.length ? section(t("Engines without an informative result"), h("ul", {}, notInf.map(([e, why]) => h("li", {}, h("b", {}, e), ": ", why || "—")))) : null,
      c.engines_not_run.length ? section(t("Engines not run on this evidence"), c.engines_not_run.join(", ")) : null,
      c.stale_results.length ? section(t("Stale (run on different bytes)"), c.stale_results.join(", ")) : null,
      section(t("AI layers"), h("div", { class: "dim" }, t("None available: no third-party AI detector is integrated. The experimental ML 'fusion' engine gives an image-level score only and has no map.")))));
}

export async function aiForensics() {
  const d = await api("/ai/models"), isAdmin = state.user.role === "admin", out = h("div", {});
  const render = (models) => fill(out, models.map((m) => section(m.name, h("div", { class: "row" }, h("span", { class: "badge b-inc" }, t(m.state)), h("span", { class: "dim" }, `${t("Enabled")}: ${m.enabled}`),
    isAdmin ? h("button", { onclick: async () => { try { await api(`/ai/models/${m.id}/enable`, { method: "POST", body: { enabled: !m.enabled } }); render((await api("/ai/models")).models); } catch (e) { fail(e); } } }, m.enabled ? t("Disable") : t("Enable")) : null),
    h("div", { class: "dim ltr" }, m.paper), h("div", { class: "mono ltr" }, m.repo),
    h("div", {}, h("span", { class: "k" }, t("Licence") + ": "), m.code_license, ` [${m.license_status}]`),
    h("div", {}, h("span", { class: "k" }, t("Weights") + ": "), m.weights_source),
    h("div", {}, h("span", { class: "k" }, t("Runtime") + ": "), m.runtime, ` — ${t("importable here")}: ${m.runtime_importable}`),
    h("div", {}, h("span", { class: "k" }, t("Blockers") + ":"), h("ul", {}, m.blockers.map((b) => h("li", {}, b)))),
    h("div", { class: "dim" }, `${t("information checked")} ${m.information_verified_on}; ${m.note}`))));
  render(d.models);
  return h("div", {}, h("h3", {}, t("Third-party model catalogue")), h("div", { class: "notice" }, t("Candidate local AI models. All run (when integrated) on this machine only; nothing is uploaded. Switches are admin-only and audited. A model is 'ready' only with a validated adapter, an importable runtime and hash-verified weights.")), out);
}
