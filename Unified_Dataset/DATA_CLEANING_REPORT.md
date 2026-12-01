# Data Cleaning and Validation Report

## Unified MOVER EPIC Research Dataset — Version 1

## 1. Research Objective

This data preparation pipeline establishes a unified analytical dataset for joint research on operating room duration prediction, predictive uncertainty and surgical scheduling optimisation.

The pipeline integrates relevant preprocessing approaches from the original research conducted by Qian and Peter while addressing patient-level data leakage, missing anthropometric measurements, predictor availability and experimental reproducibility.

## 2. Original Data Sources

Five original MOVER EPIC files are retained locally.

| Data source | Role |
|---|---|
| Patient Information | Primary analytical data source |
| Patient History | Clinical feature availability audit |
| Patient Visit | Clinical feature availability audit |
| Patient Procedure Events | Supplementary data quality assessment |
| Patient Post-operative Complications | Excluded from predictive modelling |

The SIS dataset is not included in the unified analytical cohort.

## 3. Cohort Construction

The original Patient Information dataset contains 65,728 records and 23 variables.

The sequential cohort construction process is summarised below.

| Cleaning step | Records removed | Remaining records |
|---|---:|---:|
| Original dataset | 0 | 65,728 |
| Remove exact duplicate records | 1,366 | 64,362 |
| Validate LOG_ID and MRN | 0 | 64,362 |
| Quarantine unresolved duplicate LOG_ID records | 16 | 64,346 |
| Require valid operating room timestamps | 6,491 | 57,855 |
| Apply duration eligibility criteria | 15 | 57,840 |
| Standardise categorical text | 0 | 57,840 |
| Require valid primary procedure | 2 | 57,838 |
| Apply adult age eligibility criteria | 31 | 57,807 |
| **Final master cohort** | **7,921 in total** | **57,807** |

The final master cohort contains 57,807 unique surgical encounters across 38,077 patients.

### 3.1 Duplicate Record Management

A total of 1,366 exact duplicate records were removed after initial text normalisation.

Following exact deduplication, eight unresolved duplicate LOG_ID groups containing 16 records remained.

Conflicts included patient identifiers, primary procedures, operating room timestamps and recorded ages.

All 16 records were conservatively quarantined rather than arbitrarily retaining the first occurrence.

### 3.2 Operating Room Duration

The prediction target is defined as the elapsed time between operating room entry and exit:

OR Duration = OUT_OR_DTTM − IN_OR_DTTM

Duration is expressed in minutes and represents operating room occupancy rather than incision-to-closure surgical duration.

The primary cohort retains durations greater than 10 minutes and less than 1,440 minutes.

A secondary sensitivity cohort applies an upper duration limit of 720 minutes.

These thresholds are study-specific methodological decisions.

### 3.3 Age Eligibility

The study focuses on adult surgical patients aged 18–100 years.

The recorded age range in the final cohort is 18–90 years.

### 3.4 Categorical Standardisation

Categorical text standardisation includes:

- Removal of selected encoding artefacts.
- Replacement of non-breaking spaces.
- Consolidation of consecutive whitespace.
- Removal of leading and trailing whitespace.
- Conversion of empty strings to missing values.

A total of 89 primary procedure records were modified.

The number of unique primary procedure categories in the final cohort decreased from 1,709 to 1,707.

Both category mergers were verified as formatting-related differences rather than clinically distinct procedures.

No additional missing values were introduced.

## 4. Anthropometric Data Processing

### 4.1 Height

Height measurements were converted from feet and inches to centimetres.

Height (cm) = (Feet × 12 + Inches) × 2.54

Both integer and decimal-inch formats are supported.

The accepted height range is 121.92–213.36 cm.

### 4.2 Weight

Original EPIC weight measurements were converted from ounces to kilograms.

Weight (kg) = Weight (oz) / 35.27396195

The accepted weight range is 30–250 kg.

### 4.3 Body Mass Index

BMI was calculated using valid observed height and weight measurements.

BMI = Weight (kg) / Height (m)²

The accepted BMI range is 12–70 kg/m².

### 4.4 Missing and Invalid Measurements

Missing, unparseable or out-of-range anthropometric measurements were represented as missing values rather than resulting in surgical encounter exclusion.

Binary missingness indicators were retained.

These indicators combine original missingness and invalid measurements.

No missing-value imputation was performed during dataset construction.

## 5. Final Missingness Summary

| Variable | Missing records | Percentage |
|---|---:|---:|
| Height | 11,832 | 20.47% |
| Weight | 1,911 | 3.31% |
| BMI | 12,022 | 20.80% |
| ASA Rating | 2,058 | 3.56% |
| Anaesthesia Type | 48 | 0.08% |

Retaining eligible encounters with incomplete anthropometric measurements preserved 12,022 surgical cases relative to the anthropometric complete-case cohort.

Any subsequent median imputation must be fitted exclusively on training data and applied consistently to validation and test data.

Models supporting native missing-value handling may retain missing values.

The frozen datasets must not be overwritten with imputed measurements.

## 6. Descriptive Statistics

| Variable | Mean | Standard deviation | Median | Minimum | Maximum |
|---|---:|---:|---:|---:|---:|
| Age (years) | 54.70 | 17.51 | 57.00 | 18.00 | 90.00 |
| Height (cm) | 168.40 | 10.72 | 167.64 | 121.92 | 210.82 |
| Weight (kg) | 79.05 | 21.85 | 76.10 | 30.05 | 241.10 |
| BMI (kg/m²) | 27.75 | 6.74 | 26.61 | 12.39 | 69.57 |
| OR Duration (minutes) | 200.80 | 139.38 | 164.00 | 11.00 | 1,399.00 |

Statistics for anthropometric variables are calculated using available valid observations.

## 7. Supplementary Data Source Audits

### 7.1 Procedure Events

The EPIC Procedure Events table contains 640,223 records and 90 distinct event types.

All event timestamps were successfully parsed.

A total of 39,364 master-cohort surgical encounters were matched using both LOG_ID and MRN.

Among 511 surgical encounters exceeding 720 minutes, 341 had matching procedure event records.

Explicit Wheels In and Wheels Out events were not identified in the inspected data.

Consequently, independent verification of operating room entry and exit timestamps could not be established using this table.

Procedure Events were retained for supplementary data quality assessment but were not included in the predictive feature set or imposed as a cohort eligibility requirement.

### 7.2 Patient History and Patient Visit

Neither clinical diagnosis table contained an identifiable diagnosis documentation timestamp.

The availability of individual diagnoses at the intended booking-time prediction point could therefore not be established.

Both sources were excluded from the primary predictive feature set to reduce temporal leakage risk.

### 7.3 Post-operative Complications

Post-operative complication information was excluded from predictive modelling because it becomes available after the intended prediction point.

## 8. Final Analytical Cohorts

| Cohort | Surgical encounters | Unique patients |
|---|---:|---:|
| Master cohort | 57,807 | 38,077 |
| Anthropometric complete-case cohort | 45,785 | 30,826 |
| Duration ≤720-minute cohort | 57,296 | 37,911 |

### 8.1 Master Cohort

The master cohort retains eligible surgical encounters regardless of anthropometric missingness and forms the common foundation for predictive and scheduling optimisation experiments.

### 8.2 Anthropometric Complete-case Sensitivity Analysis

This cohort contains encounters with valid height, weight and BMI measurements.

It supports investigation of whether the incremental predictive value of patient characteristics is sensitive to anthropometric completeness and missing-value handling.

The complete-case cohort may differ systematically from the master cohort.

### 8.3 Duration Threshold Sensitivity Analysis

This cohort excludes 511 surgical encounters with observed durations exceeding 720 minutes.

It supports investigation of whether predictive conclusions are sensitive to the upper duration eligibility threshold.

Because this cohort is defined using observed outcomes, it is a retrospective sensitivity analysis rather than a prospectively identifiable scheduling population.

### 8.4 Experimental Comparability

Sensitivity analyses should include evaluation on common held-out encounters where appropriate.

This helps distinguish changes in predictive performance from changes in the composition of the evaluation cohort.

## 9. Patient-Grouped Data Partitioning

A fixed 70%/15%/15% training, validation and test split was constructed at the patient level using MRN.

Random seed: 42.

All surgical encounters belonging to the same patient were assigned to the same partition.

### 9.1 Surgical Encounter Counts

| Cohort | Training | Validation | Test | Total |
|---|---:|---:|---:|---:|
| Master | 40,442 | 8,715 | 8,650 | 57,807 |
| Complete-case | 31,985 | 6,858 | 6,942 | 45,785 |
| Duration ≤720 | 40,114 | 8,627 | 8,555 | 57,296 |

### 9.2 Unique Patient Counts

| Cohort | Training | Validation | Test | Total |
|---|---:|---:|---:|---:|
| Master | 26,654 | 5,711 | 5,712 | 38,077 |
| Complete-case | 21,547 | 4,602 | 4,677 | 30,826 |
| Duration ≤720 | 26,541 | 5,687 | 5,683 | 37,911 |

### 9.3 Master Cohort Encounter Proportions

| Partition | Actual proportion |
|---|---:|
| Training | 69.96% |
| Validation | 15.08% |
| Test | 14.96% |

Both sensitivity cohorts inherit the original master-cohort partition assignments.

No additional random splitting was performed.

## 10. Leakage Prevention and Predictor Availability

The following safeguards are implemented:

- Patient-level separation across all data partitions.
- Exclusion of LOG_ID and MRN from model inputs.
- Exclusion of the target and outcome-derived sensitivity indicators from model inputs.
- Exclusion of weekday and month features derived from patient-shifted dates.
- Exclusion of diagnoses with unverified documentation timing.
- Exclusion of intraoperative and post-operative information from the primary booking-time model.
- Preservation of missing values until model-specific preprocessing.
- Training-only fitting of imputation and other learned preprocessing parameters.
- Reservation of the test partition for final evaluation.

An explicit feature whitelist must be implemented during predictive modelling.

The booking-time availability of candidate patient variables remains subject to verification.

## 11. Final Structural Validation

The final validation script independently reloaded the saved datasets and verified:

| Validation item | Result |
|---|---|
| Dataset SHA256 fingerprints | PASS |
| Master cohort size | PASS |
| Unique surgical identifiers | PASS |
| Patient identifiers | PASS |
| Preservation of cleaned feature values | PASS |
| Sensitivity cohort membership | PASS |
| Fixed partition counts | PASS |
| Patient-level partition separation | PASS |
| Preservation of missing values | PASS |

No patient overlap was detected between training, validation and test partitions in any analytical cohort.

Dataset v1 passed structural validation.

## 12. Reproducibility

The pipeline is implemented through Python scripts numbered 01–12.

Script 04 contains the primary cleaning process, including:

- Section 6A: Duration eligibility.
- Section 6B: Categorical text standardisation.

The dataset finalisation, partitioning and sensitivity cohort scripts generate SHA256 fingerprints and machine-readable manifests.

Frozen datasets must not be overwritten.

Future changes to cohort construction or partition assignments require explicit versioning and renewed validation.

## 13. Limitations

- Duration and anthropometric thresholds are study-specific choices.
- Unresolved duplicate surgical identifiers were conservatively quarantined.
- Independent operating room entry and exit event validation was unavailable from the inspected Procedure Events table.
- Diagnosis documentation timing could not be verified.
- Booking-time availability of several candidate patient variables remains unconfirmed.
- Missingness indicators combine original missingness and invalid measurements.
- Complete-case selection may introduce selection bias.
- Duration-based sensitivity cohort membership is determined retrospectively.
- Structural validation does not establish the absence of every possible form of predictive leakage.

## 14. Data Governance

The MOVER team has granted permission for the raw and processed patient-level datasets to be shared within a private research repository.

Raw data, processed patient-level datasets and partition assignments must remain within authorised research environments.

Repository access must be restricted to authorised researchers. Public redistribution and unauthorised sharing are prohibited.

Patient-level prediction outputs must remain within authorised research environments and are subject to the applicable data-sharing permissions.

All data access and sharing must comply with the applicable MOVER data usage conditions and the permission granted by the MOVER team.

## 15. Final Status

- Dataset version: v1
- Unified cohort construction: Complete
- Categorical standardisation: Complete
- Patient-grouped data partitioning: Complete
- Anthropometric sensitivity cohort: Complete
- Duration threshold sensitivity cohort: Complete
- Structural validation: PASS
- Missing-value imputation: Pending model-specific preprocessing
- Predictor availability verification: Pending final confirmation
- Predictive modelling: Pending
- Scheduling optimisation: Pending