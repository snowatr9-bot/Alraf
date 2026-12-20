# Interpretation (added after the run)

- Transforms are simulations (e.g. screenshot, social-media recompression), not real platform output.
- A clean-control FPR rise after JPEG recompression for `ela`/`double_jpeg` is correct detection: the control really was recompressed.
- Headline: copy_move and pixel_stats were stable (0/20 recall drops); noise_residual 3/20, splicing 2/20, resampling 1/20; cfa 11/20, double_jpeg 11/20, ela 15/20, steganography 17/20 (survives only crop and PNG conversion).
- Per-class sample size is 6, so rates are coarse.

# Robustness report (synthetic benchmark samples)

Originals: 108 (all re-hashed after the run: **unchanged**). Derived copies: 2160 written only to the test workspace. Seed base: 20260101.
Positive = 'Anomaly Detected'. Inconclusive, unsupported-input and failed runs count as not flagged but are shown in their own columns. Δ = change relative to the untransformed control. NOTE: for the JPEG-history engines (ela, double_jpeg) a JPEG transformation makes the originally clean control genuinely recompressed, so a higher flag rate there is a correct detection of recompression, not an engine error. Screenshot is a simulation; real re-photographs were not tested.

## cfa
Control: recall 1.00, FPR 0.00

| transform | family | recall | Δrecall | FPR | ΔFPR | inconcl. | unsupp. | failed | mean IoU | ΔIoU |
|---|---|---|---|---|---|---|---|---|---|---|
| identity | control | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.68 | +0.00 |
| jpeg_q95 | jpeg_recompression | 0.00 | -1.00 | 0.00 | +0.00 | 12 | 0 | 0 | n/a | n/a |
| jpeg_q85 | jpeg_recompression | 0.00 | -1.00 | 0.00 | +0.00 | 12 | 0 | 0 | n/a | n/a |
| jpeg_q75 | jpeg_recompression | 0.00 | -1.00 | 0.00 | +0.00 | 12 | 0 | 0 | n/a | n/a |
| jpeg_q60 | jpeg_recompression | 0.00 | -1.00 | 0.00 | +0.00 | 12 | 0 | 0 | n/a | n/a |
| resize_0.75 | resize | 0.00 | -1.00 | 0.00 | +0.00 | 12 | 0 | 0 | n/a | n/a |
| resize_1.25 | resize | 0.00 | -1.00 | 0.00 | +0.00 | 12 | 0 | 0 | n/a | n/a |
| resize_0.5 | resize | 0.00 | -1.00 | 0.00 | +0.00 | 12 | 0 | 0 | n/a | n/a |
| blur_s0.8 | blur | 0.00 | -1.00 | 0.00 | +0.00 | 12 | 0 | 0 | n/a | n/a |
| blur_s1.5 | blur | 0.00 | -1.00 | 0.00 | +0.00 | 12 | 0 | 0 | n/a | n/a |
| sharpen_r1.5_a1.0 | sharpen | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.68 | +0.00 |
| noise_s2 | added_noise | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.71 | +0.03 |
| noise_s5 | added_noise | 0.00 | -1.00 | 0.00 | +0.00 | 12 | 0 | 0 | n/a | n/a |
| gamma_0.8 | color_gamma | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.68 | +0.00 |
| gamma_1.25 | color_gamma | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.68 | +0.00 |
| contrast1.2_brightness+10 | color_gamma | 1.00 | +0.00 | 1.00 | +1.00 | 0 | 0 | 0 | 0.23 | -0.45 |
| crop_offset_13_13 | crop | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.69 | +0.02 |
| crop_center_90pct | crop | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.69 | +0.02 |
| to_png_metadata_stripped | format_conversion | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.68 | +0.00 |
| to_jpeg_q100 | format_conversion | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.68 | +0.00 |
| screenshot_sim_0.9_png | screenshot_simulation | 0.00 | -1.00 | 0.00 | +0.00 | 12 | 0 | 0 | n/a | n/a |

Per manipulation type (control recall → worst transform):
- resized-patch-in-bayer: control 1.00 (n=6) → worst blur_s0.8 0.00

## copy_move
Control: recall 1.00, FPR 0.00

| transform | family | recall | Δrecall | FPR | ΔFPR | inconcl. | unsupp. | failed | mean IoU | ΔIoU |
|---|---|---|---|---|---|---|---|---|---|---|
| identity | control | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.79 | +0.00 |
| jpeg_q95 | jpeg_recompression | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.79 | -0.00 |
| jpeg_q85 | jpeg_recompression | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.79 | +0.01 |
| jpeg_q75 | jpeg_recompression | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.83 | +0.04 |
| jpeg_q60 | jpeg_recompression | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.85 | +0.07 |
| resize_0.75 | resize | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.74 | -0.05 |
| resize_1.25 | resize | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.90 | +0.11 |
| resize_0.5 | resize | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.63 | -0.15 |
| blur_s0.8 | blur | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.81 | +0.02 |
| blur_s1.5 | blur | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.81 | +0.03 |
| sharpen_r1.5_a1.0 | sharpen | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.79 | +0.00 |
| noise_s2 | added_noise | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.78 | -0.00 |
| noise_s5 | added_noise | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.84 | +0.06 |
| gamma_0.8 | color_gamma | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.79 | +0.00 |
| gamma_1.25 | color_gamma | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.78 | -0.01 |
| contrast1.2_brightness+10 | color_gamma | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.79 | +0.01 |
| crop_offset_13_13 | crop | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.79 | +0.00 |
| crop_center_90pct | crop | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.79 | +0.00 |
| to_png_metadata_stripped | format_conversion | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.79 | +0.00 |
| to_jpeg_q100 | format_conversion | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.78 | -0.01 |
| screenshot_sim_0.9_png | screenshot_simulation | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.80 | +0.02 |

Per manipulation type (control recall → worst transform):
- copy+rotate15: control 1.00 (n=2) → worst blur_s0.8 1.00
- copy+scale1.2: control 1.00 (n=2) → worst blur_s0.8 1.00
- plain-copy: control 1.00 (n=2) → worst blur_s0.8 1.00

## double_jpeg
Control: recall 1.00, FPR 0.00

| transform | family | recall | Δrecall | FPR | ΔFPR | inconcl. | unsupp. | failed | mean IoU | ΔIoU |
|---|---|---|---|---|---|---|---|---|---|---|
| identity | control | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| jpeg_q95 | jpeg_recompression | 0.83 | -0.17 | 1.00 | +1.00 | 0 | 0 | 0 | n/a | n/a |
| jpeg_q85 | jpeg_recompression | 1.00 | +0.00 | 1.00 | +1.00 | 0 | 0 | 0 | n/a | n/a |
| jpeg_q75 | jpeg_recompression | 0.67 | -0.33 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| jpeg_q60 | jpeg_recompression | 0.67 | -0.33 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| resize_0.75 | resize | 0.17 | -0.83 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| resize_1.25 | resize | 0.00 | -1.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| resize_0.5 | resize | 0.00 | -1.00 | 0.00 | +0.00 | 12 | 0 | 0 | n/a | n/a |
| blur_s0.8 | blur | 0.00 | -1.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| blur_s1.5 | blur | 0.00 | -1.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| sharpen_r1.5_a1.0 | sharpen | 0.00 | -1.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| noise_s2 | added_noise | 0.67 | -0.33 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| noise_s5 | added_noise | 0.00 | -1.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| gamma_0.8 | color_gamma | 0.67 | -0.33 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| gamma_1.25 | color_gamma | 0.67 | -0.33 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| contrast1.2_brightness+10 | color_gamma | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| crop_offset_13_13 | crop | 0.33 | -0.67 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| crop_center_90pct | crop | 0.33 | -0.67 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| to_png_metadata_stripped | format_conversion | 0.00 | -1.00 | 0.00 | +0.00 | 0 | 12 | 0 | n/a | n/a |
| to_jpeg_q100 | format_conversion | 0.67 | -0.33 | 1.00 | +1.00 | 0 | 0 | 0 | n/a | n/a |
| screenshot_sim_0.9_png | screenshot_simulation | 0.00 | -1.00 | 0.00 | +0.00 | 0 | 12 | 0 | n/a | n/a |

Per manipulation type (control recall → worst transform):
- double-q70-then-q90: control 1.00 (n=2) → worst blur_s0.8 0.00
- double-q75-then-q90: control 1.00 (n=2) → worst blur_s0.8 0.00
- double-q80-then-q90: control 1.00 (n=2) → worst blur_s0.8 0.00

## ela
Control: recall 1.00, FPR 0.00

| transform | family | recall | Δrecall | FPR | ΔFPR | inconcl. | unsupp. | failed | mean IoU | ΔIoU |
|---|---|---|---|---|---|---|---|---|---|---|
| identity | control | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.80 | +0.00 |
| jpeg_q95 | jpeg_recompression | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.82 | +0.03 |
| jpeg_q85 | jpeg_recompression | 0.50 | -0.50 | 0.17 | +0.17 | 0 | 0 | 0 | 0.47 | -0.33 |
| jpeg_q75 | jpeg_recompression | 0.00 | -1.00 | 0.17 | +0.17 | 0 | 0 | 0 | n/a | n/a |
| jpeg_q60 | jpeg_recompression | 0.17 | -0.83 | 0.17 | +0.17 | 0 | 0 | 0 | 0.00 | -0.80 |
| resize_0.75 | resize | 0.00 | -1.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| resize_1.25 | resize | 0.00 | -1.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| resize_0.5 | resize | 0.00 | -1.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| blur_s0.8 | blur | 0.00 | -1.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| blur_s1.5 | blur | 0.00 | -1.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| sharpen_r1.5_a1.0 | sharpen | 0.83 | -0.17 | 0.00 | +0.00 | 0 | 0 | 0 | 0.45 | -0.34 |
| noise_s2 | added_noise | 0.17 | -0.83 | 0.00 | +0.00 | 0 | 0 | 0 | 0.46 | -0.34 |
| noise_s5 | added_noise | 0.00 | -1.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| gamma_0.8 | color_gamma | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.64 | -0.16 |
| gamma_1.25 | color_gamma | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.59 | -0.21 |
| contrast1.2_brightness+10 | color_gamma | 0.00 | -1.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| crop_offset_13_13 | crop | 0.00 | -1.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| crop_center_90pct | crop | 0.00 | -1.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| to_png_metadata_stripped | format_conversion | 0.00 | -1.00 | 0.00 | +0.00 | 12 | 0 | 0 | n/a | n/a |
| to_jpeg_q100 | format_conversion | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.82 | +0.03 |
| screenshot_sim_0.9_png | screenshot_simulation | 0.00 | -1.00 | 0.00 | +0.00 | 12 | 0 | 0 | n/a | n/a |

Per manipulation type (control recall → worst transform):
- q75-base-with-pasted-uncompressed-region: control 1.00 (n=6) → worst blur_s0.8 0.00

## noise_residual
Control: recall 1.00, FPR 0.00

| transform | family | recall | Δrecall | FPR | ΔFPR | inconcl. | unsupp. | failed | mean IoU | ΔIoU |
|---|---|---|---|---|---|---|---|---|---|---|
| identity | control | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.75 | +0.00 |
| jpeg_q95 | jpeg_recompression | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.74 | -0.01 |
| jpeg_q85 | jpeg_recompression | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.74 | -0.01 |
| jpeg_q75 | jpeg_recompression | 0.67 | -0.33 | 0.00 | +0.00 | 0 | 0 | 0 | 0.67 | -0.08 |
| jpeg_q60 | jpeg_recompression | 0.00 | -1.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| resize_0.75 | resize | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.67 | -0.08 |
| resize_1.25 | resize | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.81 | +0.06 |
| resize_0.5 | resize | 0.33 | -0.67 | 0.00 | +0.00 | 0 | 0 | 0 | 0.61 | -0.14 |
| blur_s0.8 | blur | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.76 | +0.01 |
| blur_s1.5 | blur | 0.00 | -1.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| sharpen_r1.5_a1.0 | sharpen | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.74 | -0.01 |
| noise_s2 | added_noise | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.75 | +0.00 |
| noise_s5 | added_noise | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.74 | -0.01 |
| gamma_0.8 | color_gamma | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.74 | -0.01 |
| gamma_1.25 | color_gamma | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.74 | -0.01 |
| contrast1.2_brightness+10 | color_gamma | 1.00 | +0.00 | 0.33 | +0.33 | 0 | 0 | 0 | 0.66 | -0.09 |
| crop_offset_13_13 | crop | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.80 | +0.05 |
| crop_center_90pct | crop | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.79 | +0.04 |
| to_png_metadata_stripped | format_conversion | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.75 | +0.00 |
| to_jpeg_q100 | format_conversion | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.74 | -0.01 |
| screenshot_sim_0.9_png | screenshot_simulation | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.77 | +0.02 |

Per manipulation type (control recall → worst transform):
- local-gaussian-noise-sigma8: control 1.00 (n=6) → worst blur_s1.5 0.00

## pixel_stats
Control: recall 1.00, FPR 0.00

| transform | family | recall | Δrecall | FPR | ΔFPR | inconcl. | unsupp. | failed | mean IoU | ΔIoU |
|---|---|---|---|---|---|---|---|---|---|---|
| identity | control | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.75 | +0.00 |
| jpeg_q95 | jpeg_recompression | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.72 | -0.03 |
| jpeg_q85 | jpeg_recompression | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.71 | -0.04 |
| jpeg_q75 | jpeg_recompression | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.71 | -0.04 |
| jpeg_q60 | jpeg_recompression | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.69 | -0.06 |
| resize_0.75 | resize | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.67 | -0.08 |
| resize_1.25 | resize | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.79 | +0.04 |
| resize_0.5 | resize | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.65 | -0.10 |
| blur_s0.8 | blur | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.68 | -0.07 |
| blur_s1.5 | blur | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.72 | -0.03 |
| sharpen_r1.5_a1.0 | sharpen | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.75 | -0.00 |
| noise_s2 | added_noise | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.73 | -0.02 |
| noise_s5 | added_noise | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.71 | -0.04 |
| gamma_0.8 | color_gamma | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.68 | -0.07 |
| gamma_1.25 | color_gamma | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.71 | -0.04 |
| contrast1.2_brightness+10 | color_gamma | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.72 | -0.03 |
| crop_offset_13_13 | crop | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.81 | +0.06 |
| crop_center_90pct | crop | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.78 | +0.03 |
| to_png_metadata_stripped | format_conversion | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.75 | +0.00 |
| to_jpeg_q100 | format_conversion | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.75 | +0.00 |
| screenshot_sim_0.9_png | screenshot_simulation | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.76 | +0.01 |

Per manipulation type (control recall → worst transform):
- local-blur-sigma2: control 1.00 (n=6) → worst blur_s0.8 1.00

## resampling
Control: recall 1.00, FPR 0.00

| transform | family | recall | Δrecall | FPR | ΔFPR | inconcl. | unsupp. | failed | mean IoU | ΔIoU |
|---|---|---|---|---|---|---|---|---|---|---|
| identity | control | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| jpeg_q95 | jpeg_recompression | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| jpeg_q85 | jpeg_recompression | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| jpeg_q75 | jpeg_recompression | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| jpeg_q60 | jpeg_recompression | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| resize_0.75 | resize | 1.00 | +0.00 | 1.00 | +1.00 | 0 | 0 | 0 | n/a | n/a |
| resize_1.25 | resize | 1.00 | +0.00 | 1.00 | +1.00 | 0 | 0 | 0 | n/a | n/a |
| resize_0.5 | resize | 1.00 | +0.00 | 0.33 | +0.33 | 0 | 0 | 0 | n/a | n/a |
| blur_s0.8 | blur | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| blur_s1.5 | blur | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| sharpen_r1.5_a1.0 | sharpen | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| noise_s2 | added_noise | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| noise_s5 | added_noise | 0.33 | -0.67 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| gamma_0.8 | color_gamma | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| gamma_1.25 | color_gamma | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| contrast1.2_brightness+10 | color_gamma | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| crop_offset_13_13 | crop | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| crop_center_90pct | crop | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| to_png_metadata_stripped | format_conversion | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| to_jpeg_q100 | format_conversion | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| screenshot_sim_0.9_png | screenshot_simulation | 1.00 | +0.00 | 1.00 | +1.00 | 0 | 0 | 0 | n/a | n/a |

Per manipulation type (control recall → worst transform):
- upscaled-x1.25: control 1.00 (n=6) → worst noise_s5 0.33

## splicing
Control: recall 1.00, FPR 0.00

| transform | family | recall | Δrecall | FPR | ΔFPR | inconcl. | unsupp. | failed | mean IoU | ΔIoU |
|---|---|---|---|---|---|---|---|---|---|---|
| identity | control | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.64 | +0.00 |
| jpeg_q95 | jpeg_recompression | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.64 | +0.00 |
| jpeg_q85 | jpeg_recompression | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.64 | +0.00 |
| jpeg_q75 | jpeg_recompression | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.66 | +0.02 |
| jpeg_q60 | jpeg_recompression | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.64 | +0.00 |
| resize_0.75 | resize | 0.83 | -0.17 | 0.00 | +0.00 | 0 | 0 | 0 | 0.53 | -0.11 |
| resize_1.25 | resize | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.69 | +0.05 |
| resize_0.5 | resize | 0.50 | -0.50 | 0.00 | +0.00 | 0 | 0 | 0 | 0.57 | -0.07 |
| blur_s0.8 | blur | 0.67 | -0.33 | 0.00 | +0.00 | 0 | 0 | 0 | 0.34 | -0.30 |
| blur_s1.5 | blur | 0.00 | -1.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| sharpen_r1.5_a1.0 | sharpen | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.64 | +0.00 |
| noise_s2 | added_noise | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.64 | +0.00 |
| noise_s5 | added_noise | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.64 | +0.00 |
| gamma_0.8 | color_gamma | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.64 | +0.00 |
| gamma_1.25 | color_gamma | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.64 | +0.00 |
| contrast1.2_brightness+10 | color_gamma | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.64 | +0.00 |
| crop_offset_13_13 | crop | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.64 | +0.00 |
| crop_center_90pct | crop | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.64 | +0.00 |
| to_png_metadata_stripped | format_conversion | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.64 | +0.00 |
| to_jpeg_q100 | format_conversion | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.64 | +0.00 |
| screenshot_sim_0.9_png | screenshot_simulation | 1.00 | +0.00 | 0.00 | +0.00 | 0 | 0 | 0 | 0.54 | -0.10 |

Per manipulation type (control recall → worst transform):
- paste-from-noisier-source: control 1.00 (n=6) → worst blur_s1.5 0.00

## steganography
Control: recall 1.00, FPR 0.00

| transform | family | recall | Δrecall | FPR | ΔFPR | inconcl. | unsupp. | failed | mean IoU | ΔIoU |
|---|---|---|---|---|---|---|---|---|---|---|
| identity | control | 1.00 | +0.00 | 0.00 | +0.00 | 5 | 0 | 0 | n/a | n/a |
| jpeg_q95 | jpeg_recompression | 0.00 | -1.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| jpeg_q85 | jpeg_recompression | 0.00 | -1.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| jpeg_q75 | jpeg_recompression | 0.00 | -1.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| jpeg_q60 | jpeg_recompression | 0.00 | -1.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| resize_0.75 | resize | 0.00 | -1.00 | 0.00 | +0.00 | 12 | 0 | 0 | n/a | n/a |
| resize_1.25 | resize | 0.00 | -1.00 | 0.00 | +0.00 | 12 | 0 | 0 | n/a | n/a |
| resize_0.5 | resize | 0.00 | -1.00 | 0.00 | +0.00 | 12 | 0 | 0 | n/a | n/a |
| blur_s0.8 | blur | 0.00 | -1.00 | 0.00 | +0.00 | 11 | 0 | 0 | n/a | n/a |
| blur_s1.5 | blur | 0.00 | -1.00 | 0.00 | +0.00 | 12 | 0 | 0 | n/a | n/a |
| sharpen_r1.5_a1.0 | sharpen | 0.00 | -1.00 | 0.00 | +0.00 | 12 | 0 | 0 | n/a | n/a |
| noise_s2 | added_noise | 0.00 | -1.00 | 0.00 | +0.00 | 12 | 0 | 0 | n/a | n/a |
| noise_s5 | added_noise | 0.00 | -1.00 | 0.00 | +0.00 | 12 | 0 | 0 | n/a | n/a |
| gamma_0.8 | color_gamma | 0.00 | -1.00 | 0.00 | +0.00 | 4 | 0 | 0 | n/a | n/a |
| gamma_1.25 | color_gamma | 0.00 | -1.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| contrast1.2_brightness+10 | color_gamma | 0.00 | -1.00 | 0.00 | +0.00 | 12 | 0 | 0 | n/a | n/a |
| crop_offset_13_13 | crop | 1.00 | +0.00 | 0.00 | +0.00 | 6 | 0 | 0 | n/a | n/a |
| crop_center_90pct | crop | 1.00 | +0.00 | 0.00 | +0.00 | 6 | 0 | 0 | n/a | n/a |
| to_png_metadata_stripped | format_conversion | 1.00 | +0.00 | 0.00 | +0.00 | 5 | 0 | 0 | n/a | n/a |
| to_jpeg_q100 | format_conversion | 0.00 | -1.00 | 0.00 | +0.00 | 0 | 0 | 0 | n/a | n/a |
| screenshot_sim_0.9_png | screenshot_simulation | 0.00 | -1.00 | 0.00 | +0.00 | 12 | 0 | 0 | n/a | n/a |

Per manipulation type (control recall → worst transform):
- lsb-replacement-rate0.5: control 1.00 (n=3) → worst blur_s0.8 0.00
- lsb-replacement-rate1.0: control 1.00 (n=3) → worst blur_s0.8 0.00
