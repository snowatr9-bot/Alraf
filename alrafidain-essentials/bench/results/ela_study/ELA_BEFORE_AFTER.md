| Set | Engine | n | TP | FP | TN | FN | Precision | Recall (95% CI) | F1 | FPR (95% CI) | FNR | Inconclusive (on positives) | Mean IoU (detected positives) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASELINE (Pass 3 'ela' items, same files) | v1 (Pass 3) | 24 | 9 | 10 | 2 | 3 | 0.474 | 0.750 (0.468, 0.911) | 0.581 | 0.833 (0.552, 0.953) | 0.250 | 0 (0) | 0.042 |
| BASELINE (Pass 3 'ela' items, same files) | v2 (Pass 4) | 24 | 12 | 0 | 12 | 0 | 1.000 | 1.000 (0.757, 1) | 1.000 | 0.000 (0, 0.243) | 0.000 | 0 (0) | 0.814 |
| DEV (seeds 1000+, used while designing v2) | v1 (Pass 3) | 52 | 21 | 11 | 17 | 3 | 0.656 | 0.875 (0.69, 0.957) | 0.750 | 0.393 (0.236, 0.576) | 0.125 | 5 (0) | 0.590 |
| DEV (seeds 1000+, used while designing v2) | v2 (Pass 4) | 52 | 21 | 0 | 28 | 3 | 1.000 | 0.875 (0.69, 0.957) | 0.933 | 0.000 (0, 0.121) | 0.125 | 4 (0) | 0.762 |
| BLIND (seeds 5000+, run once after freeze) | v1 (Pass 3) | 78 | 32 | 17 | 25 | 4 | 0.653 | 0.889 (0.747, 0.956) | 0.753 | 0.405 (0.27, 0.555) | 0.111 | 8 (0) | 0.560 |
| BLIND (seeds 5000+, run once after freeze) | v2 (Pass 4) | 78 | 31 | 0 | 42 | 5 | 1.000 | 0.861 (0.713, 0.939) | 0.925 | 0.000 (0, 0.084) | 0.139 | 6 (0) | 0.722 |
| REAL photographs (scikit-image / scikit-learn samples) | v1 (Pass 3) | 48 | 12 | 15 | 17 | 4 | 0.444 | 0.750 (0.505, 0.898) | 0.558 | 0.469 (0.309, 0.636) | 0.250 | 6 (0) | 0.375 |
| REAL photographs (scikit-image / scikit-learn samples) | v2 (Pass 4) | 48 | 6 | 2 | 30 | 10 | 0.750 | 0.375 (0.185, 0.614) | 0.500 | 0.062 (0.017, 0.201) | 0.625 | 0 (0) | 0.545 |

### False-alarm breakdown by benign condition (flagged / n)

| Set | Group | v1 flagged | v2 flagged | v2 inconclusive |
|---|---|---|---|---|
| blind | benign-resave | 5/12 | 0/12 | 0 |
| blind | benign-resize | 5/6 | 0/6 | 0 |
| blind | clean | 1/6 | 0/6 | 0 |
| blind | noisy | 6/6 | 0/6 | 0 |
| blind | non-jpeg | 0/6 | 0/6 | 6 |
| blind | positive | 32/36 | 31/36 | 0 |
| blind | saturated | 0/6 | 0/6 | 0 |
| real | real-benign-resave | 4/8 | 1/8 | 0 |
| real | real-clean:jpeg-origin | 4/6 | 0/6 | 0 |
| real | real-clean:lossless-origin | 7/18 | 1/18 | 0 |
| real | real-positive | 12/16 | 6/16 | 0 |
