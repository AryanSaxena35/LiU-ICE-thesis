# G4 — LiU-ICE post-onset fault-family diagnosis
**Executed 2026-11-20. Scope: LiU-ICE only.** No Toyota, VED, G5 or engine-fault *detection* experiment; no elapsed-time input feature. This evaluates fault family *conditional on the fault already being present*.

## Exact data/task contract
- Source: uploaded original `trainingdata.zip`; 41 recordings (3 nominal + **38 fault**). The 3 nominal recordings are **not used for family-classification inputs**.
- Classes: **PIC 12 recordings, PIM 12, WAF 12, IML 2**. Every classification test observation occurs after the original recording-specific fault-onset timestamp; no pre-onset classifier labels are included.
- Ten measured sensors: `Intercooler_pressure`, `intercooler_temperature`, `intake_manifold_pressure`, `air_mass_flow`, `engine_speed`, `throttle_position`, `wastegate_position`, `injected_fuel_mass`, `ambient_pressure`, `ambient_temperature`. **`time` is not an input feature** (it is used only to locate post-onset data and compute durations).
- Classifiers: Random Forest (10 raw sensors); Random Forest (10 raw sensors + 2 G2-style Ridge residual features for MAF and PIM); tiny **causal 1D-CNN** (10 raw sensors, fixed 3 epochs). Both residual target regressors fit **exclusively on healthy pre-onset segments of TRAIN recordings**, never validation/test.
- RF inputs are evaluated at the same endpoints as the CNN: 20-step past-only windows after decimating 20 Hz by ten (approximately 2 Hz); thus CNN temporal context approximately 10 seconds. No window crosses onset or a recording boundary. RF is pointwise at the same endpoint.
- Recording vote: majority family over all post-onset evaluated endpoints; ties broken by mean class probability. Stability delay: elapsed **seconds from onset to CONFIRMATION** of 10 continuous seconds of correct family predictions; if never sustained, N/E. Earliest possible confirmation is approximately 20 seconds after onset due to context warmup and persistence.

## Exact magnitude and recording disjoint protocol
Six folds: for PIC/PIM/WAF, the test magnitude is excluded from both train and validation across **both** driving cycles. One other whole magnitude goes to validation, remaining four to training. IML has only two examples (4 mm and 6 mm) and the opposite IML magnitude is held out in alternating folds; those two recordings repeat across folds. Their six fold-evaluations **are not six independent leak cases**. All exact recording names are in `reports/G4_exact_recording_splits.json`.

| Fold | Test magnitude, PIC/PIM/WAF | Validation magnitude | IML test | Train faults | Val faults | Test faults |
|---|---|---|---|---:|---:|---:|
| LOMO_085 | 085 | 090 | 6mm | 25 | 6 | 7 |
| LOMO_090 | 090 | 095 | 4mm | 25 | 6 | 7 |
| LOMO_095 | 095 | 105 | 6mm | 25 | 6 | 7 |
| LOMO_105 | 105 | 110 | 4mm | 25 | 6 | 7 |
| LOMO_110 | 110 | 115 | 6mm | 25 | 6 | 7 |
| LOMO_115 | 115 | 085 | 4mm | 25 | 6 | 7 |

Validation recordings remain entirely held out, with fixed model hyperparameters; no validation/test fault rows are used for supervised fitting. These 6 folds are related training experiments and not independent random trials.

## Primary results: 36 distinct sensor-fault recordings (no repeated IML)
This is the primary recording-level evaluation. PIC, PIM and WAF each contribute **12 unique recordings**, and each is tested exactly once at its held-out fault magnitude. IML results are kept separate because only two distinct cases exist.
| Model | Correct unique recordings | Recording-family accuracy |
|---|---:|---:|
| Majority_class | 12/36 | 0.333 |
| Random_uniform_per_recording | 5/36 | 0.139 |
| RF_10 | 27/36 | 0.750 |
| RF_10_plus_residual | 26/36 | 0.722 |
| Tiny_CNN | 23/36 | 0.639 |

**Caveat:** unique recordings may still share the same programmed driving-cycle trajectories. Six magnitude folds are not six independent vehicle studies.

## Supplementary: 42 fold-recording evaluations (IML repeats)
| Model | Correct / 42 fold-recording evaluations | Accuracy | Macro family recall* |
|---|---:|---:|---:|
| Majority_class | 12/42 | 0.286 | 0.250 |
| Random_uniform_per_recording | 5/42 | 0.119 | 0.104 |
| RF_10 | 33/42 | 0.786 | 0.812 |
| RF_10_plus_residual | 32/42 | 0.762 | 0.792 |
| Tiny_CNN | 23/42 | 0.548 | 0.479 |

*The 42 evaluations contain **38 distinct fault recordings** (36 standard-magnitude files tested once and only **2 IML files tested three times each**); do not treat all 42 as independent. Macro mean is per family over these repeated-fold evaluations, **not** a statistically reliable IML recall estimate.*
- Uniform-random **per-class theoretical expectation = 25%**. Seeded single random baseline produced 5/42 = 0.119; 10,000 seeded Monte Carlo draws yielded mean 0.250, central 95% range 0.119–0.381. Random baseline has no sensor data.
- Deterministic majority-class training prior resolves the PIC/PIM/WAF training-class count tie to **PIC**, yielding 12/42, rather than claiming a privileged majority class.

### Family-wise counts and recall (recording votes)
| Model | PIC (12) | PIM (12) | WAF (12) | IML (2 unique, repeated 6 evaluations) |
|---|---|---|---|---|
| Majority_class | 12/12 | 0/12 | 0/12 | 0/6 |
| Random_uniform_per_recording | 3/12 | 2/12 | 0/12 | 0/6 |
| RF_10 | 8/12 | 10/12 | 9/12 | 6/6 |
| RF_10_plus_residual | 8/12 | 9/12 | 9/12 | 6/6 |
| Tiny_CNN | 9/12 | 7/12 | 7/12 | 0/6 |

**IML recall: NOT EVALUABLE RELIABLY.** Only two independent recordings (4 mm, 6 mm) from one cycle; each is evaluated repeatedly with different fitted models. A 6/6 fold result means **only two unique leaks**. It is not evidence of reliable physical leak diagnosis.

### Confusion matrix — sixfold aggregated recording votes
Rows = actual, columns = predicted in order **PIC, PIM, WAF, IML**. IML rows repeat both physical files three times; all other families are unique.

**RF_10**
| Actual \ Predicted | PIC | PIM | WAF | IML |
|---|---:|---:|---:|---:|
| PIC | 8 | 3 | 1 | 0 |
| PIM | 0 | 10 | 1 | 1 |
| WAF | 0 | 3 | 9 | 0 |
| IML | 0 | 0 | 0 | 6 |

**RF_10_plus_residual**
| Actual \ Predicted | PIC | PIM | WAF | IML |
|---|---:|---:|---:|---:|
| PIC | 8 | 3 | 1 | 0 |
| PIM | 0 | 9 | 2 | 1 |
| WAF | 0 | 3 | 9 | 0 |
| IML | 0 | 0 | 0 | 6 |

**Tiny_CNN**
| Actual \ Predicted | PIC | PIM | WAF | IML |
|---|---:|---:|---:|---:|
| PIC | 9 | 3 | 0 | 0 |
| PIM | 1 | 7 | 4 | 0 |
| WAF | 0 | 5 | 7 | 0 |
| IML | 1 | 4 | 1 | 0 |

### Stable correct-family recognition delay
| Model | 10-second-stable correct recognitions / 42 | Median confirmation delay among those achieving it |
|---|---:|---:|
| Majority_class | 12/42 | 19.51 seconds |
| Random_uniform_per_recording | 5/42 | 19.51 seconds |
| RF_10 | 39/42 | 19.51 seconds |
| RF_10_plus_residual | 37/42 | 19.51 seconds |
| Tiny_CNN | 32/42 | 27.28 seconds |

**Caution:** transient correct predictions can satisfy the 10-second stability condition even when the full-recording majority vote is wrong. Delay is conditional on a sustained correct run and does not measure *fault onset detection*. Full per-recording delays (or missed sustained identification) are in `G4_per_recording_postonset.csv`.

## Unknown-family rejection — leave one entire family out
A separate Random Forest is trained on the other family labels, keeping all held-out unknown-family recordings completely unseen. A low-confidence `UNKNOWN` threshold is set using **known-family validation recordings only**, at the 10th percentile of the validation *recording-mean maximum class probability*. No unknown examples used for training or thresholding. Exact lists in `G4_unknown_family_splits.json`.
| Omitted family | Unique unknown recordings | Rejected as UNKNOWN | Confidently assigned a wrong known family | Known validation accepted |
|---|---:|---:|---:|---:|
| PIC | 12 | 3/12 | 9/12 | 4/5 |
| PIM | 12 | 3/12 | 9/12 | 4/5 |
| WAF | 12 | 0/12 | 12/12 | 4/5 |
| IML | 2 | 0/2 | 2/2 | 5/6 |

**Unknown-fault rejection fails particularly for WAF and IML.** A large share of omitted-family cases receive confidently wrong known-family predictions. Calibration uses very few known recordings, so confidence thresholds and results are exploratory only.

## Methodological limits and verdict
- **No time feature enters any model**, but models can still learn *operating phase* indirectly from other correlated sensors and the repeatable scripted WLTP/FTP75 driving cycles. Magnitude holdout does not prove new-engine, new-cycle or real-car generalization.
- Models were fixed small baselines, not tuned across independent datasets; the CNN had three epochs on capped windows. No class-level calibration of RF probabilities was established.
- This is **fault-family identification conditional on known post-onset state**. It says nothing about first detecting an unknown fault in normal driving, or an autonomous combined detector+classifier.
- Small source cohort and repeated IML testing mean confidence claims should be limited; data are engine-bench recordings rather than real petrol passenger-car faults.
- **Conclusion:** The 10-sensor RF outperforms majority and uniform-random baselines on held-out known magnitude experiments. Adding G2 Ridge residual features does **not** improve this benchmark. Small CNN underperforms RF. Unknown-family rejection is **not reliable**, and physical IML recall is **not evaluable reliably**. This is controlled diagnosis evidence only, **NOT deployment-validated fault diagnosis**.

## Code implemented / actually executed / result validated
| Item | Code implemented | Actually executed | Result validated |
|---|---|---|---|
| Original CSV/onset and exact splits | Yes | Yes | Yes |
| Post-onset 4-family RF benchmark | Yes | Yes | Computationally, not externally |
| Training-only fitted MAF/PIM residuals | Yes | Yes | Computationally, not externally |
| Causal tiny CNN | Yes | Yes | Computationally, not externally |
| Recording-vote, confusion and stable-delay metrics | Yes | Yes | Numerically |
| Uniform-random and majority baselines | Yes | Yes | Numerically |
| Leave-one-family-out UNKNOWN rejection | Yes | Yes | Numerically; weak confidence |
| IML reliable fault recall | No | No | No: only 2 independent cases |
| Real petrol-car family diagnosis | No | No | No: no real-car validation |

## Exact execution commands
```powershell
python -m pip install -r requirements.txt
python scripts/run_g4.py --data-zip "C:\data\trainingdata.zip"
python scripts/build_report.py
python -m unittest discover -s tests -v
```
Actual CPU execution log: `logs/G4_training_and_evaluation.log`. Automated tests output: `logs/G4_tests.log`. Checkpoints for each of the six folds (`*.joblib`, `*.pth`) and exact test splits in the included package. Original raw dataset provided separately.
