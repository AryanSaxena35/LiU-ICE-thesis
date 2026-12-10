# G2/G2b LiU-ICE full-sensor follow-up — actual run

**Scope:** Only G2/G2b LiU-ICE. No other datasets. No new model architecture, no CNN/GRU. **Existing saved RF checkpoints reused, not retrained**; the established Ridge MAF-residual method was refitted with all non-target measured signals, and analogously targeted to PIM as expressly requested.

## Input data contract

LiU original CSV has **11 columns**: `time` + 10 measured signals. `time` is excluded from sensor-feature models and used only for the separate `time_only` control, source onset and event timing.

| Raw CSV column | G2/G2b RF and IF | Original G2b MAF residual | Expanded MAF residual | Expanded PIM residual |
|---|---|---|---|---|
| time | No | No | No | No |
| Intercooler_pressure | Yes | No | Predictor | Predictor |
| intercooler_temperature | Yes | No | Predictor | Predictor |
| intake_manifold_pressure | Yes | Predictor | Predictor | Target |
| air_mass_flow | Yes | Target (MAF) | Target | Predictor |
| engine_speed | Yes | Predictor | Predictor | Predictor |
| throttle_position | Yes | Predictor | Predictor | Predictor |
| wastegate_position | Yes | No | Predictor | Predictor |
| injected_fuel_mass | Yes | No | Predictor | Predictor |
| ambient_pressure | Yes | No | Predictor | Predictor |
| ambient_temperature | Yes | No | Predictor | Predictor |

G2 original MAF residual used RPM/MAP and their interaction; G2b original residual used RPM, MAP, throttle plus interactions. No original residual used PIC as an input.

## Fault-family observability (input availability, NOT performance)

| Family | Physically affected signal | RF/IF 10-sensor | Original G2b MAF residual | Expanded residual |
|---|---|---|---|---|
| PIC | `Intercooler_pressure` | Directly included | **Unobservable directly**: PIC omitted from input | PIC predictor in both regressors; indirect, not PIC target |
| PIM | `intake_manifold_pressure` | Directly included | Input predictor, no PIM-target residual | PIM residual target; also predictor of MAF |
| WAF | `air_mass_flow` | Directly included | MAF residual target | MAF residual target; predictor in PIM residual |
| IML | Physical intake leak, no direct leak sensor | Airpath sensor effects possible | Indirect | Indirect; no guaranteed observability |

**Warning:** Input availability never guarantees that an injected fault produces detectable residuals. A regression using many redundant/affected inputs can even learn to reconstruct faulty target values. `injected_fuel_mass`, throttle and wastegate may themselves be controller responses to a fault. This remains an empirical data-driven residual, not a physical mass-balance model.

## Same source-supported split and calibration

- Original 41 recordings: 3 nominal + 38 faulty; all fault onsets exact from original metadata.
- Three G2b LONO folds: `085,090,095` fault magnitudes training, `105` only healthy pre-onset calibration, `110,115` held-out test; IML 4mm train and 6mm test.
- Additional cycle holdout: WLTP train/calibration, FTP75 test.
- Threshold derived solely from nominal and pre-onset segments in the calibration recordings. No post-onset or test data for threshold selection.
- Observed alarm budget: **1 event/hour at calibration**; 10 consecutive flagged samples and 30-second refractory, unchanged from G2b. This is not a guaranteed population false-alarm limit.
- Only alarm runs **starting at or after** metadata onset count as fault detection. Delays measured from source onset to trigger, with undetected faults counted as misses, not zero-delay detections.

## Full post-onset detection results, time-only included

`Detections` means *at any time after onset*, NOT within 60 seconds. Medians refer only to detected cases and are inappropriate alone to summarize missed cases.

| Fold | Model | Detected faults | All verified healthy alarms/hour | 95% Poisson CI | Median detected delay (s) |
|---|---|---|---:|---|---:|
| LONO_1_ftp75city2_NF | time_only | 0/13 | 0.00 | 0.00–5.40 | not detected |
| LONO_1_ftp75city2_NF | random_forest | 1/13 | 1.46 | 0.04–8.16 | 531.0 |
| LONO_1_ftp75city2_NF | maf_residual_all_sensors | 3/13 | 0.00 | 0.00–5.40 | 837.5 |
| LONO_1_ftp75city2_NF | pim_residual_all_sensors | 2/13 | 0.00 | 0.00–5.40 | 1418.0 |
| LONO_1_ftp75city2_NF | maf_pim_combined_residual | 2/13 | 0.00 | 0.00–5.40 | 1418.0 |
| LONO_2_wltp_NF | time_only | 0/13 | 0.00 | 0.00–3.92 | not detected |
| LONO_2_wltp_NF | random_forest | 0/13 | 0.00 | 0.00–3.92 | not detected |
| LONO_2_wltp_NF | maf_residual_all_sensors | 3/13 | 0.00 | 0.00–3.92 | 684.8 |
| LONO_2_wltp_NF | pim_residual_all_sensors | 1/13 | 0.00 | 0.00–3.92 | 1418.1 |
| LONO_2_wltp_NF | maf_pim_combined_residual | 3/13 | 0.00 | 0.00–3.92 | 1417.8 |
| LONO_3_wltp_NF_2 | time_only | 3/13 | 1.06 | 0.03–5.90 | 1680.9 |
| LONO_3_wltp_NF_2 | random_forest | 0/13 | 0.00 | 0.00–3.91 | not detected |
| LONO_3_wltp_NF_2 | maf_residual_all_sensors | 8/13 | 1.06 | 0.03–5.90 | 558.6 |
| LONO_3_wltp_NF_2 | pim_residual_all_sensors | 2/13 | 0.00 | 0.00–3.91 | 1418.0 |
| LONO_3_wltp_NF_2 | maf_pim_combined_residual | 4/13 | 1.06 | 0.03–5.90 | 1125.8 |
| CYCLE_WLTP_to_FTP75 | time_only | 0/18 | 0.00 | 0.00–4.27 | not detected |
| CYCLE_WLTP_to_FTP75 | random_forest | 8/18 | 0.00 | 0.00–4.27 | 241.3 |
| CYCLE_WLTP_to_FTP75 | maf_residual_all_sensors | 3/18 | 0.00 | 0.00–4.27 | 477.2 |
| CYCLE_WLTP_to_FTP75 | pim_residual_all_sensors | 0/18 | 0.00 | 0.00–4.27 | not detected |
| CYCLE_WLTP_to_FTP75 | maf_pim_combined_residual | 2/18 | 0.00 | 0.00–4.27 | 478.6 |

## Fault-family detection, by fold

Each LONO tests 4 PIC, 4 PIM, 4 WAF and 1 IML recording. The cycle holdout tests 6 each of PIC, PIM and WAF; **no IML recording exists for FTP75**, so IML is **not evaluated** there. LONO test fault recordings repeat across nominal rotations: counts across LONO folds must **not** be treated as independent trials.

| Fold | Model | PIC | PIM | WAF | IML |
|---|---|---:|---:|---:|---:|
| LONO_1_ftp75city2_NF | time_only | 0/4 | 0/4 | 0/4 | 0/1 |
| LONO_1_ftp75city2_NF | random_forest | 0/4 | 0/4 | 1/4 | 0/1 |
| LONO_1_ftp75city2_NF | maf_residual_all_sensors | 2/4 | 0/4 | 1/4 | 0/1 |
| LONO_1_ftp75city2_NF | pim_residual_all_sensors | 1/4 | 0/4 | 1/4 | 0/1 |
| LONO_1_ftp75city2_NF | maf_pim_combined_residual | 1/4 | 0/4 | 1/4 | 0/1 |
| LONO_2_wltp_NF | time_only | 0/4 | 0/4 | 0/4 | 0/1 |
| LONO_2_wltp_NF | random_forest | 0/4 | 0/4 | 0/4 | 0/1 |
| LONO_2_wltp_NF | maf_residual_all_sensors | 2/4 | 0/4 | 1/4 | 0/1 |
| LONO_2_wltp_NF | pim_residual_all_sensors | 1/4 | 0/4 | 0/4 | 0/1 |
| LONO_2_wltp_NF | maf_pim_combined_residual | 2/4 | 0/4 | 1/4 | 0/1 |
| LONO_3_wltp_NF_2 | time_only | 1/4 | 2/4 | 0/4 | 0/1 |
| LONO_3_wltp_NF_2 | random_forest | 0/4 | 0/4 | 0/4 | 0/1 |
| LONO_3_wltp_NF_2 | maf_residual_all_sensors | 2/4 | 3/4 | 3/4 | 0/1 |
| LONO_3_wltp_NF_2 | pim_residual_all_sensors | 1/4 | 0/4 | 1/4 | 0/1 |
| LONO_3_wltp_NF_2 | maf_pim_combined_residual | 2/4 | 0/4 | 2/4 | 0/1 |
| CYCLE_WLTP_to_FTP75 | time_only | 0/6 | 0/6 | 0/6 | N/E |
| CYCLE_WLTP_to_FTP75 | random_forest | 1/6 | 2/6 | 5/6 | N/E |
| CYCLE_WLTP_to_FTP75 | maf_residual_all_sensors | 0/6 | 0/6 | 3/6 | N/E |
| CYCLE_WLTP_to_FTP75 | pim_residual_all_sensors | 0/6 | 0/6 | 0/6 | N/E |
| CYCLE_WLTP_to_FTP75 | maf_pim_combined_residual | 0/6 | 0/6 | 2/6 | N/E |

## Findings and limitations

1. **RF was already an all-10-sensor classifier.** Its held-out performance and thresholds reproduce original G2b results from unchanged RF checkpoints; there was no missing PIC input in RF.
2. Expanded MAF and PIM residuals improve some individual fold detection counts, but outcomes vary sharply by held-out nominal recording and cycle. False-alarm confidence bounds are broad because available healthy hours are small.
3. **No IML leaks detected** in the three held-out 6mm examples (same recording re-used across LONO folds); 4mm is the sole training leak. Cannot claim leak detection.
4. In the explicit WLTP→FTP75 holdout, RF detects 8/18 (time-only 0/18), but detected median delay ~241s. The detailed LONO results and long residual delays do not demonstrate a reliably low-latency operating fault detector.
5. **sensor-based detection not demonstrated** as a consistent, operationally validated advantage over time-only across splits and fault families. Individual split wins are exploratory, not conclusive.
6. Nominal/pre-onset event CIs use the independent-Poisson approximation; real alarms can be temporally dependent. The 1/h empirical calibration rate is not certified on unseen conditions.

## Artifact and execution status

| Requirement | Code implemented | Executed | Result validated |
|---|---|---|---|
| Exact G2/G2b sensor inventory | Yes | Yes | Yes, source inspected |
| Fault-family observability mapping | Yes | Yes | Sensor inclusion verified; actual observability unproven |
| RF all-10-sensor saved model reuse | Yes | Yes | Yes, checkpoints hash-verified |
| Healthy-fitted full-input MAF/PIM Ridge residuals | Yes | Yes | Numerically; not physically validated |
| Same G2b session/fault magnitude splits | Yes | Yes | Yes |
| Healthy-only <=1/h calibration | Yes | Yes | Empirically on calibration; not true rate certified |
| Time-only and fault-family/per-recording evaluation | Yes | Yes | Numerically, exploratory |
| Robust deployed fault detection | No | No | No |

## Reproduction commands

From repository root, with external original `trainingdata.zip` available:

```bash
python -m pip install -r requirements.txt
python scripts/run_followup.py --data-zip /path/to/trainingdata.zip
LIU_DATA_ZIP=/path/to/trainingdata.zip python -m unittest discover -s tests -v
```

Existing RF/IF model checkpoint files are packaged unchanged. `scripts/run_followup.py` does **not** fit RF or Isolation Forest; it loads existing models, refits the requested Ridge residuals only, calibrates each score against healthy validation segments, and evaluates test recordings. No other data or model type is used.

Full outputs: `reports/fault_family_detection.csv`, `reports/per_recording.csv`, `reports/fold_model_summary.csv`, `reports/expanded_full_sensor_metrics.json`, `artifacts/logs/G2_full_sensor_followup_run.log`.
