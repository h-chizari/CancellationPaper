# MOVER EPIC — Unified Operating Room Research Dataset

## 1. Project Overview

This project establishes a unified, reproducible dataset for joint research on surgical duration prediction, predictive uncertainty and operating room scheduling optimisation.

The dataset provides a common foundation for both predictive and prescriptive modelling experiments conducted by Qian and Peter.

## 2. Data Source

The project uses the MOVER EPIC dataset.

The following original files are retained locally:

- `epic_patient_information.csv`
- `epic_patient_history.csv`
- `epic_patient_visit.csv`
- `epic_patient_procedure_events.csv`
- `epic_patient_post_op_complications.csv`

Patient Information is the primary source of the analytical cohort. Procedure Events are used for supplementary data quality assessment. History and Visit diagnoses are excluded from the primary predictive feature set because their availability at booking cannot currently be verified. Post-operative complications are excluded from predictive modelling.

## 3. Data Cleaning

The unified cleaning pipeline applies the following rules:

- Remove exact duplicate records.
- Quarantine unresolved duplicate surgical identifiers.
- Require valid LOG_ID and MRN identifiers.
- Calculate operating room duration from entry and exit timestamps.
- Retain surgical durations greater than 10 and less than 1,440 minutes.
- Restrict the cohort to patients aged 18–100 years.
- Require a valid primary procedure.
- Standardise categorical text.
- Convert height to centimetres and weight to kilograms.
- Calculate BMI from valid anthropometric measurements.
- Retain eligible surgical cases with missing or invalid anthropometric measurements.
- Preserve missing values for subsequent training-stage preprocessing.

No missing-value imputation is performed during cohort construction.

## 4. Final Analytical Cohorts

| Dataset | Surgical cases | Unique patients |
|---|---:|---:|
| Master cohort | 57,807 | 38,077 |
| Anthropometric complete-case cohort | 45,785 | 30,826 |
| Duration ≤720-minute cohort | 57,296 | 37,911 |

The two sensitivity cohorts are subsets of the master cohort.

## 5. Patient-Grouped Data Split

A fixed 70%/15%/15% training, validation and test split is implemented at the patient level using MRN, with random seed 42.

| Dataset | Training | Validation | Test |
|---|---:|---:|---:|
| Master | 40,442 | 8,715 | 8,650 |
| Complete-case | 31,985 | 6,858 | 6,942 |
| Duration ≤720 minutes | 40,114 | 8,627 | 8,555 |

All surgical encounters belonging to the same patient are assigned to the same partition.

Both sensitivity cohorts inherit the original master-cohort split assignments. No independent random splitting is performed.

## 6. Reproduction Pipeline

Run the following scripts in order from the project root:

```bash
python scripts/01_inspect_data.py
python scripts/02_audit_data.py
python scripts/03_audit_conflicts.py
python scripts/04_clean_patient_information.py
python scripts/05_inspect_procedure_events.py
python scripts/06_audit_event_types.py
python scripts/07_inspect_clinical_tables.py
python scripts/08_audit_categorical_standardisation.py
python scripts/09_finalize_dataset.py
python scripts/10_patient_grouped_split.py
python scripts/11_generate_sensitivity_datasets.py
python scripts/12_validate_final_datasets.py
```

Frozen dataset versions must not be overwritten. Reproduction should be performed in a fresh local workspace without existing frozen outputs.

## 7. Final Dataset Files

- `master_cohort_v1_with_split.csv`
- `complete_case_v1_with_split.csv`
- `duration_720_v1_with_split.csv`

These files are stored locally in `data/processed/`.

## 8. Feature Usage and Leakage Prevention

LOG_ID and MRN are retained exclusively for identification, linkage and patient-level grouping.

Operating room duration is the prediction target.

Outcome-derived sensitivity flags and split labels must not be used as predictive features.

Weekday and month features are excluded because of patient-level date shifting.

Patient variables whose availability at booking remains unverified must not be included in the strict booking-time predictive model without further justification.

The test set must not be used for model selection, hyperparameter tuning or calibration.

## 9. Validation and Reproducibility

Dataset v1 has passed structural validation, including:

- SHA256 file integrity verification.
- Surgical identifier uniqueness.
- Patient-level partition separation.
- Sensitivity cohort membership verification.
- Preservation of feature values and missingness.

Structural validation does not establish the booking-time availability of every candidate predictor.

## 10. Research Limitations

The duration and anthropometric eligibility thresholds are study-specific methodological decisions.

Independent operating room entry and exit event verification was not available from the inspected Procedure Events table.

The 720-minute sensitivity cohort is defined retrospectively using observed surgical duration and must not be interpreted as a prospectively identifiable scheduling population.

## 11. Data Governance

Permission has been obtained from the MOVER team to share the raw and processed patient-level datasets within a private research repository.

Access must be restricted to authorised researchers and comply with the applicable MOVER Data Usage Agreement and the conditions of the permission granted.

Public redistribution and unauthorised sharing of patient-level data are prohibited.

The repository must remain private while containing MOVER patient-level datasets.

Patient-level prediction outputs remain subject to the applicable data access and sharing restrictions.

## Dataset Status

Version: v1

Cohort construction: Complete

Patient-grouped splitting: Complete

Sensitivity cohort generation: Complete

Structural validation: PASS

Predictive modelling: Pending

Scheduling optimisation: Pending