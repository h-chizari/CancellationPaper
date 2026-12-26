# Phase 26.4 — Full Prediction Robustness Experiment

**Technical verdict: PASS.** Formal validation-only execution, 10 evaluation units, 79,370 prediction records, 15 comparisons and 75 pointwise intervals. Master P1 predictions were reused. Three P0 tables and four additional subset-trained LightGBM fits were completed in the production CLI. The separate P0 preflight regression rebuilt the historical table once.

| Cohort | Training cases | Training patients | Validation cases | Validation patients |
| --- | ---: | ---: | ---: | ---: |
| master | 40,442 | 26,654 | 8,715 | 5,711 |
| complete_case | 31,985 | 21,547 | 6,858 | 4,602 |
| duration_720 | 40,114 | 26,541 | 8,627 | 5,687 |

## A. Master baseline and evaluation-subset sensitivity

The first two rows reproduced the archived Master validation performance. All rows in this table use the frozen Master-trained version of each model. Master P1 raw values are unavailable and the zero raw crossing rate is inferred from the verified same-batch full validation zero count.

| Unit | Cases | MAE min | Pinball min | Exceedance % | Coverage % | Gap pp | Mean width min | Median width min | Raw crossing % | Adjusted crossing % | Unseen n | Unseen % | Fallback n | Fallback % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P0__master__master | 8715 | 61.223 | 20.120 | 12.347 | 87.653 | 2.347 | 114.991 | 102.700 | 0.000 | 0.000 | 69 | 0.792 | 69 | 0.792 |
| P1__master__master | 8715 | 77.600 | 24.646 | 10.281 | 89.719 | 0.281 | 160.642 | 174.164 | 0.000 | 0.000 | 69 | 0.792 | N/A | N/A |
| P0__master__complete_case | 6858 | 61.974 | 20.589 | 12.453 | 87.547 | 2.453 | 116.309 | 103.600 | 0.000 | 0.000 | 52 | 0.758 | 52 | 0.758 |
| P1__master__complete_case | 6858 | 78.683 | 25.093 | 10.484 | 89.516 | 0.484 | 161.170 | 174.164 | 0.000 | 0.000 | 52 | 0.758 | N/A | N/A |
| P0__master__duration_720 | 8627 | 57.311 | 18.102 | 11.603 | 88.397 | 1.603 | 113.958 | 102.400 | 0.000 | 0.000 | 66 | 0.765 | 66 | 0.765 |
| P1__master__duration_720 | 8627 | 71.996 | 21.486 | 9.389 | 90.611 | 0.611 | 159.665 | 174.164 | 0.000 | 0.000 | 66 | 0.765 | N/A | N/A |

### Master-trained model effects and evaluation-subset changes

| Comparison | MAE min | Pinball min | Exceedance pp | Coverage pp | Mean width min |
| --- | ---: | ---: | ---: | ---: | ---: |
| P1 − P0 · train master · validation master | +16.377 [+15.117, +17.673] | +4.526 [+3.893, +5.185] | -2.065 [-2.704, -1.428] | +2.065 [+1.428, +2.704] | +45.651 [+44.165, +47.133] |
| P1 − P0 · train master · validation complete_case | +16.709 [+15.296, +18.168] | +4.504 [+3.804, +5.210] | -1.969 [-2.667, -1.275] | +1.969 [+1.275, +2.667] | +44.860 [+43.212, +46.541] |
| P1 − P0 · train master · validation duration_720 | +14.685 [+13.475, +15.861] | +3.383 [+2.856, +3.892] | -2.214 [-2.842, -1.593] | +2.214 [+1.593, +2.842] | +45.707 [+44.241, +47.188] |

| Comparison | MAE min | Pinball min | Exceedance pp | Coverage pp | Mean width min |
| --- | ---: | ---: | ---: | ---: | ---: |
| P0 · validation complete_case − master · Master-trained | +0.751 [-0.092, +1.572] | +0.469 [+0.043, +0.871] | +0.106 [-0.261, +0.464] | -0.106 [-0.464, +0.261] | +1.318 [+0.519, +2.103] |
| P1 · validation complete_case − master · Master-trained | +1.083 [+0.072, +2.049] | +0.448 [-0.023, +0.894] | +0.203 [-0.133, +0.527] | -0.203 [-0.527, +0.133] | +0.528 [-0.092, +1.149] |
| P1_minus_P0 · validation complete_case − master · Master-trained | +0.332 [-0.316, +0.961] | -0.021 [-0.352, +0.289] | +0.097 [-0.241, +0.429] | -0.097 [-0.429, +0.241] | -0.791 [-1.497, -0.069] |
| P0 · validation duration_720 − master · Master-trained | -3.911 [-4.867, -2.994] | -2.018 [-2.640, -1.443] | -0.743 [-0.919, -0.574] | +0.743 [+0.574, +0.919] | -1.033 [-1.349, -0.745] |
| P1 · validation duration_720 − master · Master-trained | -5.604 [-6.875, -4.389] | -3.160 [-3.938, -2.416] | -0.892 [-1.089, -0.708] | +0.892 [+0.708, +1.089] | -0.977 [-1.306, -0.674] |
| P1_minus_P0 · validation duration_720 − master · Master-trained | -1.692 [-2.186, -1.241] | -1.142 [-1.530, -0.797] | -0.149 [-0.231, -0.078] | +0.149 [+0.078, +0.231] | +0.056 [-0.211, +0.330] |

## B. Training-cohort sensitivity

The four subset-trained units below are paired with their Master-trained versions on the same validation cases in section A. Unknown procedures and the P0 fallback use each model's training vocabulary.

| Unit | Cases | MAE min | Pinball min | Exceedance % | Coverage % | Gap pp | Mean width min | Median width min | Raw crossing % | Adjusted crossing % | Unseen n | Unseen % | Fallback n | Fallback % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P0__complete_case__complete_case | 6858 | 62.152 | 20.641 | 12.438 | 87.562 | 2.438 | 117.251 | 103.600 | 0.000 | 0.000 | 67 | 0.977 | 67 | 0.977 |
| P1__complete_case__complete_case | 6858 | 78.246 | 24.995 | 10.265 | 89.735 | 0.265 | 162.483 | 183.088 | 0.000 | 0.000 | 67 | 0.977 | N/A | N/A |
| P0__duration_720__duration_720 | 8627 | 57.205 | 17.901 | 12.252 | 87.748 | 2.252 | 108.179 | 102.000 | 0.000 | 0.000 | 66 | 0.765 | 66 | 0.765 |
| P1__duration_720__duration_720 | 8627 | 72.344 | 21.636 | 9.992 | 90.008 | 0.008 | 154.835 | 171.073 | 0.000 | 0.000 | 66 | 0.765 | N/A | N/A |

| Comparison | MAE min | Pinball min | Exceedance pp | Coverage pp | Mean width min |
| --- | ---: | ---: | ---: | ---: | ---: |
| P0 · train complete_case − Master · validation complete_case | +0.179 [-0.105, +0.458] | +0.052 [-0.082, +0.183] | -0.015 [-0.308, +0.277] | +0.015 [-0.277, +0.308] | +0.941 [+0.415, +1.470] |
| P1 · train complete_case − Master · validation complete_case | -0.437 [-0.635, -0.244] | -0.098 [-0.283, +0.108] | -0.219 [-0.464, +0.029] | +0.219 [-0.029, +0.464] | +1.314 [+0.696, +1.901] |
| P0 · train duration_720 − Master · validation duration_720 | -0.106 [-0.272, +0.066] | -0.202 [-0.347, -0.034] | +0.649 [+0.484, +0.821] | -0.649 [-0.821, -0.484] | -5.779 [-6.381, -5.219] |
| P1 · train duration_720 − Master · validation duration_720 | +0.348 [+0.204, +0.500] | +0.150 [+0.014, +0.309] | +0.603 [+0.436, +0.780] | -0.603 [-0.780, -0.436] | -4.830 [-5.219, -4.470] |

| Comparison | MAE min | Pinball min | Exceedance pp | Coverage pp | Mean width min |
| --- | ---: | ---: | ---: | ---: | ---: |
| P1 − P0 · train complete_case · validation complete_case | +16.094 [+14.675, +17.545] | +4.354 [+3.643, +5.074] | -2.173 [-2.847, -1.480] | +2.173 [+1.480, +2.847] | +45.233 [+43.612, +46.881] |
| P1 − P0 · train duration_720 · validation duration_720 | +15.139 [+13.941, +16.312] | +3.736 [+3.207, +4.254] | -2.260 [-2.883, -1.642] | +2.260 [+1.642, +2.883] | +46.656 [+45.340, +48.012] |

## C. Calibration and interpretation

Negative MAE and pinball differences indicate lower losses. Exceedance is interpreted relative to 10%. Coverage is the complement of exceedance, so the intervals represent the same calibration evidence. P90−P50 is the distance between predicted quantiles. Duration ≤ 720 conditions on observed duration and supports retrospective interpretation. Complete-case selection may change cohort composition. Intervals are exploratory and pointwise, with no multiplicity adjustment. Bootstrap uncertainty is conditional on the fitted models and excludes training parameter uncertainty.

## D. Independent verification, diagnostics and timing

Independent recomputation errors were 1.012e-11 for the ten unit metrics, 1.435e-12 for all 75 points and 1.654e-13 for all 150 endpoints. Absolute tolerance was 1e-10. Each population used 10,000 patient-cluster replicates with seed 42, shared weights for related contrasts, and case-equal aggregation. There were zero invalid resamples.

The four fitted quantile models retained the expected feature order and dimension. Known cases received the expected one-hot columns and unknown procedures encoded to all zeros. Pipeline output and name-checked Booster output matched exactly. The original feature-name metadata warnings were retained.

| Measured stage | Seconds |
| --- | ---: |
| Read-only preflight | 1.746 |
| Prediction CLI | 6.829 |
| Three production P0 fits | 0.031 |
| Four LightGBM fits | 0.485 |
| Statistics CLI | 8.128 |
| Bootstrap sampling and computation | 1.650 |
| Independent Bootstrap | 7.825 |
| Total before report serialization | 30.383 |

| Formal P1 fit | Training cases | Encoded features | Seconds |
| --- | ---: | ---: | ---: |
| complete_case α=0.5 | 31,985 | 1512 | 0.122 |
| complete_case α=0.9 | 31,985 | 1512 | 0.102 |
| duration_720 α=0.5 | 40,114 | 1592 | 0.142 |
| duration_720 α=0.9 | 40,114 | 1592 | 0.118 |

Peak working sets in bytes by process were {'verification': 414801920, 'prediction': 871493632, 'statistics': 414552064}. All 255 historical files and 32 files in the accepted and initial-attempt Smoke archives matched their pre-run SHA-256 values. Private outputs remain access-controlled and Git-ignored. There was no held-out scoring, model selection, scheduling experiment, P2 approval change or paper update.

## Exact production commands

```powershell
python -B Unified_Dataset/scripts/26_prediction_robustness.py --output Unified_Dataset/outputs/predictions/robustness/phase26_run
python -B Unified_Dataset/scripts/26_evaluate_prediction_robustness.py --input Unified_Dataset/outputs/predictions/robustness/phase26_run --output Unified_Dataset/outputs/predictions/robustness_statistics/phase26_run --input-manifest-sha256 51c003f0a66bb97fb87521a1898333ea6cb46ec0c690744b59a3df06424c6d4a
```

The prediction-manifest checksum was saved independently in prediction_manifest.sha256. Wait for human review before Phase 26.5.
