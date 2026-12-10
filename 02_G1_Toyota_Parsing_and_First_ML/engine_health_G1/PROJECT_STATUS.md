# G1 TOYOTA INGESTION REPAIR (2026-11-20)

**G1 implemented and executed, with explicit source-contract exceptions.**
- Old Toyota model, original metrics, session/regime reports, replay outputs, figure and training log were renamed `INVALIDATED_`; their bytes were retained.
- The API registry points only to `artifacts/models/toyota_monitor_G1_corrected.joblib`.
- The corrected `index_col=False` parser is used for both training and Toyota ZIP replay.
- Model retrained from actual original Toyota ZIP with exactly the previous 77/26/26 recording split and original Isolation Forest hyperparameters.
- Exactly 4 source recordings contain data-row field-width violations of the requested 27/28-field rule. These are upstream raw structural exceptions, not hidden successes. All 129 pass the requested >=95% in-range test for RPM/coolant/voltage.
- Two truncated source rows have missing selected features; the existing train-only median imputer is used. See reports/G1_Toyota_Report.md.
- This is unlabeled anomaly monitoring: no verified Toyota fault-detection accuracy, no claim of fault-free baseline.

## Pre-existing non-G1 research

## Executed, reproducible experiments

1. **LiU-ICE initial benchmark and temporal DL**: 41 CSVs, exact 38 onsets, strict session splits; trained Isolation Forest, Random Forest, causal 1D-CNN and GRU; real model checkpoints. Time-only shortcut significantly outperforms sensor models. Details: `reports/EXPERIMENT_REPORT.md`.
2. **LiU-ICE split robustness and exploratory diagnosis**: three nominal-session rotations with base/engineered features, separately trained five-class supervised RF, real held-out metrics. Details: `reports/liu_robustness_metrics.json`, `reports/liu_diagnosis_metrics.json`.
3. **Toyota**: actual 129 sessions and 304,299 measurements processed. Eleven-sensor anomaly Isolation Forest trained, train-only preprocessing, validation-only score threshold, 26 held-out recordings. Historical flagged fraction 5.07% was **INVALIDATED**; corrected G1 fraction is 5.76%, detailed in `reports/G1_Toyota_Report.md`. No fault labels.
4. **VED**: libarchive streamed all 22 actual weekly CSV files (10,236,957 rows); 6,371,268 rows belonged to static ICE candidates excluding known DSL, but fuel subtype unverified. Separate vehicle-held-out 4-feature Isolation Forest trained. Held-out flagged fraction 5.03%. Full scan inventory, vehicle splits and source SHA-256 in `reports/ved_metrics.json`.
5. **Unified inference**: three source-specific model adapters, strict schema/vehicle eligibility checks, FastAPI /health /models /infer, actual ZIP replay on Toyota/LiU and actual VED single-vehicle sample replay. No cross-domain mechanical fault classification.
6. **Automated quality gate**: 25/25 unit and integration tests passed in working environment; fresh extraction smoke test to be recorded in package verification.

## Findings / research limitations

- LiU-ICE fault-injection timing enables a strong time-only baseline. Models have NOT shown credible generalizable fault detection; split sensitivity is substantial.
- Fault-family model is exploratory, with weak pressure/airflow fault-family recall and only 2 physical manifold leak examples.
- Toyota and VED unlabeled sample flags are NOT verified faults or valid real-world false-positive rates.
- VED `ICE` is NOT equivalent to confirmed gasoline; unmatched dynamic VehIds are explicitly excluded.
- No OBD hardware, real petrol car, road test, real future-failure label, safety-critical control or production engine diagnostic was tested.

## Next research/data milestones requiring further evidence

1. Acquire independently verified conventional petrol vehicles and/or labelled real-car fault examples (with provenance, repairs, fault onset); repeat model evaluation on those without test leakage.
2. Develop better operating-regime matched novelty models, adjust onset-injection timing confounding protocol and test across independent physical engines.
3. Add actual automotive OBD-II/ELM327 read-only polling with user-authorized hardware, verify PIDs, units, rates, synchronization and privacy. Current mock is not a hardware deployment.
4. Larger prospectively collected vehicle tests, independent annotations and faculty-reviewed claims before any engine fault diagnosis deployment.
5. Optional dashboard, diesel and commercial-vehicle domains only after appropriate sensor/data revalidation.

## Reproduction quick start

See `README.md`. Models are saved under `artifacts/models/`; data archives are **not included**.