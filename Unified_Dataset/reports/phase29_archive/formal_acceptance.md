# Validation evidence review

The sealed formal audit recorded 60 of 60 checks passing. The [checklist](acceptance_checklist.csv) retains the original IDs, requirements and verdicts. Its underlying local evidence remains under separate access control. See [validation record](validation_record.json) for the source audit and post-seal digests.

| Check | Archived result |
| --- | --- |
| Matched scheduling panel | 1,200 schedules, 9,600 case assignments and 3,600 room records |
| Historical P1 | 400 reused as a group |
| Verified P0 and P2 schedules | 32 reused as a group, with 16 overlapping P1 records excluded |
| New work at the time of the experiment | 768 solver calls, 768 replays and no failures |
| Matched policy budgets | 600 pairs across three models |
| Paired estimates | 120 model, 60 policy and 60 interaction contrasts across outcomes and scopes |
| Numerical verification | 9,600 list differences, 240 estimates, 2,400,000 bootstrap values, 240 standard errors and 480 interval endpoints checked |
| Asset checks at execution | 1,769 protected files, 25 code dependencies and 11 registered predictions, no unapproved changes |

The independent checks recorded no statistical deviations above the absolute tolerance of 1e-8 minutes. [Schedule arithmetic](scheduling_integrity.json) and [identity checks](mathematical_identity_checks.csv) retain the original diagnostics. The resampling unit was a paired list within each of four equally weighted strata. The simulation used validation cases only. The full formal acceptance, reuse decision and seal records remain local. This archive was assembled from existing evidence without rerunning the experiment.
