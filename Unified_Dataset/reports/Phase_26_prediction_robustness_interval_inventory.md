# Phase 26 Prediction Robustness — Complete Interval Inventory

Formal validation analysis. All 15 prespecified contrasts and 75 pointwise percentile intervals are listed. Each interval uses 10,000 patient-cluster draws with case-equal weighting and seed 42. Evaluation-subset comparisons use common Master patient draws and subset masks. Fixed-panel contrasts sample patients from their own panel. Exceedance and coverage are complementary, so their intervals describe the same information. No multiplicity correction was applied. A and B denote the minuend and subtrahend, respectively. The aggregate CSV retains unrounded values and the four original components of each interaction.

| Index | Direction | Metric | Unit | Cases A | Cases B | Shared cases | Patients A | Patients B | Shared patients | Estimate | 95% CI lower | 95% CI upper |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C01 | P1 − P0 · Master-trained · Master validation | P50 MAE | min | 8715 | 8715 | 8715 | 5711 | 5711 | 5711 | +16.377 | +15.117 | +17.673 |
| C01 | P1 − P0 · Master-trained · Master validation | P90 pinball loss | min | 8715 | 8715 | 8715 | 5711 | 5711 | 5711 | +4.526 | +3.893 | +5.185 |
| C01 | P1 − P0 · Master-trained · Master validation | P90 exceedance | pp | 8715 | 8715 | 8715 | 5711 | 5711 | 5711 | −2.065 | −2.704 | −1.428 |
| C01 | P1 − P0 · Master-trained · Master validation | P90 coverage | pp | 8715 | 8715 | 8715 | 5711 | 5711 | 5711 | +2.065 | +1.428 | +2.704 |
| C01 | P1 − P0 · Master-trained · Master validation | Mean P90−P50 width | min | 8715 | 8715 | 8715 | 5711 | 5711 | 5711 | +45.651 | +44.165 | +47.133 |
| C02 | P1 − P0 · Master-trained · Complete-case validation | P50 MAE | min | 6858 | 6858 | 6858 | 4602 | 4602 | 4602 | +16.709 | +15.296 | +18.168 |
| C02 | P1 − P0 · Master-trained · Complete-case validation | P90 pinball loss | min | 6858 | 6858 | 6858 | 4602 | 4602 | 4602 | +4.504 | +3.804 | +5.210 |
| C02 | P1 − P0 · Master-trained · Complete-case validation | P90 exceedance | pp | 6858 | 6858 | 6858 | 4602 | 4602 | 4602 | −1.969 | −2.667 | −1.275 |
| C02 | P1 − P0 · Master-trained · Complete-case validation | P90 coverage | pp | 6858 | 6858 | 6858 | 4602 | 4602 | 4602 | +1.969 | +1.275 | +2.667 |
| C02 | P1 − P0 · Master-trained · Complete-case validation | Mean P90−P50 width | min | 6858 | 6858 | 6858 | 4602 | 4602 | 4602 | +44.860 | +43.212 | +46.541 |
| C03 | P1 − P0 · Master-trained · Duration ≤ 720 validation | P50 MAE | min | 8627 | 8627 | 8627 | 5687 | 5687 | 5687 | +14.685 | +13.475 | +15.861 |
| C03 | P1 − P0 · Master-trained · Duration ≤ 720 validation | P90 pinball loss | min | 8627 | 8627 | 8627 | 5687 | 5687 | 5687 | +3.383 | +2.856 | +3.892 |
| C03 | P1 − P0 · Master-trained · Duration ≤ 720 validation | P90 exceedance | pp | 8627 | 8627 | 8627 | 5687 | 5687 | 5687 | −2.214 | −2.842 | −1.593 |
| C03 | P1 − P0 · Master-trained · Duration ≤ 720 validation | P90 coverage | pp | 8627 | 8627 | 8627 | 5687 | 5687 | 5687 | +2.214 | +1.593 | +2.842 |
| C03 | P1 − P0 · Master-trained · Duration ≤ 720 validation | Mean P90−P50 width | min | 8627 | 8627 | 8627 | 5687 | 5687 | 5687 | +45.707 | +44.241 | +47.188 |
| C04 | P1 − P0 · Complete-case-trained · Complete-case validation | P50 MAE | min | 6858 | 6858 | 6858 | 4602 | 4602 | 4602 | +16.094 | +14.675 | +17.545 |
| C04 | P1 − P0 · Complete-case-trained · Complete-case validation | P90 pinball loss | min | 6858 | 6858 | 6858 | 4602 | 4602 | 4602 | +4.354 | +3.643 | +5.074 |
| C04 | P1 − P0 · Complete-case-trained · Complete-case validation | P90 exceedance | pp | 6858 | 6858 | 6858 | 4602 | 4602 | 4602 | −2.173 | −2.847 | −1.480 |
| C04 | P1 − P0 · Complete-case-trained · Complete-case validation | P90 coverage | pp | 6858 | 6858 | 6858 | 4602 | 4602 | 4602 | +2.173 | +1.480 | +2.847 |
| C04 | P1 − P0 · Complete-case-trained · Complete-case validation | Mean P90−P50 width | min | 6858 | 6858 | 6858 | 4602 | 4602 | 4602 | +45.233 | +43.612 | +46.881 |
| C05 | P1 − P0 · Duration ≤ 720-trained · Duration ≤ 720 validation | P50 MAE | min | 8627 | 8627 | 8627 | 5687 | 5687 | 5687 | +15.139 | +13.941 | +16.312 |
| C05 | P1 − P0 · Duration ≤ 720-trained · Duration ≤ 720 validation | P90 pinball loss | min | 8627 | 8627 | 8627 | 5687 | 5687 | 5687 | +3.736 | +3.207 | +4.254 |
| C05 | P1 − P0 · Duration ≤ 720-trained · Duration ≤ 720 validation | P90 exceedance | pp | 8627 | 8627 | 8627 | 5687 | 5687 | 5687 | −2.260 | −2.883 | −1.642 |
| C05 | P1 − P0 · Duration ≤ 720-trained · Duration ≤ 720 validation | P90 coverage | pp | 8627 | 8627 | 8627 | 5687 | 5687 | 5687 | +2.260 | +1.642 | +2.883 |
| C05 | P1 − P0 · Duration ≤ 720-trained · Duration ≤ 720 validation | Mean P90−P50 width | min | 8627 | 8627 | 8627 | 5687 | 5687 | 5687 | +46.656 | +45.340 | +48.012 |
| C06 | P0 · Complete-case validation − Master validation | P50 MAE | min | 6858 | 8715 | 6858 | 4602 | 5711 | 4602 | +0.751 | −0.092 | +1.572 |
| C06 | P0 · Complete-case validation − Master validation | P90 pinball loss | min | 6858 | 8715 | 6858 | 4602 | 5711 | 4602 | +0.469 | +0.043 | +0.871 |
| C06 | P0 · Complete-case validation − Master validation | P90 exceedance | pp | 6858 | 8715 | 6858 | 4602 | 5711 | 4602 | +0.106 | −0.261 | +0.464 |
| C06 | P0 · Complete-case validation − Master validation | P90 coverage | pp | 6858 | 8715 | 6858 | 4602 | 5711 | 4602 | −0.106 | −0.464 | +0.261 |
| C06 | P0 · Complete-case validation − Master validation | Mean P90−P50 width | min | 6858 | 8715 | 6858 | 4602 | 5711 | 4602 | +1.318 | +0.519 | +2.103 |
| C07 | P0 · Complete-case-trained − Master-trained · Complete-case validation | P50 MAE | min | 6858 | 6858 | 6858 | 4602 | 4602 | 4602 | +0.179 | −0.105 | +0.458 |
| C07 | P0 · Complete-case-trained − Master-trained · Complete-case validation | P90 pinball loss | min | 6858 | 6858 | 6858 | 4602 | 4602 | 4602 | +0.052 | −0.082 | +0.183 |
| C07 | P0 · Complete-case-trained − Master-trained · Complete-case validation | P90 exceedance | pp | 6858 | 6858 | 6858 | 4602 | 4602 | 4602 | −0.015 | −0.308 | +0.277 |
| C07 | P0 · Complete-case-trained − Master-trained · Complete-case validation | P90 coverage | pp | 6858 | 6858 | 6858 | 4602 | 4602 | 4602 | +0.015 | −0.277 | +0.308 |
| C07 | P0 · Complete-case-trained − Master-trained · Complete-case validation | Mean P90−P50 width | min | 6858 | 6858 | 6858 | 4602 | 4602 | 4602 | +0.941 | +0.415 | +1.470 |
| C08 | P1 · Complete-case validation − Master validation | P50 MAE | min | 6858 | 8715 | 6858 | 4602 | 5711 | 4602 | +1.083 | +0.072 | +2.049 |
| C08 | P1 · Complete-case validation − Master validation | P90 pinball loss | min | 6858 | 8715 | 6858 | 4602 | 5711 | 4602 | +0.448 | −0.023 | +0.894 |
| C08 | P1 · Complete-case validation − Master validation | P90 exceedance | pp | 6858 | 8715 | 6858 | 4602 | 5711 | 4602 | +0.203 | −0.133 | +0.527 |
| C08 | P1 · Complete-case validation − Master validation | P90 coverage | pp | 6858 | 8715 | 6858 | 4602 | 5711 | 4602 | −0.203 | −0.527 | +0.133 |
| C08 | P1 · Complete-case validation − Master validation | Mean P90−P50 width | min | 6858 | 8715 | 6858 | 4602 | 5711 | 4602 | +0.528 | −0.092 | +1.149 |
| C09 | P1 · Complete-case-trained − Master-trained · Complete-case validation | P50 MAE | min | 6858 | 6858 | 6858 | 4602 | 4602 | 4602 | −0.437 | −0.635 | −0.244 |
| C09 | P1 · Complete-case-trained − Master-trained · Complete-case validation | P90 pinball loss | min | 6858 | 6858 | 6858 | 4602 | 4602 | 4602 | −0.098 | −0.283 | +0.108 |
| C09 | P1 · Complete-case-trained − Master-trained · Complete-case validation | P90 exceedance | pp | 6858 | 6858 | 6858 | 4602 | 4602 | 4602 | −0.219 | −0.464 | +0.029 |
| C09 | P1 · Complete-case-trained − Master-trained · Complete-case validation | P90 coverage | pp | 6858 | 6858 | 6858 | 4602 | 4602 | 4602 | +0.219 | −0.029 | +0.464 |
| C09 | P1 · Complete-case-trained − Master-trained · Complete-case validation | Mean P90−P50 width | min | 6858 | 6858 | 6858 | 4602 | 4602 | 4602 | +1.314 | +0.696 | +1.901 |
| C10 | P1−P0 gap · Complete-case validation − Master validation | P50 MAE | min | 6858 | 8715 | 6858 | 4602 | 5711 | 4602 | +0.332 | −0.316 | +0.961 |
| C10 | P1−P0 gap · Complete-case validation − Master validation | P90 pinball loss | min | 6858 | 8715 | 6858 | 4602 | 5711 | 4602 | −0.021 | −0.352 | +0.289 |
| C10 | P1−P0 gap · Complete-case validation − Master validation | P90 exceedance | pp | 6858 | 8715 | 6858 | 4602 | 5711 | 4602 | +0.097 | −0.241 | +0.429 |
| C10 | P1−P0 gap · Complete-case validation − Master validation | P90 coverage | pp | 6858 | 8715 | 6858 | 4602 | 5711 | 4602 | −0.097 | −0.429 | +0.241 |
| C10 | P1−P0 gap · Complete-case validation − Master validation | Mean P90−P50 width | min | 6858 | 8715 | 6858 | 4602 | 5711 | 4602 | −0.791 | −1.497 | −0.069 |
| C11 | P0 · Duration ≤ 720 validation − Master validation | P50 MAE | min | 8627 | 8715 | 8627 | 5687 | 5711 | 5687 | −3.911 | −4.867 | −2.994 |
| C11 | P0 · Duration ≤ 720 validation − Master validation | P90 pinball loss | min | 8627 | 8715 | 8627 | 5687 | 5711 | 5687 | −2.018 | −2.640 | −1.443 |
| C11 | P0 · Duration ≤ 720 validation − Master validation | P90 exceedance | pp | 8627 | 8715 | 8627 | 5687 | 5711 | 5687 | −0.743 | −0.919 | −0.574 |
| C11 | P0 · Duration ≤ 720 validation − Master validation | P90 coverage | pp | 8627 | 8715 | 8627 | 5687 | 5711 | 5687 | +0.743 | +0.574 | +0.919 |
| C11 | P0 · Duration ≤ 720 validation − Master validation | Mean P90−P50 width | min | 8627 | 8715 | 8627 | 5687 | 5711 | 5687 | −1.033 | −1.349 | −0.745 |
| C12 | P0 · Duration ≤ 720-trained − Master-trained · Duration ≤ 720 validation | P50 MAE | min | 8627 | 8627 | 8627 | 5687 | 5687 | 5687 | −0.106 | −0.272 | +0.066 |
| C12 | P0 · Duration ≤ 720-trained − Master-trained · Duration ≤ 720 validation | P90 pinball loss | min | 8627 | 8627 | 8627 | 5687 | 5687 | 5687 | −0.202 | −0.347 | −0.034 |
| C12 | P0 · Duration ≤ 720-trained − Master-trained · Duration ≤ 720 validation | P90 exceedance | pp | 8627 | 8627 | 8627 | 5687 | 5687 | 5687 | +0.649 | +0.484 | +0.821 |
| C12 | P0 · Duration ≤ 720-trained − Master-trained · Duration ≤ 720 validation | P90 coverage | pp | 8627 | 8627 | 8627 | 5687 | 5687 | 5687 | −0.649 | −0.821 | −0.484 |
| C12 | P0 · Duration ≤ 720-trained − Master-trained · Duration ≤ 720 validation | Mean P90−P50 width | min | 8627 | 8627 | 8627 | 5687 | 5687 | 5687 | −5.779 | −6.381 | −5.219 |
| C13 | P1 · Duration ≤ 720 validation − Master validation | P50 MAE | min | 8627 | 8715 | 8627 | 5687 | 5711 | 5687 | −5.604 | −6.875 | −4.389 |
| C13 | P1 · Duration ≤ 720 validation − Master validation | P90 pinball loss | min | 8627 | 8715 | 8627 | 5687 | 5711 | 5687 | −3.160 | −3.938 | −2.416 |
| C13 | P1 · Duration ≤ 720 validation − Master validation | P90 exceedance | pp | 8627 | 8715 | 8627 | 5687 | 5711 | 5687 | −0.892 | −1.089 | −0.708 |
| C13 | P1 · Duration ≤ 720 validation − Master validation | P90 coverage | pp | 8627 | 8715 | 8627 | 5687 | 5711 | 5687 | +0.892 | +0.708 | +1.089 |
| C13 | P1 · Duration ≤ 720 validation − Master validation | Mean P90−P50 width | min | 8627 | 8715 | 8627 | 5687 | 5711 | 5687 | −0.977 | −1.306 | −0.674 |
| C14 | P1 · Duration ≤ 720-trained − Master-trained · Duration ≤ 720 validation | P50 MAE | min | 8627 | 8627 | 8627 | 5687 | 5687 | 5687 | +0.348 | +0.204 | +0.500 |
| C14 | P1 · Duration ≤ 720-trained − Master-trained · Duration ≤ 720 validation | P90 pinball loss | min | 8627 | 8627 | 8627 | 5687 | 5687 | 5687 | +0.150 | +0.014 | +0.309 |
| C14 | P1 · Duration ≤ 720-trained − Master-trained · Duration ≤ 720 validation | P90 exceedance | pp | 8627 | 8627 | 8627 | 5687 | 5687 | 5687 | +0.603 | +0.436 | +0.780 |
| C14 | P1 · Duration ≤ 720-trained − Master-trained · Duration ≤ 720 validation | P90 coverage | pp | 8627 | 8627 | 8627 | 5687 | 5687 | 5687 | −0.603 | −0.780 | −0.436 |
| C14 | P1 · Duration ≤ 720-trained − Master-trained · Duration ≤ 720 validation | Mean P90−P50 width | min | 8627 | 8627 | 8627 | 5687 | 5687 | 5687 | −4.830 | −5.219 | −4.470 |
| C15 | P1−P0 gap · Duration ≤ 720 validation − Master validation | P50 MAE | min | 8627 | 8715 | 8627 | 5687 | 5711 | 5687 | −1.692 | −2.186 | −1.241 |
| C15 | P1−P0 gap · Duration ≤ 720 validation − Master validation | P90 pinball loss | min | 8627 | 8715 | 8627 | 5687 | 5711 | 5687 | −1.142 | −1.530 | −0.797 |
| C15 | P1−P0 gap · Duration ≤ 720 validation − Master validation | P90 exceedance | pp | 8627 | 8715 | 8627 | 5687 | 5711 | 5687 | −0.149 | −0.231 | −0.078 |
| C15 | P1−P0 gap · Duration ≤ 720 validation − Master validation | P90 coverage | pp | 8627 | 8715 | 8627 | 5687 | 5711 | 5687 | +0.149 | +0.078 | +0.231 |
| C15 | P1−P0 gap · Duration ≤ 720 validation − Master validation | Mean P90−P50 width | min | 8627 | 8715 | 8627 | 5687 | 5711 | 5687 | +0.056 | −0.211 | +0.330 |

[Aggregate results](Phase_26_prediction_robustness_results.csv) · [Formal source](../outputs/predictions/robustness_statistics/phase26_run/paired_contrasts.csv)
