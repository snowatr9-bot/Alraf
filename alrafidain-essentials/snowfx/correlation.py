"""RAFIDAIN EVIDENCE CORRELATION - a structured side-by-side view of classical engine results. NOT a voting system.

What it does: collects the regions each engine flagged (with engine, version, parameters, analysis id), finds spatial
overlaps, labels which overlaps come from engines that share the same underlying cue (so agreement is weak evidence),
lists engines that did not run / failed / were inconclusive, and shows region-level DISAGREEMENT (an engine that analysed
the area and did not flag it). What it never does: average scores, count votes, output a verdict, or hide a conflict.

The family table below is an engineering judgement about which physical cue each engine reads; it is not a measured
statistical dependence. AI results are kept in a separate ``ai`` section and are never combined with classical ones.
"""
from __future__ import annotations

# engine -> (cue family, spatial?)  - "spatial" engines can localise; others are file/global level.
FAMILY = {
    "ela": "jpeg-compression-history", "double_jpeg": "jpeg-compression-history",
    "noise_residual": "sensor-noise-statistics", "prnu": "sensor-noise-statistics",
    "cfa": "demosaicing-pattern", "copy_move": "self-similarity", "resampling": "interpolation-periodicity",
    "pixel_stats": "local-pixel-statistics", "splicing": "composite-boundary-cues",
    "metadata": "file-level", "file_structure": "file-level", "steganography": "payload-statistics", "compare": "two-image-comparison",
}
# pairs whose cues overlap by construction; agreement between them is not independent corroboration
CORRELATED = {
    frozenset(("ela", "double_jpeg")): "both read JPEG quantisation/compression history",
    frozenset(("splicing", "noise_residual")): "the splicing engine's cue set includes local noise/blur/colour/blocking statistics",
    frozenset(("splicing", "pixel_stats")): "the splicing engine's cue set includes blur/statistics cues",
    frozenset(("splicing", "double_jpeg")): "the splicing engine includes a JPEG-blocking cue",
    frozenset(("splicing", "ela")): "the splicing engine includes a JPEG-blocking cue",
    frozenset(("noise_residual", "pixel_stats")): "both respond to local smoothing / noise-level changes",
    frozenset(("noise_residual", "prnu")): "both use a noise residual",
}
SPATIAL_CAPABLE = {"ela", "double_jpeg", "noise_residual", "cfa", "copy_move", "pixel_stats", "splicing", "resampling"}
from . import disclosure as _D
NOT_CORRELATABLE = {"metadata", "file_structure", "steganography", "prnu", "compare"}   # no comparable pixel regions


def _iou(a, b):
    x1, y1 = max(a["x"], b["x"]), max(a["y"], b["y"])
    x2, y2 = min(a["x"] + a["w"], b["x"] + b["w"]), min(a["y"] + a["h"], b["y"] + b["h"])
    inter = max(0, x2 - x1) * max(0, y2 - y1)
    u = a["w"] * a["h"] + b["w"] * b["h"] - inter
    return inter, (inter / u if u else 0.0), (inter / min(a["w"] * a["h"], b["w"] * b["h"]) if min(a["w"] * a["h"], b["w"] * b["h"]) else 0.0)


def correlate(evidence: dict, results: list[dict], overlap_iou: float = 0.2, image_size: tuple[int, int] | None = None) -> dict:
    """results: parsed result.json dicts (EngineResult) with an extra ``analysis_id``; one per engine (the latest run on
    this exact evidence hash). ``evidence`` needs id, evidence_no, sha256."""
    layers, obs, engines = [], [], {}
    for r in results:
        e = r["engine"]
        sts = [f["status"] for f in r.get("findings", [])]
        regs = [(f, g) for f in r.get("findings", []) for g in f.get("regions", [])]
        if r.get("exec_status") != "completed":
            st = "failed" if r.get("exec_status") == "failed" else r.get("exec_status", "unknown")
        elif "Anomaly Detected" in sts:
            st = "anomaly"
        elif "Inconclusive" in sts:
            st = "inconclusive"
        elif "Unsupported Input" in sts:
            st = "unsupported"
        elif "Analysis Failed" in sts:
            st = "failed"
        else:
            st = "no_anomaly"
        # a size is a property of the analysed image: take it from the first engine that reports it
        for k in ("image_size",):
            sz = r.get("raw_measurements", {}).get(k)
            if sz and not image_size:
                image_size = (int(sz[0]), int(sz[1]))
        engines[e] = {"engine": e, "version": r.get("version"), "analysis_id": r.get("analysis_id"), "state": st,
                      "family": FAMILY.get(e) or _D.ML_FAMILY.get(e, "unknown"), "kind": _D.kind_of(e), "can_localise": e in SPATIAL_CAPABLE, "n_regions": len(regs),
                      "evidence_sha256": r.get("evidence_sha256"), "parameters": r.get("parameters", {}),
                      "stale": r.get("evidence_sha256") != evidence["sha256"],
                      "failure_or_limit": r.get("error") or next((f["observation"] for f in r.get("findings", []) if f["status"] in ("Inconclusive", "Unsupported Input", "Analysis Failed")), None),
                      "limitations": r.get("limitations", [])}
        for f, g in regs:
            obs.append({"id": f"{e}#{len(obs)}", "engine": e, "engine_version": r.get("version"), "analysis_id": r.get("analysis_id"),
                        "finding_id": f.get("finding_id"), "family": FAMILY.get(e, "unknown"), "status": f["status"],
                        "region": {k: int(g[k]) for k in ("x", "y", "w", "h")}, "label": g.get("label", ""),
                        "observation": f.get("observation", ""), "parameters": r.get("parameters", {})})
    # spatial overlap clusters (connected components over pairs of different engines)
    n = len(obs); parent = list(range(n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    pairs = []
    for i in range(n):
        for j in range(i + 1, n):
            if obs[i]["engine"] == obs[j]["engine"]:
                continue
            inter, iou, cont = _iou(obs[i]["region"], obs[j]["region"])
            if inter and (iou >= overlap_iou or cont >= 0.6):
                parent[find(i)] = find(j)
                pairs.append({"a": obs[i]["id"], "b": obs[j]["id"], "iou": round(iou, 3), "containment": round(cont, 3)})
    comp: dict[int, list[int]] = {}
    for i in range(n):
        comp.setdefault(find(i), []).append(i)
    clusters = []
    for idxs in comp.values():
        engs = sorted({obs[i]["engine"] for i in idxs}); fams = sorted({obs[i]["family"] for i in idxs})
        if len(engs) < 2:
            continue
        xs = [obs[i]["region"] for i in idxs]
        box = {"x": min(r["x"] for r in xs), "y": min(r["y"] for r in xs),
               "w": max(r["x"] + r["w"] for r in xs) - min(r["x"] for r in xs), "h": max(r["y"] + r["h"] for r in xs) - min(r["y"] for r in xs)}
        corr = [{"engines": sorted(p), "why": why} for p, why in CORRELATED.items() if p <= set(engs)]
        # disagreement: spatial-capable engines that completed WITHOUT flagging anything (no_anomaly) although they could have
        disagree = [e for e, v in engines.items() if v["state"] == "no_anomaly" and v["can_localise"] and e not in engs and not v["stale"]]
        clusters.append({"id": f"C{len(clusters) + 1}", "bbox": box, "observations": [obs[i]["id"] for i in idxs], "engines": engs,
                         "independent_cue_families": len(fams), "families": fams, "correlated_engine_pairs": corr,
                         "engines_that_ran_but_did_not_flag": sorted(disagree),
                         "reading": ("Several engines flagged overlapping areas. " +
                                     ("They read " + str(len(fams)) + " distinct cue family(ies)" + (", but some pairs share an underlying cue, so this is weaker than independent corroboration" if corr else "") + ". ") +
                                     (f"{', '.join(sorted(disagree))} analysed the image and did not flag it (a conflict, not a tie-breaker). " if disagree else "") +
                                     "Overlap is a pointer for inspection, not proof of manipulation.")})
    single = [{"observation": o["id"], "engine": o["engine"], "region": o["region"],
               "note": "flagged by this engine only; no other engine flagged an overlapping area"} for o in obs
              if not any(o["id"] in c["observations"] for c in clusters)]
    not_informative = {e: v["failure_or_limit"] for e, v in engines.items() if v["state"] in ("inconclusive", "failed", "unsupported", "cancelled")}
    return {"evidence": {"id": evidence["id"], "evidence_no": evidence.get("evidence_no"), "sha256": evidence["sha256"]},
            "image_size": list(image_size) if image_size else None,
            "classical": {"engines": engines, "observations": obs, "overlap_pairs": pairs, "clusters": clusters, "single_engine_observations": single,
                          "engines_not_informative": not_informative,
                          "stale_results": [e for e, v in engines.items() if v["stale"]],
                          "engines_not_run": sorted(set(FAMILY) - set(engines) - NOT_CORRELATABLE - {"compare"})},
            "ml": {"engines": sorted(e for e in engines if _D.is_ml(e)), "note": "Machine-learning engines (currently only 'fusion') are experimental, give image-level scores without regions, and take the classical engines' measurements as input, so they are never independent evidence for them. They are listed under classical.engines with kind='ml' only so every result stays visible."},
            "ai": {"layers": [], "note": "Third-party pretrained AI detectors are optional and separate. None is integrated in this build (see /api/ai/models); their output would never be merged into the classical section."},
            "method": {"overlap_rule": f"different engines, IoU >= {overlap_iou} or containment >= 0.6", "family_table": "engineering judgement, not measured dependence",
                       "no_score": "No combined score, vote count or verdict is produced by design."},
            "limitations": ["Spatial overlap of flagged areas does not establish manipulation; natural content can trigger several engines at once.",
                            "Engines without region output (metadata, file structure, steganography, PRNU) are listed but cannot be placed on the map.",
                            "An engine that was not run says nothing about the image.",
                            "The ML 'fusion' engine reuses the classical engines' measurements: its agreement with them is not independent corroboration."]}
