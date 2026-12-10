# G2/G2b LiU-ICE Full-Sensor Follow-Up

**Scope only:** exact input columns and PIC/PIM/WAF/IML observability, existing Random Forest and time-only replay, refit existing Ridge residual method to every other available measured sensor for two targets (MAF and PIM), plus combined residual alarm score. No other domains, no new architectures, no CNN/GRU.

## Existing models and scope

G2/G2b already used **all ten** measured LiU-ICE sensors for their **Random Forest and Isolation Forest**. `time` was an independent time-only control, not a sensor model input. The previous G2b MAF residual used only RPM, MAP and throttle (and interactions). New residual Ridge fits use the other **nine** sensors as predictors of each target (MAF or PIM). This increases residual feature coverage without adding another architecture. RF and Isolation Forest checkpoints here are unchanged byte-for-byte from the original G2b repository.

## Reproduce (external original raw LiU zip)

```bash
python -m pip install -r requirements.txt
python scripts/run_followup.py --data-zip /path/to/trainingdata.zip
python scripts/build_report.py
LIU_DATA_ZIP=/path/to/trainingdata.zip python -m unittest discover -s tests -v
```

Windows PowerShell tests:

```powershell
$env:LIU_DATA_ZIP="C:\path\to\trainingdata.zip"
python -m unittest discover -s tests -v
```

No raw dataset is redistributed. Use the original uploaded `trainingdata.zip`.

## Outputs

- `reports/G2_FOLLOWUP_REPORT.md`: input matrix, observability, calibrated results, family-by-family detection, validation status
- `reports/fault_family_detection.csv`: per fold, per fault-family detection and delays
- `reports/per_recording.csv`: Per-recording evaluations for three LONO rotations and the cycle holdout (305 model-recording combinations)
- `reports/fold_model_summary.csv`: all 20 fold/model aggregates and Poisson intervals
- `reports/expanded_full_sensor_metrics.json`: full executed metrics, source manifest and hashes
- `reports/reference_G2b_executed_metrics.json`: unchanged previous G2b results for consistency comparison
- `artifacts/models/*G2b_models.joblib`: four unchanged prior checkpoints
- `artifacts/models/*MAF_PIM_expanded_residuals.joblib`: healthy-trained Ridge residuals (only newly fitted estimators)
- `artifacts/logs`: actual execution and automated test output

**Scientific conclusion:** Individual split improvements do NOT establish reliable, budget-compliant low-latency detection or generalizable leak detection. `status = EXPLORATORY`.
