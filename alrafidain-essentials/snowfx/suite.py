"""أساسيات الرافدين (Al-Rafidain Essentials) - the program. The Image Lab is its first lab.

Only the Image Lab exists. The File, Video and Web labs are API/UI placeholders: they have a stable contract and a clear
"coming soon" state, they accept no uploads, run nothing and return no results.
"""
from __future__ import annotations

SUITE = {"id": "alrafidain-essentials", "name": "Al-Rafidain Essentials", "name_ar": "أساسيات الرافدين"}

LABS = [
    {"id": "image", "name": "Image Lab", "name_ar": "مختبر الصور", "state": "available", "entry": "#dashboard",
     "api": "/api/engines"},
    {"id": "video", "name": "Video Lab", "name_ar": "مختبر الفيديو", "state": "coming_soon", "entry": "#lab/video", "api": "/api/labs/video"},
    {"id": "file", "name": "File Lab", "name_ar": "مختبر الملفات", "state": "coming_soon", "entry": "#lab/file", "api": "/api/labs/file"},
    {"id": "web", "name": "Website Lab", "name_ar": "مختبر المواقع", "state": "coming_soon", "entry": "#lab/web", "api": "/api/labs/web"},
]
BY_ID = {l["id"]: l for l in LABS}
MSG = {"en": "Coming soon. This lab is not built yet: it accepts no input and produces no results.",
       "ar": "قادم قريباً. هذا المختبر لم يُبنَ بعد: لا يقبل أي مدخلات ولا يُنتج أي نتائج."}


def info() -> dict:
    return {**SUITE, "labs": LABS}


def lab_status(lab_id: str) -> dict | None:
    l = BY_ID.get(lab_id)
    if not l:
        return None
    return {**l, "message": MSG["en"], "message_ar": MSG["ar"]} if l["state"] == "coming_soon" else dict(l)
