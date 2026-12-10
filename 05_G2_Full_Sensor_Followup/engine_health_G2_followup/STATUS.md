# G2 input-coverage follow-up — status

| Requirement | Code implemented | Actually executed | Result validated |
|---|---|---|---|
| Enumerate all 11 raw LiU columns, RF/IF/residual input mapping | YES | YES | YES, direct code inspection |
| Fault family sensor inclusion and observability map | YES | YES | Input inclusion verified; real fault observability only partially established |
| Reuse RF trained on all 10 measured signals | YES | YES, reloaded + rescored | YES, original saved checkpoint SHA-256 and results reproduced |
| Refit the existing Ridge MAF and PIM residual with all non-target sensors | YES | YES | Computation verified; no independent fault-diagnostic validation |
| Original G2b splits and healthy-only 1 alarm/h calibration | YES | YES | Validated for empirical calibration, NOT as a population rate guarantee |
| Time-only, post-onset detection, per-family results | YES | YES | Verified source-labelled counts and procedures; exploratory conclusions |
| Demonstrate robust sensor-based detection beyond time-only | NO | Compared | NOT DEMONSTRATED |

No new classifier, architecture, CNN/GRU, or other dataset was trained. Re-fitting the existing Ridge residual algorithm to requested MAF/PIM targets was necessary to run the specified input-coverage experiment.
