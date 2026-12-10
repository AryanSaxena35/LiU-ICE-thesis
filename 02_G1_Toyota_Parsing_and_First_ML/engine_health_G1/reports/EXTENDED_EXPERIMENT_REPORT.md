> **G1 correction notice:** All Toyota model results in this historical report were generated with a misaligned CSV parser and are **INVALIDATED**. Use `reports/G1_Toyota_Report.md` and `reports/toyota_metrics.json` for corrected results. LiU and VED sections are otherwise unchanged.

# Expanded executed research results — 20 November 2026

## Status
All stated experiment outputs below were generated from original uploaded archives in the active Python environment and saved in this repository. The results are negative or exploratory findings, not claims of validated real-car diagnosis.

## LiU-ICE: control for fault-onset shortcut and nominal holdout

Three deterministic nominal-session rotations; separate RF models with raw vs exploratory airflow/pressure engineered features. The 38 fault-scenario recordings retain fixed severity-level train/valid/test roles in each fold. Threshold selected only on validation. Test sampled every fifteenth row for efficient evaluation; no training row leakage.

| Fold | Feature set | Nominal-only test | Sensor RF macro-F1 | Time-only macro-F1 | RF normal recall |
|---|---|---|---:|---:|---:|
| 0 | base | ftp75city2_NF | 0.221 | 0.864 | 0.942 |
| 0 | engineered | ftp75city2_NF | 0.392 | 0.864 | 0.932 |
| 1 | base | wltp_NF | 0.649 | 0.757 | 0.637 |
| 1 | engineered | wltp_NF | 0.594 | 0.757 | 0.688 |
| 2 | base | wltp_NF_2 | 0.501 | 0.759 | 0.409 |
| 2 | engineered | wltp_NF_2 | 0.470 | 0.759 | 0.432 |

**Interpretation:** Performance is strongly dependent on nominal session/cycle identity, and time-only injection timing generally remains a stronger predictor. The engineered feature ablation does not reliably fix this. Repeated scripted driving cycles can correlate across recording IDs; treating each CSV as independent overstates external generalizability.

## LiU-ICE: exploratory fault-family classification

Using the fixed 21/10/10 recording split, Random Forest trained on downsampled actual raw ten-sensor observations and labels (normal, PIC, PIM, WAF, IML), with labels assigned from exact file onset timestamps. Test recordings are never used for fitting. This tests known engine-bench injected fault families, *not* field diagnosis.

- Held-out macro-F1: **0.463**.
- Majority-class macro-F1: **0.051**.
- Held-out normal recall: **0.796**.
- PIC recall: **0.095**; PIM recall: **0.395**; WAF recall: **0.315**; IML recall: **0.896**.

IML recall based on only two leak recordings (one in train, one in test), so it is highly unstable; the poor PIC recall is a significant unsolved problem. Confusion matrix is preserved in `liu_diagnosis_metrics.json`.

## Toyota carOBD: nominal monitoring

- Processed **304299** rows across **129** recorded sessions.
- Train/validation/test separated by recording, stratified across the five filename prefixes, 11 feature inputs.
- Anomaly threshold is the **95th percentile of independent validation scores**; it is not a calibrated mechanical-fault threshold.
- Test set consists of 26 recordings; overall flagged sample fraction: **5.07%**.
- High flagged fraction in `live` sessions compared with `drive` indicates sensitivity to operating regimes. No ground-truth faults, so neither precision nor physical false-alarm rate can be determined.
- Event rate per 1,000 samples is reported; hourly estimates are **conditional on an assumed exact 1Hz**, not verified physical duration.

## VED original 22-week archive: complete dynamic ingestion

- Opened real source 7z through libarchive and streamed **22** weekly files, **10,236,957** rows.
- Metadata matched **6,371,268** ICE-candidate rows, **2,370,092** HEV rows, **1,495,370** unmatched rows, **227** explicitly diesel rows.
- Complete-case ~1% sampled multi-sensor subset used for a four-feature Isolation Forest, with vehicle-disjoint splits and validation-only anomaly threshold.
- Held-out flagged fraction: **5.03%**. This is an unlabeled anomaly indicator, **not a fault-detection success rate**.
- The VED 264 `ICE` static entries are not verified all-petrol cars; the model must not be described as gasoline-proven.

## Integrated inference and safety boundary

Three separate source-specific model pipelines, validated sensor inputs and model provenance, no model transfer between domains. Working local FastAPI service and real-recording CLI replay. The dedicated read-only OBD mock has no hardware effects.

## Open scientific questions

1. How to separate genuine sensor fault responses from repeated scripted cycle and injection-time shortcuts?
2. Can an engine health detector achieve acceptable normal recall and event false-alarm characteristics on **unseen real petrol vehicles**?
3. Which physically verified sensors transfer between cars and datasets after units, rates and vehicle-specific engine controls are accounted for?
4. Are supervised leak/pressure faults sufficiently representative of real-world service faults? Current evidence: **not established**.

**Physical-car prospective validation: NOT EXECUTED.** This package does not support predictive maintenance / failure forecasting.
