# G1 — Toyota ingestion fix and historical-artifact quarantine

**Executed:** 20 November 2026. **Scope:** Toyota only. **Source:** original `carOBD-master.zip`, SHA-256 `241dd16d706c43a4e7b769bd44b471b5ed59b5546c3aec2eed98c158750fd273`.

## Outcome — separate implementation, execution and validation states

| Requested G1 item | Code implemented | Actually executed | Result validated / caveat |
|---|---|---|---|
| 1. `pd.read_csv(..., index_col=False)` in `src/adapters/toyota.py` | **YES** | **YES**, 129 files | **YES**: raw `drive9` mapping matches corrected column order |
| 2. Every CSV: 27 headers, 27/28 data fields, physical ranges ≥95% | **YES**, raw CSV contract auditor and 8 regression tests | **YES**, 304,299 rows | **PARTIAL**: 129/129 physical checks pass, but **4 source files FAIL strict field-width check**; not hidden |
| 3. Quarantine original model, metrics, replays, API/registry removal | **YES** | **YES**, 8 artifacts renamed | **YES**, old bytes match original SHA-256 and new API serves corrected artifact only |
| 4. Retrain same Isolation Forest and exact same recording splits | **YES**, unchanged algorithm/configuration | **YES**, 77/26/26 recordings | **YES as an unlabeled computational result**; no fault-detection accuracy claim |
| 5. Field inventory, 3 drive9 rows, flagged %, incomplete rows, commands/logs | **YES** | **YES** | **YES**, evidence files linked in this release |
| 6. Per-step code/execute/validate statuses | **YES** | **YES** | **YES**, this table and captured tests provide distinction |

**STRICT SOURCE DATA CONTRACT: FAIL (4 recordings).** This is an upstream raw-file condition; the original 24-field `live6.csv` is not rewritten or silently labelled conformant. The unchanged 11-feature model uses data from those files because those selected signal columns are present, except for two specifically imputed truncated rows. If acceptance requires *every raw row* to have 27 or 28 fields, the source itself cannot meet that gate without additional source correction/exclusion. No correction or exclusion was invented for the upstream source.

## 1. Raw field-count inventory

- **129 CSVs** have exactly **27 header fields**.
- Dominant data width **28 fields**: **121 recordings** (trailing field is empty).
- Dominant data width **27 fields**: **7 recordings** (`live5`, `live7`–`live12`).
- Dominant data width **24 fields**: **1 recording (`live6.csv`)**; the three absent trailing non-model columns are not inferred.
- Across all 304,299 nonblank data rows: **28 fields: 288,537**; **27: 13,472**; **24: 2,287**; **17: 1**; **18: 1**; **23: 1**. Five empty lines were skipped as non-data.
- Full **129-recording table** with each row-width distribution, measured physical-range coverage and schema pass flag: [`G1_toyota_129_field_and_range_inventory.csv`](G1_toyota_129_field_and_range_inventory.csv).

### Recordings that fail requested strict 27/28-field check

| Recording | Source data row widths | Nonconforming rows |
|---|---|---:|
| idle1.csv | {'17': 1, '28': 1212} | 1 |
| live16.csv | {'18': 1, '28': 3081} | 1 |
| live6.csv | {'24': 2287} | 2287 |
| ufpe4.csv | {'23': 1, '28': 1348} | 1 |

Complete line-specific evidence: `G1_toyota_raw_contract_audit.json` and `G1_toyota_failed_recordings.json`. The strict auditor was intentionally run with `--enforce-source-contract`: it **exited with code 2** and reported these upstream violations. That failed source contract is **not** a test-suite success.

### Physical plausibility acceptance (inclusive bounds)

For **each of 129 recordings**, at least **95% of rows** satisfy each of:

- `ENGINE_RPM ()` between **0 and 8,000**.
- `COOLANT_TEMPERATURE ()` between **−40 and 150**.
- `CONTROL_MODULE_VOLTAGE ()` between **9 and 16**.

**Result: 129/129 pass all three per-recording thresholds.** There are 4 low-voltage readings (7.558 V) in `long10.csv` and two truncated source rows with missing voltage; the respective recording-level valid fractions still exceed 95%. These are *range-screening results*, not independently validated engine-health labels.

## 2. `drive9.csv`: first three rows before and after decoding

The raw file has 27 headers and 28 fields per ordinary row (extra trailing empty field). Before: original Pandas implicit-index misalignment. After: `index_col=False`.

| Raw data row | Raw width | Speed before → after | Coolant before → after | Module voltage before → after |
|---|---|---|---|---|
| 1 | 28 (last empty) | 17.647 → 0.000 | -2.344 → 68.000 | 0.000 → 12.324 |
| 2 | 28 (last empty) | 17.647 → 0.000 | -2.344 → 68.000 | 0.000 → 12.304 |
| 3 | 28 (last empty) | 17.647 → 0.000 | -2.344 → 68.000 | 0.000 → 12.304 |

Engine RPM for these specific three first rows is **0 before and after**; these happen to be stationary starting observations, so RPM alone is not a useful demonstration of the shift. Raw literal cell positions, old parser's 27 mapped columns and new parser's 27 mapped columns are preserved for **all three rows** in [`G1_drive9_raw_before_after_full_27_columns.json`](G1_drive9_raw_before_after_full_27_columns.json). A compact CSV comparison is in `G1_toyota_drive9_first3_before_after.csv`.

## 3. Two incomplete selected-feature source rows

- `idle1.csv`: zero-based source row **1212**, truncated to **17 fields**; missing selected `INTAKE_AIR_TEMP`, `TIMING_ADVANCE`, `CONTROL_MODULE_VOLTAGE`. Located in **training** split.
- `live16.csv`: zero-based source row **3081**, truncated to **18 fields**; same three selected features missing. Located in **validation** split.

**Handling executed:** Keep both rows, represent missing features as NaN at ingestion, and apply `SimpleImputer(strategy='median')` fit **only on the training split**. The existing `RobustScaler` also fits only on training data. Six missing selected-feature cells are imputed across these two rows; **no source values are fabricated or silently dropped**. Regression tests confirm finite imputed values.

## 4. Invalidated original artifacts and new serving boundary

Preserved, renamed **eight** historical Toyota outputs:

1. `artifacts/models/INVALIDATED_toyota_monitor.joblib`
2. `reports/INVALIDATED_toyota_metrics.json`
3. `reports/INVALIDATED_toyota_session_results.csv`
4. `reports/INVALIDATED_toyota_regime_results.csv`
5. `reports/INVALIDATED_replay_toyota_drive1.csv`
6. `reports/INVALIDATED_replay_toyota_drive1.json`
7. `reports/INVALIDATED_toyota_anomaly_by_regime.png`
8. `artifacts/logs/INVALIDATED_toyota_train.log`

All eight original-vs-renamed SHA-256 digests matched. See `G1_quarantined_legacy_artifact_evidence.json`. Nothing was deleted. The experiment registry marks the old Toyota run **`INVALIDATED_PARSER_MISALIGNMENT`**.

The API's `REGISTRY['toyota']['artifact']` now points **only** to `artifacts/models/toyota_monitor_G1_corrected.joblib`. The old path is absent, and test API calls load the corrected model. `scripts/replay_unified.py` also uses the corrected Toyota raw parser. Other dataset models were not retrained or modified.

## 5. Reproduced original Isolation Forest, same recordings

- **129 recordings, 304,299 rows**, same 11 selected features.
- **Train: 77 recordings**; **validation: 26**; **test: 26**. Session lists match the preserved historical `INVALIDATED_toyota_metrics.json` **exactly**.
- `SimpleImputer(median)` then `RobustScaler`, fit on train only.
- `IsolationForest(n_estimators=160, max_samples=256, contamination='auto', random_state=20261120, n_jobs=2)`, training on the same randomly selected maximum **60,000 training rows**.
- Detection threshold: 95th percentile of the **unlabeled validation** anomaly-score distribution; not a measured fault-detection threshold.

| Test | Before (invalidated) | G1 corrected |
|---|---:|---:|
| Held-out data rows | 61,421 | 61,421 |
| Flagged sample fraction | 5.07% | **5.76%** |

### Held-out regime-wise anomaly flags (corrected)

| Regime | Test recordings | Test rows | Flagged rows | Flagged % |
|---|---:|---:|---:|---:|
| drive | 3 | 8,450 | 304 | 3.60% |
| idle | 9 | 14,159 | 439 | 3.10% |
| live | 8 | 21,370 | 1,499 | 7.01% |
| long | 2 | 9,076 | 1,067 | 11.76% |
| ufpe | 4 | 8,366 | 231 | 2.76% |

**Overall: 3,540 / 61,421 flagged = 5.7635%.** These are flags on **unlabeled** Toyota telemetry, not verified faults or false-positive rates. Event rates expressed as `events/hour IF 1 Hz` remain timing assumptions, not measured event rates per real hour.

## 6. Commands actually executed

```bash
cd /mnt/data/engine_health_G1
python scripts/audit_toyota_g1.py --data-zip /mnt/data/carOBD-master.zip
python scripts/audit_toyota_g1.py --data-zip /mnt/data/carOBD-master.zip --enforce-source-contract  # EXIT 2: four upstream source failures
python scripts/train_toyota.py --data-zip /mnt/data/carOBD-master.zip
python scripts/replay_unified.py --dataset toyota --data-zip /mnt/data/carOBD-master.zip --session drive1 --output reports/replay_toyota_drive1.csv
TOYOTA_DATA_ZIP=/mnt/data/carOBD-master.zip python -m unittest discover -s tests -v
python scripts/verify_milestone.py
```

Windows PowerShell equivalent (using your extracted ZIP):

```powershell
cd .\engine_health_G1
python scripts/audit_toyota_g1.py --data-zip 'C:\data\carOBD-master.zip'
python scripts/train_toyota.py --data-zip 'C:\data\carOBD-master.zip'
$env:TOYOTA_DATA_ZIP='C:\data\carOBD-master.zip'
python -m unittest discover -s tests -v
python scripts/replay_unified.py --dataset toyota --data-zip 'C:\data\carOBD-master.zip' --session drive1 --output 'reports\replay_toyota_drive1.csv'
```

Test output captured in `artifacts/logs/G1_all_tests.log`:

```text
Ran 34 tests in 4.921s
OK
```

G1 regression-only output in `artifacts/logs/G1_toyota_regression_tests.log`:

```text
Ran 8 tests in 5.387s
OK
```

The separate **strict raw-source field contract**, as noted above, exited **2**; its log is `artifacts/logs/G1_toyota_strict_source_contract.log`. An automated test passing here means it correctly **detected and disclosed** the four exceptions, NOT that those four raw source files became conformant.

## Stop condition

**G1 scope completed** as parser patch, data audit, legacy quarantine, corrected Isolation Forest retraining, model serving adjustment, regression tests and documentation. **Outstanding upstream data exception:** four recordings fail the strict 27/28-field raw rule; explicitly disclosed, not fixed or deleted. No LiU, VED, dashboard, new model architecture or unrelated experiment was added to this G1 work package.
