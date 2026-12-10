# G2b — Status at release

| User requirement | Code implemented | Actually executed | Result validated |
|---|---|---|---|
| Recording-disjoint pre-onset for fitting/calibration | YES | YES | YES — original ID+onset checks, no partition overlap |
| Nominal/pre-onset-only threshold with 1/hour observed budget | YES | YES | PARTIAL — calibration empirical rate <=1, unknown population rate remains uncertain |
| Poisson intervals for held-out false alarms/hour | YES | YES | YES mathematically for event count/exposure, subject to Poisson independence assumption |
| Full event delay distributions, censored misses, family and magnitude | YES | YES | YES reproducible on source-onset event labels; not a clinical/road-car validation |
| MAF residual fit with RPM/MAP/throttle, plots and quantiles | YES | YES | YES as a fitted statistical residual; NOT established fault signature |
| Time-only baseline in model comparison | YES | YES | YES as a control; not sensor-based detection |
| Sensor-based detection beats time-only reliably at 1/h test rate | — | COMPARED | **NOT DEMONSTRATED** |
| Unit tests | YES | YES | 15/15 PASSED |
| Reproducible source/model/metrics check | YES | YES | 4 models, 16 thresholds and 244 held-out model-recording events reproduced |

Original raw LiU-ICE recording ZIP is not redistributed. No other domain files changed.
