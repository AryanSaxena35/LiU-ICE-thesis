# G2b — LiU-ICE pre-onset-aware fault evaluation (standalone)

**Scope:** Exactly G2b. No Toyota, VED, CNN/GRU training, dashboard, or model architecture expansion.

## Quick execution (Windows PowerShell)

```powershell
python -m pip install -r requirements.txt
$env:LIU_DATA_ZIP="C:\data\trainingdata.zip"
python -m unittest discover -s tests -v
python -u scripts/run_g2b.py --data-zip "C:\data\trainingdata.zip"
python scripts/build_report.py
python -u scripts/verify_execution.py --data-zip "C:\data\trainingdata.zip"
```

Run commands from this directory. `trainingdata.zip` is the **actual LiU-ICE original dataset**; it is intentionally excluded from the distribution. Replace `C:\data\trainingdata.zip` with the actual path. The scripts read the original ZIP directly without extracting it.

## Exact experiment contract

- **Train:** 1 nominal + pre-onset segments of 19 low-magnitude faulty recordings; the supervised Random Forest additionally trains on post-onset segments of these **same train-only recordings**.
- **Calibration:** a separate full nominal recording + PRE-ONSET ONLY from 6 other fault recordings (severity 105). Neither post-onset nor test recordings enter threshold selection.
- **Test:** a third full nominal recording and 13 held-out high-severity fault recordings (110/115, 6mm leak). Repeat three nominal rotations.
- **Cycle holdout:** WLTP train/calibration and independent FTP75 test recordings (all 18 fault scenarios).
- Each raw recording ID appears in just one partition **within** a fold; repeated folds share fault recordings and are not statistically independent replications.
- 1 alarm/hour is an **observed calibration constraint**, not a certified bound on true future alarms.
- Event alarm: 10 consecutive anomalous observations, cooldown 30 seconds. Detection requires a newly starting alarm run at/after the actual source fault onset. Whole post-onset delay distribution including misses is reported; no arbitrary 60-second window is used.
- **Time-only baseline** sees only elapsed recording time, never sensors.
- **MAF residual:** Ridge fit on training healthy data using RPM, MAP, throttle and pairwise physically motivated cross terms. Its actual signed residual distributions, including post-fault vs healthy, are reported; it is **not** validated first-principles physics.

## Outputs

- `reports/G2b_PROTOCOL_AND_RESULTS.md`: full findings, exact recording lists, per-family/magnitude/cycle results, limitations, implementation/execution/validation matrix
- `reports/G2b_exact_recording_splits.json`: exact split identities and source provenance
- `reports/G2b_executed_metrics.json`: all per-recording event times, post-onset delays, thresholds and CIs
- `reports/G2b_per_recording.csv`: one row per held-out recording/model/fold
- `reports/G2b_delay_distributions_by_family_magnitude_cycle.csv`: detection fractions, missed counts, P10–P90/full observed delays in each group
- `reports/G2b_residual_distribution_summary.csv` and `reports/G2b_MAF_residual_distribution.png`
- `reports/G2b_execution_validation.json`: independent reloading/re-scoring check
- `artifacts/models/`: four saved IF/RF/MAF-regression bundles
- `artifacts/logs/`: original run, independent verification, test output

## Scientific conclusion

**sensor-based detection not demonstrated**. Calibration targets were reached on the selected healthy data, but false alarms generalize inconsistently and detection often occurs hundreds of seconds after injection. Data diversity and confidence intervals are severely limiting.
