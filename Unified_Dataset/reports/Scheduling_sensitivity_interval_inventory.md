# Interval inventory

All pointwise intervals excluding zero are listed below. The denominator excludes baseline self-comparisons, which are fixed at zero. Baseline estimates in the two phases refer to the same archived schedules. Confidence intervals are exploratory and unadjusted. Units are minutes.

| Phase | Source | Effect | Contrasts | Exclude zero |
|---|---|---|---:|---:|
| 24 | archived_primary | policy | 288 | 67 |
| 24 | archived_primary | sensitivity | 252 | 35 |
| 24 | archived_primary | workload | 96 | 12 |
| 24 | direct_cohort | policy | 96 | 5 |
| 24 | direct_cohort | sensitivity | 84 | 0 |
| 24 | direct_cohort | workload | 32 | 6 |
| 25 | archived_480_threshold | absolute_case_specific | 18 | 1 |
| 25 | archived_480_threshold | absolute_fixed | 18 | 1 |
| 25 | archived_480_threshold | policy | 27 | 0 |
| 25 | archived_480_threshold | sensitivity | 18 | 0 |
| 25 | archived_primary | absolute_case_specific | 144 | 57 |
| 25 | archived_primary | absolute_fixed | 144 | 87 |
| 25 | archived_primary | policy | 180 | 32 |
| 25 | archived_primary | sensitivity | 144 | 27 |
| 25 | archived_primary | workload | 60 | 6 |
| 25 | direct_480_threshold_cohort | absolute_case_specific | 6 | 0 |
| 25 | direct_480_threshold_cohort | absolute_fixed | 6 | 1 |
| 25 | direct_480_threshold_cohort | policy | 9 | 0 |
| 25 | direct_480_threshold_cohort | sensitivity | 6 | 0 |
| 25 | direct_cohort | absolute_case_specific | 48 | 6 |
| 25 | direct_cohort | absolute_fixed | 48 | 4 |
| 25 | direct_cohort | policy | 60 | 8 |
| 25 | direct_cohort | sensitivity | 48 | 9 |
| 25 | direct_cohort | workload | 20 | 3 |

## All main and supplementary intervals excluding zero

| Phase | Source | Configuration | Cohort | Original scope | Effect | Metric | Lists | Mean [95% CI] |
|---|---|---|---|---|---|---|---:|---|
| 24 | archived_primary | turnover_0 | independent | ordinary | policy | total_start_delay | 50 | +31.017 [+1.194, +64.606] |
| 24 | archived_primary | turnover_0 | independent | ordinary | policy | mean_actual_start | 50 | +7.595 [+2.772, +12.745] |
| 24 | archived_primary | turnover_0 | equal_cohort_average | ordinary | policy | mean_actual_start | 100 | +4.110 [+0.754, +7.619] |
| 24 | archived_primary | turnover_10 | reference | ordinary | policy | total_start_delay | 50 | +36.215 [+4.875, +71.037] |
| 24 | archived_primary | turnover_10 | reference | overloaded | policy | total_start_delay | 50 | +38.056 [+0.615, +81.616] |
| 24 | archived_primary | turnover_10 | reference | equal_scenario_average | policy | total_start_delay | 100 | +37.136 [+12.011, +64.662] |
| 24 | archived_primary | turnover_10 | equal_cohort_average | ordinary | policy | total_start_delay | 100 | +27.300 [+6.216, +50.271] |
| 24 | archived_primary | turnover_10 | equal_cohort_average | equal_scenario_average | policy | total_start_delay | 200 | +21.098 [+1.126, +41.471] |
| 24 | archived_primary | turnover_10 | reference | overloaded | sensitivity | total_start_delay | 50 | +46.170 [+12.850, +84.234] |
| 24 | archived_primary | turnover_10 | reference | equal_scenario_average | sensitivity | total_start_delay | 100 | +38.666 [+14.580, +66.012] |
| 24 | archived_primary | turnover_10 | equal_cohort_average | overloaded | sensitivity | total_start_delay | 100 | +28.496 [+3.125, +56.781] |
| 24 | archived_primary | turnover_10 | equal_cohort_average | equal_scenario_average | sensitivity | total_start_delay | 200 | +20.909 [+2.857, +40.137] |
| 24 | archived_primary | turnover_10 | reference | ordinary | policy | mean_actual_start | 50 | +5.750 [+0.403, +11.614] |
| 24 | archived_primary | turnover_10 | reference | equal_scenario_average | policy | mean_actual_start | 100 | +4.779 [+1.085, +8.745] |
| 24 | archived_primary | turnover_10 | independent | ordinary | policy | mean_actual_start | 50 | +6.703 [+2.129, +11.527] |
| 24 | archived_primary | turnover_10 | equal_cohort_average | ordinary | policy | mean_actual_start | 100 | +6.227 [+2.650, +10.032] |
| 24 | archived_primary | turnover_10 | equal_cohort_average | equal_scenario_average | policy | mean_actual_start | 200 | +3.974 [+0.981, +7.014] |
| 24 | archived_primary | turnover_10 | reference | equal_scenario_average | sensitivity | mean_actual_start | 100 | +4.379 [+0.374, +8.651] |
| 24 | archived_primary | turnover_10 | equal_cohort_average | equal_scenario_average | sensitivity | mean_actual_start | 200 | +3.382 [+0.569, +6.303] |
| 24 | archived_primary | turnover_30 | independent | ordinary | policy | total_actual_overtime | 50 | +19.200 [+0.074, +39.119] |
| 24 | archived_primary | turnover_30 | equal_cohort_average | ordinary | policy | total_actual_overtime | 100 | +16.146 [+2.668, +30.270] |
| 24 | archived_primary | turnover_30 | reference | overloaded | policy | total_start_delay | 50 | +41.514 [+1.525, +88.129] |
| 24 | archived_primary | turnover_30 | reference | overloaded | sensitivity | total_start_delay | 50 | +49.629 [+12.650, +92.958] |
| 24 | archived_primary | turnover_30 | independent | overloaded | sensitivity | total_start_delay | 50 | +28.614 [+1.208, +66.131] |
| 24 | archived_primary | turnover_30 | equal_cohort_average | overloaded | sensitivity | total_start_delay | 100 | +39.121 [+14.907, +67.434] |
| 24 | archived_primary | balance_0 | reference | ordinary | policy | total_start_delay | 50 | +36.347 [+5.190, +69.718] |
| 24 | archived_primary | balance_0 | reference | equal_scenario_average | policy | total_start_delay | 100 | +36.334 [+10.355, +64.900] |
| 24 | archived_primary | balance_0 | equal_cohort_average | ordinary | policy | total_start_delay | 100 | +25.711 [+2.759, +48.018] |
| 24 | archived_primary | balance_0 | reference | overloaded | sensitivity | total_start_delay | 50 | +44.435 [+5.411, +92.173] |
| 24 | archived_primary | balance_0 | reference | equal_scenario_average | sensitivity | total_start_delay | 100 | +37.864 [+10.221, +68.498] |
| 24 | archived_primary | balance_0 | reference | equal_scenario_average | policy | mean_actual_start | 100 | +5.195 [+1.178, +9.357] |
| 24 | archived_primary | balance_0 | equal_cohort_average | ordinary | policy | mean_actual_start | 100 | +5.015 [+1.184, +8.908] |
| 24 | archived_primary | balance_0 | reference | overloaded | sensitivity | mean_actual_start | 50 | +6.181 [+0.435, +12.695] |
| 24 | archived_primary | balance_0 | reference | equal_scenario_average | sensitivity | mean_actual_start | 100 | +4.796 [+0.459, +9.464] |
| 24 | archived_primary | balance_0 | independent | overloaded | policy | actual_makespan | 50 | +37.895 [+11.101, +64.832] |
| 24 | archived_primary | balance_0 | independent | equal_scenario_average | policy | actual_makespan | 100 | +19.443 [+1.641, +36.683] |
| 24 | archived_primary | balance_0.25 | reference | ordinary | policy | total_start_delay | 50 | +30.480 [+2.508, +60.407] |
| 24 | archived_primary | balance_0.25 | reference | overloaded | policy | total_start_delay | 50 | +53.100 [+9.804, +104.055] |
| 24 | archived_primary | balance_0.25 | reference | equal_scenario_average | policy | total_start_delay | 100 | +41.790 [+15.650, +70.795] |
| 24 | archived_primary | balance_0.25 | independent | ordinary | policy | total_start_delay | 50 | +30.835 [+0.218, +65.777] |
| 24 | archived_primary | balance_0.25 | equal_cohort_average | ordinary | policy | total_start_delay | 100 | +30.658 [+9.616, +53.810] |
| 24 | archived_primary | balance_0.25 | equal_cohort_average | equal_scenario_average | policy | total_start_delay | 200 | +28.867 [+8.882, +49.986] |
| 24 | archived_primary | balance_0.25 | reference | overloaded | sensitivity | total_start_delay | 50 | +61.214 [+20.226, +108.905] |
| 24 | archived_primary | balance_0.25 | reference | equal_scenario_average | sensitivity | total_start_delay | 100 | +43.320 [+18.572, +70.870] |
| 24 | archived_primary | balance_0.25 | equal_cohort_average | ordinary | sensitivity | total_start_delay | 100 | +16.680 [+1.476, +34.659] |
| 24 | archived_primary | balance_0.25 | equal_cohort_average | overloaded | sensitivity | total_start_delay | 100 | +40.677 [+14.531, +70.596] |
| 24 | archived_primary | balance_0.25 | equal_cohort_average | equal_scenario_average | sensitivity | total_start_delay | 200 | +28.678 [+13.091, +45.699] |
| 24 | archived_primary | balance_0.25 | reference | ordinary | policy | mean_actual_start | 50 | +5.527 [+0.108, +11.063] |
| 24 | archived_primary | balance_0.25 | reference | overloaded | policy | mean_actual_start | 50 | +7.096 [+1.587, +13.450] |
| 24 | archived_primary | balance_0.25 | reference | equal_scenario_average | policy | mean_actual_start | 100 | +6.312 [+2.397, +10.484] |
| 24 | archived_primary | balance_0.25 | independent | ordinary | policy | mean_actual_start | 50 | +6.395 [+1.163, +11.876] |
| 24 | archived_primary | balance_0.25 | equal_cohort_average | ordinary | policy | mean_actual_start | 100 | +5.961 [+2.138, +9.873] |
| 24 | archived_primary | balance_0.25 | equal_cohort_average | equal_scenario_average | policy | mean_actual_start | 200 | +4.382 [+1.436, +7.450] |
| 24 | archived_primary | balance_0.25 | reference | overloaded | sensitivity | mean_actual_start | 50 | +8.034 [+2.742, +14.199] |
| 24 | archived_primary | balance_0.25 | reference | equal_scenario_average | sensitivity | mean_actual_start | 100 | +5.912 [+2.316, +9.805] |
| 24 | archived_primary | balance_0.25 | equal_cohort_average | ordinary | sensitivity | mean_actual_start | 100 | +2.784 [+0.052, +5.796] |
| 24 | archived_primary | balance_0.25 | equal_cohort_average | overloaded | sensitivity | mean_actual_start | 100 | +4.797 [+1.243, +8.694] |
| 24 | archived_primary | balance_0.25 | equal_cohort_average | equal_scenario_average | sensitivity | mean_actual_start | 200 | +3.791 [+1.522, +6.186] |
| 24 | archived_primary | balance_0.5 | reference | equal_scenario_average | policy | total_start_delay | 100 | +29.897 [+5.497, +57.393] |
| 24 | archived_primary | balance_0.5 | independent | ordinary | policy | total_start_delay | 50 | +45.881 [+12.716, +83.755] |
| 24 | archived_primary | balance_0.5 | equal_cohort_average | ordinary | policy | total_start_delay | 100 | +34.646 [+11.525, +59.197] |
| 24 | archived_primary | balance_0.5 | equal_cohort_average | equal_scenario_average | policy | total_start_delay | 200 | +24.219 [+4.896, +43.787] |
| 24 | archived_primary | balance_0.5 | reference | overloaded | sensitivity | total_start_delay | 50 | +44.497 [+5.872, +91.111] |
| 24 | archived_primary | balance_0.5 | reference | equal_scenario_average | sensitivity | total_start_delay | 100 | +31.427 [+7.731, +58.642] |
| 24 | archived_primary | balance_0.5 | equal_cohort_average | ordinary | sensitivity | total_start_delay | 100 | +20.668 [+1.867, +40.904] |
| 24 | archived_primary | balance_0.5 | equal_cohort_average | overloaded | sensitivity | total_start_delay | 100 | +27.391 [+3.979, +54.082] |
| 24 | archived_primary | balance_0.5 | equal_cohort_average | equal_scenario_average | sensitivity | total_start_delay | 200 | +24.030 [+9.031, +40.739] |
| 24 | archived_primary | balance_0.5 | reference | ordinary | policy | mean_actual_start | 50 | +5.231 [+0.298, +10.509] |
| 24 | archived_primary | balance_0.5 | reference | overloaded | policy | mean_actual_start | 50 | +5.636 [+0.533, +11.571] |
| 24 | archived_primary | balance_0.5 | reference | equal_scenario_average | policy | mean_actual_start | 100 | +5.433 [+1.833, +9.411] |
| 24 | archived_primary | balance_0.5 | independent | ordinary | policy | mean_actual_start | 50 | +8.399 [+3.146, +13.947] |
| 24 | archived_primary | balance_0.5 | equal_cohort_average | ordinary | policy | mean_actual_start | 100 | +6.815 [+3.132, +10.588] |
| 24 | archived_primary | balance_0.5 | equal_cohort_average | equal_scenario_average | policy | mean_actual_start | 200 | +3.952 [+1.110, +6.867] |
| 24 | archived_primary | balance_0.5 | reference | overloaded | sensitivity | mean_actual_start | 50 | +6.574 [+1.364, +12.856] |
| 24 | archived_primary | balance_0.5 | reference | equal_scenario_average | sensitivity | mean_actual_start | 100 | +5.034 [+1.333, +9.193] |
| 24 | archived_primary | balance_0.5 | equal_cohort_average | ordinary | sensitivity | mean_actual_start | 100 | +3.638 [+0.445, +6.963] |
| 24 | archived_primary | balance_0.5 | equal_cohort_average | equal_scenario_average | sensitivity | mean_actual_start | 200 | +3.360 [+0.901, +5.929] |
| 24 | archived_primary | allocation_fixed | reference | equal_scenario_average | policy | total_actual_overtime | 100 | +6.942 [+0.499, +13.617] |
| 24 | archived_primary | allocation_fixed | independent | ordinary | policy | total_actual_overtime | 50 | +11.392 [+4.266, +18.319] |
| 24 | archived_primary | allocation_fixed | independent | overloaded | policy | total_actual_overtime | 50 | +10.099 [+1.822, +18.774] |
| 24 | archived_primary | allocation_fixed | independent | equal_scenario_average | policy | total_actual_overtime | 100 | +10.746 [+5.265, +16.167] |
| 24 | archived_primary | allocation_fixed | equal_cohort_average | ordinary | policy | total_actual_overtime | 100 | +8.940 [+3.679, +14.381] |
| 24 | archived_primary | allocation_fixed | equal_cohort_average | overloaded | policy | total_actual_overtime | 100 | +8.747 [+2.403, +15.381] |
| 24 | archived_primary | allocation_fixed | equal_cohort_average | equal_scenario_average | policy | total_actual_overtime | 200 | +8.844 [+4.678, +13.057] |
| 24 | archived_primary | allocation_fixed | reference | ordinary | policy | total_start_delay | 50 | +9.631 [+0.749, +21.379] |
| 24 | archived_primary | allocation_fixed | reference | overloaded | policy | total_start_delay | 50 | +19.572 [+3.723, +36.722] |
| 24 | archived_primary | allocation_fixed | reference | equal_scenario_average | policy | total_start_delay | 100 | +14.601 [+5.243, +24.739] |
| 24 | archived_primary | allocation_fixed | independent | overloaded | policy | total_start_delay | 50 | +12.923 [+5.513, +21.193] |
| 24 | archived_primary | allocation_fixed | independent | equal_scenario_average | policy | total_start_delay | 100 | +8.314 [+4.088, +12.933] |
| 24 | archived_primary | allocation_fixed | equal_cohort_average | ordinary | policy | total_start_delay | 100 | +6.668 [+1.668, +12.851] |
| 24 | archived_primary | allocation_fixed | equal_cohort_average | overloaded | policy | total_start_delay | 100 | +16.248 [+7.484, +25.767] |
| 24 | archived_primary | allocation_fixed | equal_cohort_average | equal_scenario_average | policy | total_start_delay | 200 | +11.458 [+6.259, +17.057] |
| 24 | archived_primary | allocation_fixed | reference | overloaded | sensitivity | total_start_delay | 50 | +27.686 [+4.023, +53.855] |
| 24 | archived_primary | allocation_fixed | equal_cohort_average | overloaded | sensitivity | total_start_delay | 100 | +29.848 [+8.915, +52.642] |
| 24 | archived_primary | allocation_fixed | reference | equal_scenario_average | policy | mean_actual_start | 100 | +1.361 [+0.116, +2.687] |
| 24 | archived_primary | allocation_fixed | independent | ordinary | policy | mean_actual_start | 50 | +2.785 [+1.186, +4.331] |
| 24 | archived_primary | allocation_fixed | independent | overloaded | policy | mean_actual_start | 50 | +1.818 [+0.264, +3.430] |
| 24 | archived_primary | allocation_fixed | independent | equal_scenario_average | policy | mean_actual_start | 100 | +2.302 [+1.195, +3.428] |
| 24 | archived_primary | allocation_fixed | equal_cohort_average | ordinary | policy | mean_actual_start | 100 | +2.086 [+0.955, +3.224] |
| 24 | archived_primary | allocation_fixed | equal_cohort_average | overloaded | policy | mean_actual_start | 100 | +1.576 [+0.340, +2.862] |
| 24 | archived_primary | allocation_fixed | equal_cohort_average | equal_scenario_average | policy | mean_actual_start | 200 | +1.831 [+0.999, +2.690] |
| 24 | archived_primary | allocation_fixed | equal_cohort_average | overloaded | sensitivity | mean_actual_start | 100 | +3.570 [+0.133, +6.999] |
| 24 | archived_primary | baseline | independent | overloaded_minus_ordinary | workload | mean_actual_start | 100 | -7.668 [-15.198, -0.416] |
| 24 | archived_primary | baseline | equal_cohort_average | overloaded_minus_ordinary | workload | mean_actual_start | 200 | -5.171 [-10.094, -0.268] |
| 24 | archived_primary | turnover_0 | independent | overloaded_minus_ordinary | workload | total_start_delay | 100 | -47.278 [-93.049, -5.284] |
| 24 | archived_primary | turnover_0 | independent | overloaded_minus_ordinary | workload | mean_actual_start | 100 | -12.291 [-20.022, -5.037] |
| 24 | archived_primary | turnover_0 | equal_cohort_average | overloaded_minus_ordinary | workload | mean_actual_start | 200 | -5.856 [-10.998, -0.880] |
| 24 | archived_primary | turnover_30 | independent | overloaded_minus_ordinary | workload | total_actual_overtime | 100 | -35.462 [-64.032, -7.448] |
| 24 | archived_primary | turnover_30 | equal_cohort_average | overloaded_minus_ordinary | workload | total_actual_overtime | 200 | -22.106 [-42.803, -1.472] |
| 24 | archived_primary | turnover_30 | reference | overloaded_minus_ordinary | workload | total_start_delay | 100 | +51.551 [+4.053, +103.987] |
| 24 | archived_primary | balance_0 | independent | overloaded_minus_ordinary | workload | actual_makespan | 100 | +36.903 [+1.375, +72.237] |
| 24 | archived_primary | balance_0.5 | independent | overloaded_minus_ordinary | workload | total_start_delay | 100 | -54.682 [-112.088, -1.019] |
| 24 | archived_primary | balance_0.5 | independent | overloaded_minus_ordinary | workload | mean_actual_start | 100 | -11.858 [-20.364, -3.373] |
| 24 | archived_primary | allocation_fixed | independent | overloaded_minus_ordinary | workload | total_start_delay | 100 | +9.218 [+0.605, +18.326] |
| 25 | archived_primary | capacity_420 | reference | ordinary | absolute_fixed | total_actual_overtime | 50 | +167.279 [+148.154, +186.441] |
| 25 | archived_primary | capacity_420 | reference | overloaded | absolute_fixed | total_actual_overtime | 50 | +173.736 [+159.499, +187.721] |
| 25 | archived_primary | capacity_420 | reference | equal_scenario_average | absolute_fixed | total_actual_overtime | 100 | +170.507 [+158.429, +182.207] |
| 25 | archived_primary | capacity_420 | independent | ordinary | absolute_fixed | total_actual_overtime | 50 | +171.894 [+153.507, +188.914] |
| 25 | archived_primary | capacity_420 | independent | overloaded | absolute_fixed | total_actual_overtime | 50 | +182.426 [+163.316, +202.348] |
| 25 | archived_primary | capacity_420 | independent | equal_scenario_average | absolute_fixed | total_actual_overtime | 100 | +177.160 [+164.064, +190.111] |
| 25 | archived_primary | capacity_420 | equal_cohort_average | ordinary | absolute_fixed | total_actual_overtime | 100 | +169.587 [+156.672, +182.468] |
| 25 | archived_primary | capacity_420 | equal_cohort_average | overloaded | absolute_fixed | total_actual_overtime | 100 | +178.081 [+166.125, +190.305] |
| 25 | archived_primary | capacity_420 | equal_cohort_average | equal_scenario_average | absolute_fixed | total_actual_overtime | 200 | +173.834 [+165.112, +182.782] |
| 25 | archived_primary | capacity_420 | reference | ordinary | absolute_case_specific | total_actual_overtime | 50 | +159.871 [+141.341, +178.356] |
| 25 | archived_primary | capacity_420 | reference | overloaded | absolute_case_specific | total_actual_overtime | 50 | +182.132 [+171.551, +193.089] |
| 25 | archived_primary | capacity_420 | reference | equal_scenario_average | absolute_case_specific | total_actual_overtime | 100 | +171.002 [+160.221, +181.561] |
| 25 | archived_primary | capacity_420 | independent | ordinary | absolute_case_specific | total_actual_overtime | 50 | +183.453 [+168.030, +201.251] |
| 25 | archived_primary | capacity_420 | independent | overloaded | absolute_case_specific | total_actual_overtime | 50 | +176.353 [+166.257, +186.611] |
| 25 | archived_primary | capacity_420 | independent | equal_scenario_average | absolute_case_specific | total_actual_overtime | 100 | +179.903 [+170.567, +189.889] |
| 25 | archived_primary | capacity_420 | equal_cohort_average | ordinary | absolute_case_specific | total_actual_overtime | 100 | +171.662 [+159.553, +184.471] |
| 25 | archived_primary | capacity_420 | equal_cohort_average | overloaded | absolute_case_specific | total_actual_overtime | 100 | +179.243 [+171.979, +186.658] |
| 25 | archived_primary | capacity_420 | equal_cohort_average | equal_scenario_average | absolute_case_specific | total_actual_overtime | 200 | +175.452 [+168.169, +182.692] |
| 25 | archived_primary | capacity_420 | reference | overloaded | policy | total_start_delay | 50 | +48.718 [+10.915, +94.914] |
| 25 | archived_primary | capacity_420 | reference | equal_scenario_average | policy | total_start_delay | 100 | +36.406 [+8.762, +66.509] |
| 25 | archived_primary | capacity_420 | independent | ordinary | policy | total_start_delay | 50 | +32.977 [+6.702, +63.856] |
| 25 | archived_primary | capacity_420 | equal_cohort_average | ordinary | policy | total_start_delay | 100 | +28.535 [+4.738, +53.102] |
| 25 | archived_primary | capacity_420 | equal_cohort_average | equal_scenario_average | policy | total_start_delay | 200 | +22.246 [+4.073, +41.427] |
| 25 | archived_primary | capacity_420 | reference | overloaded | sensitivity | total_start_delay | 50 | +56.832 [+19.797, +101.432] |
| 25 | archived_primary | capacity_420 | reference | equal_scenario_average | sensitivity | total_start_delay | 100 | +37.936 [+6.554, +71.900] |
| 25 | archived_primary | capacity_420 | equal_cohort_average | overloaded | sensitivity | total_start_delay | 100 | +29.558 [+5.553, +56.206] |
| 25 | archived_primary | capacity_420 | equal_cohort_average | equal_scenario_average | sensitivity | total_start_delay | 200 | +22.057 [+3.152, +42.261] |
| 25 | archived_primary | capacity_420 | reference | overloaded | absolute_fixed | total_start_delay | 50 | +38.880 [+10.692, +77.918] |
| 25 | archived_primary | capacity_420 | equal_cohort_average | overloaded | absolute_fixed | total_start_delay | 100 | +19.673 [+2.057, +40.608] |
| 25 | archived_primary | capacity_420 | independent | ordinary | absolute_case_specific | total_start_delay | 50 | -18.839 [-37.680, -4.257] |
| 25 | archived_primary | capacity_420 | equal_cohort_average | ordinary | absolute_case_specific | total_start_delay | 100 | -15.261 [-30.772, -0.979] |
| 25 | archived_primary | capacity_420 | equal_cohort_average | equal_scenario_average | absolute_case_specific | total_start_delay | 200 | -12.573 [-23.993, -2.316] |
| 25 | archived_primary | capacity_420 | reference | overloaded | policy | mean_actual_start | 50 | +6.096 [+1.122, +11.848] |
| 25 | archived_primary | capacity_420 | independent | ordinary | policy | mean_actual_start | 50 | +7.859 [+3.252, +12.850] |
| 25 | archived_primary | capacity_420 | equal_cohort_average | ordinary | policy | mean_actual_start | 100 | +4.867 [+0.932, +8.861] |
| 25 | archived_primary | capacity_420 | reference | overloaded | sensitivity | mean_actual_start | 50 | +7.034 [+1.205, +13.414] |
| 25 | archived_primary | capacity_420 | reference | overloaded | absolute_fixed | mean_actual_start | 50 | +4.770 [+0.764, +9.888] |
| 25 | archived_primary | capacity_420 | independent | ordinary | absolute_case_specific | mean_actual_start | 50 | -3.461 [-7.239, -0.101] |
| 25 | archived_primary | capacity_540 | reference | ordinary | absolute_fixed | total_actual_overtime | 50 | -143.478 [-163.649, -123.750] |
| 25 | archived_primary | capacity_540 | reference | overloaded | absolute_fixed | total_actual_overtime | 50 | -183.059 [-199.003, -168.168] |
| 25 | archived_primary | capacity_540 | reference | equal_scenario_average | absolute_fixed | total_actual_overtime | 100 | -163.269 [-175.968, -150.714] |
| 25 | archived_primary | capacity_540 | independent | ordinary | absolute_fixed | total_actual_overtime | 50 | -120.747 [-142.756, -97.271] |
| 25 | archived_primary | capacity_540 | independent | overloaded | absolute_fixed | total_actual_overtime | 50 | -176.036 [-191.412, -158.626] |
| 25 | archived_primary | capacity_540 | independent | equal_scenario_average | absolute_fixed | total_actual_overtime | 100 | -148.391 [-162.021, -133.926] |
| 25 | archived_primary | capacity_540 | equal_cohort_average | ordinary | absolute_fixed | total_actual_overtime | 100 | -132.113 [-147.188, -116.726] |
| 25 | archived_primary | capacity_540 | equal_cohort_average | overloaded | absolute_fixed | total_actual_overtime | 100 | -179.547 [-190.676, -168.288] |
| 25 | archived_primary | capacity_540 | equal_cohort_average | equal_scenario_average | absolute_fixed | total_actual_overtime | 200 | -155.830 [-165.244, -146.431] |
| 25 | archived_primary | capacity_540 | reference | ordinary | absolute_case_specific | total_actual_overtime | 50 | -142.315 [-164.071, -122.481] |
| 25 | archived_primary | capacity_540 | reference | overloaded | absolute_case_specific | total_actual_overtime | 50 | -169.078 [-181.699, -156.620] |
| 25 | archived_primary | capacity_540 | reference | equal_scenario_average | absolute_case_specific | total_actual_overtime | 100 | -155.696 [-168.226, -143.999] |
| 25 | archived_primary | capacity_540 | independent | ordinary | absolute_case_specific | total_actual_overtime | 50 | -116.575 [-132.862, -99.643] |
| 25 | archived_primary | capacity_540 | independent | overloaded | absolute_case_specific | total_actual_overtime | 50 | -171.006 [-181.156, -159.691] |
| 25 | archived_primary | capacity_540 | independent | equal_scenario_average | absolute_case_specific | total_actual_overtime | 100 | -143.790 [-153.391, -133.708] |
| 25 | archived_primary | capacity_540 | equal_cohort_average | ordinary | absolute_case_specific | total_actual_overtime | 100 | -129.445 [-142.810, -116.297] |
| 25 | archived_primary | capacity_540 | equal_cohort_average | overloaded | absolute_case_specific | total_actual_overtime | 100 | -170.042 [-178.114, -161.629] |
| 25 | archived_primary | capacity_540 | equal_cohort_average | equal_scenario_average | absolute_case_specific | total_actual_overtime | 200 | -149.743 [-157.569, -141.873] |
| 25 | archived_primary | capacity_540 | reference | overloaded | policy | total_start_delay | 50 | +53.024 [+12.916, +101.427] |
| 25 | archived_primary | capacity_540 | reference | equal_scenario_average | policy | total_start_delay | 100 | +40.469 [+14.887, +69.190] |
| 25 | archived_primary | capacity_540 | equal_cohort_average | ordinary | policy | total_start_delay | 100 | +21.604 [+2.920, +41.941] |
| 25 | archived_primary | capacity_540 | equal_cohort_average | equal_scenario_average | policy | total_start_delay | 200 | +18.867 [+0.222, +38.479] |
| 25 | archived_primary | capacity_540 | reference | overloaded | sensitivity | total_start_delay | 50 | +61.138 [+22.932, +106.913] |
| 25 | archived_primary | capacity_540 | reference | equal_scenario_average | sensitivity | total_start_delay | 100 | +42.000 [+18.065, +69.426] |
| 25 | archived_primary | capacity_540 | equal_cohort_average | overloaded | sensitivity | total_start_delay | 100 | +29.729 [+3.606, +58.762] |
| 25 | archived_primary | capacity_540 | equal_cohort_average | equal_scenario_average | sensitivity | total_start_delay | 200 | +18.678 [+2.018, +36.560] |
| 25 | archived_primary | capacity_540 | reference | overloaded | absolute_fixed | total_start_delay | 50 | +50.350 [+15.123, +93.538] |
| 25 | archived_primary | capacity_540 | reference | equal_scenario_average | absolute_fixed | total_start_delay | 100 | +31.722 [+11.254, +55.945] |
| 25 | archived_primary | capacity_540 | equal_cohort_average | overloaded | absolute_fixed | total_start_delay | 100 | +31.632 [+8.313, +58.810] |
| 25 | archived_primary | capacity_540 | equal_cohort_average | equal_scenario_average | absolute_fixed | total_start_delay | 200 | +15.164 [+0.418, +30.962] |
| 25 | archived_primary | capacity_540 | reference | overloaded | absolute_case_specific | total_start_delay | 50 | -10.789 [-25.952, -0.039] |
| 25 | archived_primary | capacity_540 | reference | overloaded | policy | mean_actual_start | 50 | +6.678 [+1.344, +12.775] |
| 25 | archived_primary | capacity_540 | reference | equal_scenario_average | policy | mean_actual_start | 100 | +6.094 [+2.173, +10.302] |
| 25 | archived_primary | capacity_540 | independent | ordinary | policy | mean_actual_start | 50 | +5.505 [+2.155, +9.111] |
| 25 | archived_primary | capacity_540 | equal_cohort_average | ordinary | policy | mean_actual_start | 100 | +5.508 [+2.223, +8.971] |
| 25 | archived_primary | capacity_540 | equal_cohort_average | equal_scenario_average | policy | mean_actual_start | 200 | +3.323 [+0.588, +6.237] |
| 25 | archived_primary | capacity_540 | reference | overloaded | sensitivity | mean_actual_start | 50 | +7.615 [+2.336, +13.724] |
| 25 | archived_primary | capacity_540 | reference | equal_scenario_average | sensitivity | mean_actual_start | 100 | +5.695 [+1.972, +9.849] |
| 25 | archived_primary | capacity_540 | equal_cohort_average | equal_scenario_average | sensitivity | mean_actual_start | 200 | +2.731 [+0.289, +5.290] |
| 25 | archived_primary | capacity_540 | reference | overloaded | absolute_fixed | mean_actual_start | 50 | +5.998 [+1.339, +11.614] |
| 25 | archived_primary | capacity_540 | reference | equal_scenario_average | absolute_fixed | mean_actual_start | 100 | +3.938 [+1.068, +7.199] |
| 25 | archived_primary | capacity_540 | equal_cohort_average | overloaded | absolute_fixed | mean_actual_start | 100 | +3.615 [+0.610, +7.081] |
| 25 | archived_primary | capacity_540 | independent | overloaded | absolute_case_specific | mean_actual_start | 50 | +2.583 [+0.026, +6.124] |
| 25 | archived_primary | sequence_spt | reference | ordinary | policy | total_actual_overtime | 50 | +29.760 [+8.567, +52.602] |
| 25 | archived_primary | sequence_spt | reference | overloaded | policy | total_actual_overtime | 50 | +31.537 [+5.701, +58.132] |
| 25 | archived_primary | sequence_spt | reference | equal_scenario_average | policy | total_actual_overtime | 100 | +30.648 [+14.176, +48.048] |
| 25 | archived_primary | sequence_spt | independent | overloaded | policy | total_actual_overtime | 50 | +20.036 [+1.825, +37.986] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | overloaded | policy | total_actual_overtime | 100 | +25.786 [+10.007, +41.861] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | equal_scenario_average | policy | total_actual_overtime | 200 | +20.019 [+9.391, +30.921] |
| 25 | archived_primary | sequence_spt | reference | ordinary | sensitivity | total_actual_overtime | 50 | +31.909 [+11.968, +50.950] |
| 25 | archived_primary | sequence_spt | reference | equal_scenario_average | sensitivity | total_actual_overtime | 100 | +24.167 [+8.453, +40.062] |
| 25 | archived_primary | sequence_spt | independent | overloaded | sensitivity | total_actual_overtime | 50 | +29.180 [+1.601, +57.836] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | overloaded | sensitivity | total_actual_overtime | 100 | +22.803 [+4.398, +41.567] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | equal_scenario_average | sensitivity | total_actual_overtime | 200 | +16.329 [+3.765, +28.497] |
| 25 | archived_primary | sequence_spt | reference | ordinary | absolute_fixed | total_actual_overtime | 50 | +38.142 [+16.726, +60.307] |
| 25 | archived_primary | sequence_spt | reference | overloaded | absolute_fixed | total_actual_overtime | 50 | +25.586 [+1.437, +49.434] |
| 25 | archived_primary | sequence_spt | reference | equal_scenario_average | absolute_fixed | total_actual_overtime | 100 | +31.864 [+15.542, +48.271] |
| 25 | archived_primary | sequence_spt | independent | ordinary | absolute_fixed | total_actual_overtime | 50 | +27.695 [+8.200, +47.415] |
| 25 | archived_primary | sequence_spt | independent | overloaded | absolute_fixed | total_actual_overtime | 50 | +43.389 [+15.956, +71.903] |
| 25 | archived_primary | sequence_spt | independent | equal_scenario_average | absolute_fixed | total_actual_overtime | 100 | +35.542 [+18.958, +52.733] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | ordinary | absolute_fixed | total_actual_overtime | 100 | +32.919 [+18.131, +47.518] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | overloaded | absolute_fixed | total_actual_overtime | 100 | +34.487 [+16.146, +53.313] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | equal_scenario_average | absolute_fixed | total_actual_overtime | 200 | +33.703 [+22.046, +45.654] |
| 25 | archived_primary | sequence_spt | independent | ordinary | absolute_case_specific | total_actual_overtime | 50 | +39.892 [+19.972, +61.240] |
| 25 | archived_primary | sequence_spt | independent | equal_scenario_average | absolute_case_specific | total_actual_overtime | 100 | +27.051 [+9.865, +44.308] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | ordinary | absolute_case_specific | total_actual_overtime | 100 | +23.063 [+9.338, +37.159] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | equal_scenario_average | absolute_case_specific | total_actual_overtime | 200 | +17.374 [+5.269, +29.056] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | overloaded | policy | total_start_delay | 100 | -27.961 [-55.215, -3.221] |
| 25 | archived_primary | sequence_spt | reference | ordinary | absolute_fixed | total_start_delay | 50 | -54.181 [-92.376, -21.424] |
| 25 | archived_primary | sequence_spt | reference | overloaded | absolute_fixed | total_start_delay | 50 | -61.345 [-111.234, -19.407] |
| 25 | archived_primary | sequence_spt | reference | equal_scenario_average | absolute_fixed | total_start_delay | 100 | -57.763 [-89.365, -30.581] |
| 25 | archived_primary | sequence_spt | independent | overloaded | absolute_fixed | total_start_delay | 50 | -72.074 [-132.957, -21.434] |
| 25 | archived_primary | sequence_spt | independent | equal_scenario_average | absolute_fixed | total_start_delay | 100 | -50.171 [-85.673, -17.533] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | ordinary | absolute_fixed | total_start_delay | 100 | -41.224 [-67.841, -15.013] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | overloaded | absolute_fixed | total_start_delay | 100 | -66.710 [-105.205, -32.831] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | equal_scenario_average | absolute_fixed | total_start_delay | 200 | -53.967 [-77.931, -32.309] |
| 25 | archived_primary | sequence_spt | reference | ordinary | absolute_case_specific | total_start_delay | 50 | -46.301 [-77.189, -20.426] |
| 25 | archived_primary | sequence_spt | reference | equal_scenario_average | absolute_case_specific | total_start_delay | 100 | -42.068 [-72.427, -16.284] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | ordinary | absolute_case_specific | total_start_delay | 100 | -24.114 [-47.575, -0.567] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | overloaded | absolute_case_specific | total_start_delay | 100 | -52.349 [-94.867, -12.005] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | equal_scenario_average | absolute_case_specific | total_start_delay | 200 | -38.232 [-62.449, -14.745] |
| 25 | archived_primary | sequence_spt | reference | ordinary | policy | mean_actual_start | 50 | +5.973 [+2.401, +9.635] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | ordinary | policy | mean_actual_start | 100 | +4.838 [+1.936, +7.759] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | equal_scenario_average | policy | mean_actual_start | 200 | +2.569 [+0.260, +4.891] |
| 25 | archived_primary | sequence_spt | reference | ordinary | absolute_fixed | mean_actual_start | 50 | -25.784 [-32.176, -19.988] |
| 25 | archived_primary | sequence_spt | reference | overloaded | absolute_fixed | mean_actual_start | 50 | -23.438 [-31.277, -16.241] |
| 25 | archived_primary | sequence_spt | reference | equal_scenario_average | absolute_fixed | mean_actual_start | 100 | -24.611 [-29.719, -19.977] |
| 25 | archived_primary | sequence_spt | independent | ordinary | absolute_fixed | mean_actual_start | 50 | -21.959 [-27.971, -15.832] |
| 25 | archived_primary | sequence_spt | independent | overloaded | absolute_fixed | mean_actual_start | 50 | -26.650 [-35.724, -18.109] |
| 25 | archived_primary | sequence_spt | independent | equal_scenario_average | absolute_fixed | mean_actual_start | 100 | -24.305 [-29.738, -19.032] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | ordinary | absolute_fixed | mean_actual_start | 100 | -23.872 [-28.242, -19.495] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | overloaded | absolute_fixed | mean_actual_start | 100 | -25.044 [-31.030, -19.412] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | equal_scenario_average | absolute_fixed | mean_actual_start | 200 | -24.458 [-28.219, -20.946] |
| 25 | archived_primary | sequence_spt | reference | ordinary | absolute_case_specific | mean_actual_start | 50 | -30.020 [-35.796, -24.601] |
| 25 | archived_primary | sequence_spt | reference | overloaded | absolute_case_specific | mean_actual_start | 50 | -24.125 [-32.962, -16.356] |
| 25 | archived_primary | sequence_spt | reference | equal_scenario_average | absolute_case_specific | mean_actual_start | 100 | -27.073 [-32.353, -22.335] |
| 25 | archived_primary | sequence_spt | independent | ordinary | absolute_case_specific | mean_actual_start | 50 | -21.045 [-28.244, -13.692] |
| 25 | archived_primary | sequence_spt | independent | overloaded | absolute_case_specific | mean_actual_start | 50 | -30.549 [-43.421, -18.240] |
| 25 | archived_primary | sequence_spt | independent | equal_scenario_average | absolute_case_specific | mean_actual_start | 100 | -25.797 [-33.145, -18.724] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | ordinary | absolute_case_specific | mean_actual_start | 100 | -25.533 [-30.204, -20.886] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | overloaded | absolute_case_specific | mean_actual_start | 100 | -27.337 [-34.923, -20.073] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | equal_scenario_average | absolute_case_specific | mean_actual_start | 200 | -26.435 [-30.902, -22.154] |
| 25 | archived_primary | sequence_spt | reference | ordinary | sensitivity | actual_makespan | 50 | +16.174 [+2.935, +29.473] |
| 25 | archived_primary | sequence_spt | reference | equal_scenario_average | sensitivity | actual_makespan | 100 | +14.241 [+4.784, +23.961] |
| 25 | archived_primary | sequence_spt | reference | ordinary | absolute_fixed | actual_makespan | 50 | +18.929 [+4.947, +32.978] |
| 25 | archived_primary | sequence_spt | reference | overloaded | absolute_fixed | actual_makespan | 50 | +11.756 [+0.431, +23.451] |
| 25 | archived_primary | sequence_spt | reference | equal_scenario_average | absolute_fixed | actual_makespan | 100 | +15.342 [+6.513, +24.281] |
| 25 | archived_primary | sequence_spt | independent | ordinary | absolute_fixed | actual_makespan | 50 | +14.139 [+0.082, +28.469] |
| 25 | archived_primary | sequence_spt | independent | equal_scenario_average | absolute_fixed | actual_makespan | 100 | +12.416 [+2.501, +22.611] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | ordinary | absolute_fixed | actual_makespan | 100 | +16.534 [+6.419, +26.315] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | overloaded | absolute_fixed | actual_makespan | 100 | +11.225 [+2.321, +20.886] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | equal_scenario_average | absolute_fixed | actual_makespan | 200 | +13.879 [+7.187, +20.712] |
| 25 | archived_primary | sequence_spt | independent | ordinary | absolute_case_specific | actual_makespan | 50 | +20.642 [+6.990, +35.825] |
| 25 | archived_primary | sequence_spt | independent | equal_scenario_average | absolute_case_specific | actual_makespan | 100 | +16.228 [+5.714, +27.010] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | ordinary | absolute_case_specific | actual_makespan | 100 | +11.698 [+2.487, +21.195] |
| 25 | archived_primary | sequence_spt | equal_cohort_average | equal_scenario_average | absolute_case_specific | actual_makespan | 200 | +8.665 [+2.029, +15.232] |
| 25 | archived_primary | sequence_lpt | reference | equal_scenario_average | absolute_fixed | total_actual_overtime | 100 | -20.123 [-38.820, -1.627] |
| 25 | archived_primary | sequence_lpt | independent | overloaded | absolute_fixed | total_actual_overtime | 50 | -28.396 [-56.474, -1.077] |
| 25 | archived_primary | sequence_lpt | independent | equal_scenario_average | absolute_fixed | total_actual_overtime | 100 | -17.727 [-35.643, -0.222] |
| 25 | archived_primary | sequence_lpt | equal_cohort_average | overloaded | absolute_fixed | total_actual_overtime | 100 | -21.991 [-41.719, -2.582] |
| 25 | archived_primary | sequence_lpt | equal_cohort_average | equal_scenario_average | absolute_fixed | total_actual_overtime | 200 | -18.925 [-31.931, -5.933] |
| 25 | archived_primary | sequence_lpt | independent | overloaded | absolute_case_specific | total_actual_overtime | 50 | -29.369 [-53.828, -6.097] |
| 25 | archived_primary | sequence_lpt | equal_cohort_average | overloaded | absolute_case_specific | total_actual_overtime | 100 | -17.052 [-33.563, -0.249] |
| 25 | archived_primary | sequence_lpt | reference | overloaded | policy | total_start_delay | 50 | +42.631 [+2.149, +87.317] |
| 25 | archived_primary | sequence_lpt | reference | equal_scenario_average | policy | total_start_delay | 100 | +42.010 [+10.508, +75.570] |
| 25 | archived_primary | sequence_lpt | equal_cohort_average | ordinary | policy | total_start_delay | 100 | +37.187 [+6.408, +70.700] |
| 25 | archived_primary | sequence_lpt | equal_cohort_average | overloaded | policy | total_start_delay | 100 | +41.812 [+3.970, +84.014] |
| 25 | archived_primary | sequence_lpt | equal_cohort_average | equal_scenario_average | policy | total_start_delay | 200 | +39.499 [+14.674, +65.372] |
| 25 | archived_primary | sequence_lpt | reference | overloaded | sensitivity | total_start_delay | 50 | +50.745 [+17.626, +85.916] |
| 25 | archived_primary | sequence_lpt | reference | equal_scenario_average | sensitivity | total_start_delay | 100 | +43.540 [+10.676, +77.545] |
| 25 | archived_primary | sequence_lpt | independent | overloaded | sensitivity | total_start_delay | 50 | +60.079 [+5.874, +123.080] |
| 25 | archived_primary | sequence_lpt | independent | equal_scenario_average | sensitivity | total_start_delay | 100 | +35.081 [+3.588, +70.042] |
| 25 | archived_primary | sequence_lpt | equal_cohort_average | overloaded | sensitivity | total_start_delay | 100 | +55.412 [+23.098, +91.442] |
| 25 | archived_primary | sequence_lpt | equal_cohort_average | equal_scenario_average | sensitivity | total_start_delay | 200 | +39.311 [+15.583, +62.820] |
| 25 | archived_primary | sequence_lpt | reference | overloaded | absolute_fixed | total_start_delay | 50 | +64.065 [+19.915, +108.807] |
| 25 | archived_primary | sequence_lpt | reference | equal_scenario_average | absolute_fixed | total_start_delay | 100 | +55.372 [+20.309, +88.711] |
| 25 | archived_primary | sequence_lpt | independent | overloaded | absolute_fixed | total_start_delay | 50 | +89.791 [+24.360, +168.145] |
| 25 | archived_primary | sequence_lpt | independent | equal_scenario_average | absolute_fixed | total_start_delay | 100 | +54.726 [+18.346, +96.343] |
| 25 | archived_primary | sequence_lpt | equal_cohort_average | ordinary | absolute_fixed | total_start_delay | 100 | +33.171 [+1.095, +62.831] |
| 25 | archived_primary | sequence_lpt | equal_cohort_average | overloaded | absolute_fixed | total_start_delay | 100 | +76.928 [+36.360, +121.302] |
| 25 | archived_primary | sequence_lpt | equal_cohort_average | equal_scenario_average | absolute_fixed | total_start_delay | 200 | +55.049 [+29.234, +81.817] |
| 25 | archived_primary | sequence_lpt | reference | ordinary | absolute_fixed | mean_actual_start | 50 | +21.862 [+14.726, +28.782] |
| 25 | archived_primary | sequence_lpt | reference | overloaded | absolute_fixed | mean_actual_start | 50 | +23.838 [+15.732, +32.080] |
| 25 | archived_primary | sequence_lpt | reference | equal_scenario_average | absolute_fixed | mean_actual_start | 100 | +22.850 [+17.548, +28.177] |
| 25 | archived_primary | sequence_lpt | independent | ordinary | absolute_fixed | mean_actual_start | 50 | +22.680 [+16.631, +28.825] |
| 25 | archived_primary | sequence_lpt | independent | overloaded | absolute_fixed | mean_actual_start | 50 | +28.531 [+17.921, +40.590] |
| 25 | archived_primary | sequence_lpt | independent | equal_scenario_average | absolute_fixed | mean_actual_start | 100 | +25.606 [+19.369, +32.197] |
| 25 | archived_primary | sequence_lpt | equal_cohort_average | ordinary | absolute_fixed | mean_actual_start | 100 | +22.271 [+17.534, +26.911] |
| 25 | archived_primary | sequence_lpt | equal_cohort_average | overloaded | absolute_fixed | mean_actual_start | 100 | +26.184 [+19.346, +33.463] |
| 25 | archived_primary | sequence_lpt | equal_cohort_average | equal_scenario_average | absolute_fixed | mean_actual_start | 200 | +24.228 [+20.104, +28.474] |
| 25 | archived_primary | sequence_lpt | reference | ordinary | absolute_case_specific | mean_actual_start | 50 | +22.971 [+15.189, +30.845] |
| 25 | archived_primary | sequence_lpt | reference | overloaded | absolute_case_specific | mean_actual_start | 50 | +20.953 [+14.285, +27.642] |
| 25 | archived_primary | sequence_lpt | reference | equal_scenario_average | absolute_case_specific | mean_actual_start | 100 | +21.962 [+16.882, +27.188] |
| 25 | archived_primary | sequence_lpt | independent | ordinary | absolute_case_specific | mean_actual_start | 50 | +26.456 [+18.806, +34.215] |
| 25 | archived_primary | sequence_lpt | independent | overloaded | absolute_case_specific | mean_actual_start | 50 | +22.986 [+14.123, +32.724] |
| 25 | archived_primary | sequence_lpt | independent | equal_scenario_average | absolute_case_specific | mean_actual_start | 100 | +24.721 [+18.846, +30.853] |
| 25 | archived_primary | sequence_lpt | equal_cohort_average | ordinary | absolute_case_specific | mean_actual_start | 100 | +24.713 [+19.265, +30.219] |
| 25 | archived_primary | sequence_lpt | equal_cohort_average | overloaded | absolute_case_specific | mean_actual_start | 100 | +21.969 [+16.323, +27.849] |
| 25 | archived_primary | sequence_lpt | equal_cohort_average | equal_scenario_average | absolute_case_specific | mean_actual_start | 200 | +23.341 [+19.450, +27.322] |
| 25 | archived_primary | sequence_lpt | independent | equal_scenario_average | sensitivity | actual_makespan | 100 | -12.999 [-23.858, -2.274] |
| 25 | archived_primary | sequence_lpt | equal_cohort_average | equal_scenario_average | sensitivity | actual_makespan | 200 | -8.573 [-16.920, -0.150] |
| 25 | archived_primary | sequence_lpt | independent | overloaded | absolute_fixed | actual_makespan | 50 | -20.334 [-34.993, -6.149] |
| 25 | archived_primary | sequence_lpt | independent | equal_scenario_average | absolute_fixed | actual_makespan | 100 | -15.080 [-25.410, -5.096] |
| 25 | archived_primary | sequence_lpt | equal_cohort_average | overloaded | absolute_fixed | actual_makespan | 100 | -13.559 [-23.836, -3.211] |
| 25 | archived_primary | sequence_lpt | equal_cohort_average | equal_scenario_average | absolute_fixed | actual_makespan | 200 | -12.221 [-19.736, -4.546] |
| 25 | archived_primary | baseline | independent | overloaded_minus_ordinary | workload | mean_actual_start | 100 | -7.668 [-15.198, -0.416] |
| 25 | archived_primary | baseline | equal_cohort_average | overloaded_minus_ordinary | workload | mean_actual_start | 200 | -5.171 [-10.094, -0.268] |
| 25 | archived_primary | capacity_420 | independent | overloaded_minus_ordinary | workload | total_start_delay | 100 | -49.781 [-99.742, -5.102] |
| 25 | archived_primary | capacity_420 | independent | overloaded_minus_ordinary | workload | mean_actual_start | 100 | -12.893 [-20.442, -5.745] |
| 25 | archived_primary | capacity_540 | independent | overloaded_minus_ordinary | workload | mean_actual_start | 100 | -9.906 [-17.621, -2.322] |
| 25 | archived_primary | sequence_spt | reference | overloaded_minus_ordinary | workload | mean_actual_start | 100 | -6.224 [-12.273, -0.482] |
| 25 | archived_480_threshold | capacity_540 | reference | overloaded | absolute_fixed | total_actual_overtime_480 | 50 | -15.024 [-31.244, -0.249] |
| 25 | archived_480_threshold | capacity_420 | independent | ordinary | absolute_case_specific | total_actual_overtime_480 | 50 | +18.911 [+5.062, +35.413] |
| 24 | direct_cohort | turnover_0 | independent_minus_reference | overloaded_minus_ordinary | workload | total_start_delay | 200 | -62.662 [-126.342, -0.963] |
| 24 | direct_cohort | turnover_0 | independent_minus_reference | ordinary | policy | mean_actual_start | 100 | +6.971 [+0.207, +13.703] |
| 24 | direct_cohort | turnover_0 | independent_minus_reference | overloaded_minus_ordinary | workload | mean_actual_start | 200 | -12.871 [-23.181, -2.782] |
| 24 | direct_cohort | turnover_30 | independent_minus_reference | ordinary | policy | mean_actual_start | 100 | +8.045 [+0.608, +15.659] |
| 24 | direct_cohort | turnover_30 | independent_minus_reference | overloaded_minus_ordinary | workload | mean_actual_start | 200 | -13.344 [-24.860, -1.837] |
| 24 | direct_cohort | balance_0 | independent_minus_reference | overloaded | policy | actual_makespan | 100 | +44.367 [+5.822, +81.677] |
| 24 | direct_cohort | balance_0 | independent_minus_reference | overloaded_minus_ordinary | workload | actual_makespan | 200 | +55.952 [+5.498, +106.839] |
| 24 | direct_cohort | balance_0.5 | independent_minus_reference | overloaded | policy | total_actual_overtime | 100 | -33.674 [-66.549, -1.011] |
| 24 | direct_cohort | balance_0.5 | independent_minus_reference | overloaded_minus_ordinary | workload | total_actual_overtime | 200 | -55.862 [-100.107, -11.638] |
| 24 | direct_cohort | balance_0.5 | independent_minus_reference | overloaded | policy | mean_actual_start | 100 | -9.095 [-17.992, -0.810] |
| 24 | direct_cohort | balance_0.5 | independent_minus_reference | overloaded_minus_ordinary | workload | mean_actual_start | 200 | -12.263 [-23.526, -1.065] |
| 25 | direct_cohort | capacity_420 | independent_minus_reference | overloaded | policy | total_start_delay | 100 | -65.522 [-124.913, -11.974] |
| 25 | direct_cohort | capacity_420 | independent_minus_reference | overloaded_minus_ordinary | workload | total_start_delay | 200 | -74.406 [-150.036, -2.519] |
| 25 | direct_cohort | capacity_420 | independent_minus_reference | overloaded | sensitivity | total_start_delay | 100 | -54.549 [-108.590, -6.383] |
| 25 | direct_cohort | capacity_420 | independent_minus_reference | overloaded | absolute_fixed | total_start_delay | 100 | -38.414 [-80.789, -4.095] |
| 25 | direct_cohort | capacity_420 | independent_minus_reference | overloaded | policy | mean_actual_start | 100 | -11.130 [-19.125, -3.762] |
| 25 | direct_cohort | capacity_420 | independent_minus_reference | overloaded_minus_ordinary | workload | mean_actual_start | 200 | -17.114 [-28.370, -6.056] |
| 25 | direct_cohort | capacity_420 | independent_minus_reference | overloaded | sensitivity | mean_actual_start | 100 | -9.017 [-17.464, -1.195] |
| 25 | direct_cohort | capacity_420 | independent_minus_reference | overloaded | absolute_fixed | mean_actual_start | 100 | -6.048 [-11.927, -1.013] |
| 25 | direct_cohort | capacity_540 | independent_minus_reference | overloaded | policy | total_start_delay | 100 | -73.791 [-140.271, -11.220] |
| 25 | direct_cohort | capacity_540 | independent_minus_reference | equal_scenario_average | policy | total_start_delay | 200 | -43.206 [-82.083, -6.410] |
| 25 | direct_cohort | capacity_540 | independent_minus_reference | overloaded | sensitivity | total_start_delay | 100 | -62.818 [-119.502, -8.369] |
| 25 | direct_cohort | capacity_540 | independent_minus_reference | equal_scenario_average | sensitivity | total_start_delay | 200 | -46.644 [-81.603, -13.460] |
| 25 | direct_cohort | capacity_540 | independent_minus_reference | equal_scenario_average | absolute_fixed | total_start_delay | 200 | -33.116 [-63.738, -3.711] |
| 25 | direct_cohort | capacity_540 | independent_minus_reference | overloaded | absolute_case_specific | total_start_delay | 100 | +25.384 [+4.678, +50.750] |
| 25 | direct_cohort | capacity_540 | independent_minus_reference | overloaded | policy | mean_actual_start | 100 | -11.079 [-20.083, -2.301] |
| 25 | direct_cohort | capacity_540 | independent_minus_reference | equal_scenario_average | policy | mean_actual_start | 200 | -5.543 [-11.162, -0.100] |
| 25 | direct_cohort | capacity_540 | independent_minus_reference | overloaded_minus_ordinary | workload | mean_actual_start | 200 | -11.074 [-22.246, -0.172] |
| 25 | direct_cohort | capacity_540 | independent_minus_reference | overloaded | sensitivity | mean_actual_start | 100 | -8.966 [-16.733, -1.677] |
| 25 | direct_cohort | capacity_540 | independent_minus_reference | equal_scenario_average | sensitivity | mean_actual_start | 200 | -5.926 [-10.958, -0.986] |
| 25 | direct_cohort | capacity_540 | independent_minus_reference | equal_scenario_average | absolute_fixed | mean_actual_start | 200 | -4.146 [-8.226, -0.223] |
| 25 | direct_cohort | capacity_540 | independent_minus_reference | overloaded | absolute_case_specific | mean_actual_start | 100 | +4.200 [+0.506, +8.355] |
| 25 | direct_480_threshold_cohort | capacity_540 | independent_minus_reference | equal_scenario_average | absolute_fixed | total_actual_overtime_480 | 200 | +16.374 [+0.144, +33.152] |
| 25 | direct_cohort | sequence_spt | independent_minus_reference | ordinary | policy | total_actual_overtime | 100 | -31.018 [-60.786, -2.056] |
| 25 | direct_cohort | sequence_spt | independent_minus_reference | equal_scenario_average | policy | total_actual_overtime | 200 | -21.259 [-42.999, -0.176] |
| 25 | direct_cohort | sequence_spt | independent_minus_reference | ordinary | sensitivity | total_actual_overtime | 100 | -44.106 [-77.182, -11.467] |
| 25 | direct_cohort | sequence_spt | independent_minus_reference | ordinary | absolute_case_specific | total_actual_overtime | 100 | +33.659 [+6.864, +61.176] |
| 25 | direct_cohort | sequence_spt | independent_minus_reference | ordinary | absolute_case_specific | total_start_delay | 100 | +44.374 [+0.682, +92.072] |
| 25 | direct_cohort | sequence_spt | independent_minus_reference | ordinary | absolute_case_specific | mean_actual_start | 100 | +8.975 [+0.166, +18.142] |
| 25 | direct_cohort | sequence_spt | independent_minus_reference | ordinary | sensitivity | actual_makespan | 100 | -22.678 [-45.841, -0.191] |
| 25 | direct_cohort | sequence_spt | independent_minus_reference | equal_scenario_average | sensitivity | actual_makespan | 200 | -18.053 [-35.059, -1.207] |
| 25 | direct_cohort | sequence_spt | independent_minus_reference | equal_scenario_average | absolute_case_specific | actual_makespan | 200 | +15.128 [+1.795, +28.962] |

## Post hoc start-delay decomposition

405 component contrasts, of which 250 intervals exclude zero. Mean and total start-time versions are both counted. See [all decomposition rows](Phase_25_start_delay_decomposition.csv).

| Configuration | Cohort | Original scope | Effect | Component | Lists | Mean [95% CI] |
|---|---|---|---|---|---:|---|
| sequence_spt | equal_cohort_average | overloaded | policy | total_start_delay | 100 | -27.961 [-55.215, -3.221] |
| sequence_spt | reference | ordinary | absolute_fixed | total_start_delay | 50 | -54.181 [-92.376, -21.424] |
| sequence_spt | equal_cohort_average | ordinary | absolute_fixed | total_start_delay | 100 | -41.224 [-67.841, -15.013] |
| sequence_spt | reference | overloaded | absolute_fixed | total_start_delay | 50 | -61.345 [-111.234, -19.407] |
| sequence_spt | independent | overloaded | absolute_fixed | total_start_delay | 50 | -72.074 [-132.957, -21.434] |
| sequence_spt | equal_cohort_average | overloaded | absolute_fixed | total_start_delay | 100 | -66.710 [-105.205, -32.831] |
| sequence_spt | reference | equal_scenario_average | absolute_fixed | total_start_delay | 100 | -57.763 [-89.365, -30.581] |
| sequence_spt | independent | equal_scenario_average | absolute_fixed | total_start_delay | 100 | -50.171 [-85.673, -17.533] |
| sequence_spt | equal_cohort_average | equal_scenario_average | absolute_fixed | total_start_delay | 200 | -53.967 [-77.931, -32.309] |
| sequence_spt | reference | ordinary | absolute_case_specific | total_start_delay | 50 | -46.301 [-77.189, -20.426] |
| sequence_spt | equal_cohort_average | ordinary | absolute_case_specific | total_start_delay | 100 | -24.114 [-47.575, -0.567] |
| sequence_spt | equal_cohort_average | overloaded | absolute_case_specific | total_start_delay | 100 | -52.349 [-94.867, -12.005] |
| sequence_spt | reference | equal_scenario_average | absolute_case_specific | total_start_delay | 100 | -42.068 [-72.427, -16.284] |
| sequence_spt | equal_cohort_average | equal_scenario_average | absolute_case_specific | total_start_delay | 200 | -38.232 [-62.449, -14.745] |
| sequence_spt | reference | ordinary | policy | mean_actual_start | 50 | +5.973 [+2.401, +9.635] |
| sequence_spt | equal_cohort_average | ordinary | policy | mean_actual_start | 100 | +4.838 [+1.936, +7.759] |
| sequence_spt | equal_cohort_average | equal_scenario_average | policy | mean_actual_start | 200 | +2.569 [+0.260, +4.891] |
| sequence_spt | reference | ordinary | absolute_fixed | mean_actual_start | 50 | -25.784 [-32.176, -19.988] |
| sequence_spt | independent | ordinary | absolute_fixed | mean_actual_start | 50 | -21.959 [-27.971, -15.832] |
| sequence_spt | equal_cohort_average | ordinary | absolute_fixed | mean_actual_start | 100 | -23.872 [-28.242, -19.495] |
| sequence_spt | reference | overloaded | absolute_fixed | mean_actual_start | 50 | -23.438 [-31.277, -16.241] |
| sequence_spt | independent | overloaded | absolute_fixed | mean_actual_start | 50 | -26.650 [-35.724, -18.109] |
| sequence_spt | equal_cohort_average | overloaded | absolute_fixed | mean_actual_start | 100 | -25.044 [-31.030, -19.412] |
| sequence_spt | reference | equal_scenario_average | absolute_fixed | mean_actual_start | 100 | -24.611 [-29.719, -19.977] |
| sequence_spt | independent | equal_scenario_average | absolute_fixed | mean_actual_start | 100 | -24.305 [-29.738, -19.032] |
| sequence_spt | equal_cohort_average | equal_scenario_average | absolute_fixed | mean_actual_start | 200 | -24.458 [-28.219, -20.946] |
| sequence_spt | reference | ordinary | absolute_case_specific | mean_actual_start | 50 | -30.020 [-35.796, -24.601] |
| sequence_spt | independent | ordinary | absolute_case_specific | mean_actual_start | 50 | -21.045 [-28.244, -13.692] |
| sequence_spt | equal_cohort_average | ordinary | absolute_case_specific | mean_actual_start | 100 | -25.533 [-30.204, -20.886] |
| sequence_spt | reference | overloaded | absolute_case_specific | mean_actual_start | 50 | -24.125 [-32.962, -16.356] |
| sequence_spt | independent | overloaded | absolute_case_specific | mean_actual_start | 50 | -30.549 [-43.421, -18.240] |
| sequence_spt | equal_cohort_average | overloaded | absolute_case_specific | mean_actual_start | 100 | -27.337 [-34.923, -20.073] |
| sequence_spt | reference | equal_scenario_average | absolute_case_specific | mean_actual_start | 100 | -27.073 [-32.353, -22.335] |
| sequence_spt | independent | equal_scenario_average | absolute_case_specific | mean_actual_start | 100 | -25.797 [-33.145, -18.724] |
| sequence_spt | equal_cohort_average | equal_scenario_average | absolute_case_specific | mean_actual_start | 200 | -26.435 [-30.902, -22.154] |
| sequence_spt | reference | ordinary | policy | total_planned_start | 50 | +50.612 [+37.016, +64.732] |
| sequence_spt | independent | ordinary | policy | total_planned_start | 50 | +33.060 [+18.240, +47.994] |
| sequence_spt | equal_cohort_average | ordinary | policy | total_planned_start | 100 | +41.836 [+31.543, +52.005] |
| sequence_spt | reference | overloaded | policy | total_planned_start | 50 | +29.621 [+14.424, +45.819] |
| sequence_spt | independent | overloaded | policy | total_planned_start | 50 | +31.089 [+15.668, +47.194] |
| sequence_spt | equal_cohort_average | overloaded | policy | total_planned_start | 100 | +30.355 [+19.480, +41.765] |
| sequence_spt | reference | equal_scenario_average | policy | total_planned_start | 100 | +40.116 [+29.832, +50.484] |
| sequence_spt | independent | equal_scenario_average | policy | total_planned_start | 100 | +32.075 [+21.189, +43.075] |
| sequence_spt | equal_cohort_average | equal_scenario_average | policy | total_planned_start | 200 | +36.095 [+28.683, +43.630] |
| sequence_spt | reference | ordinary | sensitivity | total_planned_start | 50 | +41.772 [+15.280, +67.565] |
| sequence_spt | equal_cohort_average | ordinary | sensitivity | total_planned_start | 100 | +30.398 [+11.468, +48.896] |
| sequence_spt | reference | overloaded | sensitivity | total_planned_start | 50 | +29.008 [+3.038, +54.200] |
| sequence_spt | independent | overloaded | sensitivity | total_planned_start | 50 | +36.407 [+4.386, +71.890] |
| sequence_spt | equal_cohort_average | overloaded | sensitivity | total_planned_start | 100 | +32.708 [+12.091, +54.389] |
| sequence_spt | reference | equal_scenario_average | sensitivity | total_planned_start | 100 | +35.390 [+16.361, +53.435] |
| sequence_spt | independent | equal_scenario_average | sensitivity | total_planned_start | 100 | +27.716 [+6.911, +49.605] |
| sequence_spt | equal_cohort_average | equal_scenario_average | sensitivity | total_planned_start | 200 | +31.553 [+17.483, +45.753] |
| sequence_spt | reference | ordinary | absolute_fixed | total_planned_start | 50 | -152.090 [-181.555, -123.198] |
| sequence_spt | independent | ordinary | absolute_fixed | total_planned_start | 50 | -147.407 [-172.594, -123.931] |
| sequence_spt | equal_cohort_average | ordinary | absolute_fixed | total_planned_start | 100 | -149.748 [-168.945, -131.005] |
| sequence_spt | reference | overloaded | absolute_fixed | total_planned_start | 50 | -126.156 [-161.873, -94.823] |
| sequence_spt | independent | overloaded | absolute_fixed | total_planned_start | 50 | -141.125 [-180.581, -104.352] |
| sequence_spt | equal_cohort_average | overloaded | absolute_fixed | total_planned_start | 100 | -133.640 [-160.451, -108.859] |
| sequence_spt | reference | equal_scenario_average | absolute_fixed | total_planned_start | 100 | -139.123 [-161.788, -117.724] |
| sequence_spt | independent | equal_scenario_average | absolute_fixed | total_planned_start | 100 | -144.266 [-167.132, -122.325] |
| sequence_spt | equal_cohort_average | equal_scenario_average | absolute_fixed | total_planned_start | 200 | -141.694 [-158.024, -126.190] |
| sequence_spt | reference | ordinary | absolute_case_specific | total_planned_start | 50 | -193.861 [-227.373, -160.710] |
| sequence_spt | independent | ordinary | absolute_case_specific | total_planned_start | 50 | -166.432 [-204.011, -131.566] |
| sequence_spt | equal_cohort_average | ordinary | absolute_case_specific | total_planned_start | 100 | -180.147 [-205.265, -155.590] |
| sequence_spt | reference | overloaded | absolute_case_specific | total_planned_start | 50 | -155.164 [-198.886, -114.932] |
| sequence_spt | independent | overloaded | absolute_case_specific | total_planned_start | 50 | -177.532 [-232.148, -126.075] |
| sequence_spt | equal_cohort_average | overloaded | absolute_case_specific | total_planned_start | 100 | -166.348 [-201.188, -133.214] |
| sequence_spt | reference | equal_scenario_average | absolute_case_specific | total_planned_start | 100 | -174.512 [-201.586, -148.655] |
| sequence_spt | independent | equal_scenario_average | absolute_case_specific | total_planned_start | 100 | -171.982 [-204.516, -140.700] |
| sequence_spt | equal_cohort_average | equal_scenario_average | absolute_case_specific | total_planned_start | 200 | -173.247 [-194.367, -152.421] |
| sequence_spt | reference | ordinary | policy | total_actual_start | 50 | +47.786 [+19.207, +77.078] |
| sequence_spt | equal_cohort_average | ordinary | policy | total_actual_start | 100 | +38.705 [+15.487, +62.072] |
| sequence_spt | equal_cohort_average | equal_scenario_average | policy | total_actual_start | 200 | +20.549 [+2.082, +39.131] |
| sequence_spt | reference | ordinary | absolute_fixed | total_actual_start | 50 | -206.271 [-257.406, -159.904] |
| sequence_spt | independent | ordinary | absolute_fixed | total_actual_start | 50 | -175.674 [-223.765, -126.654] |
| sequence_spt | equal_cohort_average | ordinary | absolute_fixed | total_actual_start | 100 | -190.972 [-225.938, -155.960] |
| sequence_spt | reference | overloaded | absolute_fixed | total_actual_start | 50 | -187.501 [-250.219, -129.929] |
| sequence_spt | independent | overloaded | absolute_fixed | total_actual_start | 50 | -213.199 [-285.790, -144.870] |
| sequence_spt | equal_cohort_average | overloaded | absolute_fixed | total_actual_start | 100 | -200.350 [-248.236, -155.292] |
| sequence_spt | reference | equal_scenario_average | absolute_fixed | total_actual_start | 100 | -196.886 [-237.751, -159.819] |
| sequence_spt | independent | equal_scenario_average | absolute_fixed | total_actual_start | 100 | -194.437 [-237.905, -152.257] |
| sequence_spt | equal_cohort_average | equal_scenario_average | absolute_fixed | total_actual_start | 200 | -195.661 [-225.750, -167.568] |
| sequence_spt | reference | ordinary | absolute_case_specific | total_actual_start | 50 | -240.163 [-286.372, -196.811] |
| sequence_spt | independent | ordinary | absolute_case_specific | total_actual_start | 50 | -168.360 [-225.955, -109.536] |
| sequence_spt | equal_cohort_average | ordinary | absolute_case_specific | total_actual_start | 100 | -204.261 [-241.636, -167.087] |
| sequence_spt | reference | overloaded | absolute_case_specific | total_actual_start | 50 | -192.999 [-263.695, -130.846] |
| sequence_spt | independent | overloaded | absolute_case_specific | total_actual_start | 50 | -244.395 [-347.366, -145.921] |
| sequence_spt | equal_cohort_average | overloaded | absolute_case_specific | total_actual_start | 100 | -218.697 [-279.383, -160.586] |
| sequence_spt | reference | equal_scenario_average | absolute_case_specific | total_actual_start | 100 | -216.581 [-258.820, -178.679] |
| sequence_spt | independent | equal_scenario_average | absolute_case_specific | total_actual_start | 100 | -206.377 [-265.157, -149.792] |
| sequence_spt | equal_cohort_average | equal_scenario_average | absolute_case_specific | total_actual_start | 200 | -211.479 [-247.217, -177.233] |
| sequence_spt | reference | ordinary | policy | mean_planned_start | 50 | +6.326 [+4.627, +8.092] |
| sequence_spt | independent | ordinary | policy | mean_planned_start | 50 | +4.133 [+2.280, +5.999] |
| sequence_spt | equal_cohort_average | ordinary | policy | mean_planned_start | 100 | +5.229 [+3.943, +6.501] |
| sequence_spt | reference | overloaded | policy | mean_planned_start | 50 | +3.703 [+1.803, +5.727] |
| sequence_spt | independent | overloaded | policy | mean_planned_start | 50 | +3.886 [+1.958, +5.899] |
| sequence_spt | equal_cohort_average | overloaded | policy | mean_planned_start | 100 | +3.794 [+2.435, +5.221] |
| sequence_spt | reference | equal_scenario_average | policy | mean_planned_start | 100 | +5.015 [+3.729, +6.310] |
| sequence_spt | independent | equal_scenario_average | policy | mean_planned_start | 100 | +4.009 [+2.649, +5.384] |
| sequence_spt | equal_cohort_average | equal_scenario_average | policy | mean_planned_start | 200 | +4.512 [+3.585, +5.454] |
| sequence_spt | reference | ordinary | sensitivity | mean_planned_start | 50 | +5.221 [+1.910, +8.446] |
| sequence_spt | equal_cohort_average | ordinary | sensitivity | mean_planned_start | 100 | +3.800 [+1.434, +6.112] |
| sequence_spt | reference | overloaded | sensitivity | mean_planned_start | 50 | +3.626 [+0.380, +6.775] |
| sequence_spt | independent | overloaded | sensitivity | mean_planned_start | 50 | +4.551 [+0.548, +8.986] |
| sequence_spt | equal_cohort_average | overloaded | sensitivity | mean_planned_start | 100 | +4.088 [+1.511, +6.799] |
| sequence_spt | reference | equal_scenario_average | sensitivity | mean_planned_start | 100 | +4.424 [+2.045, +6.679] |
| sequence_spt | independent | equal_scenario_average | sensitivity | mean_planned_start | 100 | +3.465 [+0.864, +6.201] |
| sequence_spt | equal_cohort_average | equal_scenario_average | sensitivity | mean_planned_start | 200 | +3.944 [+2.185, +5.719] |
| sequence_spt | reference | ordinary | absolute_fixed | mean_planned_start | 50 | -19.011 [-22.694, -15.400] |
| sequence_spt | independent | ordinary | absolute_fixed | mean_planned_start | 50 | -18.426 [-21.574, -15.491] |
| sequence_spt | equal_cohort_average | ordinary | absolute_fixed | mean_planned_start | 100 | -18.719 [-21.118, -16.376] |
| sequence_spt | reference | overloaded | absolute_fixed | mean_planned_start | 50 | -15.769 [-20.234, -11.853] |
| sequence_spt | independent | overloaded | absolute_fixed | mean_planned_start | 50 | -17.641 [-22.573, -13.044] |
| sequence_spt | equal_cohort_average | overloaded | absolute_fixed | mean_planned_start | 100 | -16.705 [-20.056, -13.607] |
| sequence_spt | reference | equal_scenario_average | absolute_fixed | mean_planned_start | 100 | -17.390 [-20.224, -14.715] |
| sequence_spt | independent | equal_scenario_average | absolute_fixed | mean_planned_start | 100 | -18.033 [-20.891, -15.291] |
| sequence_spt | equal_cohort_average | equal_scenario_average | absolute_fixed | mean_planned_start | 200 | -17.712 [-19.753, -15.774] |
| sequence_spt | reference | ordinary | absolute_case_specific | mean_planned_start | 50 | -24.233 [-28.422, -20.089] |
| sequence_spt | independent | ordinary | absolute_case_specific | mean_planned_start | 50 | -20.804 [-25.501, -16.446] |
| sequence_spt | equal_cohort_average | ordinary | absolute_case_specific | mean_planned_start | 100 | -22.518 [-25.658, -19.449] |
| sequence_spt | reference | overloaded | absolute_case_specific | mean_planned_start | 50 | -19.395 [-24.861, -14.367] |
| sequence_spt | independent | overloaded | absolute_case_specific | mean_planned_start | 50 | -22.192 [-29.018, -15.759] |
| sequence_spt | equal_cohort_average | overloaded | absolute_case_specific | mean_planned_start | 100 | -20.793 [-25.148, -16.652] |
| sequence_spt | reference | equal_scenario_average | absolute_case_specific | mean_planned_start | 100 | -21.814 [-25.198, -18.582] |
| sequence_spt | independent | equal_scenario_average | absolute_case_specific | mean_planned_start | 100 | -21.498 [-25.565, -17.588] |
| sequence_spt | equal_cohort_average | equal_scenario_average | absolute_case_specific | mean_planned_start | 200 | -21.656 [-24.296, -19.053] |
| sequence_lpt | equal_cohort_average | ordinary | policy | total_start_delay | 100 | +37.187 [+6.408, +70.700] |
| sequence_lpt | reference | overloaded | policy | total_start_delay | 50 | +42.631 [+2.149, +87.317] |
| sequence_lpt | equal_cohort_average | overloaded | policy | total_start_delay | 100 | +41.812 [+3.970, +84.014] |
| sequence_lpt | reference | equal_scenario_average | policy | total_start_delay | 100 | +42.010 [+10.508, +75.570] |
| sequence_lpt | equal_cohort_average | equal_scenario_average | policy | total_start_delay | 200 | +39.499 [+14.674, +65.372] |
| sequence_lpt | reference | overloaded | sensitivity | total_start_delay | 50 | +50.745 [+17.626, +85.916] |
| sequence_lpt | independent | overloaded | sensitivity | total_start_delay | 50 | +60.079 [+5.874, +123.080] |
| sequence_lpt | equal_cohort_average | overloaded | sensitivity | total_start_delay | 100 | +55.412 [+23.098, +91.442] |
| sequence_lpt | reference | equal_scenario_average | sensitivity | total_start_delay | 100 | +43.540 [+10.676, +77.545] |
| sequence_lpt | independent | equal_scenario_average | sensitivity | total_start_delay | 100 | +35.081 [+3.588, +70.042] |
| sequence_lpt | equal_cohort_average | equal_scenario_average | sensitivity | total_start_delay | 200 | +39.311 [+15.583, +62.820] |
| sequence_lpt | equal_cohort_average | ordinary | absolute_fixed | total_start_delay | 100 | +33.171 [+1.095, +62.831] |
| sequence_lpt | reference | overloaded | absolute_fixed | total_start_delay | 50 | +64.065 [+19.915, +108.807] |
| sequence_lpt | independent | overloaded | absolute_fixed | total_start_delay | 50 | +89.791 [+24.360, +168.145] |
| sequence_lpt | equal_cohort_average | overloaded | absolute_fixed | total_start_delay | 100 | +76.928 [+36.360, +121.302] |
| sequence_lpt | reference | equal_scenario_average | absolute_fixed | total_start_delay | 100 | +55.372 [+20.309, +88.711] |
| sequence_lpt | independent | equal_scenario_average | absolute_fixed | total_start_delay | 100 | +54.726 [+18.346, +96.343] |
| sequence_lpt | equal_cohort_average | equal_scenario_average | absolute_fixed | total_start_delay | 200 | +55.049 [+29.234, +81.817] |
| sequence_lpt | reference | ordinary | absolute_fixed | mean_actual_start | 50 | +21.862 [+14.726, +28.782] |
| sequence_lpt | independent | ordinary | absolute_fixed | mean_actual_start | 50 | +22.680 [+16.631, +28.825] |
| sequence_lpt | equal_cohort_average | ordinary | absolute_fixed | mean_actual_start | 100 | +22.271 [+17.534, +26.911] |
| sequence_lpt | reference | overloaded | absolute_fixed | mean_actual_start | 50 | +23.838 [+15.732, +32.080] |
| sequence_lpt | independent | overloaded | absolute_fixed | mean_actual_start | 50 | +28.531 [+17.921, +40.590] |
| sequence_lpt | equal_cohort_average | overloaded | absolute_fixed | mean_actual_start | 100 | +26.184 [+19.346, +33.463] |
| sequence_lpt | reference | equal_scenario_average | absolute_fixed | mean_actual_start | 100 | +22.850 [+17.548, +28.177] |
| sequence_lpt | independent | equal_scenario_average | absolute_fixed | mean_actual_start | 100 | +25.606 [+19.369, +32.197] |
| sequence_lpt | equal_cohort_average | equal_scenario_average | absolute_fixed | mean_actual_start | 200 | +24.228 [+20.104, +28.474] |
| sequence_lpt | reference | ordinary | absolute_case_specific | mean_actual_start | 50 | +22.971 [+15.189, +30.845] |
| sequence_lpt | independent | ordinary | absolute_case_specific | mean_actual_start | 50 | +26.456 [+18.806, +34.215] |
| sequence_lpt | equal_cohort_average | ordinary | absolute_case_specific | mean_actual_start | 100 | +24.713 [+19.265, +30.219] |
| sequence_lpt | reference | overloaded | absolute_case_specific | mean_actual_start | 50 | +20.953 [+14.285, +27.642] |
| sequence_lpt | independent | overloaded | absolute_case_specific | mean_actual_start | 50 | +22.986 [+14.123, +32.724] |
| sequence_lpt | equal_cohort_average | overloaded | absolute_case_specific | mean_actual_start | 100 | +21.969 [+16.323, +27.849] |
| sequence_lpt | reference | equal_scenario_average | absolute_case_specific | mean_actual_start | 100 | +21.962 [+16.882, +27.188] |
| sequence_lpt | independent | equal_scenario_average | absolute_case_specific | mean_actual_start | 100 | +24.721 [+18.846, +30.853] |
| sequence_lpt | equal_cohort_average | equal_scenario_average | absolute_case_specific | mean_actual_start | 200 | +23.341 [+19.450, +27.322] |
| sequence_lpt | reference | ordinary | policy | total_planned_start | 50 | -36.365 [-49.755, -23.855] |
| sequence_lpt | independent | ordinary | policy | total_planned_start | 50 | -26.253 [-41.168, -11.314] |
| sequence_lpt | equal_cohort_average | ordinary | policy | total_planned_start | 100 | -31.309 [-41.096, -21.487] |
| sequence_lpt | reference | overloaded | policy | total_planned_start | 50 | -27.054 [-43.416, -11.384] |
| sequence_lpt | independent | overloaded | policy | total_planned_start | 50 | -21.037 [-36.063, -6.861] |
| sequence_lpt | equal_cohort_average | overloaded | policy | total_planned_start | 100 | -24.045 [-35.254, -13.349] |
| sequence_lpt | reference | equal_scenario_average | policy | total_planned_start | 100 | -31.710 [-42.197, -21.759] |
| sequence_lpt | independent | equal_scenario_average | policy | total_planned_start | 100 | -23.645 [-34.260, -13.234] |
| sequence_lpt | equal_cohort_average | equal_scenario_average | policy | total_planned_start | 200 | -27.677 [-35.041, -20.433] |
| sequence_lpt | reference | ordinary | sensitivity | total_planned_start | 50 | -45.205 [-74.235, -18.312] |
| sequence_lpt | independent | ordinary | sensitivity | total_planned_start | 50 | -40.288 [-71.523, -10.968] |
| sequence_lpt | equal_cohort_average | ordinary | sensitivity | total_planned_start | 100 | -42.747 [-63.788, -22.788] |
| sequence_lpt | reference | overloaded | sensitivity | total_planned_start | 50 | -27.667 [-53.574, -3.007] |
| sequence_lpt | equal_cohort_average | overloaded | sensitivity | total_planned_start | 100 | -21.693 [-39.545, -4.684] |
| sequence_lpt | reference | equal_scenario_average | sensitivity | total_planned_start | 100 | -36.436 [-56.095, -18.431] |
| sequence_lpt | independent | equal_scenario_average | sensitivity | total_planned_start | 100 | -28.003 [-48.050, -9.150] |
| sequence_lpt | equal_cohort_average | equal_scenario_average | sensitivity | total_planned_start | 200 | -32.220 [-45.951, -18.916] |
| sequence_lpt | reference | ordinary | absolute_fixed | total_planned_start | 50 | +128.216 [+105.706, +152.305] |
| sequence_lpt | independent | ordinary | absolute_fixed | total_planned_start | 50 | +161.780 [+130.582, +196.047] |
| sequence_lpt | equal_cohort_average | ordinary | absolute_fixed | total_planned_start | 100 | +144.998 [+125.290, +165.152] |
| sequence_lpt | reference | overloaded | absolute_fixed | total_planned_start | 50 | +126.637 [+94.022, +160.936] |
| sequence_lpt | independent | overloaded | absolute_fixed | total_planned_start | 50 | +138.458 [+99.965, +181.322] |
| sequence_lpt | equal_cohort_average | overloaded | absolute_fixed | total_planned_start | 100 | +132.548 [+106.337, +160.539] |
| sequence_lpt | reference | equal_scenario_average | absolute_fixed | total_planned_start | 100 | +127.427 [+107.228, +147.911] |
| sequence_lpt | independent | equal_scenario_average | absolute_fixed | total_planned_start | 100 | +150.119 [+125.170, +177.546] |
| sequence_lpt | equal_cohort_average | equal_scenario_average | absolute_fixed | total_planned_start | 200 | +138.773 [+122.512, +156.096] |
| sequence_lpt | reference | ordinary | absolute_case_specific | total_planned_start | 50 | +173.422 [+139.195, +209.993] |
| sequence_lpt | independent | ordinary | absolute_case_specific | total_planned_start | 50 | +202.068 [+158.299, +250.041] |
| sequence_lpt | equal_cohort_average | ordinary | absolute_case_specific | total_planned_start | 100 | +187.745 [+160.195, +218.104] |
| sequence_lpt | reference | overloaded | absolute_case_specific | total_planned_start | 50 | +154.304 [+110.377, +199.743] |
| sequence_lpt | independent | overloaded | absolute_case_specific | total_planned_start | 50 | +154.177 [+108.564, +205.780] |
| sequence_lpt | equal_cohort_average | overloaded | absolute_case_specific | total_planned_start | 100 | +154.240 [+122.117, +188.487] |
| sequence_lpt | reference | equal_scenario_average | absolute_case_specific | total_planned_start | 100 | +163.863 [+135.793, +193.041] |
| sequence_lpt | independent | equal_scenario_average | absolute_case_specific | total_planned_start | 100 | +178.122 [+145.916, +212.653] |
| sequence_lpt | equal_cohort_average | equal_scenario_average | absolute_case_specific | total_planned_start | 200 | +170.993 [+149.664, +193.364] |
| sequence_lpt | reference | ordinary | absolute_fixed | total_actual_start | 50 | +174.896 [+117.809, +230.253] |
| sequence_lpt | independent | ordinary | absolute_fixed | total_actual_start | 50 | +181.441 [+133.044, +230.603] |
| sequence_lpt | equal_cohort_average | ordinary | absolute_fixed | total_actual_start | 100 | +178.169 [+140.273, +215.289] |
| sequence_lpt | reference | overloaded | absolute_fixed | total_actual_start | 50 | +190.702 [+125.854, +256.638] |
| sequence_lpt | independent | overloaded | absolute_fixed | total_actual_start | 50 | +228.250 [+143.366, +324.718] |
| sequence_lpt | equal_cohort_average | overloaded | absolute_fixed | total_actual_start | 100 | +209.476 [+154.768, +267.706] |
| sequence_lpt | reference | equal_scenario_average | absolute_fixed | total_actual_start | 100 | +182.799 [+140.384, +225.414] |
| sequence_lpt | independent | equal_scenario_average | absolute_fixed | total_actual_start | 100 | +204.846 [+154.955, +257.578] |
| sequence_lpt | equal_cohort_average | equal_scenario_average | absolute_fixed | total_actual_start | 200 | +193.822 [+160.834, +227.792] |
| sequence_lpt | reference | ordinary | absolute_case_specific | total_actual_start | 50 | +183.767 [+121.509, +246.760] |
| sequence_lpt | independent | ordinary | absolute_case_specific | total_actual_start | 50 | +211.646 [+150.451, +273.721] |
| sequence_lpt | equal_cohort_average | ordinary | absolute_case_specific | total_actual_start | 100 | +197.707 [+154.119, +241.753] |
| sequence_lpt | reference | overloaded | absolute_case_specific | total_actual_start | 50 | +167.623 [+114.283, +221.136] |
| sequence_lpt | independent | overloaded | absolute_case_specific | total_actual_start | 50 | +183.889 [+112.982, +261.795] |
| sequence_lpt | equal_cohort_average | overloaded | absolute_case_specific | total_actual_start | 100 | +175.756 [+130.580, +222.794] |
| sequence_lpt | reference | equal_scenario_average | absolute_case_specific | total_actual_start | 100 | +175.695 [+135.058, +217.508] |
| sequence_lpt | independent | equal_scenario_average | absolute_case_specific | total_actual_start | 100 | +197.768 [+150.771, +246.824] |
| sequence_lpt | equal_cohort_average | equal_scenario_average | absolute_case_specific | total_actual_start | 200 | +186.731 [+155.597, +218.577] |
| sequence_lpt | reference | ordinary | policy | mean_planned_start | 50 | -4.546 [-6.219, -2.982] |
| sequence_lpt | independent | ordinary | policy | mean_planned_start | 50 | -3.282 [-5.146, -1.414] |
| sequence_lpt | equal_cohort_average | ordinary | policy | mean_planned_start | 100 | -3.914 [-5.137, -2.686] |
| sequence_lpt | reference | overloaded | policy | mean_planned_start | 50 | -3.382 [-5.427, -1.423] |
| sequence_lpt | independent | overloaded | policy | mean_planned_start | 50 | -2.630 [-4.508, -0.858] |
| sequence_lpt | equal_cohort_average | overloaded | policy | mean_planned_start | 100 | -3.006 [-4.407, -1.669] |
| sequence_lpt | reference | equal_scenario_average | policy | mean_planned_start | 100 | -3.964 [-5.275, -2.720] |
| sequence_lpt | independent | equal_scenario_average | policy | mean_planned_start | 100 | -2.956 [-4.282, -1.654] |
| sequence_lpt | equal_cohort_average | equal_scenario_average | policy | mean_planned_start | 200 | -3.460 [-4.380, -2.554] |
| sequence_lpt | reference | ordinary | sensitivity | mean_planned_start | 50 | -5.651 [-9.279, -2.289] |
| sequence_lpt | independent | ordinary | sensitivity | mean_planned_start | 50 | -5.036 [-8.940, -1.371] |
| sequence_lpt | equal_cohort_average | ordinary | sensitivity | mean_planned_start | 100 | -5.343 [-7.973, -2.848] |
| sequence_lpt | reference | overloaded | sensitivity | mean_planned_start | 50 | -3.458 [-6.697, -0.376] |
| sequence_lpt | equal_cohort_average | overloaded | sensitivity | mean_planned_start | 100 | -2.712 [-4.943, -0.585] |
| sequence_lpt | reference | equal_scenario_average | sensitivity | mean_planned_start | 100 | -4.554 [-7.012, -2.304] |
| sequence_lpt | independent | equal_scenario_average | sensitivity | mean_planned_start | 100 | -3.500 [-6.006, -1.144] |
| sequence_lpt | equal_cohort_average | equal_scenario_average | sensitivity | mean_planned_start | 200 | -4.027 [-5.744, -2.365] |
| sequence_lpt | reference | ordinary | absolute_fixed | mean_planned_start | 50 | +16.027 [+13.213, +19.038] |
| sequence_lpt | independent | ordinary | absolute_fixed | mean_planned_start | 50 | +20.223 [+16.323, +24.506] |
| sequence_lpt | equal_cohort_average | ordinary | absolute_fixed | mean_planned_start | 100 | +18.125 [+15.661, +20.644] |
| sequence_lpt | reference | overloaded | absolute_fixed | mean_planned_start | 50 | +15.830 [+11.753, +20.117] |
| sequence_lpt | independent | overloaded | absolute_fixed | mean_planned_start | 50 | +17.307 [+12.496, +22.665] |
| sequence_lpt | equal_cohort_average | overloaded | absolute_fixed | mean_planned_start | 100 | +16.568 [+13.292, +20.067] |
| sequence_lpt | reference | equal_scenario_average | absolute_fixed | mean_planned_start | 100 | +15.928 [+13.403, +18.489] |
| sequence_lpt | independent | equal_scenario_average | absolute_fixed | mean_planned_start | 100 | +18.765 [+15.646, +22.193] |
| sequence_lpt | equal_cohort_average | equal_scenario_average | absolute_fixed | mean_planned_start | 200 | +17.347 [+15.314, +19.512] |
| sequence_lpt | reference | ordinary | absolute_case_specific | mean_planned_start | 50 | +21.678 [+17.399, +26.249] |
| sequence_lpt | independent | ordinary | absolute_case_specific | mean_planned_start | 50 | +25.259 [+19.787, +31.255] |
| sequence_lpt | equal_cohort_average | ordinary | absolute_case_specific | mean_planned_start | 100 | +23.468 [+20.024, +27.263] |
| sequence_lpt | reference | overloaded | absolute_case_specific | mean_planned_start | 50 | +19.288 [+13.797, +24.968] |
| sequence_lpt | independent | overloaded | absolute_case_specific | mean_planned_start | 50 | +19.272 [+13.570, +25.723] |
| sequence_lpt | equal_cohort_average | overloaded | absolute_case_specific | mean_planned_start | 100 | +19.280 [+15.265, +23.561] |
| sequence_lpt | reference | equal_scenario_average | absolute_case_specific | mean_planned_start | 100 | +20.483 [+16.974, +24.130] |
| sequence_lpt | independent | equal_scenario_average | absolute_case_specific | mean_planned_start | 100 | +22.265 [+18.240, +26.582] |
| sequence_lpt | equal_cohort_average | equal_scenario_average | absolute_case_specific | mean_planned_start | 200 | +21.374 [+18.708, +24.170] |
