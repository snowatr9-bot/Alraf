# Phase 4 addendum 1 (2026-12-19) — user confirmations and housekeeping
The Phase 4 closure (tag `phase4-audit`, commit `f9b15c5`) is **accepted and now immutable: it will not be moved again.** This addendum and later work use new commits and new tags (`phase4-addendum-1`, …).

**Disclosure:** during Phase 4 I re-pointed `phase4-audit` forward three times (`git tag -f`) as the documents were revised, and earlier re-pointed `phase3-complete` once after the Phase 3 r2 correction. Both tags currently point at the accepted final commits; neither will be moved again. (The `phase3-complete` tag therefore corresponds to the accepted r2 package.)

Confirmed by the user and folded into plan v4.1:
1. 10-second limit = warm P95 latency, 12 MP image; cold-load time reported separately.
2. `UNKNOWN`-provenance images are excluded from acceptance statistics, but their **count, percentage and separate evaluation results are still reported**.
3. AI-generated and AI-edited images stay separate evaluation categories.
4. Cluster rules are committed and SHA-256 hashed before any splitting or scoring, with no later change.
5. The unseen-generator list is finalized only after each candidate's training cutoff and documented training sources are verified (evidence saved).
6. Existing product code, models and benchmark results are not modified.

No detector selection, ranking, execution or integration is authorised. Next objective: obtain and verify the original RAIW and Community Forensics artifacts and the evaluation data — see `docs/ARTIFACT_ACQUISITION_RUNBOOK.md`.
