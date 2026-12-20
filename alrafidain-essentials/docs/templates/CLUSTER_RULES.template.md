# CLUSTER_RULES (TEMPLATE — becomes binding only when copied to bench/ai_detect/CLUSTER_RULES.md, committed, and its SHA-256 recorded BEFORE splitting or scoring; no later edits)
Dataset: <name, version, collection dates>   Frozen on: <date>   SHA-256 of this file: <recorded in the commit message and data manifest>

## Real photographs — two parents share a cluster if ANY of:
1. same camera body (EXIF body serial where reliable, otherwise the photographer's written declaration);
2. same capture session (same photographer + same outing/day/location, as declared);
3. same scene/subject (bursts, near-duplicates, same place within a session);
4. derived from the same source file.
Sources of truth: capture records / declarations. Never inferred from image similarity or by a model.

## AI-generated images — same cluster if ANY of: same prompt or prompt template; same seed family; same conditioning/source image. Record generator, version, release date.
## AI-edited photographs — cluster with their source photograph's cluster (and kept as their own category).
## Unknown provenance — any field required above that is missing/uncertain is recorded `UNKNOWN`; the image gets cluster id `UNKNOWN`; it is NOT made a singleton, NOT merged by similarity, and is excluded from acceptance statistics (count, percentage and separate results are still reported).
## Splitting — whole clusters are assigned to development or sealed by a seeded script committed with this file; seed: <value>.
