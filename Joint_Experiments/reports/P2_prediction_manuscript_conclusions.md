# P2 Patient-enriched Prediction — Manuscript Conclusions

Research record | 2026-12-21 | Frozen validation partitions | Exploratory analysis

## 1. Research Objective

This study investigates whether adding patient-level information to a procedure-only quantile prediction model improves the prediction of operating-room occupancy duration.

The primary comparison is between the existing procedure-only LightGBM model (P1) and a patient-enriched LightGBM model (P2).

This analysis extends the existing P0/P1 prediction framework and Phase 26 prediction robustness experiments by examining the incremental predictive contribution of age and sex under matched modelling and evaluation conditions.

The present experiments address predictive performance rather than downstream scheduling effectiveness. They do not establish that the recorded predictors were available at the surgical booking decision.

## 2. Methodology

### 2.1 Study Population and Data Partitions

All experiments used the previously frozen Unified MOVER EPIC Dataset v1, comprising 57,807 surgical encounters from 38,077 patients.

The original 70/15/15 patient-grouped training, validation and held-out test partitions were retained throughout. All surgical encounters belonging to the same patient were assigned to the same partition.

The complete-case cohort was defined by the presence of cleaned height, weight and body mass index measurements. This restriction was used to investigate sensitivity to cohort selection rather than to introduce additional predictors.

| Cohort | Training cases | Training patients | Validation cases | Validation patients |
|---|---:|---:|---:|---:|
| Master | 40,442 | 26,654 | 8,715 | 5,711 |
| Complete-case | 31,985 | 21,547 | 6,858 | 4,602 |

Dataset fingerprints, case membership, patient identifiers, original split assignments and relevant analytical fields were verified before model fitting.

The held-out test partition was not used for model fitting, prediction or performance evaluation.

### 2.2 Prediction Models

Two LightGBM quantile regression configurations were compared.

| Model | Predictors |
|---|---|
| P1 | Primary procedure |
| P2 | Primary procedure, age and sex |

Both configurations reused the existing preprocessing and LightGBM implementation. Separate models were fitted for the conditional 0.50 and 0.90 quantiles using a log1p-transformed target.

The existing hyperparameters, preprocessing rules, inverse transformation and quantile-crossing correction were retained. No hyperparameter optimisation was performed.

| Parameter | Setting |
|---|---|
| Objective | Quantile regression |
| Number of estimators | 100 |
| Learning rate | 0.05 |
| Number of leaves | 31 |
| Random state | 42 |
| Quantiles | 0.50 and 0.90 |
| Target transformation | log1p |
| Crossing correction | P90 = max(P50, raw P90) |

Age and sex were included as conservative candidate patient predictors. Their availability at booking was assumed rather than independently verified.

Height, weight, body mass index, ASA classification, patient class, diagnoses and anaesthesia type were not added to P2.

### 2.3 Experimental Design

Three experimental configurations were evaluated.

| Experiment | Training cohort | Validation cohort | Purpose |
|---|---|---|---|
| E1 | Master | Master | Main exploratory comparison |
| E2 | Master | Complete-case | Evaluation-subset sensitivity |
| E3 | Complete-case | Complete-case | Training-cohort sensitivity |

For E2, predictions from the Master-trained models were restricted to the frozen complete-case validation subset without refitting.

For E3, both models were refitted using the complete-case training cohort and evaluated on the same validation cases as E2.

This design distinguishes changes in evaluation population from changes in training cohort, although the latter simultaneously changes training size, case composition and procedure support.

### 2.4 Evaluation and Statistical Analysis

Predictive performance was assessed using:

- P50 mean absolute error (MAE).
- P90 pinball loss.
- P90 exceedance rate.
- P90 coverage.
- Mean separation between the predicted P90 and P50 quantiles.

Model differences were calculated as P2 minus P1. Positive differences in MAE and pinball loss indicate higher predictive loss for P2.

Following the existing Phase 26 methodology, pointwise 95% percentile confidence intervals were estimated using 10,000 patient-cluster bootstrap replicates, seed 42 and case-equal weighting.

Paired comparisons used common patient draws. Comparisons involving overlapping Master and complete-case validation panels used shared Master patient draws with the corresponding subset restriction.

Two additional sensitivity contrasts were evaluated:

- Evaluation-subset effect: the E2 model difference minus the E1 model difference.
- Training-cohort effect: the E3 model difference minus the E2 model difference.

All confidence intervals are exploratory and pointwise, without multiplicity adjustment. Bootstrap uncertainty is conditional on the fitted predictors and does not incorporate model-training uncertainty.

## 3. Results

### 3.1 Prediction Performance

**Table 1. Prediction performance across experimental configurations**

| Experiment | Model | MAE, min | P90 pinball loss, min | P90 exceedance, % | Mean P90−P50, min |
|---|---|---:|---:|---:|---:|
| E1 | P1 | 77.600 | 24.646 | 10.281 | 160.642 |
| E1 | P2 | 77.615 | 24.663 | 10.373 | 160.356 |
| E2 | P1 | 78.683 | 25.093 | 10.484 | 161.170 |
| E2 | P2 | 78.685 | 25.113 | 10.528 | 160.893 |
| E3 | P1 | 78.246 | 24.995 | 10.265 | 162.483 |
| E3 | P2 | 78.222 | 25.123 | 10.280 | 163.004 |

The addition of age and sex did not produce a consistent improvement across the prediction metrics.

On the Master validation panel, both MAE and P90 pinball loss increased slightly after adding patient information. However, the absolute differences were small relative to the overall prediction losses.

### 3.2 Incremental Predictive Value of Patient Information

**Table 2. Paired P2−P1 differences with pointwise 95% confidence intervals**

| Metric | E1: Master | E2: Evaluation subset | E3: Complete-case training |
|---|---|---|---|
| P50 MAE, min | +0.015 [−0.028, +0.058] | +0.002 [−0.048, +0.051] | −0.024 [−0.074, +0.027] |
| P90 pinball loss, min | +0.017 [−0.041, +0.080] | +0.020 [−0.045, +0.093] | +0.128 [+0.036, +0.221] |
| P90 exceedance, pp | +0.092 [−0.046, +0.232] | +0.044 [−0.116, +0.205] | +0.015 [−0.203, +0.231] |
| P90 coverage, pp | −0.092 [−0.232, +0.046] | −0.044 [−0.205, +0.116] | −0.015 [−0.231, +0.203] |
| Mean P90−P50, min | −0.286 [−0.515, −0.062] | −0.277 [−0.526, −0.036] | +0.520 [+0.102, +0.941] |

Note: pp denotes percentage points. Coverage and exceedance are complementary measures.

Across all three experimental configurations, the confidence intervals for MAE differences included zero. The observed differences therefore provide no clear evidence of improved median prediction after adding age and sex.

For P90 pinball loss, the Master-trained comparisons produced small positive differences with intervals spanning zero. Complete-case training produced an increase of 0.128 minutes, with a pointwise confidence interval of 0.036 to 0.221 minutes.

P90 exceedance differences were small, and all corresponding confidence intervals included zero.

The mean P90−P50 separation decreased by approximately 0.286 minutes on the Master validation panel and 0.277 minutes on the complete-case evaluation subset. In contrast, complete-case training produced an increase of approximately 0.520 minutes.

### 3.3 Evaluation-subset and Training-cohort Sensitivity

**Table 3. Changes in the incremental P2−P1 difference**

| Metric | Evaluation-subset effect | Training-cohort effect |
|---|---|---|
| P50 MAE, min | −0.013 [−0.035, +0.008] | −0.026 [−0.068, +0.016] |
| P90 pinball loss, min | +0.003 [−0.030, +0.033] | +0.108 [+0.040, +0.174] |
| P90 exceedance, pp | −0.048 [−0.120, +0.019] | −0.029 [−0.262, +0.191] |
| P90 coverage, pp | +0.048 [−0.019, +0.120] | +0.029 [−0.191, +0.262] |
| Mean P90−P50, min | +0.010 [−0.083, +0.107] | +0.797 [+0.486, +1.118] |

Restricting the evaluation population to complete-case encounters did not produce clear changes in the incremental P2−P1 differences. All evaluation-subset effect intervals included zero.

Changing the training cohort while holding the validation cases fixed increased the incremental P90 pinball loss difference by 0.108 minutes and the mean quantile-separation difference by 0.797 minutes. Both corresponding pointwise confidence intervals excluded zero.

These findings suggest that selected aspects of the incremental patient-feature contribution are sensitive to training-cohort selection, although the absolute effects remained modest.

## 4. Discussion

The addition of age and sex to the existing procedure-only LightGBM framework provided limited evidence of incremental predictive benefit in the evaluated retrospective population.

Median prediction performance remained similar across the three experimental configurations, with paired MAE differences below 0.025 minutes in absolute magnitude. No clear improvement in P90 loss or marginal calibration was observed.

The complete-case sensitivity analyses provide complementary evidence. Restricting evaluation to cases with recorded anthropometric measurements did not reveal clear changes in the estimated incremental patient-feature contribution. However, restricting the training cohort changed the estimated P90 loss and quantile-separation effects.

These changes cannot be attributed exclusively to missing-data availability, because the training-cohort restriction also changes sample size, patient composition and procedure support.

The findings should be interpreted alongside the existing Phase 26 results, in which historical procedure quantiles achieved lower validation prediction losses than procedure-only LightGBM, while LightGBM achieved marginal P90 exceedance closer to the nominal target.

The present analysis provides no clear evidence that adding age and sex resolves the predictive-loss disadvantage observed for the existing LightGBM framework.

The results do not demonstrate that patient information is generally uninformative. They are specific to the selected predictors, dataset, modelling approach and experimental conditions.

## 5. Limitations

1. The recorded primary procedure, age and sex were not independently verified against information available at the surgical booking decision.
2. The patient-enriched model was restricted to age and sex. Other potentially informative patient characteristics were not evaluated in this comparison.
3. Complete-case restriction may introduce selection effects through differences in measurement availability, patient composition and procedure distribution.
4. Training-cohort sensitivity cannot isolate the separate contributions of training size, procedure support and case composition.
5. Confidence intervals are exploratory, pointwise and unadjusted for multiple comparisons.
6. Bootstrap uncertainty is conditional on the fitted models and excludes model-training variability.
7. Confidence intervals spanning zero do not establish formal statistical equivalence.
8. Marginal P90 calibration does not guarantee calibration within individual procedures or patient groups.
9. P90−P50 separation is not a central prediction interval and should not be interpreted directly as overall predictive uncertainty.
10. The final held-out test partition remains unevaluated. No downstream scheduling conclusions have yet been established for P2.

## 6. Implications for Subsequent Scheduling Experiments

The small differences in aggregate prediction losses and marginal calibration do not establish whether P2 improves or worsens scheduling performance.

Although mean quantile separation changed after adding patient predictors, individual case-level changes may influence buffer allocation, room assignment and sequencing differently.

A subsequent scheduling comparison should use common validation case lists, consistent scheduling and replay rules, and a predeclared comparison protocol.

When isolating buffer allocation effects, the comparison should retain common P50 forecasts and equivalent total planned time. Comparisons of alternative prediction models should be distinguished from comparisons of alternative buffer policies.

The prediction results should therefore inform, but not independently determine, final prediction model selection or scheduling policy selection.

Any conclusions regarding overtime, start delay, makespan or operational benefits require direct evaluation within the scheduling simulation framework.

## 7. Provenance and Research Contributions

### Dataset and Existing Research Infrastructure

- Unified dataset construction, patient-grouped partitioning and sensitivity cohort preparation: Qian.
- Existing historical quantile and LightGBM prediction implementation: Peter.
- Existing Phase 26 P0/P1 prediction robustness analysis and patient-cluster bootstrap methodology: Peter.

### Additional Experiments

The following experiments were conducted by Qian using the existing shared dataset and reference modelling implementation:

- P2 patient-feature prediction analysis.
- Paired P1/P2 validation comparison.
- Complete-case evaluation-subset sensitivity.
- Complete-case training-cohort sensitivity.
- Incremental prediction-effect sensitivity contrasts.

### Experimental Scripts

- `Joint_Experiments/prediction/p2_lightgbm/run_p2_validation.py`
- `Joint_Experiments/prediction/p2_lightgbm/run_p2_paired_bootstrap.py`
- `Joint_Experiments/prediction/p2_lightgbm/run_p2_complete_case.py`

Reference implementation:

- `Unified_Dataset/scripts/14_quantile_uncertainty_LightGBM.py`

Reference statistical implementation:

- `Unified_Dataset/scripts/26_evaluate_prediction_robustness.py`

Reference methodological report:

- `Unified_Dataset/reports/Phase_26_prediction_robustness_manuscript_conclusions.md`

### Local Experiment Archives

| Experiment | Local run directory |
|---|---|
| P1 reproduction | `cancellation-p1-check.vDnPMu` |
| P2 Master validation | `cancellation-p2-check.GgH9F0` |
| Master paired bootstrap | `cancellation-p2-paired.a1IwZj` |
| Complete-case sensitivity | `cancellation-p2-complete.GWS7pf` |

These directories are local experiment archives outside the Git repository.

The numerical tables in this research record are rounded to three decimal places. The corresponding local CSV archives retain the original numerical precision.

The experiment configuration files retain dataset fingerprints, reference script fingerprints, analysis settings and dependency versions.

The Master P1/P2 aggregate validation results and previously computed paired statistics were reproduced. Complete-case P1 results agreed with the existing Phase 26 report at its published numerical precision.

All executed bootstrap replicates were valid. Selected replicate calculations were independently verified against direct case-weighted calculations.

No frozen datasets or existing reference model implementations were modified. No case-level prediction files were exported by these additional experiments.

## 8. Research Status

The exploratory P2 validation analysis and anthropometric complete-case sensitivity analysis have been completed.

Formal booking-time predictor approval, prediction model scheduling sensitivity, final model selection, experimental protocol freeze and held-out test evaluation remain outstanding.

The P2 Duration ≤ 720 sensitivity extension was not undertaken in this work package.