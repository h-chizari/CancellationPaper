# Phase 26 Prediction Robustness — Manuscript Conclusions

研究记录 · 2026-12-14 · 冻结验证集 · 探索性分析

## 中文研究结果概述

**在三种冻结验证面板上，Master-trained P0 的预测损失均低于 P1，P1 的边际 P90 超出率均更接近名义 10%。** Master 面板上，P0、P1 的 P50 MAE 分别为 **61.223、77.600 分钟**，P90 pinball loss 分别为 **20.120、24.646 分钟**。配对 P1−P0 差值为 **+16.377［+15.117，+17.673］**及 **+4.526［+3.893，+5.185］分钟**。P0 与 P1 的超出率分别为 **12.347% 和 10.281%**，校准缺口分别为 **2.347 和 0.281 个百分点**。P1 的平均 P90−P50 宽度多 **45.651［44.165，47.133］分钟**。这些结果说明预测损失与边际超出率可给出不同的模型比较结果。

- **Complete-case 评价。** 保留清洗后身高、体重及 BMI 均有记录的验证病例。P0 的 pinball loss 和平均宽度增加，P1 的 MAE 增加，对应逐项区间均排除 0。P1−P0 的 MAE 和 pinball loss 差距变化分别为 **+0.332［−0.316，+0.961］**和 **−0.021［−0.352，+0.289］分钟**。两项区间跨 0。宽度差缩小 **0.791 分钟［−1.497，−0.069］**，其幅度相对于原有约 46 分钟的宽度差较小。
- **Duration ≤ 720 评价。** 依据观察到的占室时长排除 88 例长尾病例。两模型的 MAE、pinball loss 和超出率均下降，P1−P0 的 MAE 与 pinball loss 差距缩小 **1.692** 和 **1.142 分钟**，对应区间排除 0。P1 超出率从 **10.281%** 降至 **9.389%**，绝对校准缺口反而增加至 **0.611 个百分点**。P0 的缺口则从 **2.347** 降至 **1.603 个百分点**。这些变化适用于按真实时长截断后的病例组成。
- **固定验证病例后的重训。** Complete-case 重训使 P1 MAE 降低 **0.437［0.244，0.635］分钟**，约为对应 Master-trained MAE 的 **0.56%**。P1 的 pinball loss 和超出率变化区间跨 0，P0 的三项主要指标也都跨 0。两模型的平均宽度均增加。Duration ≤ 720 重训使 P0 pinball loss **下降 0.202 分钟**、P1 **增加 0.150 分钟**。两模型的宽度均缩小、超出率均上升。P1 的超出率回到 **9.992%**，同时其 MAE 与 pinball loss 均小幅上升。四项重训对照的完整差值及区间见 Table 4。
- **术式支持与量级。** Complete-case 训练病例减少约 **21%**，术式由 **1,596** 类减至 **1,512** 类，单病例术式由 **270** 类增至 **293** 类。同一 Complete-case 验证面板的未知术式病例由 **52** 增至 **67**，P0 回退病例同步增加。Duration ≤ 720 训练去掉 **328** 例及 **4** 类术式，对应验证面板的未知术式病例仍为 **66**。重训对 MAE 和 pinball loss 的变化均小于 0.5 分钟，虽有多项逐项区间排除 0，运营意义仍需直接评价。

## Methodology

We evaluated historical procedure quantiles (P0) and procedure-only LightGBM quantile regression (P1) using the frozen patient-level training and validation partitions. Complete-case eligibility required recorded values for cleaned height, weight and body mass index. The duration-restricted cohort retained cases with observed operating-room occupancy of 720 minutes or less. P0 used empirical procedure-specific P50 and P90 with a minimum training count of one and used training-cohort global quantiles for unseen procedures. P1 used the frozen procedure-only one-hot encoding and separately fitted P50 and P90 on the log-transformed target. Unseen procedures received an all-zero encoding. The reported P90 was the larger of P50 and the unadjusted P90. The Master-trained P1 predictions were reused from the verified archive. The supplementary P1 models retained the frozen hyperparameters.

Evaluation-subset sensitivity was the primary analysis. Master-trained P0 and P1 were evaluated on the Master validation panel and on its two frozen subsets. Model differences were defined as P1 minus P0 within identical validation cases. Evaluation-subset effects were defined as the subset metric minus the full Master validation metric for a given model, or the corresponding difference between P1−P0 gaps. Training-cohort sensitivity was supplementary. Each subset-trained model was compared with its same-model Master-trained counterpart on exactly the same subset validation cases. The resulting ten evaluation units contained 79,370 cumulative prediction evaluations across overlapping panels.

All measures were case-weighted. We report individual 95% percentile intervals from 10,000 patient-cluster bootstrap replicates per sampling population with seed 42. Evaluation-subset contrasts shared Master patient draws, and subset masks retained the eligible cases within each draw. Fixed-panel comparisons shared draws among the patients in the corresponding validation panel. We preserved all operations contributed by a sampled patient and weighted them by the patient's multiplicity in each draw. MAE, pinball loss and width differences are expressed in minutes. Changes in exceedance and coverage are expressed in percentage points (pp). The calibration gap is the absolute difference between observed exceedance and 10%, expressed in pp.

## Results

On the Master panel, P0 had lower P50 MAE and lower P90 pinball loss than P1. All five within-panel model comparisons showed the same ordering of those two losses, alongside a lower P90 exceedance rate and a greater average P90−P50 width for P1. In all five comparisons P1's observed exceedance was closer to 10%. The Master model differences and their intervals are shown in Table 3, and the two supplementary model comparisons are in Table 4.

Applying the complete-case restriction to evaluation changed both losses by less than 1.1 minutes for each model. The complete-case changes in the P1−P0 MAE and pinball loss gaps had intervals spanning zero. The small reduction in the width gap had a pointwise interval below zero. Under the observed duration restriction, the MAE gap decreased by 1.692 minutes [−2.186, −1.241] and the P90 pinball gap decreased by 1.142 minutes [−1.530, −0.797]. The model-specific decreases in exceedance improved the marginal calibration gap for P0 and increased it for Master-trained P1, whose exceedance moved below 10%.

With validation cases fixed, Complete-case training reduced P1 MAE by 0.437 minutes [−0.635, −0.244]. Its pinball and exceedance changes had intervals spanning zero. Duration-restricted training reduced P0 pinball loss by 0.202 minutes [−0.347, −0.034] and increased P1 pinball loss by 0.150 minutes [+0.014, +0.309]. It raised exceedance and narrowed average width for both models. In this comparison, P1 exceedance moved from 9.389% to 9.992%, while P0 moved from 11.603% to 12.252%. The observed lower and upper quantile outputs showed zero adjusted crossings throughout. Raw crossings were zero for the empirical and newly fitted models. For Master P1, the zero count was inferred from the verified original full-panel raw count, since the case-level archive holds only the adjusted forecasts. See the [interval inventory](Phase_26_prediction_robustness_interval_inventory.md) for all 75 estimates and both endpoints, including intervals that cross zero.

### Table 1 — Cohort Characteristics and Procedure Support

Unseen cases are defined relative to each training vocabulary. The Master training column holds that vocabulary fixed. Matching training uses the cohort in the same row. At threshold 1, P0 fallback matches the unseen count for that vocabulary.

| Cohort | Train cases | Train patients | Train procedures | Train singleton procedures | Validation cases | Validation patients | Validation procedures | Validation duration median [Q1, Q3], min | Unseen with Master training, n (%) | Unseen with matching training, n (%) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Master | 40,442 | 26,654 | 1,596 | 270 | 8,715 | 5,711 | 1,096 | 166.000 [102.000, 264.000] | 69 (0.792) | 69 (0.792) |
| Complete-case | 31,985 | 21,547 | 1,512 | 293 | 6,858 | 4,602 | 996 | 165.000 [102.000, 265.000] | 52 (0.758) | 67 (0.977) |
| Duration ≤ 720 | 40,114 | 26,541 | 1,592 | 268 | 8,627 | 5,687 | 1,089 | 164.000 [101.000, 261.000] | 66 (0.765) | 66 (0.765) |

### Table 2 — Prediction Performance Across Evaluation Subsets

Both models use Master training throughout. Each validation panel has the same cases for P0 and P1.

| Validation panel | Model | Cases | MAE, min | Pinball, min | Exceedance, % | Mean width, min |
| --- | --- | --- | --- | --- | --- | --- |
| Master | P0 | 8,715 | 61.223 | 20.120 | 12.347 | 114.991 |
| Master | P1 | 8,715 | 77.600 | 24.646 | 10.281 | 160.642 |
| Complete-case | P0 | 6,858 | 61.974 | 20.589 | 12.453 | 116.309 |
| Complete-case | P1 | 6,858 | 78.683 | 25.093 | 10.484 | 161.170 |
| Duration ≤ 720 | P0 | 8,627 | 57.311 | 18.102 | 11.603 | 113.958 |
| Duration ≤ 720 | P1 | 8,627 | 71.996 | 21.486 | 9.389 | 159.665 |

### Table 3 — Paired Model Differences and Evaluation-subset Effects

Estimate [pointwise 95% interval]. Positive MAE and pinball differences indicate higher loss for the first term. Changes in exceedance should be interpreted against the 10% target.

| Index | Comparison | P50 MAE, min | P90 pinball loss, min | P90 exceedance, pp | Mean P90−P50 width, min |
| --- | --- | --- | --- | --- | --- |
| C01 | P1 − P0 · Master-trained · Master validation | +16.377 [+15.117, +17.673] | +4.526 [+3.893, +5.185] | −2.065 [−2.704, −1.428] | +45.651 [+44.165, +47.133] |
| C02 | P1 − P0 · Master-trained · Complete-case validation | +16.709 [+15.296, +18.168] | +4.504 [+3.804, +5.210] | −1.969 [−2.667, −1.275] | +44.860 [+43.212, +46.541] |
| C03 | P1 − P0 · Master-trained · Duration ≤ 720 validation | +14.685 [+13.475, +15.861] | +3.383 [+2.856, +3.892] | −2.214 [−2.842, −1.593] | +45.707 [+44.241, +47.188] |
| C06 | P0 · Complete-case validation − Master validation | +0.751 [−0.092, +1.572] | +0.469 [+0.043, +0.871] | +0.106 [−0.261, +0.464] | +1.318 [+0.519, +2.103] |
| C08 | P1 · Complete-case validation − Master validation | +1.083 [+0.072, +2.049] | +0.448 [−0.023, +0.894] | +0.203 [−0.133, +0.527] | +0.528 [−0.092, +1.149] |
| C10 | P1−P0 gap · Complete-case validation − Master validation | +0.332 [−0.316, +0.961] | −0.021 [−0.352, +0.289] | +0.097 [−0.241, +0.429] | −0.791 [−1.497, −0.069] |
| C11 | P0 · Duration ≤ 720 validation − Master validation | −3.911 [−4.867, −2.994] | −2.018 [−2.640, −1.443] | −0.743 [−0.919, −0.574] | −1.033 [−1.349, −0.745] |
| C13 | P1 · Duration ≤ 720 validation − Master validation | −5.604 [−6.875, −4.389] | −3.160 [−3.938, −2.416] | −0.892 [−1.089, −0.708] | −0.977 [−1.306, −0.674] |
| C15 | P1−P0 gap · Duration ≤ 720 validation − Master validation | −1.692 [−2.186, −1.241] | −1.142 [−1.530, −0.797] | −0.149 [−0.231, −0.078] | +0.056 [−0.211, +0.330] |

### Table 4 — Training-cohort Sensitivity on Identical Validation Cases

The absolute results below are for the subset-trained models. Their corresponding Master-trained levels are in Table 2. The table of contrasts reports subset-trained minus Master-trained for the same model, followed by P1 minus P0 within each subset-trained pair.

| Validation panel | Model | Cases | MAE, min | Pinball, min | Exceedance, % | Mean width, min |
| --- | --- | --- | --- | --- | --- | --- |
| Complete-case | P0 | 6,858 | 62.152 | 20.641 | 12.438 | 117.251 |
| Complete-case | P1 | 6,858 | 78.246 | 24.995 | 10.265 | 162.483 |
| Duration ≤ 720 | P0 | 8,627 | 57.205 | 17.901 | 12.252 | 108.179 |
| Duration ≤ 720 | P1 | 8,627 | 72.344 | 21.636 | 9.992 | 154.835 |

| Index | Comparison | P50 MAE, min | P90 pinball loss, min | P90 exceedance, pp | Mean P90−P50 width, min |
| --- | --- | --- | --- | --- | --- |
| C04 | P1 − P0 · Complete-case-trained · Complete-case validation | +16.094 [+14.675, +17.545] | +4.354 [+3.643, +5.074] | −2.173 [−2.847, −1.480] | +45.233 [+43.612, +46.881] |
| C05 | P1 − P0 · Duration ≤ 720-trained · Duration ≤ 720 validation | +15.139 [+13.941, +16.312] | +3.736 [+3.207, +4.254] | −2.260 [−2.883, −1.642] | +46.656 [+45.340, +48.012] |
| C07 | P0 · Complete-case-trained − Master-trained · Complete-case validation | +0.179 [−0.105, +0.458] | +0.052 [−0.082, +0.183] | −0.015 [−0.308, +0.277] | +0.941 [+0.415, +1.470] |
| C09 | P1 · Complete-case-trained − Master-trained · Complete-case validation | −0.437 [−0.635, −0.244] | −0.098 [−0.283, +0.108] | −0.219 [−0.464, +0.029] | +1.314 [+0.696, +1.901] |
| C12 | P0 · Duration ≤ 720-trained − Master-trained · Duration ≤ 720 validation | −0.106 [−0.272, +0.066] | −0.202 [−0.347, −0.034] | +0.649 [+0.484, +0.821] | −5.779 [−6.381, −5.219] |
| C14 | P1 · Duration ≤ 720-trained − Master-trained · Duration ≤ 720 validation | +0.348 [+0.204, +0.500] | +0.150 [+0.014, +0.309] | +0.603 [+0.436, +0.780] | −4.830 [−5.219, −4.470] |

### Supplementary diagnostic table

The adjusted quantiles determine exceedance, coverage, calibration gap and width. Coverage and exceedance provide complementary information. The P1 explicit fallback diagnostic is inapplicable.

| Training | Validation | Model | Coverage, % | Gap, pp | Median width, min | Raw crossing, % | Adjusted crossing, % | Unseen n (%) | Fallback n (%) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Master | Master | P0 | 87.653 | 2.347 | 102.700 | 0.000 | 0.000 | 69 (0.792) | 69 (0.792) |
| Master | Master | P1 | 89.719 | 0.281 | 174.164 | 0.000 | 0.000 | 69 (0.792) | N/A |
| Master | Complete-case | P0 | 87.547 | 2.453 | 103.600 | 0.000 | 0.000 | 52 (0.758) | 52 (0.758) |
| Master | Complete-case | P1 | 89.516 | 0.484 | 174.164 | 0.000 | 0.000 | 52 (0.758) | N/A |
| Master | Duration ≤ 720 | P0 | 88.397 | 1.603 | 102.400 | 0.000 | 0.000 | 66 (0.765) | 66 (0.765) |
| Master | Duration ≤ 720 | P1 | 90.611 | 0.611 | 174.164 | 0.000 | 0.000 | 66 (0.765) | N/A |
| Complete-case | Complete-case | P0 | 87.562 | 2.438 | 103.600 | 0.000 | 0.000 | 67 (0.977) | 67 (0.977) |
| Complete-case | Complete-case | P1 | 89.735 | 0.265 | 183.088 | 0.000 | 0.000 | 67 (0.977) | N/A |
| Duration ≤ 720 | Duration ≤ 720 | P0 | 87.748 | 2.252 | 102.000 | 0.000 | 0.000 | 66 (0.765) | 66 (0.765) |
| Duration ≤ 720 | Duration ≤ 720 | P1 | 90.008 | 0.008 | 171.073 | 0.000 | 0.000 | 66 (0.765) | N/A |

### Figures

![Master-trained performance across validation panels](Phase_26_prediction_performance.png)

![Evaluation-subset effects and changes in the P1 minus P0 gap](Phase_26_evaluation_subset_effects.png)

![Training-cohort effects on identical validation cases](Phase_26_training_cohort_effects.png)

![Calibration, prediction width, unseen procedures and fallback](Phase_26_calibration_and_procedure_support.png)

## Discussion

The empirical procedure quantiles achieved lower validation losses than the procedure-only LightGBM across the observed cohort definitions. LightGBM delivered marginal P90 exceedance closer to the nominal target and wider average P90−P50 separation. That combination indicates a trade-off in this study population. An exceedance rate within a small distance of 10% can coexist with larger case-level errors and with different performance across individual procedures. The observed design does not isolate the contributions of the learning algorithm, the target transformation or the resulting forecast distribution.

The two filters address distinct questions. Complete-case restriction selects by data availability and can change the mix of observed procedures and patients. Duration restriction selects on observed operating-room occupancy and removes part of the upper tail assessed by the P90 loss and calibration metrics. The smaller model loss gap after duration restriction should therefore be interpreted within that retrospective validation population. When training changed on fixed validation cases, the pointwise evidence was metric-specific. The sub-minute loss changes had modest absolute size relative to the original between-model differences. Complete-case training also reduced procedure support and increased the number of validation cases assigned to P0's global fallback or to P1's all-zero procedure encoding. The duration-restricted training changed forecast widths and marginal exceedance even though the number of unknown validation cases remained the same.

## Limitations

- Availability of the recorded procedure field at the booking decision has yet to be formally verified. P2 patient-feature approval is pending.
- Duration ≤ 720 is a retrospective selection on observed occupancy. Complete-case selection can shift sample composition through measurement availability.
- The training-cohort comparisons jointly change training size, case composition and procedure support. Their separate contributions cannot be identified from this design.
- Intervals are exploratory and pointwise, with no multiplicity adjustment. Intervals spanning zero leave uncertainty about the direction and magnitude of change.
- The bootstrap is conditional on the trained predictors and excludes training parameter uncertainty.
- P90 calibration is marginal across the validation panel. It gives no guarantee of calibration within procedures or patient groups. P90−P50 measures the distance between the two predicted quantiles and cannot be interpreted as a central predictive interval.
- The final held-out test set remains unevaluated.

## Implications for Subsequent Scheduling Experiments

Prediction loss and marginal calibration are candidate inputs to a downstream scheduling comparison. They do not determine the ordering of overtime, delay or makespan, which also depend on assignments, sequencing and the buffer policy as implemented. A separately approved scheduling study should test the prediction alternatives on the same frozen validation lists with a predeclared comparison protocol. These prediction results establish neither the final model choice nor the final scheduling protocol.

### Provenance

All ten evaluation units and 75 intervals come from the formal Phase 26.4 archive. The aggregate CSV retains source precision, and the technical audit verified all 150 archived interval endpoints. No re-estimation of intervals was performed for this report.

[Formal prediction metrics](../outputs/predictions/robustness/phase26_run/evaluation_metrics.csv) · [Formal paired statistics](../outputs/predictions/robustness_statistics/phase26_run/paired_contrasts.csv) · [Technical verification](../outputs/predictions/phase26_execution/statistics_integrity.json) · [Aggregate results](Phase_26_prediction_robustness_results.csv)

