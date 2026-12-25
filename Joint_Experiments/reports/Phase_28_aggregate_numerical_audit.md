# Phase 28 — Aggregate numerical audit

Audit date: 2026-12-25  
**Result: PASS for the submitted aggregate evidence and the integrated report.**  
Scope: 12-file audit input ZIP, previous aggregate P2 results and both newly completed Phase 28 validation extensions.

This is a separate aggregate-level audit, not a rerun of fitting or patient-level bootstrap. No original patient records, individual predictions, model binaries, resample draws or held-out test results were present or used. The two analysis configurations and the prior run logs provide execution provenance; the audit does not independently establish the input dataset contents, training or resampling correctness from scratch. The bootstrap confidence endpoints themselves are imported from the verified output CSVs; their numerical consistency, direction, complementary relationship and transcription were checked, but they were not re-estimated.

## Input integrity

ZIP: `P28_audit_inputs_20261225_202542.zip`  
ZIP SHA256: `859074707fe6ec39853377eba706b4bc944a7b2da66122a7f980ffa935f5d7b5`

- Exactly 12 unique expected entries; ZIP CRC check passed.
- All seven fresh Phase 28 files matched the SHA256 values the researcher previously supplied from their local terminal.
- The four earlier payloads matched their checksums in the included prior archive manifest. The previous report also matched the separately supplied 21 December digest. The included checksum manifest itself has no independently supplied earlier digest.
- Both new configuration files' input/script fingerprints agreed with the recorded frozen dataset/reference hashes, delivered script digests and archived checksum manifest. This compares reported fingerprints; the source scripts, frozen data and all earlier artifact files were not themselves included in this package.

| Input file | SHA256 | Check |
| --- | --- | --- |
| xgboost/analysis_config.json | 8bf4a732886338fdcbae74204c5b89ac03a50ba3f6d97c192e12df38ff3bbe7a | Recorded terminal hash matches |
| xgboost/paired_contrasts.csv | 41b2c49f5e30a48d76cc09a87336eb4e0efe401b1a4812d5a7b35538495f7f7e | Recorded terminal hash matches |
| xgboost/selected_metrics.csv | d434df6a259c47908049a825dae1d8d00cce28daf5b3e86cbf3e4371f7c4d5e9 | Recorded terminal hash matches |
| duration_720/analysis_config.json | 0e9b89fa23088d295c5e5e4bced93c19a92a2fcefda074773d31d358e39a4498 | Recorded terminal hash matches |
| duration_720/bootstrap_diagnostics.csv | c5fc4a73f2e0a82e9103654a54f13d724ff9abf11ae5ed614dd43da5f61b5ac0 | Recorded terminal hash matches |
| duration_720/evaluation_metrics.csv | 3dc5349d3114b2ea0c05df1c6f139e61392165820af0db0db2146f21fba1f137 | Recorded terminal hash matches |
| duration_720/paired_contrasts.csv | a160c2d44d3da0b19ef2ae799d21f207d3c7389cd656081307eef58978b209b0 | Recorded terminal hash matches |
| previous/paired_bootstrap/paired_contrasts.csv | c05f5bfbd24ab55673b1d690055e9c51e77f5abe371434655b3fbfaac6f2e725 | Archived manifest matches |
| previous/complete_case_sensitivity/evaluation_metrics.csv | 626e8201ddd3e17763b06ad3c8340c09b4c3f4eff49259c3966011591c9cd4cd | Archived manifest matches |
| previous/complete_case_sensitivity/paired_contrasts.csv | 11f769bad131cc383cb4981cfe2a05bc64f5fa01887eb816db6e1eb905e526ac | Archived manifest matches |
| previous/reports/P2_prediction_manuscript_conclusions.md | 3e660176d937e5eacf709f1101ae86004a14f5a93a82388b7a5905571f083e6d | Archived manifest matches |
| previous/SHA256SUMS.txt | 2dc4c5d71de6c04e6da6956997d13b40e41d11ca86dcc21dc0f78fcbcb1e4a15 | Manifest present; no independent prior digest |

## Protocol, output and cohort assertions

PASS: Common exploratory validation-only status; feature groups; frozen hyperparameters, versions, target transform, quantile specification and crossing correction; cluster bootstrap cluster, weighting, 10,000 replicates, seed, pointwise confidence level, and no multiplicity adjustment. The input configurations both report no held-out test evaluation and no case-level exports. Phase 28 XGBoost and duration-restricted scripts' recorded SHA256 values match their delivered source digests.

PASS: Cohort counts / unseen-procedure counts on each comparison; Master and duration-restricted panel seed streams; XGBoost zero raw crossings and equality of raw/adjusted loss and exceedance; finite nonnegative levels, bounds of percentages, pairing of rows and intended units.

PASS: Duration sensitivity D1 and previously archived E1 levels agreed; D2 and D3 P1 losses, exceedance, separation and unseen-procedure counts agreed with Peter's published Phase 26 references within published rounding tolerance. Prior Master and XGBoost paired level values agreed with the separately stored evaluation levels, including percent conversion for XGBoost.

PASS: All 50 contrast point estimates (5 previous Master, 5 XGBoost, 20 complete-case, 20 duration restriction) independently computed from aggregate model levels; all 50 confidence interval ordering and zero-inclusion classifications checked. All complementary P90 coverage/exceedance levels, differences and opposite confidence limits agreed.

## Numerical consistency

Tolerance: 1e-10 for full-precision arithmetic agreement; 0.000500001 for comparisons to three-decimal published numbers or table rounding. The table counts are individual numeric checks, not counts of statistically independent estimates.

| Recomputed/compared quantity | Checks | Max absolute difference |
| --- | --- | --- |
| XGB raw versus adjusted | 6 | 0 |
| Complementary level rates | 14 | 1.42108547152e-14 |
| Reproduced E1/D1 levels | 10 | 0 |
| Phase 26 published rounding | 8 | 0.000334741566547 |
| Primary levels versus contrast file | 20 | 4.26325641456e-13 |
| All contrast point estimates | 50 | 2.18738083202e-11 |
| Complementary contrast estimates and bounds | 30 | 5.55111512313e-17 |
| Report rounding | 210 | 0.000496844520942 |

**Results-table transcription:** 210 numeric values in three tables (60 model levels, 90 within-panel estimates/endpoints, 60 sensitivity estimates/endpoints) re-read from the final report and compared to source precision. Maximum absolute rounding error: 0.000496844520942. The P0 values in the discussion are contextual rounded values independently read from Peter's existing Phase 26 report, not raw P0 recalculations. They are outside the 210-cell audit.

## Bootstrap execution diagnostics (as reported by source artifacts)

| Analysis / population | Patients | Replicates valid | Invalid | Audited unit-replicates | Max direct audit error |
| --- | ---: | ---: | ---: | ---: | ---: |
| XGBoost Master | 5,711 | 10,000 | 0 | 3 | 2.09832151654e-14 |
| Duration sensitivity Master | 5,711 | 10,000 | 0 | 6 | 2.49800180541e-15 |
| Duration sensitivity ≤720 | 5,687 | 10,000 | 0 | 6 | 3.94129173742e-15 |

Each diagnostics record passes the execution requirements. These are checks of the recorded run diagnostics, not an independent regeneration of the underlying patient resampling. The prior complete-case source diagnostics were not included in the current ZIP; their original audit remains separate.

## Final scope statement

- Research model training performed during this audit: **False**.
- Held-out test evaluation performed during this audit: **False**.
- Existing research inputs modified: **False**.
- New documents generated: integrated Phase 28 research report and this audit.
- Numerical and provenance assertions above: **PASS**, within the stated aggregate-evidence limits.
- Final model selection, scheduling tests, booking availability approval and data governance are outside this audit.

Report verified: `Phase_28_prediction_robustness_manuscript_conclusions.md`  
Report SHA256: `b7d5e00ec3fff1fd267fd0bc88973cfbe750adddae9bf1080e27476df921ada0`
