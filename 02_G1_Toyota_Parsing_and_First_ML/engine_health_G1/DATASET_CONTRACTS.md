# Source-specific data contracts

## LiU-ICE — controlled engine laboratory

- Source: `trainingdata.zip`, 41 CSV sessions, WLTP and FTP75city2 cycles; 3 nominal-only and 38 fault-scenario recordings.
- Original headers: `time,Intercooler_pressure,intercooler_temperature,intake_manifold_pressure,air_mass_flow,engine_speed,throttle_position,wastegate_position,injected_fuel_mass,ambient_pressure,ambient_temperature`.
- Time is present per row; original sampling approximately 20Hz. Model uses ten numeric signals, not time as a predictor in the sensor models.
- Label from official `wltp_fault_time.txt` and `ftp75city2_fault_time.txt`. Only after actual fault onset is label 1; files with unknown onset rejected. `fiml` metadata alias explicitly maps to `f_iml` filenames.
- Binary RF, CNN, GRU and exploratory 5-class RF belong to this engine-bench domain only. They are *not* transferable to Toyota or VED cars without evidence.

## Toyota carOBD — real-car, unlabeled

- Source: `carOBD-master.zip`, `carOBD-master/obdiidata/*.csv`, 129 original recordings, 304,299 observations, 27 raw PID-like headers.
- Eleven selected raw headers map to internal numeric signals in `src/adapters/toyota.py`. Actual spelling `ENGINE_RUN_TINE ()` is not corrected silently; engine-run-time column is not used for current models.
- Recordings categorised by original filename prefix `idle`,`drive`,`live`,`long`,`ufpe`; train/validation/test held out at recording level, within each prefix.
- No true fault labels, no validated sample timestamp; models produce anomaly flags, **not diagnoses or verified false positives**.

## VED Part1 — heterogeneous ICE and hybrid fleet

- Source: `VED_DynamicData_Part1.7z`, 22 weekly CSVs totalling 10,236,957 data rows.
- Source static metadata `VED_Static_Data_ICE&HEV.xlsx`, exported as `reports/ved_vehicle_eligibility.json` with metadata source SHA-256 to support Windows reproduction without Excel libraries.
- Used raw features: `Vehicle Speed[km/h]`, `Engine RPM[RPM]`, `MAF[g/sec]`, `Absolute Load[%]`.
- Model training pool: entries marked ICE in metadata **but not explicitly diesel**; ICE fuel subtype not confirmed petrol. HEVs, explicitly DSL, and unmatched VehIds excluded from modelling while still counted in archive inventory.
- Approximately 1% of eligible complete rows randomly retained for efficient fitting; vehicle IDs split train/validation/test so no vehicle appears in multiple partitions.
- VED has no source-confirmed mechanical faults; output anomaly-score distributions only. Cross-vehicle validation does not imply fault-detection accuracy.

## Shared interface rules

- Each source keeps native feature schema, physical meaning and preprocessing model.
- All inference input rows must have every required sensor and finite numeric values.
- For VED the source vehicle ID must match a known eligible metadata ID and any `VehId` column in input.
- The integrated service explicitly forbids using engine-bench fault classification as real-car diagnosis.
- Real OBD hardware, variable data rates, fuel confirmation and supported PID discovery require prospective testing.
