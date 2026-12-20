"""Photo facts: one read-only card that summarises what the EXISTING metadata and steganography engines already measured.

It never re-analyses the image. If an engine has not been run (or failed) the matching field says so explicitly
("not_run" / "engine_failed") instead of guessing. Metadata is self-asserted by whoever wrote the file: it can be edited,
stripped or forged, so every value here is a claim in the file, not a verified fact.

Field states: found | not_present | not_run | engine_failed | indicators_found | none_detected | inconclusive.
"""
from __future__ import annotations

from typing import Any

CLAIM_NOTE = "Value is read from the file's own metadata. Metadata can be edited, stripped or forged; it is a claim, not proof."


def _s(v: Any) -> str | None:
    if v is None:
        return None
    if isinstance(v, bytes):
        v = v.decode("utf-8", "replace")
    v = str(v).replace("\x00", "").strip()
    return v or None


def _engine_state(res: dict | None) -> str | None:
    """None when usable, otherwise the reason it is not."""
    if not res:
        return "not_run"
    if res.get("exec_status") != "completed":
        return "engine_failed"
    return None


def _raw(res: dict) -> dict:
    return res.get("raw_measurements") or res.get("raw") or {}


def _device(meta: dict | None) -> dict:
    bad = _engine_state(meta)
    if bad:
        return {"state": bad, "note": "Run the metadata engine to read the camera/device."}
    g = (_raw(meta).get("groups") or {}); e0, ex = g.get("IFD0") or {}, g.get("Exif") or {}
    xmp = _raw(meta).get("xmp") or {}
    d = {"make": _s(e0.get("Make")), "model": _s(e0.get("Model")), "lens": _s(ex.get("LensModel")),
         "software": _s(e0.get("Software") or xmp.get("CreatorTool")),
         "body_serial_present": bool(_s(ex.get("BodySerialNumber"))), }
    if not (d["make"] or d["model"]):
        return {"state": "not_present", "software": d["software"], "note": "No camera make/model in the metadata (stripped, screenshot, or exported file)."}
    return {"state": "found", **d, "note": CLAIM_NOTE}


def _captured(meta: dict | None) -> dict:
    bad = _engine_state(meta)
    if bad:
        return {"state": bad, "note": "Run the metadata engine to read the capture time."}
    r = _raw(meta); tl = r.get("timeline") or []
    cap = next((t for t in tl if t["label"].startswith("Capture")), None) or next((t for t in tl if t["source"] == "XMP" and "Create" in t["label"]), None)
    if not cap:
        return {"state": "not_present", "timeline": tl, "note": "No capture time in the metadata."}
    return {"state": "found", "time": cap["time"], "source": cap["label"],
            "timezone_known": not cap["time"].endswith("+00:00") or bool((r.get("groups") or {}).get("Exif", {}).get("OffsetTimeOriginal")),
            "timeline": tl, "note": CLAIM_NOTE, "note2": "Without an OffsetTime tag the time zone is unknown."}


def _location(meta: dict | None) -> dict:
    bad = _engine_state(meta)
    if bad:
        return {"state": bad, "note": "Run the metadata engine to read GPS."}
    gps = _raw(meta).get("gps") or {}
    lat, lon = gps.get("latitude"), gps.get("longitude")
    if lat is None or lon is None:
        return {"state": "not_present", "note": "No GPS coordinates in the metadata (many apps strip them on sharing)."}
    if not gps.get("valid_range"):
        return {"state": "inconclusive", "latitude": lat, "longitude": lon, "note": "GPS values are outside the valid range; treated as unreliable."}
    return {"state": "found", "latitude": round(lat, 6), "longitude": round(lon, 6), "altitude_m": gps.get("altitude"),
            # plain link only; nothing is fetched by this program. The user decides whether to open it.
            "map_link": f"https://www.openstreetmap.org/?mlat={lat:.6f}&mlon={lon:.6f}#map=16/{lat:.6f}/{lon:.6f}",
            "map_link_note": "Opening the link contacts an external site; this program never does it on its own.",
            "note": CLAIM_NOTE, "note2": "GPS can be spoofed or copied from another file."}


def _hidden(st: dict | None) -> dict:
    bad = _engine_state(st)
    if bad:
        return {"state": bad, "items": [], "note": "Run the steganography engine to look for hidden data."}
    r = _raw(st); items = []
    if r.get("trailing_bytes"):
        items.append({"kind": "trailing_data", "detail": f"{r['trailing_bytes']} bytes after the end of the image data"})
    for c in r.get("carved") or []:
        if not isinstance(c, dict):
            items.append({"kind": "embedded_data", "detail": str(c)[:120]}); continue
        if c.get("kind") == "trailing_data":
            for i in items:                                   # same bytes as the trailing-data item: enrich it, do not list twice
                if i["kind"] == "trailing_data" and c.get("signature"):
                    i["detail"] += f"; starts with a {c['signature']} signature"
            continue
        items.append({"kind": c.get("kind", "embedded_data"), "detail": f"{c.get('bytes', '?')} bytes" + (f" in {c['segment']}" if c.get("segment") else "")})
    for p in (r.get("lsb_extraction_probe") or [])[:3]:
        items.append({"kind": "lsb_stream", "detail": p.get("signature") or f"readable text: {p.get('text_prefix')!r}", "extracted_text": p.get("text_prefix")})
    anomalies = [f for f in st.get("findings", []) if f.get("status") == "Anomaly Detected"]
    covered = ("follow the image end marker",)
    for f in anomalies:
        if any(k in f.get("observation", "") for k in covered) and r.get("trailing_bytes"):
            continue                                          # already listed as trailing_data
        if not any(f.get("observation", "")[:40] in str(i) for i in items):
            items.append({"kind": "statistical_indicator", "detail": f.get("observation", "")[:240]})
    if items:
        return {"state": "indicators_found", "items": items, "note": "Indicators only; a statistical anomaly is not proof of a message. Extracted text, if any, is shown exactly as read."}
    if any(f.get("status") == "Inconclusive" for f in st.get("findings", [])):
        return {"state": "inconclusive", "items": [], "note": "Some tests could not be run on this file; see the steganography result."}
    return {"state": "none_detected", "items": [], "note": "The tests run found no indicators. This does NOT prove nothing is hidden (encrypted or well-hidden payloads can evade these tests)."}


def build(evidence: dict, latest: dict[str, dict]) -> dict:
    meta, st = latest.get("metadata"), latest.get("steganography")
    return {"evidence_id": evidence["id"], "sha256": evidence["sha256"],
            "device": _device(meta), "captured_at": _captured(meta), "location": _location(meta), "hidden_data": _hidden(st),
            "sources": {k: (latest[k].get("exec_status") if k in latest else "not_run") for k in ("metadata", "steganography")},
            "no_verdict": "These are facts reported by the file and by the engines that ran; this card gives no authenticity verdict."}
