# Phase 26.3 system acceptance

SMOKE TEST — NOT FOR MANUSCRIPT RESULTS

Verdict **PASS**, 13 system checks passed, 0 failed. Total measured 10.730 s.

Command: `python -B Unified_Dataset/scripts/26_validate_prediction_robustness_system.py --run-smoke`

The initial attempt is archived separately. Its four small fits completed before a CSV numeric conversion error in independent verification. The accepted run repeated the same deterministic sample to obtain complete per-stage timing.

All 26 inherited tests passed. The Smoke run produced 10 units, 15 contrasts and 75 intervals. Three P0 tables were constructed and four sampled-cohort LightGBM fits completed. Master P1 was reused.

| Panel | Train cases | Train patients | Validation cases | Validation patients |
| --- | ---: | ---: | ---: | ---: |
| master | 40442 | 26654 | 741 | 500 |
| complete_case | 2380 | 1616 | 585 | 400 |
| duration_720 | 3034 | 1992 | 735 | 499 |

Maximum independent error 1.762e-12, tolerance 1.0e-10. Historical file hashes matched for all 255 paths. Peak memory 464723968 bytes (Windows process peak working set, excludes child processes).

The full Master validation population has 5,711 patients versus 500 in this Smoke run. With unchanged bootstrap settings, Master weight generation therefore processes about 11.4 times as many patient draws. Full-cohort training and wall time were not measured. The batched calculation keeps working arrays bounded by patient count and batch size. Smoke effect sizes are technical checks only.

No held-out performance, scheduling experiment, feature approval change or formal ten-unit run. Phase 26.4 awaits separate approval.
