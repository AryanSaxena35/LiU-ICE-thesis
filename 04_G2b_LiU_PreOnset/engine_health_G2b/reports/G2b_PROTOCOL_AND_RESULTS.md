# G2b — Independent LiU-ICE pre-onset evaluation protocol

## Scope and execution

Only LiU-ICE. No Toyota/VED access; no CNN/GRU training; no added diagnostic architectures.
- **Status:** EXECUTED
- Original ZIP SHA-256: `c35b3696a2e56709e4497c7af130b4daf3ca5b15b3ff08d85fe7379a3fb95f52`
- Executed four group-disjoint evaluation folds; runtime: 16.331 seconds.
- Models: time-only control; Isolation Forest; Random Forest; nominal-fitted physically motivated airflow regression residual.
- **Primary endpoints:** post-onset event detection, full onset-to-first-alert delay distribution, false alarms per healthy hour with exact Poisson 95% intervals.
- **Threshold:** 1 detected alarm/hour maximum on pooled calibration-only healthy observations: one independent full nominal recording plus the PRE-ONSET of separately allocated 105-magnitude fault recordings. Fault post-onsets and all test data prohibited.
- Alarms: 10 consecutive samples above threshold, then 30-second refractory; event trigger is timestamp of tenth sample. Fault detection requires alarm run BEGIN on/after onset; runs starting pre-onset and triggering later are excluded.
- **Explicit caution:** “1 alarm/hour” is an empirical training/calibration budget, **not** a proven false-alarm rate. Calibration exposure is under an hour, so zero events is required; measured uncertainty is large.

## 1. Comparison — time-only included in EVERY fold

| Fold | Model | Faults detected ever | Event delay median (s, detected only) | Held-out healthy alarms/hour | 95% Poisson CI (alarms/hour) | Calibration alarms |
|---|---|---:|---:|---:|---|---:|
| LONO_1_ftp75city2_NF | time_only | 0/13 | — | 0.00 | [0.00, 5.40] | 0 |
| LONO_1_ftp75city2_NF | isolation_forest | 0/13 | — | 0.00 | [0.00, 5.40] | 0 |
| LONO_1_ftp75city2_NF | random_forest | 1/13 | 530.99 | 1.46 | [0.04, 8.16] | 0 |
| LONO_1_ftp75city2_NF | maf_rpm_map_throttle_residual | 3/13 | 837.50 | 0.00 | [0.00, 5.40] | 0 |
| LONO_2_wltp_NF | time_only | 0/13 | — | 0.00 | [0.00, 3.92] | 0 |
| LONO_2_wltp_NF | isolation_forest | 0/13 | — | 0.00 | [0.00, 3.92] | 0 |
| LONO_2_wltp_NF | random_forest | 0/13 | — | 0.00 | [0.00, 3.92] | 0 |
| LONO_2_wltp_NF | maf_rpm_map_throttle_residual | 4/13 | 737.40 | 0.00 | [0.00, 3.92] | 0 |
| LONO_3_wltp_NF_2 | time_only | 3/13 | 1680.94 | 1.06 | [0.03, 5.90] | 0 |
| LONO_3_wltp_NF_2 | isolation_forest | 4/13 | 716.73 | 9.54 | [4.36, 18.11] | 0 |
| LONO_3_wltp_NF_2 | random_forest | 0/13 | — | 0.00 | [0.00, 3.91] | 0 |
| LONO_3_wltp_NF_2 | maf_rpm_map_throttle_residual | 4/13 | 737.40 | 0.00 | [0.00, 3.91] | 0 |
| CYCLE_WLTP_to_FTP75 | time_only | 0/18 | — | 0.00 | [0.00, 4.27] | 0 |
| CYCLE_WLTP_to_FTP75 | isolation_forest | 0/18 | — | 0.00 | [0.00, 4.27] | 0 |
| CYCLE_WLTP_to_FTP75 | random_forest | 8/18 | 241.27 | 0.00 | [0.00, 4.27] | 0 |
| CYCLE_WLTP_to_FTP75 | maf_rpm_map_throttle_residual | 0/18 | — | 0.00 | [0.00, 4.27] | 0 |

## 2. Leave-one-nominal-out uncertainty (all three unique full nominal recordings)

| Model | Total nominal alarms | Total distinct nominal hours | Rate/hour | Approx. exact 95% Poisson CI |
|---|---:|---:|---:|---|
| time_only | 1 | 1.245 | 0.80 | [0.02, 4.47] |
| isolation_forest | 9 | 1.245 | 7.23 | [3.30, 13.72] |
| random_forest | 0 | 1.245 | 0.00 | [0.00, 2.96] |
| maf_rpm_map_throttle_residual | 0 | 1.245 | 0.00 | [0.00, 2.96] |

Nominal exposure here counts each of the three whole nominal recordings ONCE as a held-out test, across three separate model-fitting rotations. The same 13 fault-test recordings are reused across LONO folds; **their repeated outcomes are correlated and must not be treated as 39 independent fault scenarios.**
Poisson intervals assume independent alarm arrivals and do not correct for dependence within a recording or between shared drive cycles.

## 3. Full detection-delay distributions (no 60-second cutoff)

The tables below include ALL detected post-onset delays regardless of size. Undetected faults are right-censored at the end of the recording, and are always included in the denominator.

| Fold | Model | Detected/missed | Minimum (s) | 25th (s) | Median (s) | 75th (s) | Maximum (s) | All detected delays (seconds) |
|---|---|---|---:|---:|---:|---:|---:|---|
| LONO_1_ftp75city2_NF | time_only | 0/13 | — | — | — | — | — | none |
| LONO_1_ftp75city2_NF | isolation_forest | 0/13 | — | — | — | — | — | none |
| LONO_1_ftp75city2_NF | random_forest | 1/12 | 530.99 | 530.99 | 530.99 | 530.99 | 530.99 | 531.0 |
| LONO_1_ftp75city2_NF | maf_rpm_map_throttle_residual | 3/10 | 139.70 | 488.60 | 837.50 | 840.57 | 843.64 | 843.6, 837.5, 139.7 |
| LONO_2_wltp_NF | time_only | 0/13 | — | — | — | — | — | none |
| LONO_2_wltp_NF | isolation_forest | 0/13 | — | — | — | — | — | none |
| LONO_2_wltp_NF | random_forest | 0/13 | — | — | — | — | — | none |
| LONO_2_wltp_NF | maf_rpm_map_throttle_residual | 4/9 | 139.70 | 512.90 | 737.40 | 839.04 | 843.64 | 843.6, 837.5, 637.3, 139.7 |
| LONO_3_wltp_NF_2 | time_only | 3/10 | 1679.26 | 1680.10 | 1680.94 | 1681.20 | 1681.45 | 1680.9, 1679.3, 1681.5 |
| LONO_3_wltp_NF_2 | isolation_forest | 4/9 | 154.25 | 399.31 | 716.73 | 952.88 | 954.15 | 952.5, 481.0, 954.2, 154.3 |
| LONO_3_wltp_NF_2 | random_forest | 0/13 | — | — | — | — | — | none |
| LONO_3_wltp_NF_2 | maf_rpm_map_throttle_residual | 4/9 | 139.70 | 512.90 | 737.40 | 839.04 | 843.64 | 843.6, 837.5, 637.3, 139.7 |
| CYCLE_WLTP_to_FTP75 | time_only | 0/18 | — | — | — | — | — | none |
| CYCLE_WLTP_to_FTP75 | isolation_forest | 0/18 | — | — | — | — | — | none |
| CYCLE_WLTP_to_FTP75 | random_forest | 8/10 | 31.01 | 155.67 | 241.27 | 346.56 | 548.69 | 31.0, 369.8, 187.2, 295.4, 90.0, 338.8, 548.7, 177.6 |
| CYCLE_WLTP_to_FTP75 | maf_rpm_map_throttle_residual | 0/18 | — | — | — | — | — | none |

### Detection by fault family (each fold and model)

| Fold | Model | Fault family | Detected/tested | Delay median (s) | Missed |
|---|---|---|---:|---:|---:|
| LONO_1_ftp75city2_NF | time_only | iml | 0/1 | — | 1 |
| LONO_1_ftp75city2_NF | time_only | pic | 0/4 | — | 4 |
| LONO_1_ftp75city2_NF | time_only | pim | 0/4 | — | 4 |
| LONO_1_ftp75city2_NF | time_only | waf | 0/4 | — | 4 |
| LONO_1_ftp75city2_NF | isolation_forest | iml | 0/1 | — | 1 |
| LONO_1_ftp75city2_NF | isolation_forest | pic | 0/4 | — | 4 |
| LONO_1_ftp75city2_NF | isolation_forest | pim | 0/4 | — | 4 |
| LONO_1_ftp75city2_NF | isolation_forest | waf | 0/4 | — | 4 |
| LONO_1_ftp75city2_NF | random_forest | iml | 0/1 | — | 1 |
| LONO_1_ftp75city2_NF | random_forest | pic | 0/4 | — | 4 |
| LONO_1_ftp75city2_NF | random_forest | pim | 0/4 | — | 4 |
| LONO_1_ftp75city2_NF | random_forest | waf | 1/4 | 530.99 | 3 |
| LONO_1_ftp75city2_NF | maf_rpm_map_throttle_residual | iml | 0/1 | — | 1 |
| LONO_1_ftp75city2_NF | maf_rpm_map_throttle_residual | pic | 2/4 | 840.57 | 2 |
| LONO_1_ftp75city2_NF | maf_rpm_map_throttle_residual | pim | 0/4 | — | 4 |
| LONO_1_ftp75city2_NF | maf_rpm_map_throttle_residual | waf | 1/4 | 139.70 | 3 |
| LONO_2_wltp_NF | time_only | iml | 0/1 | — | 1 |
| LONO_2_wltp_NF | time_only | pic | 0/4 | — | 4 |
| LONO_2_wltp_NF | time_only | pim | 0/4 | — | 4 |
| LONO_2_wltp_NF | time_only | waf | 0/4 | — | 4 |
| LONO_2_wltp_NF | isolation_forest | iml | 0/1 | — | 1 |
| LONO_2_wltp_NF | isolation_forest | pic | 0/4 | — | 4 |
| LONO_2_wltp_NF | isolation_forest | pim | 0/4 | — | 4 |
| LONO_2_wltp_NF | isolation_forest | waf | 0/4 | — | 4 |
| LONO_2_wltp_NF | random_forest | iml | 0/1 | — | 1 |
| LONO_2_wltp_NF | random_forest | pic | 0/4 | — | 4 |
| LONO_2_wltp_NF | random_forest | pim | 0/4 | — | 4 |
| LONO_2_wltp_NF | random_forest | waf | 0/4 | — | 4 |
| LONO_2_wltp_NF | maf_rpm_map_throttle_residual | iml | 0/1 | — | 1 |
| LONO_2_wltp_NF | maf_rpm_map_throttle_residual | pic | 2/4 | 840.57 | 2 |
| LONO_2_wltp_NF | maf_rpm_map_throttle_residual | pim | 1/4 | 637.29 | 3 |
| LONO_2_wltp_NF | maf_rpm_map_throttle_residual | waf | 1/4 | 139.70 | 3 |
| LONO_3_wltp_NF_2 | time_only | iml | 0/1 | — | 1 |
| LONO_3_wltp_NF_2 | time_only | pic | 1/4 | 1680.94 | 3 |
| LONO_3_wltp_NF_2 | time_only | pim | 2/4 | 1680.35 | 2 |
| LONO_3_wltp_NF_2 | time_only | waf | 0/4 | — | 4 |
| LONO_3_wltp_NF_2 | isolation_forest | iml | 0/1 | — | 1 |
| LONO_3_wltp_NF_2 | isolation_forest | pic | 1/4 | 952.46 | 3 |
| LONO_3_wltp_NF_2 | isolation_forest | pim | 1/4 | 481.00 | 3 |
| LONO_3_wltp_NF_2 | isolation_forest | waf | 2/4 | 554.20 | 2 |
| LONO_3_wltp_NF_2 | random_forest | iml | 0/1 | — | 1 |
| LONO_3_wltp_NF_2 | random_forest | pic | 0/4 | — | 4 |
| LONO_3_wltp_NF_2 | random_forest | pim | 0/4 | — | 4 |
| LONO_3_wltp_NF_2 | random_forest | waf | 0/4 | — | 4 |
| LONO_3_wltp_NF_2 | maf_rpm_map_throttle_residual | iml | 0/1 | — | 1 |
| LONO_3_wltp_NF_2 | maf_rpm_map_throttle_residual | pic | 2/4 | 840.57 | 2 |
| LONO_3_wltp_NF_2 | maf_rpm_map_throttle_residual | pim | 1/4 | 637.29 | 3 |
| LONO_3_wltp_NF_2 | maf_rpm_map_throttle_residual | waf | 1/4 | 139.70 | 3 |
| CYCLE_WLTP_to_FTP75 | time_only | pic | 0/6 | — | 6 |
| CYCLE_WLTP_to_FTP75 | time_only | pim | 0/6 | — | 6 |
| CYCLE_WLTP_to_FTP75 | time_only | waf | 0/6 | — | 6 |
| CYCLE_WLTP_to_FTP75 | isolation_forest | pic | 0/6 | — | 6 |
| CYCLE_WLTP_to_FTP75 | isolation_forest | pim | 0/6 | — | 6 |
| CYCLE_WLTP_to_FTP75 | isolation_forest | waf | 0/6 | — | 6 |
| CYCLE_WLTP_to_FTP75 | random_forest | pic | 1/6 | 31.01 | 5 |
| CYCLE_WLTP_to_FTP75 | random_forest | pim | 2/6 | 278.47 | 4 |
| CYCLE_WLTP_to_FTP75 | random_forest | waf | 5/6 | 295.37 | 1 |
| CYCLE_WLTP_to_FTP75 | maf_rpm_map_throttle_residual | pic | 0/6 | — | 6 |
| CYCLE_WLTP_to_FTP75 | maf_rpm_map_throttle_residual | pim | 0/6 | — | 6 |
| CYCLE_WLTP_to_FTP75 | maf_rpm_map_throttle_residual | waf | 0/6 | — | 6 |

### Detection by held-out fault magnitude (each fold and model)

| Fold | Model | Magnitude | Detected/tested | Delay median (s) | Missed |
|---|---|---|---:|---:|---:|
| LONO_1_ftp75city2_NF | time_only | 110 | 0/6 | — | 6 |
| LONO_1_ftp75city2_NF | time_only | 115 | 0/6 | — | 6 |
| LONO_1_ftp75city2_NF | time_only | 6mm | 0/1 | — | 1 |
| LONO_1_ftp75city2_NF | isolation_forest | 110 | 0/6 | — | 6 |
| LONO_1_ftp75city2_NF | isolation_forest | 115 | 0/6 | — | 6 |
| LONO_1_ftp75city2_NF | isolation_forest | 6mm | 0/1 | — | 1 |
| LONO_1_ftp75city2_NF | random_forest | 110 | 0/6 | — | 6 |
| LONO_1_ftp75city2_NF | random_forest | 115 | 1/6 | 530.99 | 5 |
| LONO_1_ftp75city2_NF | random_forest | 6mm | 0/1 | — | 1 |
| LONO_1_ftp75city2_NF | maf_rpm_map_throttle_residual | 110 | 2/6 | 491.67 | 4 |
| LONO_1_ftp75city2_NF | maf_rpm_map_throttle_residual | 115 | 1/6 | 837.50 | 5 |
| LONO_1_ftp75city2_NF | maf_rpm_map_throttle_residual | 6mm | 0/1 | — | 1 |
| LONO_2_wltp_NF | time_only | 110 | 0/6 | — | 6 |
| LONO_2_wltp_NF | time_only | 115 | 0/6 | — | 6 |
| LONO_2_wltp_NF | time_only | 6mm | 0/1 | — | 1 |
| LONO_2_wltp_NF | isolation_forest | 110 | 0/6 | — | 6 |
| LONO_2_wltp_NF | isolation_forest | 115 | 0/6 | — | 6 |
| LONO_2_wltp_NF | isolation_forest | 6mm | 0/1 | — | 1 |
| LONO_2_wltp_NF | random_forest | 110 | 0/6 | — | 6 |
| LONO_2_wltp_NF | random_forest | 115 | 0/6 | — | 6 |
| LONO_2_wltp_NF | random_forest | 6mm | 0/1 | — | 1 |
| LONO_2_wltp_NF | maf_rpm_map_throttle_residual | 110 | 2/6 | 491.67 | 4 |
| LONO_2_wltp_NF | maf_rpm_map_throttle_residual | 115 | 2/6 | 737.40 | 4 |
| LONO_2_wltp_NF | maf_rpm_map_throttle_residual | 6mm | 0/1 | — | 1 |
| LONO_3_wltp_NF_2 | time_only | 110 | 2/6 | 1680.10 | 4 |
| LONO_3_wltp_NF_2 | time_only | 115 | 1/6 | 1681.45 | 5 |
| LONO_3_wltp_NF_2 | time_only | 6mm | 0/1 | — | 1 |
| LONO_3_wltp_NF_2 | isolation_forest | 110 | 2/6 | 717.58 | 4 |
| LONO_3_wltp_NF_2 | isolation_forest | 115 | 2/6 | 553.36 | 4 |
| LONO_3_wltp_NF_2 | isolation_forest | 6mm | 0/1 | — | 1 |
| LONO_3_wltp_NF_2 | random_forest | 110 | 0/6 | — | 6 |
| LONO_3_wltp_NF_2 | random_forest | 115 | 0/6 | — | 6 |
| LONO_3_wltp_NF_2 | random_forest | 6mm | 0/1 | — | 1 |
| LONO_3_wltp_NF_2 | maf_rpm_map_throttle_residual | 110 | 2/6 | 491.67 | 4 |
| LONO_3_wltp_NF_2 | maf_rpm_map_throttle_residual | 115 | 2/6 | 737.40 | 4 |
| LONO_3_wltp_NF_2 | maf_rpm_map_throttle_residual | 6mm | 0/1 | — | 1 |
| CYCLE_WLTP_to_FTP75 | time_only | 085 | 0/3 | — | 3 |
| CYCLE_WLTP_to_FTP75 | time_only | 090 | 0/3 | — | 3 |
| CYCLE_WLTP_to_FTP75 | time_only | 095 | 0/3 | — | 3 |
| CYCLE_WLTP_to_FTP75 | time_only | 105 | 0/3 | — | 3 |
| CYCLE_WLTP_to_FTP75 | time_only | 110 | 0/3 | — | 3 |
| CYCLE_WLTP_to_FTP75 | time_only | 115 | 0/3 | — | 3 |
| CYCLE_WLTP_to_FTP75 | isolation_forest | 085 | 0/3 | — | 3 |
| CYCLE_WLTP_to_FTP75 | isolation_forest | 090 | 0/3 | — | 3 |
| CYCLE_WLTP_to_FTP75 | isolation_forest | 095 | 0/3 | — | 3 |
| CYCLE_WLTP_to_FTP75 | isolation_forest | 105 | 0/3 | — | 3 |
| CYCLE_WLTP_to_FTP75 | isolation_forest | 110 | 0/3 | — | 3 |
| CYCLE_WLTP_to_FTP75 | isolation_forest | 115 | 0/3 | — | 3 |
| CYCLE_WLTP_to_FTP75 | random_forest | 085 | 2/3 | 200.39 | 1 |
| CYCLE_WLTP_to_FTP75 | random_forest | 090 | 1/3 | 295.37 | 2 |
| CYCLE_WLTP_to_FTP75 | random_forest | 095 | 2/3 | 138.56 | 1 |
| CYCLE_WLTP_to_FTP75 | random_forest | 105 | 1/3 | 338.83 | 2 |
| CYCLE_WLTP_to_FTP75 | random_forest | 110 | 1/3 | 548.69 | 2 |
| CYCLE_WLTP_to_FTP75 | random_forest | 115 | 1/3 | 177.57 | 2 |
| CYCLE_WLTP_to_FTP75 | maf_rpm_map_throttle_residual | 085 | 0/3 | — | 3 |
| CYCLE_WLTP_to_FTP75 | maf_rpm_map_throttle_residual | 090 | 0/3 | — | 3 |
| CYCLE_WLTP_to_FTP75 | maf_rpm_map_throttle_residual | 095 | 0/3 | — | 3 |
| CYCLE_WLTP_to_FTP75 | maf_rpm_map_throttle_residual | 105 | 0/3 | — | 3 |
| CYCLE_WLTP_to_FTP75 | maf_rpm_map_throttle_residual | 110 | 0/3 | — | 3 |
| CYCLE_WLTP_to_FTP75 | maf_rpm_map_throttle_residual | 115 | 0/3 | — | 3 |

Complete P10/P25/P50/P75/P90, minimum/maximum, every recorded delay, cycle groups and per-recording alarm counts: `reports/G2b_delay_distributions_by_family_magnitude_cycle.csv`, `reports/G2b_per_recording.csv` and `reports/G2b_executed_metrics.json`.

## 4. Nominal-fitted airflow residual distributions

Residual: measured MAF minus fitted MAF, where fitted MAF is a regularized linear function of RPM, MAP, throttle, RPM×MAP, RPM×throttle and MAP×throttle. The fit uses only **training full nominal + training-fault pre-onset healthy segments**. No test or calibration data are used to fit or scale it.
This is a physically motivated, empirical **air-path proxy**, not a calibrated first-principles engine physics model.

| Fold | Segment | N | Signed residual mean | Signed residual median | 5th percentile | 95th percentile |
|---|---|---:|---:|---:|---:|---:|
| LONO_1_ftp75city2_NF | train_healthy | 84439 | 6.73712e-05 | -4.3089e-05 | -0.00133335 | 0.00171318 |
| LONO_1_ftp75city2_NF | calibration_healthy | 51040 | 0.000130745 | -1.31665e-06 | -0.00144872 | 0.0025421 |
| LONO_1_ftp75city2_NF | test_healthy | 49177 | 4.89345e-05 | -2.77718e-06 | -0.000998821 | 0.000886535 |
| LONO_1_ftp75city2_NF | test_post_fault | 325919 | 7.11094e-05 | -4.74848e-05 | -0.00214921 | 0.00327854 |
| LONO_2_wltp_NF | train_healthy | 65794 | 4.02758e-05 | -6.42989e-06 | -0.000887889 | 0.000872814 |
| LONO_2_wltp_NF | calibration_healthy | 51040 | 3.2743e-05 | -7.99054e-06 | -0.00132055 | 0.00206716 |
| LONO_2_wltp_NF | test_healthy | 67822 | 1.82094e-05 | -4.31696e-05 | -0.00125662 | 0.00165162 |
| LONO_2_wltp_NF | test_post_fault | 325919 | -6.01261e-06 | -5.37202e-05 | -0.0020308 | 0.00301557 |
| LONO_3_wltp_NF_2 | train_healthy | 65794 | 4.02758e-05 | -6.42989e-06 | -0.000887889 | 0.000872814 |
| LONO_3_wltp_NF_2 | calibration_healthy | 50925 | 2.1611e-05 | -4.62506e-05 | -0.00137804 | 0.00207231 |
| LONO_3_wltp_NF_2 | test_healthy | 67937 | 2.65785e-05 | -1.60275e-05 | -0.00119919 | 0.00162464 |
| LONO_3_wltp_NF_2 | test_post_fault | 325919 | -6.01261e-06 | -5.37202e-05 | -0.0020308 | 0.00301557 |
| CYCLE_WLTP_to_FTP75 | train_healthy | 61964 | 6.98602e-06 | -3.39525e-05 | -0.0015604 | 0.00185736 |
| CYCLE_WLTP_to_FTP75 | calibration_healthy | 43493 | 9.99173e-06 | -8.06397e-06 | -0.00164476 | 0.00221429 |
| CYCLE_WLTP_to_FTP75 | test_healthy | 62188 | -0.000652737 | -0.00020053 | -0.00329414 | 0.000514413 |
| CYCLE_WLTP_to_FTP75 | test_post_fault | 270901 | -0.000379237 | -0.000185319 | -0.00231713 | 0.00084552 |

Distribution plot (first LONO rotation; display only clipped at the overall 99.5th absolute residual percentile; full untrimmed numeric quantiles below): `reports/G2b_MAF_residual_distribution.png`. Numerical 1st, 5th, 25th, 50th, 75th, 95th, 99th percentiles, means and SDs for every fold are in `reports/G2b_residual_distribution_summary.csv`.

The plotted values are not independent observations; most measurements originate from repeated samples along a small number of scripted driving traces.

## 5. Exact fault-magnitude and driving-cycle split identities

Each recording appears in only one of model-training, alarm-calibration or test within a fold. A calibration fault recording contributes ONLY its source-verified pre-onset samples. Its post-onset samples never enter any model fitting, calibration or test evaluation.

### `LONO_1_ftp75city2_NF` — fault_magnitude_holdout

- Train full nominal (1): `wltp_NF`
- Model-training fault recordings (19; pre- and post-onset from TRAIN only): `ftp75city2_f_pic_085, ftp75city2_f_pic_090, ftp75city2_f_pic_095, ftp75city2_f_pim_085, ftp75city2_f_pim_090, ftp75city2_f_pim_095, ftp75city2_f_waf_085, ftp75city2_f_waf_090, ftp75city2_f_waf_095, wltp_f_iml_4mm, wltp_f_pic_085, wltp_f_pic_090, wltp_f_pic_095, wltp_f_pim_085, wltp_f_pim_090, wltp_f_pim_095, wltp_f_waf_085, wltp_f_waf_090, wltp_f_waf_095`
- Calibration full nominal (1): `wltp_NF_2`
- Calibration PRE-ONSET-only fault recordings (6): `ftp75city2_f_pic_105, ftp75city2_f_pim_105, ftp75city2_f_waf_105, wltp_f_pic_105, wltp_f_pim_105, wltp_f_waf_105`
- Test full nominal (1): `ftp75city2_NF`
- Test fault recordings (13; full recording reserved): `ftp75city2_f_pic_110, ftp75city2_f_pic_115, ftp75city2_f_pim_110, ftp75city2_f_pim_115, ftp75city2_f_waf_110, ftp75city2_f_waf_115, wltp_f_iml_6mm, wltp_f_pic_110, wltp_f_pic_115, wltp_f_pim_110, wltp_f_pim_115, wltp_f_waf_110, wltp_f_waf_115`

### `LONO_2_wltp_NF` — fault_magnitude_holdout

- Train full nominal (1): `ftp75city2_NF`
- Model-training fault recordings (19; pre- and post-onset from TRAIN only): `ftp75city2_f_pic_085, ftp75city2_f_pic_090, ftp75city2_f_pic_095, ftp75city2_f_pim_085, ftp75city2_f_pim_090, ftp75city2_f_pim_095, ftp75city2_f_waf_085, ftp75city2_f_waf_090, ftp75city2_f_waf_095, wltp_f_iml_4mm, wltp_f_pic_085, wltp_f_pic_090, wltp_f_pic_095, wltp_f_pim_085, wltp_f_pim_090, wltp_f_pim_095, wltp_f_waf_085, wltp_f_waf_090, wltp_f_waf_095`
- Calibration full nominal (1): `wltp_NF_2`
- Calibration PRE-ONSET-only fault recordings (6): `ftp75city2_f_pic_105, ftp75city2_f_pim_105, ftp75city2_f_waf_105, wltp_f_pic_105, wltp_f_pim_105, wltp_f_waf_105`
- Test full nominal (1): `wltp_NF`
- Test fault recordings (13; full recording reserved): `ftp75city2_f_pic_110, ftp75city2_f_pic_115, ftp75city2_f_pim_110, ftp75city2_f_pim_115, ftp75city2_f_waf_110, ftp75city2_f_waf_115, wltp_f_iml_6mm, wltp_f_pic_110, wltp_f_pic_115, wltp_f_pim_110, wltp_f_pim_115, wltp_f_waf_110, wltp_f_waf_115`

### `LONO_3_wltp_NF_2` — fault_magnitude_holdout

- Train full nominal (1): `ftp75city2_NF`
- Model-training fault recordings (19; pre- and post-onset from TRAIN only): `ftp75city2_f_pic_085, ftp75city2_f_pic_090, ftp75city2_f_pic_095, ftp75city2_f_pim_085, ftp75city2_f_pim_090, ftp75city2_f_pim_095, ftp75city2_f_waf_085, ftp75city2_f_waf_090, ftp75city2_f_waf_095, wltp_f_iml_4mm, wltp_f_pic_085, wltp_f_pic_090, wltp_f_pic_095, wltp_f_pim_085, wltp_f_pim_090, wltp_f_pim_095, wltp_f_waf_085, wltp_f_waf_090, wltp_f_waf_095`
- Calibration full nominal (1): `wltp_NF`
- Calibration PRE-ONSET-only fault recordings (6): `ftp75city2_f_pic_105, ftp75city2_f_pim_105, ftp75city2_f_waf_105, wltp_f_pic_105, wltp_f_pim_105, wltp_f_waf_105`
- Test full nominal (1): `wltp_NF_2`
- Test fault recordings (13; full recording reserved): `ftp75city2_f_pic_110, ftp75city2_f_pic_115, ftp75city2_f_pim_110, ftp75city2_f_pim_115, ftp75city2_f_waf_110, ftp75city2_f_waf_115, wltp_f_iml_6mm, wltp_f_pic_110, wltp_f_pic_115, wltp_f_pim_110, wltp_f_pim_115, wltp_f_waf_110, wltp_f_waf_115`

### `CYCLE_WLTP_to_FTP75` — cycle_holdout

- Train full nominal (1): `wltp_NF`
- Model-training fault recordings (10; pre- and post-onset from TRAIN only): `wltp_f_iml_4mm, wltp_f_pic_085, wltp_f_pic_090, wltp_f_pic_095, wltp_f_pim_085, wltp_f_pim_090, wltp_f_pim_095, wltp_f_waf_085, wltp_f_waf_090, wltp_f_waf_095`
- Calibration full nominal (1): `wltp_NF_2`
- Calibration PRE-ONSET-only fault recordings (3): `wltp_f_pic_105, wltp_f_pim_105, wltp_f_waf_105`
- Test full nominal (1): `ftp75city2_NF`
- Test fault recordings (18; full recording reserved): `ftp75city2_f_pic_085, ftp75city2_f_pic_090, ftp75city2_f_pic_095, ftp75city2_f_pic_105, ftp75city2_f_pic_110, ftp75city2_f_pic_115, ftp75city2_f_pim_085, ftp75city2_f_pim_090, ftp75city2_f_pim_095, ftp75city2_f_pim_105, ftp75city2_f_pim_110, ftp75city2_f_pim_115, ftp75city2_f_waf_085, ftp75city2_f_waf_090, ftp75city2_f_waf_095, ftp75city2_f_waf_105, ftp75city2_f_waf_110, ftp75city2_f_waf_115`

## 6. Scientific verdict

**sensor-based detection not demonstrated**.

The empirical 1/hour threshold calibration was successful on eligible calibration healthy segments, but this did not generalize consistently to independent healthy test intervals. Fault detections are uneven and often delayed by hundreds of seconds. In one rotation, the time-only baseline also fires very late (>1,600 seconds), demonstrating why any post-onset detection should not be interpreted as useful early diagnosis.
The WLTP→FTP75 holdout yielded 8/18 post-onset fault events detected by RF, with an observed zero held-out healthy alarm rate, but the 95% upper confidence bound remains >1 alarm/hour. It is an isolated exploratory result, not validated operational superiority.
The fitting of RF necessarily uses fault-labeled TRAIN recordings; the calibration of EVERY model threshold (including RF) uses only healthy nominal and pre-onset calibration segments. No labelled fault period enters threshold tuning.

## 7. Implementation / execution / validation status

| Requested item | Code implemented | Actually executed | Result validated |
|---|---|---|---|
| Pre-onset train/calibration source grouping without leakage | YES | YES | YES — checked recording IDs and strict onset masks |
| 1/h budget from healthy-only calibration and Poisson uncertainty | YES | YES | PARTIAL — empirical calibration achieved, population-rate guarantee NOT established |
| Full delays and misses, by family/magnitude/cycle/recording | YES | YES | YES — internally verified timestamps and partition integrity; small data limits inference |
| MAF ~ f(RPM, MAP, throttle) fitted on healthy data and distributions | YES | YES | YES as executed empirical residual; NOT validated as mechanical fault indicator |
| Time-only in every comparison | YES | YES | YES as a control, NOT proof of sensor superiority |
| Reliable sensor-based diagnosis vs time-only | — | Compared | NOT DEMONSTRATED |

## 8. Reproduction

Run from this repository root and provide the ORIGINAL LiU-ICE `trainingdata.zip` (not distributed in package):

```powershell
python -m pip install -r requirements.txt
$env:LIU_DATA_ZIP="C:\data\trainingdata.zip"
python -m unittest discover -s tests -v
python -u scripts/run_g2b.py --data-zip "C:\data\trainingdata.zip"
python scripts/build_report.py
python -m unittest discover -s tests -v
```

Exact captured stdout: `artifacts/logs/G2b_training_and_evaluation.log` and `artifacts/logs/G2b_unit_tests.log`.
No previous G1, G2, Toyota, VED, CNN/GRU, or dashboard artifacts were modified.
