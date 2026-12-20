# Real-data results, split = dev

| Engine | Dataset | n | TP | FP | TN | FN | Precision | Recall (95% CI) | F1 | FPR (95% CI) | FNR | Undecided | IoU | Label |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ela | casia | 1135 | 33 | 10 | 523 | 569 | 0.767 | 0.055 [0.039, 0.076] | 0.102 | 0.019 [0.01, 0.034] | 0.945 | 1 | 0.463 | experimental |
| copy_move | casia | 1135 | 268 | 73 | 460 | 334 | 0.786 | 0.445 [0.406, 0.485] | 0.568 | 0.137 [0.11, 0.169] | 0.555 | 5 | 0.271 | measured |
| splicing | casia | 1135 | 240 | 234 | 299 | 362 | 0.506 | 0.399 [0.36, 0.438] | 0.446 | 0.439 [0.397, 0.481] | 0.601 | 0 | 0.085 | experimental |
| resampling | casia | 1135 | 4 | 1 | 532 | 598 | 0.8 | 0.007 [0.003, 0.017] | 0.013 | 0.002 [0.0, 0.011] | 0.993 | 0 | 0.0 | experimental |
| double_jpeg | casia | 1135 | 137 | 35 | 498 | 465 | 0.797 | 0.228 [0.196, 0.263] | 0.354 | 0.066 [0.048, 0.09] | 0.772 | 0 | 0.0 | measured |
| noise_residual | casia | 1135 | 31 | 33 | 500 | 571 | 0.484 | 0.051 [0.037, 0.072] | 0.093 | 0.062 [0.044, 0.086] | 0.949 | 0 | 0.07 | experimental |
| pixel_stats | casia | 1135 | 393 | 386 | 147 | 209 | 0.504 | 0.653 [0.614, 0.69] | 0.569 | 0.724 [0.685, 0.76] | 0.347 | 0 | 0.097 | experimental |
| cfa | casia | 1135 | 0 | 0 | 533 | 602 | None | 0.0 [0.0, 0.006] | 0.0 | 0.0 [0.0, 0.007] | 1.0 | 1135 | None | experimental |
| steganography | casia | 1135 | 0 | 0 | 533 | 602 | None | 0.0 [0.0, 0.006] | 0.0 | 0.0 [0.0, 0.007] | 1.0 | 0 | None | experimental |
| file_structure | casia | 1135 | 0 | 0 | 533 | 602 | None | 0.0 [0.0, 0.006] | 0.0 | 0.0 [0.0, 0.007] | 1.0 | 0 | None | experimental |
| metadata | casia | 1135 | 413 | 2 | 531 | 189 | 0.995 | 0.686 [0.648, 0.722] | 0.812 | 0.004 [0.001, 0.014] | 0.314 | 691 | 0.0 | measured |

prnu: not evaluated (needs >= 5 reference images from the same camera; these datasets are not organised that way).

