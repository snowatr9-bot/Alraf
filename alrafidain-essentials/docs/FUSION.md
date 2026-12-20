# ML Fusion engine (`fusion` 1.0.0): model card and honest status

**This is a machine-learning component.** All other engines are classical signal-processing / statistical methods with no trained parameters.
The decision rule of `fusion` was learned from labelled data. It is EXPERIMENTAL and is disclosed as such in the report (PDF and JSON), the
`/api/engines` response (`kind: "ml"`), the correlation output and the UI.

## What it is
| | |
|---|---|
| Algorithm | scikit-learn `HistGradientBoostingClassifier` (max_depth 3, 200 iterations, l2 1.0), two variants: `full` and `content` |
| Inputs | 83 numeric features: raw measurements of 7 classical engines (ELA, copy-move, double JPEG, noise residual, pixel statistics, resampling, splicing) + 12 residual statistics. The image is first re-encoded to JPEG q90, 4:4:4 (the same preprocessing as training). Schema: `snowfx/learned/models/manifest.json` |
| `content` variant | 75 features: drops ELA and double-JPEG (compression-history) features |
| Training data | CASIA 1.0 development split, 1135 images. Group-aware split: an original and its forgeries never cross dev/heldout |
| Output | image-level score and a threshold decision. **No localisation. Score is not a calibrated probability** |
| Applicable range | 128–768 px on the long side. Larger images are reported Inconclusive (not analysed) |
| Files | `snowfx/learned/models/fusion_full.joblib` SHA-256 `bfb80075…732c`; `fusion_content.joblib` SHA-256 `a4cf9c76…dfb6`. Hash is verified before loading (a pickle is code: never load an unverified one) |
| Dependency | scikit-learn 1.9.1 (the pickles require the same version) |

## Measured performance (and what it does not mean)
Heldout CASIA 1.0, 586 images (319 manipulated, 267 authentic), frozen models, evaluated once (`bench/results_real/fusion_heldout.json`, ledger `heldout_ledger.jsonl`):

| Variant | ROC-AUC | Recall (95% CI) | False-positive rate (95% CI) |
|---|---|---|---|
| full | 0.919 | 0.881 (0.841–0.912) | 0.180 (0.138–0.230) |
| content | 0.767 | 0.602 (0.547–0.654) | 0.165 (0.125–0.214) |

External test, CocoGlide (512 authentic + 512 GLIDE-inpainted, 256×256), frozen models, never used for training or thresholds
(`bench/results_real/external_cocoglide.json`): AUC 0.518 (full) / 0.514 (content). **Chance level: the engine does not detect AI inpainting.**

* These numbers come from one old dataset (small 384×256 JPEGs, one tampering workflow). They are **not real-world accuracy**.
* The `full` variant leans on compression-history cues. Images re-compressed for innocent reasons may be flagged.
* The model uses the classical engines' measurements, so its agreement with them is **not independent corroboration**.

## Do NOT cite `bench/results_real/fusion_cv_dev.json` (AUC 0.965)
That file was produced **before** JPEG equalisation. It is leaky: in the same file a model that sees only file size, dimensions and the JPEG quantisation
table scores AUC 0.996 (authentic and tampered CASIA files were saved differently). It is kept unchanged as a record of how the leakage was found.
The equalised feature files (`features_dev_eq.jsonl`, `features_heldout_eq.jsonl`; 1135 and 586 rows, 83 features, no shared images) exist, but **a leakage-free
development cross-validation on them has not been run or stored yet**: it needs the CASIA group labels, which require the CASIA image files (not in this package). Planned work.

## Status of work items
| Item | Status |
|---|---|
| Heldout feature extraction | complete (586/586) |
| Models trained on dev only, weights saved, hash-checked | done (unchanged in Phase 2) |
| Frozen heldout evaluation | done once; must not be used for tuning |
| External test | done (chance level) |
| Leakage-free dev cross-validation on equalised features | **not done** |
| Images > 768 px | **not supported** (reported Inconclusive); investigation planned |
| Exposed in the UI labs | **yes (Phase 3, v2.1.0)**: selectable in Manipulation Detection → Lab and the New Image Analysis wizard (Comprehensive), labelled "machine learning (experimental)"; also via API/queue |
| Independent real-world validation | **not done** |

## scikit-learn version guard (Phase 3)
The pickles were written with scikit-learn 1.9.1. `fusion` raises Unsupported Input on any other version (an `InconsistentVersionWarning` is also treated as refusal). Setting `SNOW_ALLOW_SKLEARN_MISMATCH=1` runs it anyway and records the mismatch in the result; scores are then not guaranteed identical.
