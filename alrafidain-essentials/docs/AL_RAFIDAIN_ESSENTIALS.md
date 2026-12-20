# أساسيات الرافدين (Al-Rafidain Essentials)

The program. **The Image Lab is its first lab.**

| Lab | State | Notes |
|---|---|---|
| Image Lab (مختبر الصور) | available | This project, unchanged. |
| Video Lab (مختبر الفيديو) | coming soon | `/api/labs/video` → 501. No video upload is accepted anywhere. |
| File Lab (مختبر الملفات) | coming soon | `GET /api/labs/file`, `POST /api/labs/file/analyze` → 501 `coming_soon`. |
| Website Lab (مختبر المواقع) | coming soon | `/api/labs/web` → 501. |

`GET /api/suite` lists the labs. After sign-in the UI shows four lab cards (Image, Video, File, Website). Only the Image Lab opens; the other three open a "coming soon" page with no upload control and no results. Theme (dark / light / auto) and accent colour (blue, green, purple, orange) are chosen in Settings. Source: `snowfx/suite.py`.

## Photo facts (added in 2.2.0)
Device (make/model), capture time, GPS position and hidden-data indicators, summarised from the existing Metadata and Steganography engines (not re-implemented). `GET /api/evidence/{id}/photo-facts`; UI: results page of the wizard and Image History → Photo facts. States: found / not_present / not_run / engine_failed / indicators_found / none_detected / inconclusive. All values are claims inside the file; "none detected" never proves nothing is hidden. The map link is a plain link that you click yourself (the program never contacts a map service).
