# Phase 28 — Integrated prediction robustness: manuscript conclusions

Research record | 2026-12-25 | Frozen development partitions | Exploratory validation analysis

## 1. Research question and scope

Does adding age and sex to primary procedure improve the prediction of operating-room occupancy duration, and is the incremental effect robust to cohort restriction and a change of quantile-regression algorithm?

This report extends the 21 December P2 analysis with (i) a matched XGBoost feature-addition experiment and (ii) a retrospective duration-restricted LightGBM sensitivity analysis. The earlier Master and anthropometric complete-case comparisons are retained for context. D1 and E1 refer to the same Master comparison; the reproduced result is counted once. This is an incremental prediction study, not a final model-selection or scheduling evaluation.

## 2. Methods

### 2.1 Cohort and predictor contract

All comparisons used the frozen Unified MOVER EPIC v1 dataset (57,807 cases, 38,077 patients) and its inherited patient-grouped 70/15/15 split. The held-out test partition was not fitted, predicted or evaluated in the Phase 28 scripts. The two feature configurations were primary procedure alone (P1) and primary procedure with age and sex (P2); these are candidate booking-time predictors, not independently verified booking-time fields. No anthropometric measurements, ASA class, diagnoses or other patient variables were added.

The complete-case cohort required recorded cleaned height, weight and BMI; these fields defined membership, not predictor inclusion. The duration-restricted cohort retained cases with observed OR occupancy at most 720 minutes. The latter is a retrospective outcome-based sensitivity restriction, not a prospective booking rule. Both subsets inherited the frozen split.

**Development panels (training → validation).** Counts below are cases, except the final column, which is the number of distinct validation patients.

| Algorithm / panel | Train cases | Validation cases | Validation patients |
| --- | --- | --- | --- |
| LGBM: Master / Master | 40,442 | 8,715 | 5,711 |
| LGBM: Master / Complete-case | 40,442 | 6,858 | 4,602 |
| LGBM: Complete-case / Complete-case | 31,985 | 6,858 | 4,602 |
| LGBM: Master / ≤720 | 40,442 | 8,627 | 5,687 |
| LGBM: ≤720 / ≤720 | 40,114 | 8,627 | 5,687 |
| XGB: Master / Master | 40,442 | 8,715 | 5,711 |

For evaluation-subset sensitivity, the Master-trained predictions were restricted to the corresponding validation subset without fitting additional models. For training-cohort sensitivity, both feature configurations were refitted on the corresponding training subset and evaluated on the same restricted validation cases. The training-cohort comparison therefore changes training size and composition as well as procedure support. The Master LightGBM predictions and paired estimates were reproduced against the 21 December archive before the new duration results were accepted.

### 2.2 Model specification

The existing LightGBM 4.6.0 preprocessor and quantile implementation were reused. The two quantiles were fitted separately (0.50 and 0.90), using a log1p target and expm1 inverse transform. In both algorithms, the training-fitted preprocessor one-hot encoded categorical predictors (including procedure), handled unseen categories through the reference encoder, and used the reference imputation and scaling rules for age when included. P90 was set to the larger of P50 and the raw P90 to correct crossings. The target and reported prediction losses remained in minutes after inverse transformation.

The XGBoost 3.3.0 extension tests the same feature contrast on the same Master validation cases. It uses the main fixed tree and sampling settings of the prior XGBoost implementation, adapted to the current cohort and feature contract. The transformed features were represented as dense float32 arrays so that one-hot zeros were valid inputs, rather than implicit missing values. The four XGBoost fits were run sequentially on CPU with four threads. Both feature configurations within each algorithm used identical hyperparameters; no result-dependent tuning or further model search was conducted.

| Setting | LightGBM | XGBoost |
| --- | --- | --- |
| Objective | quantile | reg:quantileerror |
| Estimators | 100 | 100 |
| Learning rate | 0.05 | 0.05 |
| Tree size | num_leaves = 31 | max_depth = 6 |
| Row / column sampling | Frozen reference defaults | 0.8 / 0.8 |
| Tree method | Frozen reference implementation | hist |
| Random state | 42 | 42 |
| Threads | 4 | 4 |
| Quantiles | 0.50, 0.90 | 0.50, 0.90 |

These settings support a matched feature comparison within each algorithm; they do not establish an equally tuned algorithm ranking.

### 2.3 Evaluation and uncertainty

The primary reported measures were P50 mean absolute error (MAE), P90 pinball loss and marginal P90 exceedance (the percentage of observed durations above predicted P90). P90 coverage is the complement of exceedance, rather than an independent endpoint. Mean P90−P50 separation characterises the gap between predicted quantiles, not a central prediction interval. All differences are P2 minus P1. Positive differences in MAE or pinball loss indicate greater predictive loss for P2; for exceedance, proximity to the nominal 10% target matters rather than the direction of change alone.

Pointwise 95% percentile confidence intervals were calculated using 10,000 paired patient-cluster bootstrap replicates, seed 42, retaining case-equal weighting within each replicate. Overlapping Master and restricted validation panels used common draws from Master patients with the appropriate subset restriction for the evaluation-subset contrast; fixed-subset training-cohort comparisons used the corresponding subset patient draws. The contrasts of interest were the within-panel model gap, the change in this gap after restricting validation cases, and the change in this gap after restricting training cases. The intervals are exploratory, conditional on the fitted models and unadjusted for multiplicity; they do not capture model-training uncertainty or constitute equivalence tests.

## 3. Results

**Table 1. Validation prediction levels across the two algorithms and cohort configurations.** P1 and P2 are procedure-only and procedure + age + sex, respectively, within each listed algorithm. Panels overlap and must not be pooled as independent samples.

| Algorithm: train / validation | Model | P50 MAE (min) | P90 pinball (min) | P90 exceedance (%) | P90 coverage (%) | Mean P90−P50 (min) |
| --- | --- | --- | --- | --- | --- | --- |
| LGBM: Master / Master | P1 | 77.600 | 24.646 | 10.281 | 89.719 | 160.642 |
| LGBM: Master / Master | P2 | 77.615 | 24.663 | 10.373 | 89.627 | 160.356 |
| LGBM: Master / Complete-case | P1 | 78.683 | 25.093 | 10.484 | 89.516 | 161.170 |
| LGBM: Master / Complete-case | P2 | 78.685 | 25.113 | 10.528 | 89.472 | 160.893 |
| LGBM: Complete-case / Complete-case | P1 | 78.246 | 24.995 | 10.265 | 89.735 | 162.483 |
| LGBM: Complete-case / Complete-case | P2 | 78.222 | 25.123 | 10.280 | 89.720 | 163.004 |
| LGBM: Master / ≤720 | P1 | 71.996 | 21.486 | 9.389 | 90.611 | 159.665 |
| LGBM: Master / ≤720 | P2 | 72.012 | 21.495 | 9.470 | 90.530 | 159.390 |
| LGBM: ≤720 / ≤720 | P1 | 72.344 | 21.636 | 9.992 | 90.008 | 154.835 |
| LGBM: ≤720 / ≤720 | P2 | 72.338 | 21.653 | 10.073 | 89.927 | 154.563 |
| XGB: Master / Master | P1 | 89.487 | 28.325 | 10.453 | 89.547 | 195.214 |
| XGB: Master / Master | P2 | 89.459 | 28.499 | 10.338 | 89.662 | 194.966 |

**Table 2. Paired incremental effect of age and sex (P2 − P1) with pointwise 95% confidence intervals.** Units for exceedance and coverage differences are percentage points (pp); all other differences are minutes.

| Algorithm: train / validation | P50 MAE (min) | P90 pinball (min) | P90 exceedance (pp) | P90 coverage (pp) | Mean P90−P50 (min) |
| --- | --- | --- | --- | --- | --- |
| LGBM: Master / Master | +0.015 [-0.028, +0.058] | +0.017 [-0.041, +0.080] | +0.092 [-0.046, +0.232] | -0.092 [-0.232, +0.046] | -0.286 [-0.515, -0.062] |
| LGBM: Master / Complete-case | +0.002 [-0.048, +0.051] | +0.020 [-0.045, +0.093] | +0.044 [-0.116, +0.205] | -0.044 [-0.205, +0.116] | -0.277 [-0.526, -0.036] |
| LGBM: Complete-case / Complete-case | -0.024 [-0.074, +0.027] | +0.128 [+0.036, +0.221] | +0.015 [-0.203, +0.231] | -0.015 [-0.231, +0.203] | +0.520 [+0.102, +0.941] |
| LGBM: Master / ≤720 | +0.016 [-0.027, +0.059] | +0.009 [-0.044, +0.064] | +0.081 [-0.058, +0.221] | -0.081 [-0.221, +0.058] | -0.275 [-0.501, -0.055] |
| LGBM: ≤720 / ≤720 | -0.006 [-0.051, +0.040] | +0.016 [-0.036, +0.069] | +0.081 [-0.070, +0.242] | -0.081 [-0.242, +0.070] | -0.272 [-0.496, -0.058] |
| XGB: Master / Master | -0.028 [-0.074, +0.019] | +0.175 [+0.100, +0.262] | -0.115 [-0.241, 0.000] | +0.115 [0.000, +0.241] | -0.248 [-0.408, -0.099] |

**Table 3. Sensitivity of the incremental LightGBM effect, with pointwise 95% confidence intervals.** Evaluation-subset effect = restricted-validation gap minus Master-validation gap (same trained models). Training-cohort effect = restricted-trained gap minus Master-trained gap (same restricted validation cases).

| Sensitivity contrast | P50 MAE (min) | P90 pinball (min) | P90 exceedance (pp) | P90 coverage (pp) | Mean P90−P50 (min) |
| --- | --- | --- | --- | --- | --- |
| Complete-case: evaluation subset | -0.013 [-0.035, +0.008] | +0.003 [-0.030, +0.033] | -0.048 [-0.120, +0.019] | +0.048 [-0.019, +0.120] | +0.010 [-0.083, +0.107] |
| Complete-case: training cohort | -0.026 [-0.068, +0.016] | +0.108 [+0.040, +0.174] | -0.029 [-0.262, +0.191] | +0.029 [-0.191, +0.262] | +0.797 [+0.486, +1.118] |
| ≤720: evaluation subset | +0.001 [-0.007, +0.008] | -0.008 [-0.041, +0.017] | -0.011 [-0.035, +0.002] | +0.011 [-0.002, +0.035] | +0.011 [-0.019, +0.049] |
| ≤720: training cohort | -0.022 [-0.056, +0.014] | +0.007 [-0.025, +0.039] | 0.000 [-0.161, +0.161] | 0.000 [-0.161, +0.161] | +0.003 [-0.107, +0.114] |

### 3.1 Cross-algorithm robustness

On the Master panel, LightGBM median error and upper-tail loss changed by approximately +0.015 and +0.017 minutes after adding age and sex; both intervals included zero. Under XGBoost, the median error changed by −0.028 minutes [−0.074, +0.019], likewise not clearly improved. The XGBoost P90 pinball loss increased by +0.175 minutes [+0.100, +0.262] (a pointwise interval excluding zero). The absolute deterioration was small relative to its total loss. XGBoost exceedance moved from 10.453% to 10.338%, closer to the nominal 10%, but the corresponding change interval included zero (upper bound exactly zero in the archived file). Both XGBoost feature configurations reported zero raw quantile crossings.

Taken together, the two algorithms provide no clear and consistent evidence that age and sex improve median or upper-tail prediction. They do not have identical estimated effects: XGBoost's upper-tail loss was higher after feature enrichment, whereas the Master LightGBM estimate was near zero. No formal paired contrast between the two algorithms' incremental effects was estimated, so the findings do not establish algorithm equivalence or an algorithm-by-feature interaction. The observed XGBoost losses were also higher than those of the corresponding LightGBM configurations on this panel, but that ranking is descriptive and not the purpose of this fixed-configuration sensitivity check.

### 3.2 Cohort robustness

Restricting the Master-trained models to the anthropometric complete-case validation panel did not materially change the estimated incremental effect. Complete-case refitting produced a small increase in P90 pinball loss for P2 relative to P1 (+0.128 min), and the corresponding training-cohort change was +0.108 min; both pointwise intervals excluded zero. Mean P90−P50 also increased after complete-case refitting with patient features. This sensitivity cannot be attributed solely to missing anthropometry because the restriction changes the training sample and procedure support.

Under the observed-duration restriction, absolute prediction losses were lower on the restricted validation cases than on the Master panel, consistent with removal of extreme observed durations. However, P1 and P2 performed very similarly within both duration-restricted comparisons. The MAE, pinball and exceedance contrasts in both D2 and D3 had intervals including zero. The mean P90−P50 separation decreased slightly in both feature-enrichment comparisons, but the magnitude was small and does not itself demonstrate better calibrated or more useful buffers. All ten evaluation-subset and training-cohort contrast intervals in the duration-restricted analysis included zero. These observations support the stability of the *lack of clear incremental gain* under this sensitivity design, not a proof that the models are equivalent.

### 3.3 Relation to the historical baseline

The earlier Phase 26 report documented Master-validation P0 (historical procedure quantiles) MAE of 61.223 min, P90 pinball loss of 20.120 min and exceedance of 12.347%. These are previously reported reference values, not new P0 calculations in Phase 28. They indicate lower observed losses but less accurate marginal exceedance calibration than the Master P1/P2 configurations. Model selection should not be based on calibration alone or a single point-accuracy statistic. No new formal paired P0–XGBoost contrast was undertaken.

## 4. Discussion and limitations

The feature-addition comparison is the central estimand. In all six presented algorithm/panel comparisons, the P50 MAE difference interval included zero. P90 pinball loss intervals excluded zero in the direction of higher P2 loss in two comparisons (XGBoost Master and complete-case-trained LightGBM). The remaining upper-tail loss intervals included zero. The observed separation between P50 and P90 changed in both directions across the cohort configurations, emphasising that confidence in typical duration and protection against longer cases are distinct questions.

The results are conditional on the particular features, retrospective measurement assumptions, procedure representation, frozen patient split, algorithm configurations and evaluation cohort. They do not establish that patient information in general is uninformative; richer or verifiably booking-time information may behave differently. The observed-duration restriction selects on the realised outcome and cannot itself support a deployable screening policy. Complete-case selection can shift the case mix. Patient-level bootstrap accounts for within-patient dependence but not training uncertainty; intervals are pointwise and unadjusted for multiple comparisons. Coverage and exceedance are complementary, and marginal calibration does not establish procedure- or subgroup-specific calibration. XGBoost was used as an algorithm robustness check, not as a tuned competitor or a downstream scheduling model.

### Implication for Phase 29

Prediction loss, marginal calibration and quantile separation are not direct measures of operational benefit. The downstream P0/P1/P2 LightGBM scheduling comparison should evaluate the same frozen case lists under consistent allocation, buffer and realised-replay rules. The matched-budget fixed versus case-specific buffer comparison must be distinguished from the comparison of prediction models. This report draws no conclusions about realised overtime, delay or start time, and it does not select a final prediction model, freeze the final test protocol, or evaluate the held-out test set.

## 5. Contributions and reproducibility

- Shared dataset construction and frozen patient partition: Qian.
- Existing procedure-quantile, LightGBM, data-sensitivity and patient-cluster statistical framework: Peter.
- Incremental P2 prediction, paired analysis and complete-case extension (21 December): Qian, reusing the reference framework.
- Phase 28 XGBoost feature-addition and duration-restricted P2 extensions (25 December): Qian, reusing the reference preprocessing/statistics and adapting the existing XGBoost parameter configuration.

New scripts:
- `Joint_Experiments/prediction/p28_xgboost/run_p28_xgboost.py`
- `Joint_Experiments/prediction/p2_lightgbm/run_p28_duration_720.py`

Primary references within the project:
- `Unified_Dataset/reports/Phase_26_prediction_robustness_manuscript_conclusions.md` (previous P0/P1 reference results).
- `Joint_Experiments/reports/P2_prediction_manuscript_conclusions.md` (21 December P2 work, retained unchanged).
- `Unified_Dataset/scripts/14_quantile_uncertainty_LightGBM.py` and `Joint_Experiments/prediction/p2_lightgbm/run_p2_paired_bootstrap.py` / `run_p2_complete_case.py` (reference implementation and statistical functions).
- `Peter_code/Prescriptive/xgb_quantile_uncertainty.py` (source of the main fixed XGBoost parameter settings, not run directly for Phase 28).

Aggregate input folders in the 25 December audit package: `xgboost/`, `duration_720/` and `previous/`. The full numerical precision remains in the source CSVs; the three results tables above are rounded to three decimal places. See the accompanying Phase 28 aggregate numerical audit for file hashes, independent consistency checks and the limits of that audit.

**Research status:** The two Phase 28 prediction extensions are complete on frozen validation data. Formal feature availability approval, governance closure, downstream scheduling comparison, final model decision, protocol freeze, held-out evaluation and final manuscript integration remain separate tasks.
