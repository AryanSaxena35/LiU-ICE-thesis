# Research validation status

- Source data inspected and processed with executed Python, not simulated inputs.
- LiU-ICE 41 CSVs and 38 fault onset timestamps verified; trained binary RF, IF, CNN and GRU plus separate exploratory fault-family classifier.
- Toyota: 129 sessions, 304,299 observations, independent session splits. Unlabeled anomaly monitoring only.
- VED: all original 22 weekly CSVs, 10,236,957 rows streamed; independent vehicle-held-out experiment. Portable static JSON re-execution reproduced identical held-out score fraction and vehicle partitions.
- Integrated FastAPI has a local HTML dashboard, JSON inference and source-specific CSV replay; models reject incompatible sensors and unknown VED vehicles.
- Tests: see `artifacts/logs/full_test_suite.log` (26 passed in working runtime). Package will be smoke-tested from a fresh extraction.

## Hard limitations

No sufficiently reliable LiU sensor-based detector yet: time-only shortcut remains stronger. Fault-family macro-F1 is low and rare leaks cannot support broad inference. No Toyota/VED fault labels, no guaranteed gasoline-only VED group. No real-car OBD connection, physical prospective fault trial or predictive maintenance proof.
