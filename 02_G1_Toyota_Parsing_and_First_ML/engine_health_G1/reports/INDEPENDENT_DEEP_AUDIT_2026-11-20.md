# Independent deep technical audit — Engine Health Research Integrated Milestone 2
**20 November 2026 | Basis:** Original mounted LiU-ICE/Toyota/VED dataset files; integrated release source, model artifacts, JSON metrics, logs and tests. Source code and archived results inspected directly. Existing unit tests rerun locally (26/26 passed). Original VED 1.46GB scan was NOT rerun during this audit; its existing captured inventories and code were inspected. New Toyota physical-plausibility checks were executed on the original ZIP. 

## Decision
**Status: Working multi-source experimental research prototype — NOT a scientifically validated petrol-car engine diagnostic or predictive-maintenance product.** Prior statement that most implementation was complete and only validation remained was too optimistic. Data quality, experimental design, operational alerting, sensor compatibility and online ingestion also need engineering corrections.

## Verification summary
- LiU-ICE: 41 CSVs, 38 exact onsets; 10 signals, previously trained IF/RF/CNN/GRU and separate 5-class RF. Data contains 22 WLTP and 19 FTP75city2 CSVs. Official DX2026 page describes a 26-dataset WLTP training set, so benchmark version/provenance must be reconciled before claiming official results.
- Toyota: 129 CSVs and 304,299 data rows; pointwise 11-feature IF trained on recording-disjoint partitions, 5.07% sample flags on test. This is **not** fault accuracy or verified false-positive rate.
- VED: code and output inventory report 22 weekly CSVs, 10,236,957 scanned rows, 6,371,268 ICE-fuel-unverified rows, 2,370,092 HEV rows, 1,495,370 unmatched rows and 227 known DSL rows. Just 42,238 complete-case rows (~0.663% of ICE candidate rows) entered the modeled table after 1% Bernoulli sampling; 152 vehicles represented across train/val/test, 23 held-out test vehicles. Data has no mechanical-fault labels.
- Tests: 26/26 existing unit and integration tests rerun successfully; these are smoke/schema/model-loading checks, **not** retraining/clinical-style external validation. Saved models and results present.

## P0: Must fix before relying on model interpretations

### P0-A — **Confirmed Toyota CSV parsing bug, invalidating old trained model**
**Root cause independently proven on original raw CSV bytes:** header has 27 fields, but 121 recording files have an *extra trailing delimiter/empty field*, giving 28 fields per data row. `pandas.read_csv(zip_member)` silently interprets the first data field as an implicit row index and shifts the 27 displayed sensor values one column to the left. Eight recordings (`live5`–`live12`) contain 27 fields per row and parse correctly. The current `src/adapters/toyota.py` uses `pd.read_csv(z.open(path))` without `index_col=False`, and hence fits the trained Isolation Forest to incorrectly identified sensors across most recordings. This is a **code/data-ingestion defect**, NOT proof that the original raw signals are corrupted.

**Demonstration:** `drive9.csv` actual row has engine RPM 722.5, vehicle speed 0, coolant 66, ECU voltage 14.062, but the existing parser produces RPM 0, speed 16.862745, coolant 2.34375 and voltage 0. An explicit `pd.read_csv(..., index_col=False)` restores the proper alignment (with no adverse effect on 27-field rows). With the corrected parser, zero recordings have RPM maximum <=200, versus 121 under the old parser. Two isolated rows contain absent selected-sensor values (`idle1.csv` row index 1212 and `live16.csv` row index 3081); quarantine/impute according to a documented policy.

**Old vs isolated corrected diagnostic run:** identical session partitions and nominal IF configuration, retrained on correctly aligned Toyota data, yielding **5.7635%** held-out flagged samples versus old **5.0716%**. Per regime: `idle` 3.10% vs old 0%; `drive` 3.60% vs 0.38%; `live` 7.01% vs 14.18%; `long` 11.76% vs 0.57%; `ufpe` 2.76% vs 0%. Old `live5` 64.8% and `live7` 60.5% flagged fell to 5.3% and 5.6%. New isolated result file: `reports/toyota_corrected_parser_audit.json`; code `/mnt/data/toyota_corrected_audit_replay.py`. Original saved Toyota model and report have **not been overwritten**.

**Required correction:** Fix source adapter, add a raw CSV field-count/strict schema test against 27 source columns (allow trailing empty delimiter, reject unexpected non-empty fields), verify decoded physical ranges and valid sensor-update timestamps, then completely retrain and relabel versions of Toyota preprocessing/model/validation/replay artifacts. All old Toyota results are superseded, not meaningful comparisons to mechanical fault labels. Nominal source README claims 1Hz; logging/holding effects and per-sensor update cadence still need investigation.

### P0-B — LiU-ICE timing shortcut and alarm burden
Saved classical results on held-out 267,909 samples (85.31% post-onset fault-labelled):

| Detector | Macro-F1 | Balanced accuracy | Nominal-only alarm events/hour | Fault sessions with event onset <=60s |
|---|---:|---:|---:|---:|
| Always fault | 0.460 | 0.500 | 4.13 | 0/9 (alarm already active) |
| Time-only threshold | 0.863 | 0.809 | 4.13 | 9/9 |
| Isolation Forest | 0.531 | 0.630 | 371.92 | 8/9 |
| Random Forest | 0.355 | 0.595 | 33.06 | 6/9 |

CNN macro-F1 0.537 and GRU 0.502 on sampled endpoints (three training epochs). Direct row-level F1 does not establish deployability. Time-only control outperforms sensor models; cycle/injection-time confounding must be controlled. Operating regime and source physical system must be accounted for. IF threshold is chosen using **labelled faulty validation data**, so it is novelty-model fitting with *supervised* threshold calibration rather than wholly unsupervised anomaly detection. Evaluate benchmark's official FAR/TDR/FIA and diagnosis interface if claiming benchmark comparability. Include record-level rates, confidence intervals clustered by recording, and fault-severity holdouts. Valid alarm calibration requires independent normal runs; the available three nominal recordings sharply limit strong claims.

### P0-C — No real petrol-car fault labels or deployment signal equivalence
LiU-ICE engine-bench signals (intercooler pressure, wastegate position, injected fuel mass) are not necessarily available as generic OBD PIDs in a passenger car; Toyota lacks a confirmed fault label; VED is OBD-based unlabeled heterogeneous ICE-candidate fleet. The registry correctly blocks direct cross-dataset transfer but also does **not** create a unified, sensor-compatible petrol diagnostic model. Current API selects by dataset identity, not actual live vehicle profile/PID capabilities. Do not claim real-car fault diagnosis, fault isolation on unseen vehicles or predictive failure forecasting.

## P1: High-priority scientific and engineering improvements
1. **LiU provenance/official metric alignment:** uploaded archive has 41 CSVs, official DX2026 page describes 26 training WLTP files. Reconcile acquisition provenance and create a protocol linked to the precise version. Keep 41-file custom evaluation clearly distinguished from official secret-test benchmark.
2. **Beyond recording-disjoint:** WLTP/FTP driving cycles are repeated scripted trajectories; recordings are not independent engines or real cars. Perform cycle/magnitude/family holdouts where possible, aligned nominal reference and physics-informed residual modeling; time-only and operating-regime negative controls. Prevent tuning based on test folds.
3. **Nominal & event metrics:** choose predefined false-alarm budget and persistence/hysteresis. Report alarms per *measured* hour, detection delay, missed detection, pre-fault-alarm rates, and per-record confusion matrices with uncertainty. Current `event_metrics` only counts new event starts after onset, and can ambiguously classify persistent alarms active before onset; report separately.
4. **Deep learning quality:** current CNN/GRU are very small and trained for 3 epochs with a per-class/session subsample; validation used for threshold selection but not early stopping. Add validation-curves/early-stopping, robust per-session time context, sequence/regime baselines and repeated-seed variance. No architecture superiority established.
5. **Fault family classifier:** five-class RF macro-F1 0.463 on one split, PIC recall ~0.095, PIM ~0.395, WAF ~0.315; IML ~0.896 is based on a single test leak recording. Need family/magnitude/recording uncertainty, unknown-fault rejection, probability calibration, preferably benchmark-compatible isolation scores.
6. **VED representativeness:** only 42,238 complete-case rows were sampled from 6.37M ICE-candidate rows. The current 4-feature IF is pointwise; it does not model 22 weeks' temporal sequences or trips. Perform per-vehicle coverage, missingness mechanism, vehicle-balanced sampling, trip continuity/temporal evaluation, fuel identity checks, and OOD detection. Existing 5.03% flag rate is mainly a score-budget statistic, not fault accuracy.
7. **Toyota anomaly evaluation:** after P0-A, perform separate quality-cleared cohorts, valid session timing, controlled physical ranges, train/val/test stratified by truly verified operating regimes, OOD and uncertainty. One-car sessions do not prove cross-vehicle generalization.
8. **Inference:** `/infer` is a batch CSV/JSON processor with no timestamps, session boundaries or live PID polling; persistence counts consecutive **rows**, not elapsed time, and can join unrelated trips. Add per-vehicle session state, real timestamps, TTL/missing/stale readings, OBD capability discovery, unknown input mode and model abstention, 1 Hz vs ~20Hz specific output clocks. Dashboard truncates to 2,000 rows with simple nonquoted parser.
9. **Reproducibility:** existing 26 unit/integration tests do not retrain with held-out raw datasets. Add data-based regression tests, exact dependency lock, Windows CPU/GPU clean install verification, fresh model-from-source retrain on known hashes, per-run immutable IDs, CI and protocol lock before evaluation. Training used Python 3.13 and torch 2.10 CPU, while README proposes Python 3.11 and open-ended versions.
10. **Study design:** use per-independent-recording and per-vehicle uncertainty intervals; never claim confidence from millions of highly autocorrelated per-sample rows. Document source-specific legal licenses/provenance and privacy for original location traces.

## P2: Scope-defining additions rather than quick fixes
- If the research title includes CAN-bus health monitoring, implement **actual** CAN IDs/DBC decoding and timestamp handling, or accurately label the present prototype OBD/laboratory telemetry; a CSV loader is not a CAN stack.
- Add DTC/OBD diagnostic baseline, supported PID and units schema (on real vehicle) plus offline simulator/replay contract. Read-only hardware access under owner/faculty authorization only; no control commands.
- Obtain independent and correctly labelled *petrol car* engine-fault evidence or a vetted independent spark-ignition laboratory benchmark such as EngineFaultDB, then clearly separate lab classification from on-road evidence. Static emissions-lab features may not be available from standard OBD.
- Prospective safe vehicle tests on compatible petrol car (vehicle identification, supported PIDs, health condition, labelled episodes, latency, false alarms, environment) before field validity claims. Actual deterioration-to-failure ground truth required for forecasting or RUL.

## Suggested next gates (do in order)

**Gate 1 — Data truth before re-training:** correct the Toyota 27-header/28-field trailing-comma alignment, add mandatory strict parser tests, and rerun all 129 recordings with per-file PID plausibility/quality checks. Reconcile LiU archive/version and source sensor units; create per-dataset quality-contract test that fails when raw physics assumptions are violated. Deliver quality matrix + executable tests.

**Gate 2 — Sound LiU benchmark:** implement regime-matched/physics residual baseline and time-only control, predeclared cycle/family/magnitude experiments, calibrated operating alarm events and benchmark-specific FAR/TDR/FIA. Deliver per-recording metrics, confidence intervals, logs + reproducible re-train, report negative results honestly.

**Gate 3 — Honest OBD nominal modelling:** retrain Toyota on only correctly decoded recordings; VED on well-characterized source-constrained ICE vehicles with per-vehicle/trip features, validation by vehicle. Compare shared OBD-feature models only when units and operating regimes agree. Quality/error coverage and alert-budget evaluation are mandatory; no unlabeled 'accuracy' claim.

**Gate 4 — Integrated robust inference:** live-like timestamped PID adapter, freshness, stateful per-vehicle alerts, model compatibility and abstention, safe read-only mock + hardware contract, model version IDs. Reproduce outputs for replay tests and fault-safe state.

**Gate 5 — Independent evidence:** real petrol-car nominal and safely labelled fault examples / trusted independent domain dataset, repeated independent-condition evaluation, thesis claims restricted to actual evidence. Edge proof only after physical tests.

## What to keep vs retire
**Keep:** original archives, source-onset parser, no-cross-session causal windowing, preserved v1 metrics, source-specific model isolation, libarchive ingestion, vehicle/session manifests, loadable checkpoints, baseline API tests.

**Retire as conclusions:** Toyota 5.07% legacy misparsed-data score and corrected 5.76% unlabeled score as 'healthy' success, VED 5.03% 'health' success, any diagnosis or deployment claim based on LiU-ICE; headline count of rows/CSV files as proxy for statistically independent evidence. Keep metrics as historical artifacts with explicit limitations, not final scientific findings.

## Relevant original source references
- Official LiU-ICE DX2026: https://vehsys.gitlab-pages.liu.se/dx_benchmarks/liuice/liuice_index
- Original carOBD: https://github.com/eron93br/carOBD
- Original VED: https://github.com/gsoh/VED
- EngineFaultDB: https://github.com/leoxthomas/EngineFaultDB
