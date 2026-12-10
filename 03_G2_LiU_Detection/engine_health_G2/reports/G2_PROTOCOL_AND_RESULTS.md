# G2 — LiU-ICE nominal-only event evaluation (executed)

**Scope:** G2 only. No Toyota, VED, dashboard, CNN or GRU training or edits. Data: the user-provided `trainingdata.zip` (sha256: `c35b3696a2e56709e4497c7af130b4daf3ca5b15b3ff08d85fe7379a3fb95f52`).

**Protocol:** 20 Hz source timestamps preserved; 10 consecutive supra-threshold samples (approximately 0.5 s) required to create one event, 30 s refractory after each triggered event; persistent alarm crossing the fault onset is **not** a post-onset detection. Successful detection is an event whose **start time** is in [onset, onset+60 s]. A later first event is reported separately but is not a 60-s success.

**Threshold policy:** Each model, including time-only, selects its threshold from a separate **complete nominal** calibration recording, with ≤1 alarm per hour as the empirical target. No fault recordings or fault labels enter threshold selection. Each nominal calibration recording lasts <1 hour: this requires **zero** observed calibration events, thus **cannot statistically verify** a true 1/h operating rate. Test rates with Poisson 95% intervals are an exploratory uncertainty description, not independent confidence guarantees for related drive cycles.

**Models:** existing Isolation Forest and Random Forest architectures retrained only for these partition definitions; a simple empirical `MAF ~ RPM + MAP + RPM×MAP` nominal-fit residual; elapsed-time-only negative control. No other architectures.

## 1. Execution and acceptance status

| Requirement | Code implemented | Actually executed | Result validated |
|---|---|---|---|
| Time-only control in all results tables | Yes | Yes | Yes — included in each fold, per-recording and family-cycle breakdown |
| Nominal-only 1 event/hour threshold | Yes | Yes | Yes — observed calibration ≤1/h in all 16 model/fold cases; true 1/h rate NOT established |
| 3-way leave-one-nominal-out | Yes | Yes | Yes — held-out each nominal once; full-recording Poisson uncertainty computed |
| Per-recording and event metrics | Yes | Yes | Yes — real onset, post-onset only, false alarms on verified nominal/prefault intervals |
| Fault magnitude + cycle split | Yes | Yes | Yes — severity low vs 105 probe vs 110/115 held-out, plus explicit WLTP→FTP75 |
| IF, RF and MAF/RPM/MAP residual | Yes | Yes | Yes — trained and executed; not validated as deployable detectors |
| Evidence of sensor method beating time-only at 1/h | Yes | Yes | No — RF detects more cases, but its pre-fault test rate violates 1/h in all 3 LONO folds |

## 2. Per-fold results (includes elapsed-time negative control)

| Fold | Model | Detection ≤60s | Median successful delay (s) | Held-out nominal alarms/h | All test healthy intervals alarms/h |
|---|---|---:|---:|---:|---:|
| `LONO_1_ftp75city2_NF` | time_only | 0/13 | — | 0.00 | 0.00 |
| `LONO_1_ftp75city2_NF` | isolation_forest | 0/13 | — | 0.00 | 0.00 |
| `LONO_1_ftp75city2_NF` | random_forest | 2/13 | 34.18 | 0.00 | 11.71 |
| `LONO_1_ftp75city2_NF` | maf_rpm_map_residual | 0/13 | — | 0.00 | 0.00 |
| `LONO_2_wltp_NF` | time_only | 0/13 | — | 0.00 | 0.00 |
| `LONO_2_wltp_NF` | isolation_forest | 0/13 | — | 0.00 | 0.00 |
| `LONO_2_wltp_NF` | random_forest | 2/13 | 29.31 | 0.00 | 4.25 |
| `LONO_2_wltp_NF` | maf_rpm_map_residual | 0/13 | — | 2.00 | 1.06 |
| `LONO_3_wltp_NF_2` | time_only | 0/13 | — | 1.99 | 1.06 |
| `LONO_3_wltp_NF_2` | isolation_forest | 0/13 | — | 5.97 | 3.18 |
| `LONO_3_wltp_NF_2` | random_forest | 2/13 | 29.31 | 0.00 | 4.24 |
| `LONO_3_wltp_NF_2` | maf_rpm_map_residual | 0/13 | — | 0.00 | 0.00 |
| `CYCLE_WLTP_to_FTP75` | time_only | 0/18 | — | 0.00 | 0.00 |
| `CYCLE_WLTP_to_FTP75` | isolation_forest | 0/18 | — | 0.00 | 0.00 |
| `CYCLE_WLTP_to_FTP75` | random_forest | 5/18 | 28.71 | 0.00 | 0.00 |
| `CYCLE_WLTP_to_FTP75` | maf_rpm_map_residual | 0/18 | — | 0.00 | 0.00 |

The "all healthy intervals" denominator combines the held-out nominal recording and the **pre-onset** segments of each held-out fault recording. Rates on test data were never used for selecting thresholds.

## 3. Leave-one-nominal-out uncertainty (three distinct held-out nominal recordings)

| Model | Events / exposure (h) | Pooled rate / h | Approx. Poisson 95% interval (/h) | Individual nominal fold rates (/h) |
|---|---|---:|---|---|
| time_only | 1 / 1.245 | 0.80 | [0.02, 4.47] | 0.00, 0.00, 1.99 |
| isolation_forest | 3 / 1.245 | 2.41 | [0.50, 7.04] | 0.00, 0.00, 5.97 |
| random_forest | 0 / 1.245 | 0.00 | [0.00, 2.96] | 0.00, 0.00, 0.00 |
| maf_rpm_map_residual | 1 / 1.245 | 0.80 | [0.02, 4.47] | 0.00, 2.00, 0.00 |

Even **zero** events over only 1.245 h yields an upper 95% rate bound of about 2.96/hour. Thus no model can establish the 1/hour deployment budget from these data, especially given repeated scripted-cycle dependence. These intervals assume independent Poisson events and should be interpreted cautiously.

### Per-held-out-nominal recording uncertainty

| Nominal test session | Model | Observed alarm events | Exposure (h) | Rate (/h) | Approx. 95% Poisson CI (/h) |
|---|---|---:|---:|---:|---|
| `ftp75city2_NF` | time_only | 0 | 0.242 | 0.00 | [0.00, 15.24] |
| `ftp75city2_NF` | isolation_forest | 0 | 0.242 | 0.00 | [0.00, 15.24] |
| `ftp75city2_NF` | random_forest | 0 | 0.242 | 0.00 | [0.00, 15.24] |
| `ftp75city2_NF` | maf_rpm_map_residual | 0 | 0.242 | 0.00 | [0.00, 15.24] |
| `wltp_NF` | time_only | 0 | 0.501 | 0.00 | [0.00, 7.36] |
| `wltp_NF` | isolation_forest | 0 | 0.501 | 0.00 | [0.00, 7.36] |
| `wltp_NF` | random_forest | 0 | 0.501 | 0.00 | [0.00, 7.36] |
| `wltp_NF` | maf_rpm_map_residual | 1 | 0.501 | 2.00 | [0.05, 11.12] |
| `wltp_NF_2` | time_only | 1 | 0.503 | 1.99 | [0.05, 11.09] |
| `wltp_NF_2` | isolation_forest | 3 | 0.503 | 5.97 | [1.23, 17.45] |
| `wltp_NF_2` | random_forest | 0 | 0.503 | 0.00 | [0.00, 7.34] |
| `wltp_NF_2` | maf_rpm_map_residual | 0 | 0.503 | 0.00 | [0.00, 7.34] |


## 4. Model comparisons by driving cycle and fault family (held-out magnitude test, LONO 1)

| Driving cycle | Fault family | Model | Detected within 60s / tested recordings | Pre-fault alarms |
|---|---|---|---:|---:|
| ftp75city2 | pic | time_only | 0/2 | 0 |
| ftp75city2 | pic | isolation_forest | 0/2 | 0 |
| ftp75city2 | pic | random_forest | 0/2 | 0 |
| ftp75city2 | pic | maf_rpm_map_residual | 0/2 | 0 |
| ftp75city2 | pim | time_only | 0/2 | 0 |
| ftp75city2 | pim | isolation_forest | 0/2 | 0 |
| ftp75city2 | pim | random_forest | 0/2 | 0 |
| ftp75city2 | pim | maf_rpm_map_residual | 0/2 | 0 |
| ftp75city2 | waf | time_only | 0/2 | 0 |
| ftp75city2 | waf | isolation_forest | 0/2 | 0 |
| ftp75city2 | waf | random_forest | 2/2 | 8 |
| ftp75city2 | waf | maf_rpm_map_residual | 0/2 | 0 |
| wltp | pic | time_only | 0/2 | 0 |
| wltp | pic | isolation_forest | 0/2 | 0 |
| wltp | pic | random_forest | 0/2 | 0 |
| wltp | pic | maf_rpm_map_residual | 0/2 | 0 |
| wltp | pim | time_only | 0/2 | 0 |
| wltp | pim | isolation_forest | 0/2 | 0 |
| wltp | pim | random_forest | 0/2 | 0 |
| wltp | pim | maf_rpm_map_residual | 0/2 | 0 |
| wltp | waf | time_only | 0/2 | 0 |
| wltp | waf | isolation_forest | 0/2 | 0 |
| wltp | waf | random_forest | 0/2 | 0 |
| wltp | waf | maf_rpm_map_residual | 0/2 | 0 |
| wltp | iml | time_only | 0/1 | 0 |
| wltp | iml | isolation_forest | 0/1 | 0 |
| wltp | iml | random_forest | 0/1 | 0 |
| wltp | iml | maf_rpm_map_residual | 0/1 | 0 |

## 5. Exact recording lists for every split

### `LONO_1_ftp75city2_NF`

- **Nominal model-training recording:** `wltp_NF`
- **Nominal threshold-calibration recording:** `wltp_NF_2`
- **Held-out nominal test recording:** `ftp75city2_NF`
- **Train faults (19):** `ftp75city2_f_pic_085`, `ftp75city2_f_pic_090`, `ftp75city2_f_pic_095`, `ftp75city2_f_pim_085`, `ftp75city2_f_pim_090`, `ftp75city2_f_pim_095`, `ftp75city2_f_waf_085`, `ftp75city2_f_waf_090`, `ftp75city2_f_waf_095`, `wltp_f_iml_4mm`, `wltp_f_pic_085`, `wltp_f_pic_090`, `wltp_f_pic_095`, `wltp_f_pim_085`, `wltp_f_pim_090`, `wltp_f_pim_095`, `wltp_f_waf_085`, `wltp_f_waf_090`, `wltp_f_waf_095`
- **Severity-105 evaluation probe, excluded from fitting and calibration (6):** `ftp75city2_f_pic_105`, `ftp75city2_f_pim_105`, `ftp75city2_f_waf_105`, `wltp_f_pic_105`, `wltp_f_pim_105`, `wltp_f_waf_105`
- **Held-out test faults (13):** `ftp75city2_f_pic_110`, `ftp75city2_f_pic_115`, `ftp75city2_f_pim_110`, `ftp75city2_f_pim_115`, `ftp75city2_f_waf_110`, `ftp75city2_f_waf_115`, `wltp_f_iml_6mm`, `wltp_f_pic_110`, `wltp_f_pic_115`, `wltp_f_pim_110`, `wltp_f_pim_115`, `wltp_f_waf_110`, `wltp_f_waf_115`

### `LONO_2_wltp_NF`

- **Nominal model-training recording:** `ftp75city2_NF`
- **Nominal threshold-calibration recording:** `wltp_NF_2`
- **Held-out nominal test recording:** `wltp_NF`
- **Train faults (19):** `ftp75city2_f_pic_085`, `ftp75city2_f_pic_090`, `ftp75city2_f_pic_095`, `ftp75city2_f_pim_085`, `ftp75city2_f_pim_090`, `ftp75city2_f_pim_095`, `ftp75city2_f_waf_085`, `ftp75city2_f_waf_090`, `ftp75city2_f_waf_095`, `wltp_f_iml_4mm`, `wltp_f_pic_085`, `wltp_f_pic_090`, `wltp_f_pic_095`, `wltp_f_pim_085`, `wltp_f_pim_090`, `wltp_f_pim_095`, `wltp_f_waf_085`, `wltp_f_waf_090`, `wltp_f_waf_095`
- **Severity-105 evaluation probe, excluded from fitting and calibration (6):** `ftp75city2_f_pic_105`, `ftp75city2_f_pim_105`, `ftp75city2_f_waf_105`, `wltp_f_pic_105`, `wltp_f_pim_105`, `wltp_f_waf_105`
- **Held-out test faults (13):** `ftp75city2_f_pic_110`, `ftp75city2_f_pic_115`, `ftp75city2_f_pim_110`, `ftp75city2_f_pim_115`, `ftp75city2_f_waf_110`, `ftp75city2_f_waf_115`, `wltp_f_iml_6mm`, `wltp_f_pic_110`, `wltp_f_pic_115`, `wltp_f_pim_110`, `wltp_f_pim_115`, `wltp_f_waf_110`, `wltp_f_waf_115`

### `LONO_3_wltp_NF_2`

- **Nominal model-training recording:** `ftp75city2_NF`
- **Nominal threshold-calibration recording:** `wltp_NF`
- **Held-out nominal test recording:** `wltp_NF_2`
- **Train faults (19):** `ftp75city2_f_pic_085`, `ftp75city2_f_pic_090`, `ftp75city2_f_pic_095`, `ftp75city2_f_pim_085`, `ftp75city2_f_pim_090`, `ftp75city2_f_pim_095`, `ftp75city2_f_waf_085`, `ftp75city2_f_waf_090`, `ftp75city2_f_waf_095`, `wltp_f_iml_4mm`, `wltp_f_pic_085`, `wltp_f_pic_090`, `wltp_f_pic_095`, `wltp_f_pim_085`, `wltp_f_pim_090`, `wltp_f_pim_095`, `wltp_f_waf_085`, `wltp_f_waf_090`, `wltp_f_waf_095`
- **Severity-105 evaluation probe, excluded from fitting and calibration (6):** `ftp75city2_f_pic_105`, `ftp75city2_f_pim_105`, `ftp75city2_f_waf_105`, `wltp_f_pic_105`, `wltp_f_pim_105`, `wltp_f_waf_105`
- **Held-out test faults (13):** `ftp75city2_f_pic_110`, `ftp75city2_f_pic_115`, `ftp75city2_f_pim_110`, `ftp75city2_f_pim_115`, `ftp75city2_f_waf_110`, `ftp75city2_f_waf_115`, `wltp_f_iml_6mm`, `wltp_f_pic_110`, `wltp_f_pic_115`, `wltp_f_pim_110`, `wltp_f_pim_115`, `wltp_f_waf_110`, `wltp_f_waf_115`

### `CYCLE_WLTP_to_FTP75`

- **Nominal model-training recording:** `wltp_NF`
- **Nominal threshold-calibration recording:** `wltp_NF_2`
- **Held-out nominal test recording:** `ftp75city2_NF`
- **Train faults (10):** `wltp_f_iml_4mm`, `wltp_f_pic_085`, `wltp_f_pic_090`, `wltp_f_pic_095`, `wltp_f_pim_085`, `wltp_f_pim_090`, `wltp_f_pim_095`, `wltp_f_waf_085`, `wltp_f_waf_090`, `wltp_f_waf_095`
- **Severity-105 evaluation probe, excluded from fitting and calibration (3):** `wltp_f_pic_105`, `wltp_f_pim_105`, `wltp_f_waf_105`
- **Held-out test faults (18):** `ftp75city2_f_pic_085`, `ftp75city2_f_pic_090`, `ftp75city2_f_pic_095`, `ftp75city2_f_pic_105`, `ftp75city2_f_pic_110`, `ftp75city2_f_pic_115`, `ftp75city2_f_pim_085`, `ftp75city2_f_pim_090`, `ftp75city2_f_pim_095`, `ftp75city2_f_pim_105`, `ftp75city2_f_pim_110`, `ftp75city2_f_pim_115`, `ftp75city2_f_waf_085`, `ftp75city2_f_waf_090`, `ftp75city2_f_waf_095`, `ftp75city2_f_waf_105`, `ftp75city2_f_waf_110`, `ftp75city2_f_waf_115`

The severity-105 recordings are separately evaluated *after* threshold selection as an exploratory probe. They are not used to fit classifiers or to calibrate alarm thresholds. Magnitude 085/090/095 → train; 105 → probe; 110/115 → held-out test; physical leaks 4 mm train and 6 mm test. WLTP→FTP75 also tests **all 18 FTP fault recordings**, including severity levels seen in WLTP training, as a distinct cycle generalization experiment.

## 6. Interpretation: does any sensor-based model genuinely beat time-only?

**Not established across the required operating constraint.** Random Forest detects 2/13 faults within 60 seconds in each magnitude-holdout fold, versus time-only 0/13. Its held-out nominal-only recordings had 0 events, but its verified healthy *pre-fault* intervals produce a combined 4.2–11.7 false alarms/hour. Consequently it does **not** satisfy the 1/hour test operating requirement. On the explicit WLTP→FTP75 cycle holdout, RF detects 5/18 within 60 seconds with zero test pre-fault/nominal alarm starts; that is a **promising isolated result**, not evidence of repeatable 1/hour generalization. Isolation Forest and the MAF residual detect 0/13 in each magnitude holdout. Time-only detects 0/13 after nominal-only 1/hour calibration; its threshold is near the end of the nominal calibration run and so effectively cannot detect faults near the 120-second injection time. This is a deliberate shortcut control under the user-requested calibration rule, not a strong timing benchmark. A pre-chosen 120-second time rule would violate the alarm budget and is not reported as a successful detector.

**Data limitation:** There are only 3 full nominal recordings, ~1.245 hours total, and 2 leak recordings. Numerical 95% event-rate intervals are very wide and assume a Poisson process; test recordings share fixed driving cycles. No verified vehicle deployment or generalizable fault isolation claim is supported.

## 7. Executed commands

```powershell
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -u scripts/run_g2.py --data-zip "C:\data\trainingdata.zip"
python -u scripts/build_g2_report.py
```

Original container executed `python -u scripts/run_g2.py --data-zip /mnt/data/trainingdata.zip`. See `artifacts/logs/G2_experiment.log` and `artifacts/logs/G2_tests_final.log`.

## 8. Output evidence

- `reports/G2_exact_recording_splits.json`
- `reports/G2_executed_metrics.json`
- `reports/G2_per_recording_metrics.csv`
- `reports/G2_model_comparison.csv`
- `artifacts/logs/G2_experiment.log`
- `artifacts/logs/G2_tests_final.log`

Trained model files are in `artifacts/models/`, one per fold. Model loadability is tested. Original LiU-ICE ZIP is intentionally excluded from the distribution. Historical G1 and original integrated source files remain unchanged.
