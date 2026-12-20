import { AR } from "./locale_ar.js";
// Language / theme / font / mode preferences + translation lookup. Storage is wrapped in try/catch (private windows etc.).
// Translation keys are the English strings themselves; anything not in the Arabic table falls back to English.
// NOT translated: engine observation/interpretation/methodology texts produced by the Python engines (English only).
const FONTS = { default: "Default (system UI)", serif: "Serif", mono: "Monospace", arabic: "Arabic-friendly (Naskh/Tahoma)" };
const KEY = "alrafidain_prefs";
export const ACCENTS = ["blue", "green", "purple", "orange"];
export const prefs = { lang: "ar", theme: "system", accent: "blue", font: "default", mode: "simple", guide: "show" };
try { Object.assign(prefs, JSON.parse(localStorage.getItem(KEY) || "{}")); } catch (e) { /* storage unavailable: defaults apply */ }
if (!["en", "ar"].includes(prefs.lang)) prefs.lang = "en";
if (!["system", "light", "dark"].includes(prefs.theme)) prefs.theme = "system";
if (!ACCENTS.includes(prefs.accent)) prefs.accent = "blue";
if (!(prefs.font in FONTS)) prefs.font = "default";
if (!["simple", "advanced"].includes(prefs.mode)) prefs.mode = "simple";
if (!["show", "hide"].includes(prefs.guide)) prefs.guide = "show";

// t("Hello {name}", { name }) -> lookup then fill placeholders (so translators can reorder words)
export const t = (s, vars) => {
  let r = (prefs.lang === "ar" && AR[s]) || s;
  if (vars) for (const [k, v] of Object.entries(vars)) r = r.split("{" + k + "}").join(String(v));
  return r;
};
export const isAdvanced = () => prefs.mode === "advanced";
export const FONT_OPTIONS = FONTS;
const mq = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;
export function applyPrefs() {
  const d = document.documentElement;
  d.lang = prefs.lang; d.dir = prefs.lang === "ar" ? "rtl" : "ltr";
  d.dataset.theme = prefs.theme === "system" ? (mq && mq.matches ? "dark" : "light") : prefs.theme;
  d.dataset.accent = prefs.accent;
  d.dataset.font = prefs.font;
}
export function setPref(k, v, onChange) {
  prefs[k] = v;
  try { localStorage.setItem(KEY, JSON.stringify(prefs)); } catch (e) { /* not persisted */ }
  applyPrefs(); if (onChange) onChange();
}
if (mq && mq.addEventListener) mq.addEventListener("change", () => { if (prefs.theme === "system") applyPrefs(); });
applyPrefs();
