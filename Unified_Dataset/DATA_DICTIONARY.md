# Data Dictionary — Unified MOVER EPIC Dataset v1

## 1. Dataset Overview

- Data source: MOVER EPIC Patient Information
- Unit of observation: One surgical encounter
- Surgical encounters: 57,807
- Unique patients: 38,077
- Unique primary procedure categories: 1,707
- Number of variables in the final split dataset: 18
- Dataset version: v1
- Patient-grouped split: 70% / 15% / 15%
- Random seed: 42

## 2. Variable Definitions

| Variable | Data type | Definition | Unit / Format |
|---|---|---|---|
| LOG_ID | String | Unique surgical encounter identifier | Identifier |
| MRN | String | De-identified patient identifier | Identifier |
| PRIMARY_PROCEDURE_NM | Categorical | Primary planned surgical procedure | Standardised text |
| PRIMARY_ANES_TYPE_NM | Categorical | Recorded anaesthesia type | Category |
| PATIENT_CLASS_GROUP | Categorical | Patient classification group | Category |
| ASA_RATING | Categorical | American Society of Anesthesiologists physical status rating | Category |
| SEX | Categorical | Recorded patient sex | Category |
| AGE_YEARS | Numeric | Recorded patient age | Years |
| HEIGHT_CM | Numeric | Valid converted patient height | cm |
| WEIGHT_KG | Numeric | Valid converted patient weight | kg |
| BMI | Numeric | Body mass index calculated from valid height and weight | kg/m² |
| HEIGHT_MISSING | Binary | Height is missing or invalid after cleaning | 0 / 1 |
| WEIGHT_MISSING | Binary | Weight is missing or invalid after cleaning | 0 / 1 |
| BMI_MISSING | Binary | BMI is missing or invalid after cleaning | 0 / 1 |
| ANTHROPOMETRIC_COMPLETE_CASE | Binary | Height, weight and BMI are all available and valid | 0 / 1 |
| DURATION_WITHIN_720 | Binary | Observed operating room duration is no greater than 720 minutes | 0 / 1 |
| OR_DURATION_MIN | Numeric | Operating room occupancy duration | Minutes |
| SPLIT | Categorical | Fixed patient-level dataset partition | train / validation / test |

## 3. Numerical Eligibility and Validity Rules

| Variable | Accepted range | Handling of invalid values |
|---|---|---|
| AGE_YEARS | 18–100 years, inclusive | Exclude surgical encounter |
| OR_DURATION_MIN | Greater than 10 and less than 1,440 minutes | Exclude surgical encounter |
| HEIGHT_CM | 121.92–213.36 cm, inclusive | Set to missing |
| WEIGHT_KG | 30–250 kg, inclusive | Set to missing |
| BMI | 12–70 kg/m², inclusive | Set to missing |

These thresholds are study-specific methodological decisions rather than mandatory MOVER eligibility criteria.

## 4. Derived Variables

### 4.1 Operating Room Duration

Operating room duration is calculated as the elapsed time between OUT_OR_DTTM and IN_OR_DTTM, expressed in minutes.

This represents operating room occupancy duration rather than incision-to-closure surgical duration.

### 4.2 Height

The original height values are recorded in feet and inches.

Height in centimetres = (Feet × 12 + Inches) × 2.54

Both integer and decimal-inch formats are supported.

### 4.3 Weight

The original EPIC weight values are recorded in ounces.

Weight in kilograms = Weight in ounces / 35.27396195

### 4.4 Body Mass Index

BMI = Weight in kilograms / (Height in metres)²

BMI is calculated only when both height and weight are valid.

### 4.5 Missingness Indicators

A missingness indicator of 1 denotes a missing or invalid measurement after cleaning.

A value of 0 denotes an available and valid measurement.

These indicators do not distinguish original missingness from invalid measurements.

## 5. Missing Value Summary

| Variable | Missing values | Percentage |
|---|---:|---:|
| HEIGHT_CM | 11,832 | 20.47% |
| WEIGHT_KG | 1,911 | 3.31% |
| BMI | 12,022 | 20.80% |
| ASA_RATING | 2,058 | 3.56% |
| PRIMARY_ANES_TYPE_NM | 48 | 0.08% |

Missing or invalid anthropometric measurements do not result in surgical encounter exclusion from the master cohort.

No missing-value imputation has been performed in Dataset v1.

## 6. Missing Value Handling During Modelling

Missing-value handling must be implemented within the predictive modelling pipeline.

For models requiring numerical imputation, median imputation may be applied using statistics calculated exclusively from the training partition.

The fitted training-set imputation rules must subsequently be applied to the validation and test partitions.

During cross-validation, imputation statistics must be fitted independently within each training fold.

Models supporting native missing-value handling may retain missing values without imputation.

Imputed measurements must not overwrite the frozen master dataset.

## 7. Feature Usage Policy

| Variable | Permitted role |
|---|---|
| PRIMARY_PROCEDURE_NM | Core procedure-based predictor |
| AGE_YEARS | Candidate patient predictor |
| SEX | Candidate patient predictor |
| HEIGHT_CM | Pending booking-time availability verification |
| WEIGHT_KG | Pending booking-time availability verification |
| BMI | Pending booking-time availability verification |
| ASA_RATING | Pending booking-time availability verification |
| PATIENT_CLASS_GROUP | Pending booking-time availability verification |
| PRIMARY_ANES_TYPE_NM | Excluded from the strict booking-time model unless planned anaesthesia availability can be established |
| HEIGHT_MISSING | Conditional predictor, subject to height availability verification |
| WEIGHT_MISSING | Conditional predictor, subject to weight availability verification |
| BMI_MISSING | Conditional predictor, subject to BMI availability verification |
| LOG_ID | Identification and prediction-output linkage only |
| MRN | Patient identification, linkage and grouped splitting only |
| ANTHROPOMETRIC_COMPLETE_CASE | Sensitivity cohort selection only |
| DURATION_WITHIN_720 | Retrospective sensitivity cohort selection only |
| OR_DURATION_MIN | Prediction target only |
| SPLIT | Dataset partition selection only |

The availability of candidate patient predictors at the intended prediction time must be justified before their inclusion in a strict booking-time model.

Model inputs must be selected using an explicit feature whitelist.

## 8. Excluded Data Sources and Features

The following information is excluded from the primary booking-time predictive feature set:

- Patient History diagnoses with unverified documentation timing.
- Patient Visit diagnoses with unverified documentation timing.
- Intraoperative Procedure Events.
- Post-operative complications.
- Weekday and month features derived from patient-shifted dates.
- Observed operating room entry and exit timestamps as predictors.
- Actual surgical duration and outcome-derived sensitivity indicators.

## 9. Sensitivity Cohorts

### Anthropometric Complete-case Cohort

Selection criterion:

ANTHROPOMETRIC_COMPLETE_CASE = 1

- Surgical encounters: 45,785