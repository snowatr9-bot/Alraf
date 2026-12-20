# API (all under /api, JSON, `Authorization: Bearer <token>` except status/setup/login)
GET `/status` · POST `/setup` (first run only) · POST `/login` · POST `/logout` · GET `/me` · POST `/users` (admin)
GET/POST `/investigations` · GET `/evidence?investigation_id=&q=` · POST `/evidence/upload` (multipart: file, investigation_id, notes)
GET `/evidence/{id}` · POST `/evidence/{id}/verify` · GET `/evidence/{id}/custody` · GET `/evidence/{id}/preview[?raw=1]`
GET `/engines` · POST `/jobs/submit` `{engines|engine, evidence_ids|evidence_id, params}` · GET `/jobs` · POST `/jobs/{id}/cancel`
Special params resolved server-side: `other_evidence_id` (compare), `reference_evidence_ids` (prnu).
GET `/analyses?evidence_id=` · GET `/analyses/{id}` (full result JSON) · GET `/analyses/{id}/artifact/{name}.png`
POST `/reports` `{investigation_id, kind: pdf|json, notes}` · GET `/exports` · GET `/exports/{name}`
GET `/audit?q=&limit=` · GET `/audit/verify` · GET `/diagnostics` (includes `ml_runtime`: required/installed scikit-learn) · POST `/diagnostics/selftest`
Errors: `{"error": "..."}` with 400/401/403/404/409/413/415/422/429.

## Phase 2 additions (additive; no existing field changed)
* `GET /api/engines`: every entry now also has `kind` (`"classical"` or `"ml"`) and `disclosure` (`null`, or the model card for `fusion`: algorithm, inputs, model SHA-256, heldout and external figures, what is not established).
* `GET /api/correlation/{id}`: engine entries have `kind`; new top-level `ml` block (`engines`, `note`). The `ai` block now refers to third-party pretrained detectors only.
* Reports (`POST /api/reports`): JSON has top-level `ml_disclosure`; PDF has a separate "Machine-learning analysis" section and model card, and `fusion` is no longer listed under the classical sections. `analyses` still contains every result unchanged.

## Pass 4 endpoints
* `GET /api/correlation/{evidence_id}`: structured cross-engine view for the latest run of each engine on the *current* evidence bytes (read access; evidence re-verified first). Audited as `correlation.view`.
* `GET /api/ai/models`: state of every candidate AI model (read access, status only). `POST /api/ai/models/{id}/enable` `{"enabled": bool}`: admin only, audited.
* `POST /api/reports` accepts `"lang": "en" | "ar"` for the PDF.
