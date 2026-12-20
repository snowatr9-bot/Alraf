# Benchmark before / after (Pass 3 → Pass 4)

Same Pass 3 synthetic benchmark (`bench/run_benchmark.py`, 12 positives + 12 negatives per detector). Only ELA changed.

| Engine | Version | TP | FP | TN | FN | Precision | Recall | FPR |
|---|---|---|---|---|---|---|---|---|
| ela (before) | 1.0.0 | 9 | 10 | 2 | 3 | 0.474 | 0.75 | 0.833 |
| ela (after) | 2.0.0 | 12 | 0 | 12 | 0 | 1.00 | 1.00 | 0.00 |

Caveat: the benchmark recipe lies inside the ELA development grid, so this table is optimistic. The independent blind set (78 items) gave FPR 0 (95% CI 0–0.084), recall 0.861; on 48 real-photo-derived items FPR was 0.062 but recall only **0.375**. Full study: `docs/ELA_STUDY.md`, `bench/results/ela_study/ELA_BEFORE_AFTER.md`. All other detectors: unchanged vs Pass 3 (see `bench/results/RESULTS.md`). These are synthetic results, not evidence of real-world performance.
