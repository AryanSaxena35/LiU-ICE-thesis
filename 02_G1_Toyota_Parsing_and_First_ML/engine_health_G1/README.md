# Multi-Sensor Engine Health Monitoring — Research Repository

**Execution snapshot: 20 November 2026.** This repository contains actual executed experiments and saved model artifacts for LiU-ICE, Toyota carOBD and VED Part1. It is experimental software, **not a safety-certified diagnostic product**.

## Research scope and delivered components

- **LiU-ICE**: validated 41 recorded engine-bench scenarios and 38 source-labelled onsets, multiple binary classical ML and temporal DL baselines, three nominal-session sensitivity rotations, exploratory five-class fault-family classifier.
- **Toyota carOBD**: 129 CSVs, 304,299 observations, 11-feature unlabeled monitoring model, recording-disjoint train/validation/test, per-regime anomaly-alarm analysis.
- **VED Part1**: actually ingested all 22 weekly dynamic CSV files from original 7z; 10,236,957 rows scanned. Filtered metadata-known ICE candidates, excluding known diesel and HEV. Trained separate four-signal vehicle-disjoint unlabeled model; source static vehicle classes converted to `reports/ved_vehicle_eligibility.json` for portable reuse.
- **Integration**: strict dataset-specific model registry, JSON FastAPI service, CSV replay for each domain, blocked incompatible sensor schemas and metadata-unknown VED vehicles. Read-only mock OBD adapter interface; no car communication has occurred.
- **Evaluation**: metrics, histories, trained checkpoints, negative controls, 25 tests, limitations, source provenance and reproducible commands.

**Critical interpretation:** LiU-ICE time-since-recording-start baseline still beats available sensor-based fault detectors. Toyota and VED contain no confirmed mechanical-fault labels. Fuel subtype for most VED `ICE` entries is unknown. No real petrol car or OBD hardware has been tested.

## Setup: Windows 11 PowerShell

Use Python 3.10 or 3.11 (64-bit), with sufficient disk space. The raw datasets are supplied separately; the repository ZIP does not contain 1.46 GB of VED CSVs or other complete original datasets.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:LIU_ZIP = 'C:\data\trainingdata.zip'
python -m unittest discover -s tests -v
```

Run the LiU-ICE benchmark from scratch (the repository already includes historical *executed* checkpoints; rerunning deliberately replaces them):

```powershell
python scripts/inspect_and_split.py --data-zip $env:LIU_ZIP
python scripts/train_classical.py --data-zip $env:LIU_ZIP
python scripts/train_dl.py --data-zip $env:LIU_ZIP
python scripts/train_liu_extended.py --data-zip $env:LIU_ZIP
```

Toyota training and replay:

```powershell
python scripts/train_toyota.py --data-zip 'C:\data\carOBD-master.zip'
python scripts/replay_unified.py --dataset toyota --data-zip 'C:\data\carOBD-master.zip' --session drive1 --output 'reports\my_toyota_replay.csv'
```

VED full 22-week run on Windows: extract `VED_DynamicData_Part1.7z` with 7-Zip GUI or command line. **Do not attempt to load all CSVs into RAM.** The exported static metadata JSON in this repository removes the need for local `artifact_tool` to read Excel:

```powershell
7z x 'C:\data\VED_DynamicData_Part1.7z' -o'C:\data\ved_extracted'
python scripts/train_ved.py --csv-dir 'C:\data\ved_extracted' --static-json 'reports\ved_vehicle_eligibility.json'
```

On Linux with system libarchive installed, direct archive streaming also works without extraction:

```bash
python scripts/train_ved.py --archive /path/to/VED_DynamicData_Part1.7z --static-json reports/ved_vehicle_eligibility.json
```

Replaying one extracted VED CSV requires a **single metadata-authorized `VehId`**, not a mixed weekly CSV. Use `--vehicle-id N --csv source_one_vehicle.csv --output predictions.csv`. An eligible subset example is in `reports/ved_example_eligible_input.csv`.

Run the API (requires no car or CAN hardware):

```powershell
python -m uvicorn src.api:app --host 127.0.0.1 --port 8000
```

Visit `http://127.0.0.1:8000/dashboard` for the local browser-based CSV replay dashboard, or `http://127.0.0.1:8000/docs` for interactive API documentation. Endpoints: `GET /health`, `GET /models`, `POST /infer` with JSON `{"dataset":"toyota","records":[{"ENGINE_RPM ()":800,...}]}` and all required sensor fields. The API limits requests to 2,000 samples and refuses incompatible/missing sensors.

## Report index

- `reports/EXPERIMENT_REPORT.md`: earlier actual LiU-ICE baseline and DL experiment.
- `reports/EXTENDED_EXPERIMENT_REPORT.md`: expanded experiments and limitations.
- `reports/liu_robustness_metrics.json`: three-fold nominal-session robustness experiment.
- `reports/liu_diagnosis_metrics.json`: exploratory fault-family classification.
- `reports/toyota_metrics.json` + `toyota_session_results.csv`: nominal telemetry anomaly flags.
- `reports/ved_metrics.json` + `ved_weekly_inventory.csv`: complete VED dynamic read and vehicle-held-out experiment.
- `reports/DATASET_COMPATIBILITY.md`: why cross-domain sensor models cannot be merged casually.
- `artifacts/logs/`: captured training/tests and checkpoint verification.

## Reproducibility and deployment limitations

The first LiU-ICE study had a fixed severity-disjoint recording protocol. The expanded study rotates the nominal-only recording across three folds; fault partitions remain fixed and repeated scripted cycles may correlate. The derived ratio features are exploratory. Neither LiU baseline nor fault-family RF is approved for in-car usage.

Toyota's reporting uses anomaly flags and distinct sample-contiguous alarm events. Events/hour is only an *illustration assuming exact 1Hz*, not a measured real-time rate unless verified timestamps are available. VED sampling is approximately 1% of ICE-candidate rows and its `ICE` tag does not establish gasoline fuel type.

Read-only real-car hardware integration, safe OBD polling-rate calibration, model transfer to a verified petrol car, meaningful failure labels, and prospective validation remain **NOT EXECUTED**. The mock OBD source demonstrates an interface; it does not communicate with a vehicle. No predictive maintenance/RUL claim is supported.

## Security

Model files are joblib/pickle format and should only be loaded from trusted project artifacts, not untrusted external files. Never connect this experimental service to vehicle-control command channels.


## G1 Toyota correction and reproduction

The original Toyota model and dependent outputs were invalidated following a
27-header/28-field CSV alignment defect. Use only the G1 corrected model.

```powershell
python scripts/audit_toyota_g1.py --data-zip C:\path\to\carOBD-master.zip
python scripts/train_toyota.py --data-zip C:\path\to\carOBD-master.zip
$env:TOYOTA_DATA_ZIP='C:\path\to\carOBD-master.zip'
python -m unittest discover -s tests -p 'test_toyota_g1.py' -v
python scripts/replay_unified.py --dataset toyota --data-zip C:\path\to\carOBD-master.zip --session drive1 --output reports\replay_toyota_drive1.csv
```

`reports/G1_Toyota_Report.md` identifies four raw field-count exceptions, including
`live6.csv` with 24 fields per row, and two isolated incomplete sensor rows.
Original files are not included in the project ZIP. The 95% physical-range
contract passes for all 129 recordings; the strict 27/28-fields-per-row contract
does NOT pass for four specific upstream files. These exceptions are disclosed
rather than silently filtered.
