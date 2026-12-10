# LiU-ICE first independently executed benchmark — 2026-11-20

## Scope

Executed classical ML + compact CNN and GRU on the original 41 LiU-ICE recordings; binary fault detection only. **No validated real-car fault diagnosis.**

## Methods

- Original 38 fault onsets mapped to metadata exactly; 3 nominal runs kept distinct.
- Train 1 nominal + 20 fault recordings; validation 1 nominal + 9 fault recordings; test 1 nominal + 9 fault recordings. Test nominal `ftp75city2_NF` has a different driving-cycle family than the nominal training recording `wltp_NF`.
- Classical models use all 10 original numeric sensor signals. A StandardScaler fits on training-partition normal rows only; learned-model thresholds are selected using validation only.
- Classical training samples drawn from individual training sessions and labels, no more than 1500/class/session.
- DL 20-step causal windows are formed within recording boundaries, retaining ~20 Hz raw samples; scores emitted every 5 observations (~4 Hz). Input data was not downsampled.
- CNN uses 20-observation input but only 5-step effective receptive field; GRU processes all 20. Each network trained 3 CPU epochs, with balanced training subsamples.
- All comparative metrics below are computed at the same exact held-out test prediction endpoints for classical ML and DL.

## Held-out test metrics

| Model | Macro-F1 | Balanced accuracy | Fault F1 | Normal recall |
|---|---:|---:|---:|---:|
| always_fault | 0.4605 | 0.5000 | 0.9210 | 0.0000 |
| always_normal | 0.1277 | 0.5000 | 0.0000 | 1.0000 |
| time_only | 0.8625 | 0.8084 | 0.9671 | 0.6193 |
| random_forest | 0.3542 | 0.5948 | 0.4106 | 0.9282 |
| isolation_forest | 0.5305 | 0.6298 | 0.7300 | 0.6504 |
| cnn | 0.5373 | 0.5480 | 0.8345 | 0.2933 |
| gru | 0.5022 | 0.5464 | 0.7510 | 0.4330 |

## Independent held-out nominal recording alarms

Alarm event rates are source-labelled-nominal alarms, not independently verified false mechanical failures.

| Model | Nominal alarm events/hour |
|---|---:|
| always_normal | 0.0 |
| always_fault | 4.1 |
| time_only | 4.1 |
| isolation_forest | 371.9 |
| random_forest | 33.1 |
| cnn | 306.2 |
| gru | 297.9 |

## Primary finding

The **time-only** model, which receives *no sensor values*, outperforms the trained sensor models on this split. Most LiU-ICE induced faults begin around 120 seconds, so elapsed time is a serious shortcut/confounding variable. Time-only falsely alarms throughout later nominal time, thus is not an operationally useful detector. This is a benchmark-design warning, not proof sensor ML/DL can never work.

## Limitations and next steps

- Three nominal recordings total; one per split creates severe uncertainty. Test nominal is FTP75 cycle, trained nominal is WLTP.
- Laboratory engine fault injection, scripted/repeated driving-cycle profiles; recording-disjoint does not mean independent vehicles.
- Two physical intake leak sessions only; one train, one test, no valid group-level leak generalization estimate.
- CNN receptive field is only 5 samples (despite 20-row input); GRU uses the 20-row history.
- Event metrics require a **new** persistence-qualified alert beginning during 60 seconds after fault onset; a preexisting alert does not qualify.
- Pre-fault and nominal alerts are high for multiple models; practical diagnostic performance remains inadequate.
- Toyota and full VED training, real OBD, and fault-family classification are **not yet executed**.

## Reproduction

```bash
python scripts/inspect_and_split.py --data-zip /path/to/trainingdata.zip
python -m unittest discover -s tests -v
python scripts/train_classical.py --data-zip /path/to/trainingdata.zip
python scripts/train_dl.py --data-zip /path/to/trainingdata.zip
python scripts/replay_liu.py --data-zip /path/to/trainingdata.zip --session wltp_f_iml_6mm --model cnn
```

Actual model checkpoints, tests, logs and metrics are included. Original data is not redistributed.
