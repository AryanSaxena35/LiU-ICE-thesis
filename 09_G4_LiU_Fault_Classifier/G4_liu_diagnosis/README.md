# G4 — LiU-ICE Fault-Family Diagnosis Only

Diagnosis of an **already-present** fault on labelled **post-onset** segments. Not fault detection. No elapsed time input to any model.

```powershell
python -m pip install -r requirements.txt
python scripts/run_g4.py --data-zip "C:\data\trainingdata.zip"
$env:LIU_ICE_DATA_ZIP="C:\data\trainingdata.zip"
python -m unittest discover -s tests -v
```

Six strict leave-one-magnitude-out folds across PIC/PIM/WAF and both WLTP/FTP75 cycle families; the two IML examples are alternately tested, and explicitly do not support reliable recall estimation. Entire recordings are separated among train, validation, and test. Residual regressors use *only pre-onset segments of training recordings*; classifiers use post-onset segments only. CNN uses post-onset-only 20-step (~10-second) causal windows sampled at approximately 2 Hz; tests begin only after a whole window exists. A stable family recognition event means **10 seconds continuously classified as the true fault family**, and its delay is measured at the moment the 10-second persistence requirement is confirmed. Recording decisions use the majority of post-onset window predictions, not pooled row F1.

Unknown-fault rejection is a separate leave-one-family-out exploratory evaluation with threshold calibrated on known-family validation recordings only, never held-out unknowns.

The original dataset ZIP is required externally; it is not redistributed.
