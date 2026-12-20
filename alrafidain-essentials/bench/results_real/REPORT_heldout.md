# Real-data results, split = heldout

| Engine | Dataset | n | TP | FP | TN | FN | Precision | Recall (95% CI) | F1 | FPR (95% CI) | FNR | Undecided | IoU | Label |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| copy_move | casia | 586 | 146 | 50 | 217 | 173 | 0.745 | 0.458 [0.404, 0.513] | 0.567 | 0.187 [0.145, 0.238] | 0.542 | 1 | 0.302 | measured |
| splicing | casia | 586 | 126 | 132 | 135 | 193 | 0.488 | 0.395 [0.343, 0.45] | 0.437 | 0.494 [0.435, 0.554] | 0.605 | 0 | 0.076 | experimental |
| resampling | casia | 586 | 1 | 1 | 266 | 318 | 0.5 | 0.003 [0.001, 0.018] | 0.006 | 0.004 [0.001, 0.021] | 0.997 | 0 | 0.0 | experimental |
| double_jpeg | casia | 586 | 79 | 23 | 244 | 240 | 0.775 | 0.248 [0.203, 0.298] | 0.375 | 0.086 [0.058, 0.126] | 0.752 | 0 | 0.0 | measured |
| noise_residual | casia | 586 | 17 | 23 | 244 | 302 | 0.425 | 0.053 [0.034, 0.084] | 0.095 | 0.086 [0.058, 0.126] | 0.947 | 0 | 0.079 | experimental |
| pixel_stats | casia | 586 | 209 | 198 | 69 | 110 | 0.514 | 0.655 [0.601, 0.705] | 0.576 | 0.742 [0.686, 0.79] | 0.345 | 0 | 0.091 | experimental |
| cfa | casia | 586 | 0 | 0 | 267 | 319 | None | 0.0 [0.0, 0.012] | 0.0 | 0.0 [0.0, 0.014] | 1.0 | 586 | None | experimental |
| steganography | casia | 586 | 0 | 0 | 267 | 319 | None | 0.0 [0.0, 0.012] | 0.0 | 0.0 [0.0, 0.014] | 1.0 | 0 | None | experimental |
| file_structure | casia | 586 | 0 | 0 | 267 | 319 | None | 0.0 [0.0, 0.012] | 0.0 | 0.0 [0.0, 0.014] | 1.0 | 0 | None | experimental |
| metadata | casia | 586 | 205 | 0 | 267 | 114 | 1.0 | 0.643 [0.589, 0.693] | 0.782 | 0.0 [0.0, 0.014] | 0.357 | 375 | 0.0 | measured |

prnu: not evaluated (needs >= 5 reference images from the same camera; these datasets are not organised that way).

