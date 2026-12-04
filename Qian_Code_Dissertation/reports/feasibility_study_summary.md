# Feasibility Study Summary


## 1. Database Selection

I am currently using the EPIC structured EMR data as the main database for this dissertation. The reason is practical: EPIC contains the variables that are most useful for preoperative operating room duration prediction, including operating room timestamps, procedure name, anaesthesia type, ASA rating, patient class, sex, height, weight and patient-level information.

I also reviewed the SIS files. SIS seems more useful for intraoperative workflow or physiological signal analysis, because it contains more event-level and intraoperative records. For my current research focus, however, EPIC is a better fit. The dissertation is now focused on patient-level feature enrichment for operating room duration prediction, rather than building a full operating room scheduling optimisation system.

At this stage, I do not think I need to change database. EPIC gives enough usable cases, a definable target variable and several groups of predictors that can be linked and tested.

## 2. Target Variable Construction

The target variable is operating room duration in minutes. It was calculated as:

`OUT_OR_DTTM - IN_OR_DTTM`

The initial EPIC patient information table contained 65,728 records. Among these, 59,078 had available OR duration values. Records without valid duration could not be used for modelling. I also removed non-positive duration values and extreme duration values during the feasibility stage.

The preliminary cleaning rule kept cases between 10 and 720 minutes. This was used to remove very short cases that are likely to be timestamp errors and very long cases that may either be rare extremes or data quality problems. After cleaning and basic plausibility checks, the modelling dataset still contained more than 44,000 usable surgical cases, which is enough for the current dissertation plan.

## 3. Feature Availability

The EPIC patient information table provided several useful feature groups.

The main procedure and administrative variables were:

- primary procedure name;
- primary anaesthesia type;
- patient class;
- ASA rating;
- sex.

Some patient-level variables needed conversion before use. Height was stored as feet and inches, for example `5' 6`, so it was converted into inches and metres. Weight appeared to be stored in ounces, so it was converted into kilograms. BMI was then calculated from the converted height and weight.

Age needed more caution. The `BIRTH_DATE` field did not look like a normal date of birth. It appeared to contain a de-identified age representation. For this reason, I reconstructed age from the encoded value rather than treating it as a normal birth-date calculation. This will need to be explained clearly in the methodology.

## 4. Clinical Feature Enrichment

The EPIC history and visit diagnosis tables could be linked to the modelling dataset.

`epic_patient_history.csv` was linked by MRN. From this table, I created:

- history record count;
- unique history diagnosis count;
- disease-specific history flags.

The disease flags included cancer, hypertension, kidney disease, cardiac disease, diabetes, respiratory disease, liver disease and obesity.

`epic_patient_visit.csv` was linked by `LOG_ID`. This table was used to create visit-level diagnosis counts and visit-level disease flags. These features are useful because they are closer to the current surgical encounter than general patient history.

I did not use postoperative complications as predictors because they happen after the operation. I also did not use procedure event variables as primary predictors because many of them occur during or after surgery. Including these variables would create a data leakage risk for a scheduling-related prediction task.

## 5. Same-Sample Modelling Results

The first modelling stage used a progressive feature-enrichment design. The aim was not only to compare models, but to check whether richer patient-level and clinical features add value beyond a procedure-level baseline.

The same-sample comparison used one fixed train-test split for all models:

- training set: 35,621 cases;
- test set: 8,906 cases.

The model results were:

| Model | Feature set | MAE | RMSE | R² |
|---|---|---:|---:|---:|
| Baseline A | Procedure average only | 60.41 | 86.93 | 0.525 |
| Model B | Procedure + administrative variables | 60.10 | 85.68 | 0.538 |
| Model C | Model B + basic patient-level variables | 59.96 | 85.50 | 0.540 |
| Model D | Model C + history count features | 59.94 | 85.49 | 0.540 |
| Model E | Model D + history disease flags | 59.99 | 85.45 | 0.541 |
| Model F | Model E + visit-level diagnosis features | 59.97 | 85.41 | 0.541 |

The procedure-average baseline was already strong, with an MAE of about 60 minutes and an R² of about 0.52. The enriched Ridge models gave small but consistent improvements. The largest changes were seen in RMSE and R² rather than MAE. Model D had the lowest MAE, while Model F had the best RMSE and R².

## 6. Current Interpretation

The results suggest that the project is feasible. EPIC provides enough data, the target variable can be constructed, and the modelling pipeline runs successfully.

The improvement from patient-level and clinical features is not dramatic. This is important. Procedure type remains the strongest predictor of OR duration, which makes sense because different operations have very different expected durations. However, adding administrative, patient-level, history and visit-level features does give a small improvement over the procedure-average baseline.

For the dissertation, I should avoid claiming that patient-level enrichment strongly outperforms procedure-level prediction. A more careful interpretation is that patient-level and clinical features provide incremental value and may improve the interpretability of OR duration prediction for scheduling decision support.

## 7. Next Steps

The same-sample model comparison has now been completed. The next coding stage should focus less on adding more basic feature groups and more on interpretation.

The next steps are:

1. Create feature importance analysis to see which variables contribute most to prediction.
2. Produce variable relationship plots, such as OR duration by ASA rating, anaesthesia type, patient class and common procedure groups.
3. Test at least one non-linear model, such as Random Forest or Gradient Boosting, to compare with the Ridge benchmark.
4. Check whether the same variables appear important across different models.
5. Start writing the methodology chapter using the current data cleaning, feature engineering and model comparison workflow.
6. Draft the results chapter after feature importance and variable relationship analysis are complete.