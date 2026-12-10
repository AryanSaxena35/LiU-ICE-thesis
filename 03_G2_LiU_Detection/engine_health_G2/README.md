# G2 — LiU-ICE event-based evaluation only

This standalone directory contains only the G2 LiU-ICE protocol implementation. It does not edit the prior G1 repository or run Toyota, VED, dashboard, CNN or GRU code.

## Inputs
Original `trainingdata.zip` from user is required externally. Archive SHA-256, exact 41-recording inventory and split lists are recorded in the reports.

## Reproduction (Windows PowerShell)
```
py -m pip install -r requirements.txt
 $env:LIU_ICE_ZIP="C:\data\trainingdata.zip"
py -m unittest discover -s tests -v
py -u scripts/run_g2.py --data-zip "C:\data\trainingdata.zip"
py scripts/build_g2_report.py
```

## Outputs
- `reports/G2_PROTOCOL_AND_RESULTS.md`: scope, result tables, confidence intervals, exact session lists and limitations
- `reports/G2_executed_metrics.json`: complete per-fold, per-model and per-recording metrics, alarm times, thresholds and calibration provenance
- `reports/G2_exact_recording_splits.json`: frozen train / nominal calibration / test recording IDs, fault severity and cycle labels
- `reports/G2_per_recording_metrics.csv`: all tested recordings, each model and fold
- `reports/G2_model_comparison.csv`: nominal-only LONO rates, detection, uncertainty, cross-cycle sensitivity
- `artifacts/models/*_G2_models.joblib`: versioned per-fold models (no modification to historic files)
- `artifacts/logs/*`: full captured actual execution and test outputs

## Calibration interpretation
Each nominal calibration recording is under 1 hour. To observe <=1 alarm per hour on such a short recording means observing **zero** alarm events. This is not proof that a true vehicle-level 1/hour false alarm rate has been reached. Zero events in the three held-out nominal sessions also gives an upper 95% rate bound >1/hour.

The model comparison must be interpreted with this limitation. This is an evaluation protocol correction, not a new architecture or an achieved real-car diagnostic performance claim.
