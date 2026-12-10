# G4 execution status — 2026-11-20

**Scope**: LiU-ICE controlled post-onset 4-family diagnosis only. No detection, Toyota, VED, G5, dashboard, new large architectures, or hardware.

| Requested item | Code implemented | Actually executed | Result validated |
|---|---|---|---|
| Post-onset four-family task; no elapsed-time feature | YES | YES, 38 real fault recordings | Verified parsing and code/data invariant |
| Majority-class and uniform-random-per-class baselines | YES | YES | Numerically validated; random expectation 25% |
| Six recording/magnitude-disjoint test folds | YES | YES | Full exact recording manifests and overlap tests |
| RF on all ten measured sensors | YES | YES, six saved folds | Computationally verified; real-car transfer NOT validated |
| RF + G2 full-sensor MAF/PIM residuals | YES | YES, six saved folds | Residuals fit only on training recordings' healthy pre-onset parts; no demonstrated benefit |
| Small causal 1D CNN | YES | YES, six saved fold checkpoints | Model replay/checkpoint checks; no independent engine validation |
| Per-recording majority vote, family counts, confusion matrices | YES | YES | Numerically verified; IML repeats separated |
| Ten-second stable-family confirmation times | YES | YES | Numerically verified; conditional on known fault onset |
| Leave-one-family-out unknown rejection | YES | YES, four family holdouts | Numerically verified; unsafe rejection performance |
| Reliable IML recall | NO | NOT EVALUABLE | Two unique leak recordings cannot establish reliability |
| Real-world vehicle diagnosis | NO | NOT EXECUTED | No validated real-car fault data |

**Primary recording-level results:** 36 distinct PIC/PIM/WAF sessions, one held-out magnitude test per original recording: majority PIC **12/36**, random uniformly sampled one seed **5/36** (theoretical expectation 25%), 10-sensor RF **27/36**, RF+MAF/PIM residual **26/36**, tiny CNN **23/36**. IML: 2 independent cases, each repeated across 3 folds; **not evaluable reliably**. No unknown-rejection reliability demonstrated.

**Tests:** 13/13 passed on original LiU-ICE ZIP. Exact code and output in `logs/`.

All original `trainingdata.zip` recordings remain external and unchanged.
