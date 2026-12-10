# G2 bounded completion status

Scope: LiU-ICE evaluation protocol only; no changes to G1, Toyota, VED, dashboard, CNN or GRU.

| Item | Code implemented | Actually executed | Result validated |
|---|---|---|---|
| Elapsed-time-only control in every result comparison | YES | YES | YES (negative control only) |
| Nominal-only thresholds at empirical <=1 alarm/hour | YES | YES, all 16 calibrations produced 0 events | PARTIAL: <1-hour calibration intervals cannot establish true 1/hour rate |
| Three nominal holdout rotations | YES | YES, all three | YES for arithmetic and recording-disjointness; no population-level performance guarantee |
| Per-recording onset/event metrics and detection delay | YES | YES | YES for source-backed timing, not road-car diagnosis |
| Pre-onset false alarms not counted as detections | YES | YES | YES, unit tests |
| Fault-severity split and cross-cycle holdout | YES | YES, exact lists preserved | YES for split integrity; limited statistical independence |
| Isolation Forest | YES | YES, retrained for G2 | YES as executed exploratory baseline; DOES NOT pass operating target |
| Supervised Random Forest | YES | YES, retrained for G2 | YES as executed exploratory baseline; DOES NOT consistently pass <=1/h on test prefault intervals |
| MAF vs RPM/MAP linear residual | YES | YES, fitted per nominal train fold | YES as executed exploratory baseline; NOT a validated physical engine model |
| Demonstrated robust superiority to time-only at 1 alarm/hour | N/A | Compared | NO |
| CNN/GRU retraining | NOT REQUESTED | NOT EXECUTED | N/A |
| Toyota/VED/dashboard | NOT REQUESTED | UNTOUCHED | N/A |

Full details: `reports/G2_PROTOCOL_AND_RESULTS.md`.
