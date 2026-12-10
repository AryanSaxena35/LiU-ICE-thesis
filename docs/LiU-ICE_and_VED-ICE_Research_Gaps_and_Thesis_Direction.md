# LiU-ICE and VED-ICE: Research Gaps and Thesis Direction

Nov 23, 2026 · @edualc

## Executive answer

For LiU-ICE, the defensible open gap is keeping false alarms under control when the driving cycle changes, judged against timing and operating-regime shortcut controls. G1–G8 investigated it and got a negative, partly defective result, so it is open, not bridged. For VED-ICE there is no health-monitoring literature and no fault labels; the defensible gap is alert-rate calibration on unseen vehicles with missing, multi-rate signals. G3c exposed that problem (about 0.93 alerts/h on validation vehicles became 2.85/h on unseen ones) but did not solve it.

|  | LiU-ICE | VED-ICE |
| --- | --- | --- |
| Verified gap | Cross-cycle false alarms (author-stated: nominal FAR 0.913 on a new cycle, Coursey et al. 2025); no timing/regime controls in any LiU-ICE paper read | Calibrated health alerting on unseen vehicles; no VED health study found |
| What G1–G8 did | Event-level detection incl. WLTP→FTP75 (negative); time-only control (valid in G1, degenerate in G2/G2b); onset-known diagnosis 27/36 | Leakage-free vehicle-disjoint IF/GRU; median-fill bias removed; 2- vs 4-sensor models; guarded inference |
| Status | Investigated, not bridged | Problem measured, not solved |
| Next method | Regime-conditional conformal calibration of physics-structured residuals, with elapsed-time, regime-only and pseudo-onset controls | Same calibration, conditioned on regime and signal availability, with a time-aware model |
| Measurable success | Fewer target-cycle healthy alarms/h than a global threshold at equal detection, and more detections than every control | Fewer unseen vehicles whose alert-rate CI excludes the target |
| Falsified if | A control matches the detector, or alarms do not fall | No reduction versus global calibration |

**Recommendation.** A LiU-centred thesis (direction D1, 72/100 in Section 10) with a VED chapter that reuses the same calibration code. The two datasets are linked by one question — does a threshold keep its alarm rate under shift? — never by shared training or labels.

**Two corrections from this review.**

- The provenance question is mostly answered. "26 WLTP training recordings" describes the DX'25 release. Our 41 files (3 nominal + 38 faulty, WLTP + FTP-75, magnitudes 0.85–1.15) match the DX'26 release. A hash comparison is still required.
- G4's FTP75 15/18 vs WLTP 12/18 is not a significant difference (Fisher exact p = 0.44). It should not be reported as a cycle effect.

G4's 27/36 is conditional bench family recognition after a known onset; it is not real-car fault-detection accuracy. No VED alert is a verified false alarm or fault.

## 1. LiU-ICE: dataset identity and provenance

LiU-ICE is a real engine test-bench benchmark from Linköping University. Our 41-recording archive matches, by count and composition, the 41-file FTP-75 + WLTP release used in the DX'26 LiU-ICE track. It does not match the older 25/26-file WLTP-only releases. This match is strong but unverified by hash, so the provenance warning stays, in a narrower form.

| Attribute | Verified value | Source |
| --- | --- | --- |
| Official name | LiU-ICE Industrial Fault Diagnosis Benchmark | [Jung, Frisk, Krysander 2024, arXiv:2408.13269](https://arxiv.org/html/2408.13269v1) |
| Authors / institution | Daniel Jung, Erik Frisk, Mattias Krysander; Vehicular Systems, Dept. of Electrical Engineering, Linköping University | same |
| Peer-reviewed reference | Jung et al. (2025), *A fault diagnosis benchmark of technical systems with incomplete data — six solutions*, Control Engineering Practice 164, 106427, DOI [10.1016/j.conengprac.2025.106427](https://doi.org/10.1016/j.conengprac.2025.106427) | [open-access PDF](https://aisberg.unibg.it/bitstream/10446/303427/1/%5bJung%5d%20Fault%20diagnosis%20benchmark%20LiU-ICE.pdf) |
| Dataset paper DOI | None found for the 2024 benchmark description itself; it is an arXiv preprint | arXiv:2408.13269 |
| Download page | [vehsys.gitlab-pages.liu.se/diagnostic\_competition](https://vehsys.gitlab-pages.liu.se/diagnostic_competition/); the current page is titled for IFAC SafeProcess 2027 and offers `trainingdata_2027.zip` | page, read 23 Nov 2026 |
| Engine | Four-cylinder turbocharged engine on a test bench; the air path is the monitored system. Displacement is not stated. | arXiv:2408.13269 |
| Fuel | Gasoline ("turbocharged gasoline engine") | [Rogowski & Sztyber-Betley 2026](https://drops.dagstuhl.de/storage/01oasics/oasics-vol148-dx2026/OASIcs.DX.2026.15/OASIcs.DX.2026.15.pdf); [Mohammadi et al. 2025](https://arxiv.org/pdf/2509.18810) |
| Sampling | 20 Hz, CSV, first column `time` | arXiv:2408.13269 |
| Signals | 8 sensors: y\_pic (intercooler pressure), y\_pim (intake manifold pressure), y\_pamb, y\_Tic, y\_Tamb, y\_Waf (air mass flow after filter), y\_ω (engine speed), y\_xpos (throttle position). 2 actuators: u\_wg (wastegate), u\_mf (injected fuel mass). Units are not given in the paper text. | arXiv:2408.13269 |
| Fault mechanism | Sensor faults y = (1+f)·x injected in the ECU on y\_pic, y\_pim, y\_Waf. Intake-manifold leak f\_iml made by opening a valve (4 mm, 6 mm orifice). | arXiv:2408.13269 |
| Onset | About 120 s into every dataset; the fault persists to the end | arXiv:2408.13269; [DX'25 paper](https://drops.dagstuhl.de/storage/01oasics/oasics-vol136-dx2025/OASIcs.DX.2025.14/OASIcs.DX.2025.14.pdf) |
| Independent units | One engine on one bench in every published description (reviewer reading: no paper describes a second engine) | all LiU-ICE papers reviewed |
| Labels | Fault family and magnitude in the file name; approximate onset time. No per-sample ground truth beyond onset. | arXiv:2408.13269 |
| Official scoring | Streaming, per-sample FAR, TDR, FIA on a secret test set; total = ((1−FAR)+TDR+FIA)/3 | [DX'25 paper](https://drops.dagstuhl.de/storage/01oasics/oasics-vol136-dx2025/OASIcs.DX.2025.14/OASIcs.DX.2025.14.pdf) |

### Releases and how our archive fits

| Release (source) | Files | Composition | Cycles | Sensor-fault magnitudes |
| --- | --- | --- | --- | --- |
| Benchmark description ([arXiv 2024](https://arxiv.org/html/2408.13269v1)) | 25 | 2 nominal + 21 sensor-fault + 2 leak | WLTP | −20 % to +15 % (7 levels) |
| SafeProcess 2024 competition ([CEP 2025](https://doi.org/10.1016/j.conengprac.2025.106427)) | 8 train + 17 test | train: 1 nominal + 7 faulty; test adds a nominal file | WLTP | test includes magnitudes unseen in training |
| DX'25 ([OASIcs DX.2025.14](https://doi.org/10.4230/OASIcs.DX.2025.14)) | 26 train | 20 fault realisations listed; nominal count not stated | WLTP; test may use other cycles | ±5, ±10, ±15 % |
| DX'26 track, as used by [Rogowski & Sztyber-Betley](https://doi.org/10.4230/OASIcs.DX.2026.15) | 41 validation files | nominal + faults | FTP-75 and WLTP | 0.85–1.15; leaks 4 and 6 mm |
| Current download page | "three datasets from nominal operation and 38 datasets with different fault scenarios" | 3 + 38 = 41 | text still says WLTP in all training data | not listed |
| **Our archive** (\[G1\] `reports/liu_provenance.json`) | **41** | WLTP 22 (NF 2, PIC 6, PIM 6, WAF 6, IML 2) + FTP75city2 19 (NF 1, PIC 6, PIM 6, WAF 6) | WLTP, FTP75city2 | 085–115 (no 080) |

**Provenance verdict.** The "26 WLTP training recordings" figure is the DX'25 release. Our 41 files match the DX'26/current release on four counts: 41 files, 3 nominal + 38 faulty, both FTP-75 and WLTP, and magnitudes 0.85–1.15. Three things keep this unverified. No SHA-256 comparison has been made against `trainingdata_2027.zip`. The download page contradicts itself ("eight datasets", "WLTP … in all datasets"). Its update note reads "July 18th, 2027", a date that has not yet occurred. Wording to use: "a 41-recording LiU-ICE archive consistent with the DX'26 public release (hash not verified)".

**Limits on transfer to real cars (reviewer inference).** One engine, scripted cycles followed by a driver model, and sensor faults injected as software gains. Four of the ten channels (y\_pic, y\_Tic, u\_wg, u\_mf) are rarely or never exposed through generic SAE J1979 Mode 01 on typical passenger cars. Results therefore describe bench air-path diagnosis, not on-road health monitoring.

A separate Linköping study ([Jung & Westny 2026](https://doi.org/10.4230/OASIcs.DX.2026.19)) uses other faults from the same bench (air-filter clogging, leaks after the filter and before the throttle, intermittent sensor faults). The group therefore holds more data than the public releases.

## 2. VED and its ICE subset

VED is a naturalistic fleet energy dataset with no fault, DTC, maintenance or health labels. The publisher calls the 264 ICE vehicles "gasoline", but no per-vehicle fuel field has been verified by us. It supports energy, driving-behaviour and unlabeled normal-behaviour research, not fault detection.

### Source-documented facts

| Attribute | Value | Source |
| --- | --- | --- |
| Publication | G. S. Oh, D. J. LeBlanc, H. Peng, *Vehicle Energy Dataset (VED), A Large-scale Dataset for Vehicle Energy Consumption Research*, IEEE T-ITS (online 2020), DOI [10.1109/TITS.2020.3035596](https://doi.org/10.1109/TITS.2020.3035596) | [GitHub README](https://github.com/gsoh/VED); [arXiv:1905.02081](https://arxiv.org/pdf/1905.02081) |
| Download / licence | [github.com/gsoh/VED](https://github.com/gsoh/VED), Apache 2.0 | README |
| Fleet | 383 personal cars, Ann Arbor, Michigan; Nov 1 2017 – Nov 9 2018; 373,964 miles | arXiv Table I |
| Categories (Table I) | ICE with fuel signal 249; ICE "No Fuel" 15 (ICE total 264); HEV 90 + 2; PHEV 24; EV 3 | arXiv Table I |
| Fuel type | Abstract: "264 gasoline vehicles". The body never mentions diesel, so diesel is neither confirmed nor excluded. | arXiv |
| Acquisition | Consented owners; OBD-II loggers sending GPS and OBD-II signals over cellular links; standard and OEM-specific PIDs; with Argonne and Idaho National Labs | arXiv §II |
| Nominal update intervals (Table II) | Speed 1 s; RPM 2 s; MAF 2 s; absolute load 5 s; fuel rate 5 s; STFT 5 s; LTFT 30 s; GPS 3 s; outside air temperature 60 s | arXiv Table II |
| Availability | Uneven: fuel rate populated in 0.3 % of ICE/HEV data, absolute load in 83.9 % | arXiv Table II |
| Dynamic columns | DayNum, VehId, Trip, Timestamp(ms), lat/lon, Vehicle Speed, MAF, Engine RPM, Absolute Load, OAT, Fuel Rate, AC/heater power, HV battery signals, STFT/LTFT banks 1–2 | README |
| Static file | `VED_Static_Data_ICE&HEV.xlsx`: VehId, EngineType, Vehicle Class, Engine Configuration & Displacement, Transmission, Drive Wheels, Generalized\_Weight | README |
| De-identification | Random "fogging" near trip start and end, an Ann Arbor geofence, and trimming to the first and last major intersection | arXiv §III |
| Health ground truth | None: the paper does not mention fault codes, DTCs, maintenance, vehicle health or anomaly detection | arXiv (full text) |
| Stated purposes | Energy modelling, driver behaviour, ML/DL, traffic-simulator calibration, route choice | arXiv abstract |

### What our processing reports add (not source-verified)

These come from G1/G3b/G3c reports as summarised in the G8 audit. The static workbook was not in the audit packs.

- Part 1 of the dynamic data: 22 weekly CSVs, 10,236,957 rows; 247 ICE-candidate vehicles observed.
- Workbook counts recorded earlier: 263 ICE + 1 explicitly diesel + 93 HEV, versus the publisher's 264 / 92. The mismatch is unexplained.
- Row spacing median about 700 ms, irregular. This is shorter than any nominal update interval, which fits asynchronous rows written whenever any one signal updates (reviewer inference).
- MAF and/or absolute load missing for trips of 95 of 247 vehicles.

### Which tasks VED genuinely supports

| Task | Supported? | Why |
| --- | --- | --- |
| Energy / fuel modelling | Yes | Designed for it; most published uses |
| Driving-behaviour analysis | Yes | GPS + speed traces, a year of seasons |
| Normal-behaviour modelling | Yes, with caveats | Health state of each car is unknown; "normal" means "typical fleet operation" |
| Unlabeled anomaly monitoring | Yes, as alert-rate and calibration studies only | No way to call an alert true or false |
| Fault detection / diagnosis | No | No fault, DTC or maintenance ground truth |
| Prognostics / RUL | No | No failure or degradation labels |

**Reviewer inference.** De-identification trims trip starts and ends, so cold starts and idle periods, where many engine faults show first, are under-represented.

## 3. Dataset comparison and invalid comparisons

The two datasets answer different questions: LiU-ICE has labels but one engine; VED has 247+ vehicles but no labels. They share no sensor contract, sampling regime or ground truth, so no number from one can be compared with a number from the other.

| Dimension | LiU-ICE | VED-ICE |
| --- | --- | --- |
| Provenance | Linköping test bench; public releases 2024–2026; our 41-file archive hash-unverified | U. Michigan fleet study; public GitHub; Part 1 dynamic archive hashed; static XLSX missing |
| Acquisition | Bench instrumentation, ECU-injected faults, 20 Hz | Commercial OBD-II loggers, cellular upload, 1–60 s nominal intervals |
| Population | 1 turbocharged gasoline engine | 264 ICE (publisher), 247 observed in Part 1; fuel per vehicle unverified |
| Measurements | 8 sensors + 2 actuator commands, air path | Speed, RPM, MAF, absolute load, fuel trims, OAT, GPS; availability varies by vehicle |
| Fault labels | Family + magnitude + approx. onset | None |
| Healthy exposure | 3 nominal recordings, about 1.245 h distinct (G8) | Unknown: no car is certified healthy |
| Time | Uniform 20 Hz `time` column | Real `Timestamp(ms)`, irregular, multi-rate |
| Independent units | 1 engine; 41 recordings | 247 vehicles; trips nested in vehicles |
| Operating regimes | WLTP and FTP-75 city, scripted | Year of real traffic, seasons, highway and downtown |
| Main limitation | Single engine; injected sensor gains; onset always ≈120 s | No health ground truth; de-identified trip trimming |
| Appropriate ML tasks | Detection, isolation, open-set, magnitude and cycle shift | Normal-behaviour modelling, forecasting, alert-rate calibration, data-quality study |
| Real-car relevance | Low-to-moderate: some channels map to OBD PIDs (MAP, MAF, RPM, throttle, baro, ambient) | Moderate: same kind of OBD channels and sampling problems as a real logger |

### Scientifically invalid comparisons

1. LiU detection or isolation scores beside VED alert rates. One is labelled, the other is not.
2. Any VED alert rate called a false-alarm rate. No VED car is certified healthy.
3. Training on LiU and scoring VED (or the reverse). Channels, units, rates and engines differ.
4. G4's 27/36 compared with competition FIA or TDR. G4 is recording-level, onset-known and internal; competitions are per-sample, streaming and on secret data.
5. Our internal LiU results called "DX'25" or "DX'26" results. We never ran the official evaluation.
6. VED alert rates compared with Toyota carOBD alert rates. Toyota has no verified wall clock (G8: about 2.04 rows per ECU-runtime second).
7. VED 4-sensor test results compared with 2-sensor-expanded results as if both were out-of-sample. 17 of the 23 four-sensor test vehicles are in the two-sensor training set (G8 finding).

## 4. Verified literature review

LiU-ICE has a small, active literature (2024–2026) built around competitions; its consistent unsolved problems are unseen magnitudes, new driving cycles and false alarms under distribution shift. For VED I found no peer-reviewed study using it for fault diagnosis or health anomaly detection; its uses are energy research. 21 papers are listed: 15 dataset-specific, 6 related.

### DIRECT DATASET-SPECIFIC EVIDENCE — LiU-ICE (and the same Linköping test bench)

| Authors/Year | Paper | DOI/URL | Dataset | Method | Evaluation protocol | Reported results | Author-stated limitation | Reviewer-inferred limitation | Remaining gap |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Jung, Frisk, Krysander 2024 | The LiU-ICE Benchmark – An Industrial Fault Diagnosis Case Study | [arXiv:2408.13269](https://arxiv.org/html/2408.13269v1) (preprint) | 25 WLTP files | Benchmark + mean-value engine model (94 equations, redundancy 4) | None (data paper) | None | Training data "not representative of all fault scenarios"; model parameters withheld | One engine; WLTP only | Cycle shift; unknown faults |
| Jung et al. 2025 (27 authors) | A fault diagnosis benchmark of technical systems with incomplete data — six solutions | [10.1016/j.conengprac.2025.106427](https://doi.org/10.1016/j.conengprac.2025.106427) | SafeProcess 2024: 8 train, 17 test, WLTP | Six teams: NN+ridge residuals; RLS + KL open-set; Gaussian/KL matching; ANFIS; CCDNN; β-VAE + OC-SVM | Secret test with unseen magnitudes | Best 1−FAR/TDR/TIR: RLS 100.0/83.1/85.5 %; ANFIS 99.9/97.2/68.0 %; two DL entries had FAR ≈ 64–70 % | Unseen magnitudes are the main challenge; false alarms partly from ambient out-of-distribution data; one-sign training hurt PIM/WAF isolation | WLTP only; no unknown faults in test; two solutions report internally inconsistent numbers | Cycle shift; unknown faults |
| Pill, Jung et al. 2025 | The DX Competition 2025 and Its Benchmarks | [10.4230/OASIcs.DX.2025.14](https://doi.org/10.4230/OASIcs.DX.2025.14) | 26 WLTP training files | Benchmark design; Docker streaming evaluation | Secret test "can be other driving cycles" | No LiU-ICE results | — | Per-sample metrics only | — |
| Coursey, Diaz-Gonzalez, Quinones-Grueiro, Biswas 2025 | Data-Driven Fault Detection and Isolation Enhanced with System Structural Relationships | [10.4230/OASIcs.DX.2025.15](https://doi.org/10.4230/OASIcs.DX.2025.15) | 25 files; hidden unseen city cycle | Transformer autoencoder + 7 s persistence; MSO-structured MLP residuals; softmax with unknown threshold | Fixed split, held-out magnitudes, then hidden data | Known cycle: TDR 0.87, FAR 0.00, FIA 0.738. New city cycle: nominal FAR 0.913, mean FAR 0.526, FIA 0.662. Won (71.2) | Autoencoder does not transfer to a new nominal distribution; 4 mm leak hard; unknown faults untested; no ablations | "Competition data" results include classifier training data | **Cross-cycle false-alarm control** |
| Rogowski, Sztyber-Betley 2026 | Physics-Informed ML Diagnostic Engine: DXC'26 LiU-ICE Track Solution | [10.4230/OASIcs.DX.2026.15](https://doi.org/10.4230/OASIcs.DX.2026.15) | 41 files, FTP-75 + WLTP; hidden WLTP, FTP75 City/Highway | Grey-box NN residuals from MSO sets; warm-up-based adaptive threshold; signature matching | Developed on the 41 files; official hidden test | Hidden: TDR 92.26 %, 1−FAR 92.14 %, FIA 79.62 %, score 88.01 % | 0.95/1.05 faults hard; leak isolation weak; 90 s warm-up can mask a fault | Warm-up rule leans on the fixed ≈120 s onset; no timing control | **Timing-shortcut controls**; independent healthy exposure |
| Jung, Westny 2026 | Uncertainty-Aware Fault Diagnosis of Unknown Faults Using Ensemble-Based NODE Residuals | [10.4230/OASIcs.DX.2026.19](https://doi.org/10.4230/OASIcs.DX.2026.19) (journal: MSSP 242, 113599) | Same bench, other faults; ftp75 city2 example | NODE residual ensembles; adaptive threshold; training-density OOD measure | About 10 % of data for training | Qualitative only in the abstract | OOD inputs inflate thresholds and cause missed detections; training-data design matters | Journal version not read | Quantified cross-cycle calibration |
| Mohammadi, Krysander, Jung, Frisk 2025 | Probabilistic Machine Learning for Uncertainty-Aware Diagnosis of Industrial Systems | [arXiv:2509.18810](https://arxiv.org/pdf/2509.18810) (preprint) | LiU-ICE, several cycles | LSTM ensemble (mean/std heads); OOD gating + adaptive threshold; OC-SVM baseline | Nominal for train/val; faults + extra nominal for test | Full method: p\_FA 0.501 %, p\_MD 38.36 % | Gaussian assumption; OOD gating can hide faults | High missed detection; split sizes unstated | Detection power at a fixed alarm budget |
| Corrini, Mazzoleni, Scandella, Previdi 2025 | A Novel Quadratic Entropy Classifier for FDI with Application to the LiU-ICE Benchmark | [hdl.handle.net/10446/317666](https://aisberg.unibg.it/handle/10446/317666) | LiU-ICE | Quadratic-entropy residual classifier vs open-set best solution | Not read | Not read | — | Venue not verified | — |
| Jung, Ng, Frisk, Krysander 2018 | Combining model-based diagnosis and data-driven anomaly classifiers for fault isolation | [10.1016/j.conengprac.2018.08.013](https://doi.org/10.1016/j.conengprac.2018.08.013) | Same engine bench (pre-benchmark data) | Residuals + incremental anomaly classifiers | Bench data | Identifies unknown and multiple faults from single-fault training | Lack of fault training data | Pre-benchmark release | — |
| Jung 2020 | Data-Driven Open-Set Fault Classification of Residual Data Using Bayesian Filtering | [10.1109/TCST.2020.2997648](https://doi.org/10.1109/TCST.2020.2997648) | Engine bench | Weibull-calibrated OC-SVM + Bayesian filtering | Bench data | Open-set classification of residuals | Unknown faults, limited data | Metadata verified only | Open-set already addressed |
| Lundgren, Jung 2022 | Data-driven fault diagnosis analysis and open-set classification of time-series data | [10.1016/j.conengprac.2021.105006](https://doi.org/10.1016/j.conengprac.2021.105006) | Engine bench | KL-divergence class models; fault-size estimation | Bench data | Open-set + magnitude estimation | Class overlap for small faults | Metadata verified only | — |
| Jung 2022 | Automated Design of Grey-Box RNNs for Fault Diagnosis using Structural Models and Causal Information | [PMLR 168:8–20](https://proceedings.mlr.press/v168/jung22a.html) | Engine bench | Structural-model-driven grey-box RNN residuals | Bench data | Not extracted | — | — | Physics-guided residuals already established |

### DIRECT DATASET-SPECIFIC EVIDENCE — VED

| Authors/Year | Paper | DOI/URL | Dataset | Method | Evaluation protocol | Reported results | Author-stated limitation | Reviewer-inferred limitation | Remaining gap |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Oh, LeBlanc, Peng 2020 | Vehicle Energy Dataset (VED) | [10.1109/TITS.2020.3035596](https://doi.org/10.1109/TITS.2020.3035596) | VED | Descriptive case studies | None | Highway MPG ≈ 2× urban; summer 25.5 % > winter | Some cars give no fuel data; HEVs give no battery signals | No health labels; trips trimmed | All health tasks |
| Zhang et al. 2022 | Extended vehicle energy dataset (eVED) | [arXiv:2203.08630](https://arxiv.org/abs/2203.08630) (preprint) | VED + map data | GPS calibration, road attributes | None | Enriched dataset | — | Energy focus only | — |
| Khiari, Olaverri-Monreal 2023 | Uncertainty-Aware Vehicle Energy Efficiency Prediction using an Ensemble of Neural Networks | [10.1109/MITS.2023.3268032](https://doi.org/10.1109/MITS.2023.3268032) | VED | Neural-network ensemble with uncertainty | Per vehicle/energy type | Not extracted | — | Energy, not health | Calibrated uncertainty for *health* alerts on VED |

No VED paper on fault diagnosis, anomaly detection, missing-sensor robustness or cross-vehicle health monitoring was found (searches up to 23 Nov 2026). Absence in search is not proof of absence.

### RELATED BUT INDIRECT RESEARCH

| Authors/Year | Paper | DOI/URL | Dataset | Method | Evaluation protocol | Reported results | Author-stated limitation | Reviewer-inferred limitation | Remaining gap |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Geglio et al. 2022 | Deep Convolutional Autoencoder for Assessment of Drive-Cycle Anomalies in Connected Vehicle Sensor Data | [arXiv:2202.07592](https://arxiv.org/abs/2202.07592) (preprint) | Proprietary powertrain drive cycles | Convolutional autoencoder vs outlier detectors | Unsupervised | AE beat other detectors | No labelled problems typical | Proprietary; preliminary | Not on VED/LiU |
| Hojjati et al. 2026 | EngineAD: A Real-World Vehicle Engine Anomaly Detection Dataset | [arXiv:2603.25955](https://arxiv.org/pdf/2603.25955.pdf) (preprint) | 25 trucks, 13 sensors, technician labels | 9 detectors incl. Isolation Forest, OC-SVM, AE, Deep SVDD | Per-vehicle one-class, 95th-percentile threshold | Mean F1 ≈ 0.64–0.65 for all; per-truck 0.21–0.93 | Strong cross-vehicle variability; PCA hides sensors | Labels lightly described | Cross-vehicle generalisation |
| Che et al. 2018 | Recurrent Neural Networks for Multivariate Time Series with Missing Values (GRU-D) | [10.1038/s41598-018-24271-9](https://doi.org/10.1038/s41598-018-24271-9) | Clinical + synthetic | GRU with masks and time gaps | Supervised | Not extracted | — | Not vehicle data | Untested on VED |
| Wu, Keogh 2021 | Current Time Series Anomaly Detection Benchmarks are Flawed and are Creating the Illusion of Progress | [10.1109/TKDE.2021.3112126](https://doi.org/10.1109/TKDE.2021.3112126) | Yahoo, NASA, Numenta etc. | Benchmark critique | — | Four flaws: triviality, unrealistic density, mislabels, run-to-failure bias | — | — | Applies to LiU's fixed-onset design |
| Kapoor, Narayanan 2023 | Leakage and the reproducibility crisis in machine-learning-based science | [10.1016/j.patter.2023.100804](https://doi.org/10.1016/j.patter.2023.100804) | 17 fields | Leakage taxonomy, model info sheets | — | Leakage found in 294 papers | — | — | Method for our leakage audit |
| Bates, Candès, Lei, Romano, Sesia 2023 | Testing for outliers with conformal p-values | [10.1214/22-AOS2244](https://doi.org/10.1214/22-AOS2244) | Real + simulated | Conformal p-values; FPR bounds | — | Finite-sample false-positive control | Needs exchangeable reference data | Time-series dependence breaks exchangeability | Calibration under shift |

**Verification level.** Full text (or full extraction) read: arXiv:2408.13269, CEP 2025 six solutions, DX'25 benchmark, Coursey 2025, Rogowski 2026, Jung & Westny 2026 abstract, Mohammadi 2025, VED arXiv, EngineAD. Bibliographic metadata only (title, authors, venue, DOI): all others. Method claims for metadata-only rows come from abstracts.

## 5. LiU-ICE research-gap matrix (L1–L10)

Two LiU-ICE gaps are verified in the literature: false alarms when the driving cycle changes (L2), and the absence of timing-shortcut controls (L4). Unseen magnitudes, unknown faults, explainability and speed are already the benchmark's core topics and are heavily covered. Certifying a low alarm rate is not possible with this dataset's healthy exposure.

| Gap | Status | Original paper / later studies | What was demonstrated | What remains | Valid LiU experiment? | Experiment that would establish or falsify a contribution | Limitation that could block it |
| --- | --- | --- | --- | --- | --- | --- | --- |
| L1 Unseen severities | ALREADY SUBSTANTIALLY ADDRESSED | Core design of the benchmark (2024); six solutions (2025); DX'25 and DX'26 test unseen magnitudes | Best 2024 entries reach TDR 83–97 %; DX'26 hidden TDR 92.26 % | Small faults (0.95/1.05) and one-sign training still fail | Yes | Leave-one-magnitude-out with recording-level CIs | 6 recordings per family per cycle; one engine |
| L2 Operating-condition (cycle) shift | VERIFIED LITERATURE GAP | 2024 paper: WLTP only. Coursey 2025: autoencoder "does not transfer" to a new cycle (nominal FAR 0.913). Jung & Westny 2026: OOD inputs inflate thresholds | DX'26 entry trained on both cycles reached 1−FAR 92.14 % | Train-on-one-cycle, deploy-on-another with a controlled false-alarm rate; no study isolates the cycle as the variable | Yes: 22 WLTP + 19 FTP75city2 recordings | WLTP→FTP75 and FTP75→WLTP: does regime-conditional calibration reduce healthy alarms/h versus a global threshold at equal detection? | FTP75 has 1 nominal recording; no FTP75 leak recordings |
| L3 Onset detection at a low alarm budget | PROMISING BUT NOT YET VERIFIED | Literature scores per-sample FAR/TDR; Solution 4 reports delays; Coursey uses a 7 s persistence filter | Sample-level FAR near 0 on known cycles | Event-level alarms per hour with CIs on held-out healthy recordings is not the literature's metric; novelty unverified | Yes, partially | Event metrics on recording-disjoint folds with exact Poisson CIs | Healthy exposure ≈ 1.245 h |
| L4 Shortcut learning / leakage | VERIFIED LITERATURE GAP (absent from the 7 LiU-ICE papers read in full) | No paper reports a time-only, regime-only or pseudo-onset control. DX'26 winner's threshold uses the first 90 s of each run | — | Whether published detectors exploit the fixed ≈120 s onset | Yes | Report every detector beside (a) elapsed-time and (b) operating-regime-only controls, and (c) pseudo-onsets in nominal runs | Onset is always ≈120 s, so timing and fault are confounded by design |
| L5 Few healthy recordings | NOT SUPPORTED BY THIS DATASET (for certifying an alarm rate) | Jung & Westny 2026; Mohammadi 2025: ensembles and adaptive thresholds | Lower FA with OOD gating, at the cost of missed detections | Statistically certifying ≤1 alarm/h | Method development only | Zero alarms in ≈3.0 h (one-sided 95 %) or 3.7 h (two-sided) healthy data needed to bound <1/h | 3 nominal recordings; pre-onset parts are all cycle starts |
| L6 Unknown-family recognition | ALREADY SUBSTANTIALLY ADDRESSED | Jung 2020 (TCST), Lundgren & Jung 2022, Corrini RLS + KL, Coursey unknown threshold, DX'26 f\_x class | Open-set methods exist; DX'26 includes an unknown class | Reliable rejection when families share symptoms (PIM vs WAF) | Yes, but only 4 families | Leave-one-family-out with rejection curves | IML only 2 recordings |
| L7 Sensor-efficient diagnosis | PROMISING BUT NOT YET VERIFIED | Coursey dropped 3 ambient signals; MSO residual selection is standard | Structural selection of residuals | Diagnosis restricted to channels a generic OBD logger exposes (MAP, MAF, RPM, throttle, baro, ambient temperature) | Yes | Same protocol with the OBD-observable subset vs all 10 channels | Software-injected faults may not look like real sensor faults |
| L8 Missing or degraded sensors | PROMISING BUT NOT YET VERIFIED | "Incomplete data" in the benchmark means few fault examples, not missing channels | — | Robustness to a dropped or frozen channel | Partly: dropout is realistic, noise injection is synthetic | Channel-dropout ablations per family | Synthetic corruption is weak evidence |
| L9 Explainable diagnosis | ALREADY SUBSTANTIALLY ADDRESSED | MSO residuals + fault signature matrices (Coursey; Rogowski; Jung 2022) | Which physical relation is violated | Explanations for purely black-box models | Yes | Compare isolation from residual signatures vs SHAP-style attributions | — |
| L10 Real-time inference | ALREADY SUBSTANTIALLY ADDRESSED (desktop) | Coursey 3.65 ms mean; Rogowski 0.82 ms per sample | Real-time on desktop CPU | Embedded-device latency | Not a data question | Raspberry Pi replay | Engineering, not a thesis contribution |

## 6. VED-ICE research-gap matrix (V1–V10)

On VED, every gap is "promising but not yet verified" or unsupported, because no health-monitoring literature on VED was found and no fault labels exist. The defensible VED questions are label-free: does an alert threshold calibrated on some vehicles keep its alert rate on unseen vehicles, and how should models handle missing and multi-rate signals?

No VED alert in this document or the thesis may be called a false alarm, a true detection or a mechanical fault.

| Gap | Status | What published research covers | Gap left? | Can VED answer it? | Fault ground truth needed? | Acceptable output and metrics | M.Tech feasible? |
| --- | --- | --- | --- | --- | --- | --- | --- |
| V1 Vehicle-to-vehicle generalisation | PROMISING BUT NOT YET VERIFIED | VED: energy only. EngineAD (trucks) reports strong cross-vehicle variability | Likely, for health monitoring | Only as transfer of alert rate and forecast error to unseen vehicles | Yes, for any detection claim | Alert rate/h per held-out vehicle with exact Poisson CI; forecast NLL; between-vehicle dispersion | Yes |
| V2 Missing sensors | PROMISING BUT NOT YET VERIFIED | GRU-D (clinical); VED paper documents uneven availability | Yes on VED | Yes: real missingness (MAF/load absent for 95/247 vehicles) | No | Alert-rate and score stability under real and masked missingness; abstention rate | Yes |
| V3 Irregular multi-rate sampling | PROMISING BUT NOT YET VERIFIED | GRU-D, attention-based models (general); none on VED found | Yes on VED | Yes: nominal intervals 1–60 s per signal | No | Forecast error vs gap length; calibration with time-aware vs forward-fill models | Yes |
| V4 Operating-regime dependence | PROMISING BUT NOT YET VERIFIED | VED paper: MPG varies with road type, speed, season, temperature, time of day | Yes for health normality | Yes: speed, OAT, day, GPS | No | Alert rate by regime bin; regime-conditional vs global calibration | Yes |
| V5 Sensor-efficient monitoring | NOT SUPPORTED BY THIS DATASET (as "diagnostic information") | — | — | Only predictive information (how well 2 signals predict the others) | Yes, to measure diagnostic value | Cross-signal prediction error, not detection | Partly |
| V6 Per-vehicle personalisation | PROMISING BUT NOT YET VERIFIED | — | Yes | Yes, with time-ordered splits per vehicle | No | Within-vehicle forecast error and alert-rate drift over months | Yes |
| V7 Self-supervised representations | PROMISING BUT NOT YET VERIFIED | General SSL; none on VED found | Unclear | Data yes; evaluation weak without labels | For usefulness claims, yes | Proxy tasks only (energy prediction, vehicle re-identification) | Risky |
| V8 Calibration and uncertainty | PROMISING BUT NOT YET VERIFIED | Conformal outlier testing (Bates 2023); VED uncertainty only for energy (Khiari 2023) | Yes for health alerts on VED | Yes: calibration is testable without labels | No | Alert-rate calibration error on unseen vehicles; CI coverage; abstention | Yes |
| V9 Leakage | PROMISING BUT NOT YET VERIFIED (low novelty) | Kapoor & Narayanan 2023 taxonomy | Good practice rather than a gap | Yes | No | Same metric with and without each leak | Yes |
| V10 Real-world OBD applicability | NOT SUPPORTED BY THIS DATASET | — | Yes | No: needs physical sessions | No for data quality; yes for faults | Per-PID rates, gaps, pair completeness on real sessions | Depends on hardware (G8 U4–U6) |

## 7. What G1–G8 already did: progress matrix

Our work has investigated most gaps, but none is bridged. LiU detection is a documented negative result with two control defects; LiU diagnosis is a conditional bench result (27/36 after known onset); VED work is a leakage-aware, unlabeled alert-rate pipeline whose calibration did not transfer to unseen vehicles for Isolation Forest.

**Evidence basis.** This section relies on the G8 audit reports and the G8 file inventory (675 files, SHA-256 each). The audit packs, code and raw data were not available in this session, so numbers are G8's recomputations from saved outputs, not my re-runs. I checked arithmetic (Wilson and Poisson intervals) and checkpoint hashes in the inventory myself.

### Preliminary findings, checked

| Finding | Result | How checked here |
| --- | --- | --- |
| G4 RF 27/36 correct, known onset | Confirmed; Wilson 95 % CI 58.9–86.2 % | G8 recount from `G4_per_recording_postonset.csv`; CI recomputed |
| G4 CNN 23/36 | Confirmed; CI 47.6–77.5 % | G8; CI recomputed |
| FTP75 15/18 vs WLTP 12/18 | Counts confirmed, but **not a significant difference** (Fisher exact p = 0.44) | Recomputed |
| G2b time-only thresholds near run length | Confirmed: 1803.19–1808.97 s; LONO\_3 "detections" are the 3 WLTP runs longer than ≈1803.7 s | G8 from `registry.json`, `G2b_per_recording.csv` |
| G2b RF threshold 1.0 with strict `>` | Confirmed in LONO\_2 and LONO\_3; LONO\_1 threshold 0.999976 | G8 from `G2b_executed_metrics.json`, `g2b_protocol.py:84` |
| LONO\_2 = LONO\_3 model bundles | Confirmed: identical SHA-256 in G2 (`f41023720b…`), G2b (`c3369a070f…`), G2f (`faa83e7742…`) | Read directly in `G8_FILE_INVENTORY.csv` |
| G3c 4-sensor test: 23 vehicles, 6.322 h, 18 IF / 6 GRU events | Confirmed; IF 2.85/h (CI 1.69–4.50), GRU 0.95/h (CI 0.35–2.07) | G8; Poisson CIs recomputed |
| G3c 2-sensor expanded test: 37 vehicles, 11.203 h | Confirmed | G8 |
| 17 of 23 four-sensor test vehicles are 2-sensor-expanded training vehicles | Confirmed | G8 from `vehicle_splits_evaluated.json` |
| No real-car mechanical-fault diagnosis | Confirmed | Ledger rows 26, 48 |
| Physical OBD acquisition not executed | Confirmed: exposure ledger has 0 measured hours | G8 from runner `exposure_ledger.csv` |

### Research-gap progress matrix

| Dataset | Candidate gap | Published evidence | Our experiment/gate | Exact code/report | What we implemented | Measured result | Was the gap bridged? | Remaining work |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| LiU | L1 Unseen severities | Six solutions; DX'25/'26 | G4 leave-one-magnitude-out; G2/G2b magnitude splits | \[G4\] `src/g4.py`, `reports/G4_per_recording_postonset.csv` | RF, RF+residual, tiny CNN on post-onset windows | RF 27/36, RF+res 26/36, CNN 23/36; majority 12/36 | DEMONSTRATED UNDER LIMITED CONDITIONS (known onset, one engine) | Detection→diagnosis without true onset |
| LiU | L2 Cycle shift | Coursey 2025 (FAR 0.913 on new cycle) | G2/G2b WLTP→FTP75 holdout; G2f residuals; G4 by cycle | \[G2b\] `reports/G2b_executed_metrics.json`; \[G2f\] `fault_family_detection.csv` | Cycle-holdout fold | RF 5/18 (G2), 8/18 (G2b); MAF residual 3/18; G4 cycle gap not significant | INVESTIGATED, NEGATIVE RESULT | Calibration that survives the cycle change |
| LiU | L3 Low-alarm onset detection | Sample-level FAR in literature | G2, G2b, G2f event protocol (≤1 event/h, persistence, refractory) | \[G2\] `src/protocol.py`; \[G2b\] `src/g2b_protocol.py` | Event-level metrics, healthy alarms/h | RF 2/13 per fold with 4.2–11.7 alarms/h (G2); RF disabled in 2 folds (G2b) | INVESTIGATED, NEGATIVE RESULT | Non-degenerate calibration (G8 E2) |
| LiU | L4 Shortcuts | None found | Milestone-2 time-only control; G2/G2b time-only | \[G1\] `reports/liu_classical_metrics.json` | Elapsed-time baseline | Time-only macro-F1 0.863 vs sensors ≤ 0.537 (valid); G2/G2b control degenerate | PARTIALLY ADDRESSED | Valid event-level timing + regime controls (G8 E1) |
| LiU | L5 Few healthy recordings | Jung & Westny; Mohammadi | G2b pre-onset calibration pool | \[G2b\] `src/g2b_models.py:32-38` | Pre-onset segments in calibration | 1.245 h distinct nominal; zero events still allows up to 2.96/h | PARTIALLY ADDRESSED (limit quantified) | Report as a data limit |
| LiU | L6 Unknown family | Open-set literature | G4 leave-one-family-out | \[G4\] `reports/G4_unknown_family_rejection.csv` | Confidence-threshold rejection | PIC 3/12, PIM 3/12, WAF 0/12, IML 0/2 rejected | INVESTIGATED, NEGATIVE RESULT | Not a thesis priority |
| LiU | L7 Sensor subsets | None for OBD subset | G2 follow-up input audit | \[G2f\] `src/expanded_residuals.py` | Confirmed all 10 sensors used; MAF/PIM residuals on 9 others | MAF residual 8/13 in LONO\_3 at 1.06 alarms/h | NOT INVESTIGATED (as a subset study) | OBD-observable subset experiment |
| LiU | L8 Missing sensors | None | — | — | — | — | NOT INVESTIGATED | Optional ablation |
| LiU | L9 Explainability | MSO literature | Residuals in G2/G2b/G2f | \[G2b\] `src/g2b_models.py:17-21` | Physics-motivated regression residuals | PIC detected via MAF residual only after 837–844 s | NOT INVESTIGATED (no explanation evaluation) | Covered by residual design |
| LiU | L10 Real-time | Desktop ms latencies | G5 replay | \[G5f\] `reports/G5_FOLLOWUP_REPORT.md` | Registry, hash checks, streaming replay | 0.071–0.227 ms on sandbox CPU; LiU IDs forced NOT\_DEMONSTRATED | NOT SCIENTIFICALLY VALIDATED | Edge run (optional) |
| VED | V1 Unseen vehicles | None on VED | G3b → G3c vehicle-disjoint splits | \[G3c\] `scripts/run_g3c.py`, `reports/G3c_executed_metrics.json` | IF and GRU, validation-calibrated thresholds | IF validation ≈0.93/h → test 2.85/h; GRU 0.95/h | PARTIALLY ADDRESSED (IF calibration did not transfer) | Calibration method that transfers |
| VED | V2 Missing sensors | VED paper; GRU-D | G3b fallback audit; G3c eligibility; G5 4→2 fallback | \[G6f\] `evidence/G3b/G3b_alarm_rates_after_fallback_exclusion.csv`; \[G3c\] `scripts/train_g3c_models.py` | Removed median fill; 80 % eligibility; separate 2-sensor models | Median fill hid alerts (0 on 14 fallback vehicles); fallback evaluation in-sample for 17/23 | PARTIALLY ADDRESSED | Missingness-aware model; clean common split |
| VED | V3 Irregular sampling | GRU-D etc. | G3b spacing histogram; G3c ffill ≤3 s; G7a/G7b rate audit; G5 rate contracts | \[G3b\] `reports/timestamp_spacing_histogram.csv`; \[G5f\] `g5/engine.py:182-188` | Gap resets, rate checks, stride-2 scoring | Median spacing ≈700 ms; real logger never run | PARTIALLY ADDRESSED (engineering, not modelling) | Time-aware model comparison |
| VED | V4 Regime dependence | VED paper (energy) | — | — | — | — | NOT INVESTIGATED | Regime-conditional calibration |
| VED | V5 Sensor efficiency | — | G3c 4- vs 2-sensor | \[G3c\] `reports/G3c_executed_metrics.json` | Matched and expanded 2-sensor models | IF 3.64/h vs 2.85/h; GRU 0.47/h vs 0.95/h (unlabeled) | NOT SCIENTIFICALLY VALIDATED | Needs labels; reframe as predictive information |
| VED | V6 Personalisation | — | — | — | — | — | NOT INVESTIGATED | Within-vehicle temporal splits |
| VED | V7 Self-supervised | — | GRU forecasters (3 epochs) | \[G3c\] `scripts/train_g3c_models.py:36` | Next-step forecasting | No representation evaluation | NOT SCIENTIFICALLY VALIDATED | Convergence study (G8 E3) |
| VED | V8 Calibration | Bates 2023 (generic) | Poisson CIs; 3 s persistence; G5 abstention | \[G5f\] `g5/engine.py:189-204` | Validation-calibrated thresholds, abstention | CIs reported; calibration shift observed | PARTIALLY ADDRESSED | Shift-robust calibration method |
| VED | V9 Leakage | Kapoor & Narayanan | G3b fallback finding; G3c fix; G8 overlap finding | G8 `G8_INTEGRATION_RISK_REGISTER.csv` R09 | Vehicle-disjoint splits within cohorts | Cross-cohort overlap 17/23 | PARTIALLY ADDRESSED | Re-evaluate fallback on a common split |
| VED | V10 Real-world OBD | — | G7a logger, G7b audit, G7b runner | \[G7bR\] `runner/cli.py`; `exposure_ledger.csv` | Read-only logger, emulator sessions | 0.167 simulated h; 0 measured h | NOT SCIENTIFICALLY VALIDATED | Physical sessions (G8 U4–U6) |

## 8. Five candidate thesis directions

Of the five candidates, D1 (shift-robust, shortcut-controlled detection on LiU-ICE) has the best literature support and labels; D3 is its label-free counterpart on VED. D2 and D4 are weaker on novelty or evaluation. D5 is the only honest bridge between the datasets, through a shared fault model and shared OBD channels rather than shared labels.

### D1 — LiU-ICE: false-alarm-calibrated fault detection under driving-cycle shift, with shortcut controls

| # | Item | Content |
| --- | --- | --- |
| 1 | Problem | Detectors calibrated on one driving cycle raise many false alarms on another, and no published LiU-ICE detector is reported beside timing or operating-regime controls |
| 2 | Evidence | Coursey 2025: nominal FAR 0.913 on an unseen city cycle. Jung & Westny 2026: out-of-distribution inputs inflate thresholds. Six-solutions paper: false alarms partly from ambient shift. Our G1: time-only macro-F1 0.863 beats every sensor model |
| 3 | Why unresolved | The DX'26 entry trained on both cycles, so the cycle was never isolated as the variable; no paper reports shortcut controls |
| 4 | Dataset | Our 41-recording archive: WLTP 22, FTP75city2 19 |
| 5 | Research question | Can operating-regime-conditional calibration of physics-structured residuals keep the healthy alarm rate on an unseen cycle near its source-cycle level, while detecting more faulty recordings than timing-only and regime-only controls? |
| 6 | Falsifiable hypotheses | H1: in WLTP→FTP75 and FTP75→WLTP transfer, regime-conditional thresholds give fewer healthy alarms/h than a global threshold, at equal or better recording-level detection. H2: the chosen detector detects more fault recordings than both controls at the same alarm budget. Either failing falsifies the claim |
| 7 | Contribution | A shift-aware calibration method plus a shortcut-controlled evaluation protocol for LiU-ICE, with a quantified answer to whether published-style detectors survive a cycle change |
| 8 | Existing work used | G2/G2b event protocol and splits; G2f residual code; G1 time-only finding; G8 defect list |
| 9 | New development | Regime binning; recording-blocked conformal calibration; pseudo-onset and regime-only controls; non-degenerate threshold rule (`>=`, threshold below calibration maximum); two-way cycle holdout |
| 10 | Features and labels | Up to 10 channels; regime variables RPM and u\_mf (not fault-injected); onset times; family labels for per-family reporting |
| 11 | Classical baselines | Isolation Forest; Random Forest (fixed rule); global-threshold ridge residuals (G2f); one-class SVM |
| 12 | Deep-learning baseline | One GRU forecaster-residual, trained to a documented plateau, as a stand-in for the DX'25 autoencoder family |
| 13 | Proposed method | Structurally motivated residuals (e.g. MAF from RPM, PIM, throttle; PIM from PIC, throttle, RPM), conformal p-values computed per regime bin from healthy calibration recordings, persistence/CUSUM aggregation, abstention where training density is low |
| 14 | Protocol | Unit = recording. Cycle holdout both ways; leave-one-nominal-out within cycle. Calibration only on healthy data from calibration recordings; test recordings never touch calibration |
| 15 | Calibration and controls | Elapsed-time detector; regime-only detector (RPM, u\_mf); pseudo-onsets at 120 s in nominal runs; always-alarm and never-alarm event baselines |
| 16 | Metrics | Recording-level detection with Wilson CIs; delay distribution; healthy event alarms/h with exact Poisson CIs; per-sample FAR/TDR as a secondary, literature-comparable view |
| 17 | Ablations | Global vs regime-conditional threshold; persistence on/off; residuals vs raw-feature IF; OBD-observable channel subset; calibration pool with and without pre-onset segments |
| 18 | Compute | CPU only; about 1.1 M rows; hours, not days |
| 19 | Feasibility | High for one student: 8–10 weeks |
| 20 | Failure risks | Only about 1 h of FTP75 healthy data, so alarm-rate CIs stay wide; the regime-only control may match the sensor detectors (still a publishable negative); autocorrelation weakens conformal guarantees; archive provenance |

### D2 — LiU-ICE: unseen-severity family diagnosis without a known onset

| # | Item | Content |
| --- | --- | --- |
| 1 | Problem | G4 needs the true onset; a deployable system must diagnose from its own alarm |
| 2 | Evidence | Benchmark designed around unseen magnitudes; six solutions; DX'25/'26 |
| 3 | Why unresolved | Small (0.95/1.05) and opposite-sign faults still fail; isolation of PIM vs WAF weak |
| 4 | Dataset | LiU archive, 36 sensor-fault recordings + 2 IML |
| 5 | Research question | How much of G4's 27/36 survives when onset comes from a calibrated detector? |
| 6 | Hypothesis | Accuracy falls by less than 15 points when onset is detector-estimated; falsified if it drops to the majority baseline (12/36) |
| 7 | Contribution | Quantified detection→diagnosis loss on held-out magnitudes |
| 8 | Existing work | G4 models, per-recording CSVs |
| 9 | New | Handoff from a D1-style detector; open-set rejection curve |
| 10 | Features/labels | 10 channels; family, magnitude, onset |
| 11 | Classical | RF, RF+residuals, k-NN on residual signatures |
| 12 | DL | Small CNN, trained to plateau |
| 13 | Method | Residual-signature classifier with rejection |
| 14 | Protocol | Leave-one-magnitude-out, recording-disjoint |
| 15 | Controls | Majority, random, cycle-only classifier |
| 16 | Metrics | Recording accuracy with Wilson CI; per-family recall; rejection AUROC |
| 17 | Ablations | True vs detected onset; with/without residual features |
| 18 | Compute | CPU |
| 19 | Feasibility | High, but depends on a working detector |
| 20 | Failure risks | Low novelty; with 12 recordings per family, differences under about 25 points are undetectable |

### D3 — VED: shift-robust alert-rate calibration for multi-vehicle OBD monitoring with missing and multi-rate signals

| # | Item | Content |
| --- | --- | --- |
| 1 | Problem | Thresholds tuned on some vehicles do not hold their alert rate on unseen vehicles; signals are missing and asynchronous |
| 2 | Evidence | Our G3c: IF validation ≈0.93/h became 2.85/h (CI 1.69–4.50) on unseen vehicles; VED paper documents uneven availability and 1–60 s intervals; EngineAD reports large cross-vehicle variability |
| 3 | Why unresolved | No VED health-monitoring paper found; generic conformal and missing-data methods untested on fleet OBD data |
| 4 | Dataset | VED Part 1 (and Part 2 if obtained); static workbook needed for displacement and fuel |
| 5 | Research question | Does calibration conditioned on regime and signal availability, with a time-aware model, keep per-vehicle alert rates near target on unseen vehicles better than global thresholds? |
| 6 | Hypothesis | Fewer held-out vehicles whose exact Poisson CI excludes the target rate; falsified if no reduction versus global calibration |
| 7 | Contribution | A label-free, testable calibration result for fleet OBD monitoring, with missing-signal handling |
| 8 | Existing work | G3c eligibility pipeline, splits, IF/GRU; G5 abstention and rate contracts |
| 9 | New | Common split for all cohorts; time-aware model (mask + gap inputs); availability-conditional calibration |
| 10 | Features/labels | Speed, RPM, MAF, absolute load, OAT, gaps; no labels |
| 11 | Classical | IF, k-NN distance, Gaussian mixture |
| 12 | DL | GRU forecaster vs GRU-D-style model |
| 13 | Method | Regime × availability conformal calibration on calibration vehicles |
| 14 | Protocol | Vehicle-disjoint train/calibration/test; time-ordered within vehicle |
| 15 | Controls | Speed-only and time-of-day-only scores (if they match, alerts track driving, not engines) |
| 16 | Metrics | Alert-rate calibration error; share of vehicles outside CI; forecast NLL; abstention rate |
| 17 | Ablations | Forward-fill vs time-aware; 2 vs 4 signals; regime conditioning on/off |
| 18 | Compute | CPU/GPU moderate; 10 M rows |
| 19 | Feasibility | Medium-high |
| 20 | Failure risks | Without labels, reviewers may see it as data engineering; fuel identity unverified |

### D4 — VED: self-supervised representations of operating behaviour

| # | Item | Content |
| --- | --- | --- |
| 1 | Problem | Large unlabeled telemetry may yield reusable representations |
| 2 | Evidence | Generic SSL literature; none on VED found |
| 3 | Why unresolved | Untested on VED |
| 4 | Dataset | VED |
| 5 | Research question | Do SSL embeddings improve proxy tasks over hand features? |
| 6 | Hypothesis | Better energy-prediction error with frozen embeddings; falsified if not |
| 7 | Contribution | Weak for a health thesis: proxy tasks are not health tasks |
| 8 | Existing work | GRU forecasters |
| 9 | New | Contrastive or masked-reconstruction pretraining |
| 10 | Features/labels | Signals; energy as proxy label |
| 11 | Classical | Hand-crafted trip statistics + ridge |
| 12 | DL | TCN / Transformer encoder |
| 13 | Method | Masked reconstruction with time gaps |
| 14 | Protocol | Vehicle-disjoint |
| 15 | Controls | Random-init encoder |
| 16 | Metrics | Proxy-task error |
| 17 | Ablations | Masking ratio, window |
| 18 | Compute | GPU |
| 19 | Feasibility | Medium |
| 20 | Failure risks | No link to vehicle health can be shown |

### D5 — Both datasets, separately: physics-consistency monitoring with OBD-observable signals

| # | Item | Content |
| --- | --- | --- |
| 1 | Problem | Real cars expose only a few Mode 01 PIDs; it is unknown how much bench diagnosability survives on that subset, or what consistency checks those PIDs allow in a fleet |
| 2 | Evidence | LiU signals include MAP (y\_pim), MAF (y\_Waf), RPM, throttle, baro, ambient temperature; VED has MAF, RPM, load, fuel trims and displacement in static data |
| 3 | Why unresolved | No study found on an OBD-observable LiU subset |
| 4 | Dataset | LiU (labelled part); VED (unlabeled part) |
| 5 | Research question | What fraction of LiU fault detection survives on OBD-observable channels; do displacement-normalised airflow and fuel-trim consistency checks give stable fleet baselines on VED? |
| 6 | Hypothesis | Subset detects ≥ 70 % of what the full set detects at the same alarm budget; falsified below that |
| 7 | Contribution | A shared fault model (multiplicative sensor gain) evaluated where labels exist, then characterised where they do not |
| 8 | Existing work | G2f residuals; G3c pipeline |
| 9 | New | OBD-subset LiU experiment; VED consistency residuals; synthetic gain injection as sensitivity only |
| 10 | Features/labels | LiU labels; VED none |
| 11 | Classical | Ridge residuals |
| 12 | DL | Not needed |
| 13 | Method | Physics-structured consistency residuals |
| 14 | Protocol | LiU recording-disjoint; VED vehicle-disjoint |
| 15 | Controls | As in D1 and D3 |
| 16 | Metrics | LiU detection/alarm rate; VED residual dispersion per vehicle |
| 17 | Ablations | Channel drop-one |
| 18 | Compute | CPU |
| 19 | Feasibility | Medium |
| 20 | Failure risks | The ECU may compute absolute load from MAF, which would hide MAF gain faults in a MAF–load check; fuel-trim population unknown; needs the static workbook |

### Rejected: attractive but inappropriate

Training a fault classifier on LiU-ICE and applying it to VED or to a real car, or reporting VED alerts as "faults detected". Channels, units, rates and engines differ, and VED has no labels to check anything against.

## 9. Should both datasets be in one thesis?

Yes, but only through a shared method, not shared data: make LiU-ICE the spine (Option A) and add a VED chapter that applies the same calibration-under-shift method to unseen vehicles. One question connects them honestly: does an alarm threshold keep its promised rate when operating conditions shift? On LiU the shift is the driving cycle and alarms can be scored; on VED the shift is the vehicle and only alert rates can be measured.

Naming note: the two-track design called "Option B" in `G8_NEXT_ACTION_PLAN.md` is Option C here.

| Criterion | A: LiU-centred | B: VED-centred | C: Two-track |
| --- | --- | --- | --- |
| Scientific coherence | High: one labelled question | Medium: health claims without health labels | Medium; high only if linked by one method |
| Publishable contribution | Moderate: cross-cycle calibration + shortcut controls fits DX / IFAC SafeProcess venues | Low–moderate: label-free calibration study | Moderate |
| Ground truth | Fault family, magnitude, onset | None | Track 2 only |
| Dataset compatibility | Not an issue | Not an issue | Must stay separate; no joint training |
| Methodological novelty | Moderate (verified gaps L2, L4) | Moderate in application, weak in evaluation | Sum of A and B |
| Engineering effort | Low–moderate; code exists | Moderate–high; 10 M rows | High |
| Supervisory defensibility | High | Medium: "how do you know it works?" | Medium–high if claims are kept apart |
| Risk of inconclusive thesis | Low–moderate: a controlled negative result still answers the question | High | Moderate: two half-finished tracks |

**Can one contribution connect both without unsupported transfer?** Yes, if the contribution is the calibration method and its evaluation protocol. The same code calibrates thresholds per operating regime on healthy data and reports alarm rates with exact CIs. It is validated with labels on LiU and stress-tested without labels on VED. Nothing trained on one dataset is applied to the other.

Real-car logging (G8 Track A) fits as a deployment-feasibility chapter. It should not carry the main claim, because a consented car gives no verified fault events.

## 10. Weighted ranking and selections

D1 ranks first at 72/100, mainly because its novelty rests on an author-stated limitation (Coursey 2025) and a control absent from all LiU-ICE papers read, and because LiU has labels. D3 is second at 61.5. Scores are 0–10 per criterion; weighted total = 3×novelty + 2.5×feasibility + 2×significance + 1.5×rigour + 1×practicality.

| Rank | Direction | Novelty, 30 % | Dataset feasibility, 25 % | Significance, 20 % | Evaluation rigour, 15 % | Practicality, 10 % | Total /100 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | D1 LiU cross-cycle calibrated detection + shortcut controls | 6: L2 author-stated (Coursey); L4 absent; partly covered by DX'26 and Jung & Westny | 8: both cycles present; only 3 nominal runs | 7: false alarms block deployment in every LiU paper | 8: labels, recording-disjoint, controls | 8: code exists | **72** |
| 2 | D3 VED alert-rate calibration with missing/multi-rate signals | 5: no VED health paper found, but generic methods exist | 7: large data; no labels; static XLSX missing | 6: fleet monitoring relevance | 6: label-free metrics only | 8: G3c pipeline exists | **61.5** |
| 3 | D2 LiU unseen-severity diagnosis without known onset | 3: benchmark's core topic, six solutions + DX'25/'26 | 8 | 5 | 6: 36 recordings | 9 | **57** |
| 4 | D5 OBD-observable physics consistency (separate on each dataset) | 5: OBD subset untested; residuals established | 5: needs workbook; trims coverage unknown | 7: direct real-car bridge | 5: VED side synthetic only | 6 | **55** |
| 5 | D4 VED self-supervised representations | 4 | 6 | 5 | 3: proxy tasks only | 5 | **46.5** |

- **Best primary LiU-ICE gap:** cycle-shift false-alarm control with shortcut controls (L2 + L4), developed as D1.
- **Best primary VED-ICE gap:** alert-rate calibration on unseen vehicles under missing and multi-rate signals (V8 + V1 + V2), developed as D3.
- **Best overall thesis direction:** D1, with a D3-style VED chapter reusing the same calibration code.
- **Backup direction:** D3 alone, if the LiU archive proves to be an unusable release.
- **Reject:** cross-domain label transfer (LiU-trained fault models on VED or a real car), and any "VED fault detection" claim.

## 11. Experimental roadmap for D1 (December 2026 – June 2027)

The plan has seven stages and two hard gates: the archive must be identified before any new run, and the protocol must be frozen (committed with a hash) before any test fold is scored. Nothing below has been executed; every run needs separate approval, as in the G8 plan.

1. **Stage 1 — Establish evidence (1–14 Dec 2026).**
   1. Download `trainingdata_2027.zip` from the official page, record date and SHA-256, list the CSV names, and compare with the 41 names in \[G1\] `liu_provenance.json` (G8 action U1).
   2. Confirm FTP75city2 files and magnitudes 085–115 match the DX'26 description; email the organisers if not.
   3. Read in full: CEP 2025 six solutions, Coursey 2025, Rogowski 2026, Jung & Westny 2026 (journal version).
   4. Gate: archive identified, or the provenance warning frozen into the thesis text.
2. **Stage 2 — Freeze the evaluation protocol (15–31 Dec 2026).**
   1. Unit of analysis: recording. Folds: WLTP→FTP75, FTP75→WLTP, and leave-one-nominal-out within WLTP (only 2 WLTP nominal runs exist).
   2. Calibration pool: healthy data from calibration recordings only (nominal runs; pre-onset segments flagged and tested as an ablation, because they all sit at cycle start).
   3. Threshold rule: alarm if score ≥ threshold; the threshold must be below the calibration maximum, and every fold reports both.
   4. Primary endpoints: healthy event alarms/h on the target cycle (exact Poisson CI) and number of fault recordings detected (Wilson CI) with delay distribution.
   5. Controls fixed in advance: elapsed-time detector, regime-only detector (RPM, u\_mf), pseudo-onsets at 120 s in nominal runs, always-alarm, never-alarm.
   6. Success and failure criteria written down before running (Stage 6). Commit the document and record its hash.
3. **Stage 3 — Reproduce baselines (Jan 2027).**
   1. Reuse: `src/liu.py` loader and onset parser; G2b split JSON; G2f `expanded_residuals.py`; G4 per-recording CSVs for reference.
   2. Do not reuse as evidence: G2b RF results in LONO\_2/LONO\_3 (disabled threshold), any G2/G2b time-only result (degenerate), LONO\_2 and LONO\_3 as two folds (one model).
   3. Re-run IF, RF (fixed rule) and global-threshold residuals as new, separately labelled runs (G8 items E1, E2). Check that the G2f MAF residual reproduces 8/13 in LONO\_3 before going further.
4. **Stage 4 — Develop the method (20 Jan – 15 Mar 2027).**
   1. Residuals from structurally motivated relations (MAF, PIM, PIC each predicted from non-faulted channels), fitted on calibration-fold healthy data.
   2. Regime bins from RPM × u\_mf quantiles of calibration data.
   3. Conformal p-values per bin from calibration recordings, blocked by recording; aggregate with persistence or CUSUM.
   4. Abstain where training density is low, following Jung & Westny's density idea.
   5. The contribution is this calibration-and-control layer, not a new network.
5. **Stage 5 — Comparative evaluation (15 Mar – 30 Apr 2027).**
   1. Baselines: IF, RF, OC-SVM, global-threshold residuals, one GRU forecaster trained to a documented plateau.
   2. Statistics: exact McNemar on paired recording outcomes (at least 5 discordant recordings, all favouring one method, are needed for one-sided p < 0.05); exact conditional Poisson test for alarm counts on equal exposure (e.g. 8 vs 1 alarms gives one-sided p = 0.0195); bootstrap over recordings for delays.
   3. Ablations: global vs regime-conditional; persistence on/off; residuals vs raw features; OBD-observable subset (y\_pim, y\_Waf, y\_ω, y\_xpos, y\_pamb, y\_Tamb); calibration pool with/without pre-onset segments.
   4. Robustness: drop-one-channel; report per family and per magnitude.
   5. Secondary view: per-sample FAR/TDR as in the competitions, labelled "internal protocol, not official".
6. **Stage 6 — Interpret (May 2027).**
   1. Success: on both transfer directions, fewer target-cycle healthy alarms than the global threshold at equal or better detection, and more detections than both controls at the same budget.
   2. Falsified if: the regime-only or elapsed-time control matches the detector; or conditional calibration does not reduce alarms; or gains appear in one direction only.
   3. A falsified hypothesis is reported as the result, with the same tables.
7. **Stage 7 — Deployment discussion (May–June 2027).**
   1. Map LiU channels to SAE J1979 Mode 01: MAP (PID 0x0B), RPM (0x0C), MAF (0x10), throttle (0x11), barometric pressure (0x33), ambient temperature (0x46). Intercooler pressure and temperature, wastegate command and injected fuel mass are generally not available; do not assume them on a real car.
   2. Real faults are not clean multiplicative gains, and a polled ELM327 gives a few Hz shared across PIDs, not 20 Hz per channel.
   3. Include real-car sessions (G8 U4–U7) only as data-quality and feasibility evidence; no fault claims (G8 §5 gate).

## 12. Thesis title, problem statement and one-page proposal

**Recommended title:** *Calibrated Fault Detection under Operating-Condition Shift: Shortcut-Controlled Engine Air-Path Diagnosis on LiU-ICE and Alert-Rate Transfer across Unseen Vehicles in VED*

**Problem statement.** Data-driven engine fault detectors are tuned on limited healthy data from a few operating conditions. When the driving cycle or the vehicle changes, their false-alarm rate rises sharply: the DX'25 LiU-ICE winner reported a 0.913 false-alarm rate on nominal data from an unseen city cycle. In addition, the LiU-ICE benchmark introduces every fault at about 120 s, so elapsed time alone can predict the fault label, and no published detector is reported beside such a control. This thesis asks whether operating-regime-conditional calibration can keep alarm rates stable under shift while still detecting faults better than timing-only and regime-only controls.

### One-page proposal

**Background.** LiU-ICE (Linköping University) provides labelled air-path faults on a turbocharged gasoline engine under WLTP and FTP-75 cycles. VED (University of Michigan) provides a year of unlabeled OBD-II data from 264 ICE cars.

**Gap.** (1) Cross-cycle false-alarm control is an author-stated open limitation (Coursey et al. 2025). (2) Timing and regime shortcut controls are absent from the seven LiU-ICE papers reviewed. (3) No VED study on calibrated health alerting was found.

**Objectives.**

1. Build a shortcut-controlled, recording-disjoint evaluation protocol for LiU-ICE detection under cycle shift.
2. Develop regime-conditional conformal calibration of physics-structured residuals.
3. Test whether the method beats global thresholds and timing/regime controls on LiU-ICE.
4. Apply the same calibration to unseen VED vehicles and measure alert-rate transfer, without fault claims.

**Method.** Residuals from engine air-path relations; per-regime conformal thresholds from healthy calibration recordings; persistence aggregation; abstention in sparse regimes. Baselines: Isolation Forest, Random Forest, one-class SVM, global-threshold residuals, a GRU forecaster.

**Evaluation.** LiU: WLTP↔FTP75 holdout; healthy alarms/h with exact Poisson CIs; detected recordings with Wilson CIs; exact McNemar tests; elapsed-time, regime-only and pseudo-onset controls. VED: vehicle-disjoint calibration; alert-rate calibration error and share of vehicles outside the target CI.

**Expected outcome.** Either a measured reduction in cross-cycle false alarms at equal detection, or a controlled negative result showing that current detectors track operating regime or elapsed time rather than faults. Both answer the question.

**Already done.** G1–G8: data pipelines, leakage fixes, event-level protocol, conditional diagnosis 27/36, a guarded inference engine, a read-only OBD logger (emulator-tested), and an independent audit listing defects to correct.

**Timeline.** Dec 2026 evidence + protocol freeze; Jan baselines; Feb–Mar method; Apr evaluation; May VED chapter and interpretation; June writing; July 2027 submission.

**Risks.** Only about 1 h of FTP75 healthy data (wide CIs); archive provenance not hash-verified; VED has no labels; the method may not beat the controls.

**Resources.** CPU workstation; public data; no hardware needed for the main claim.

## 13. Supervisor-ready answers

Short answers to the supervisor's 13 questions follow, per dataset, then an oral version in Hindi-English and a 3-minute combined script.

### LiU-ICE

| # | Question | Answer |
| --- | --- | --- |
| 1 | What is it? | Linköping test-bench data from one turbocharged gasoline engine's air path: 20 Hz, 8 sensors + 2 actuator commands, sensor-gain faults on PIC/PIM/WAF and an intake leak, onset ≈120 s. Our archive: 41 recordings, WLTP + FTP75city2. |
| 2 | Original paper | Jung, Frisk, Krysander (2024), arXiv:2408.13269; peer-reviewed in Jung et al. (2025), Control Eng. Practice 164, 106427. |
| 3 | Major studies | Six SafeProcess 2024 solutions (CEP 2025); Coursey et al. 2025 (DX'25 winner); Rogowski & Sztyber-Betley 2026 (DX'26); Jung & Westny 2026; Mohammadi et al. 2025. |
| 4 | Methods tried | MSO / grey-box residuals, RLS, ANFIS, transformer autoencoder, β-VAE + OC-SVM, NODE ensembles, probabilistic LSTM ensembles, open-set classifiers. |
| 5 | Remaining limitations | Unseen magnitudes, small faults, leaks, unknown faults, and false alarms on new driving cycles (nominal FAR 0.913 in DX'25). One engine only. |
| 6 | Our gap | Cross-cycle false-alarm control, and the missing timing/regime shortcut controls. |
| 7 | What we investigated | Event-level detection with a WLTP→FTP75 holdout (G2, G2b, G2f); a time-only control (G1); onset-known family diagnosis (G4). |
| 8 | Proof of work | \[G2b\] `src/g2b_protocol.py`, `reports/G2b_executed_metrics.json`; \[G2f\] `fault_family_detection.csv`; \[G1\] `liu_classical_metrics.json`; \[G4\] `G4_per_recording_postonset.csv`; checkpoint SHA-256s in `G8_FILE_INVENTORY.csv`. |
| 9 | What results established | No sensor detector met a low alarm budget; time-only beat sensor models (macro-F1 0.863 vs ≤ 0.537); RF named the family in 27/36 recordings given the true onset (95 % CI 58.9–86.2 %). |
| 10 | Why not yet novel | Detection is negative and had control defects (degenerate time-only control, RF disabled in 2 folds, one duplicated fold). Diagnosis needs the true onset and repeats a known protocol. Nothing yet beats a valid control. |
| 11 | New method | Regime-conditional conformal calibration of physics-structured residuals, evaluated with elapsed-time, regime-only and pseudo-onset controls. |
| 12 | How we prove it | Two-way cycle holdout: fewer target-cycle healthy alarms than a global threshold at equal detection, and more detections than every control, with exact tests. |
| 13 | What invalidates it | A control matching the detector, or no alarm reduction from conditional calibration. |

**Hindi-English oral version.** "Sir, LiU-ICE Linköping University ka engine test-bench dataset hai — ek turbocharged petrol engine ka air path, 20 Hz pe das signals. Isme faults controlled tarike se dale gaye hain: teen sensors pe gain error aur intake manifold leak, har recording mein lagbhag 120 second pe. Published papers ka sabse bada open problem yeh hai ki driving cycle badalte hi detector bahut false alarm deta hai — DX 2025 winner ka nominal false-alarm rate naye city cycle pe 0.913 tha. Doosra gap: kisi paper ne check nahi kiya ki detector sirf 'start se kitna time hua' dekh kar toh fault predict nahi kar raha, kyunki fault hamesha 120 second pe aata hai. Humne G2, G2b, G2f mein event-level detection try kiya; result negative aaya, aur G8 audit mein control ki do galtiyan mili. G4 mein true onset diya hua tha, tab Random Forest ne 36 mein se 27 recordings ki fault family sahi batayi. Ab naya kaam: operating regime ke hisaab se calibrated thresholds, aur har detector ke saath time-only aur regime-only control. Agar control bhi utna hi detect kare, toh hypothesis galat — aur woh bhi hum report karenge."

### VED-ICE

| # | Question | Answer |
| --- | --- | --- |
| 1 | What is it? | A year (Nov 2017–Nov 2018) of OBD-II and GPS data from 383 private cars in Ann Arbor, built for energy research; 264 ICE cars (publisher: "gasoline"); no health labels. |
| 2 | Original paper | Oh, LeBlanc, Peng, IEEE T-ITS, DOI 10.1109/TITS.2020.3035596. |
| 3 | Major studies | eVED (Zhang et al. 2022); uncertainty-aware energy efficiency (Khiari & Olaverri-Monreal 2023). No health-monitoring study found. |
| 4 | Methods tried | Energy modelling, map enrichment, neural-network ensembles. |
| 5 | Remaining limitations | No fault/DTC/maintenance labels; uneven, multi-rate signals; trimmed trips; per-vehicle fuel unverified. |
| 6 | Our gap | Alert thresholds do not keep their rate on unseen vehicles; missing and multi-rate signals in health monitoring are untested on VED. |
| 7 | What we investigated | Vehicle-disjoint IF/GRU (G3b, G3c), median-fill bias, eligibility rules, 2- vs 4-sensor models, G5 abstention, G7 multi-rate audit. |
| 8 | Proof of work | \[G3c\] `G3c_executed_metrics.json`, `vehicle_splits_evaluated.json`, `scripts/run_g3c.py`; \[G6f\] `G3b_alarm_rates_after_fallback_exclusion.csv`; checkpoint `four_sensor_IF.joblib` (SHA `a32582436e…`). |
| 9 | What results established | A pipeline free of median-fill bias; IF alert rate rose from ≈0.93/h on validation vehicles to 2.85/h (CI 1.69–4.50) on unseen ones. Unlabeled. |
| 10 | Why not yet novel | Unlabeled alert rates are not detection; GRUs trained 3 epochs; 17/23 cross-cohort overlap; static workbook missing. |
| 11 | New method | Availability- and regime-conditional calibration with a time-aware model (D3). |
| 12 | How we prove it | Fewer unseen vehicles whose alert-rate CI excludes the target, and lower calibration error, than global thresholds. |
| 13 | What invalidates it | No reduction; or alerts explained equally well by speed-only or time-of-day-only scores. |

**Hindi-English oral version.** "Sir, VED University of Michigan ka dataset hai — 383 private cars ka ek saal ka OBD-II data, Ann Arbor mein. Yeh energy research ke liye bana tha; isme koi fault, DTC ya maintenance label nahi hai. Isliye VED pe hum 'fault detect kiya' nahi bol sakte, sirf 'alert rate' bol sakte hain. G3b aur G3c mein humne vehicle-disjoint models banaye, median-fill ka bias pakda aur hataya, aur 4-sensor aur 2-sensor models train kiye. Important finding: Isolation Forest ka threshold validation vehicles pe lagbhag ek alert per hour deta tha, par naye vehicles pe 2.85 per hour ho gaya — calibration transfer nahi hua. Ab wahi calibration method jo LiU pe banayenge, VED ke unseen vehicles pe test karenge. Success ka matlab: zyada vehicles target alert rate ke andar rahein. Yeh label-free claim hai, fault claim nahi."

### 3-minute combined explanation

**Published work.** LiU-ICE is a Linköping engine test-bench benchmark with labelled air-path faults. Its literature, about eight papers from 2024 to 2026, solves known-cycle detection well but still fails on unseen magnitudes and new driving cycles: the DX'25 winner reported a 0.913 false-alarm rate on nominal data from a new city cycle. VED is a large real-fleet OBD dataset made for energy research; I found no published health-monitoring work on it, and it has no fault labels.

**Our completed implementation.** G1 to G8 built hash-tracked pipelines for both datasets, fixed leakage (median fill on VED, parser alignment on Toyota), ran recording- and vehicle-disjoint evaluations with exact confidence intervals, built a guarded inference engine, and wrote a read-only OBD logger tested on an emulator. G8 then audited everything and found defects we must correct.

**Our preliminary results.** On LiU, no sensor detector achieved low-alarm detection under our protocols. Elapsed time alone beat the sensor models in frame-level classification, and our later time-only control was degenerate. Given the true onset, a random forest identified the fault family in 27 of 36 recordings. On VED, an Isolation Forest threshold calibrated near one alert per hour on validation vehicles produced 2.85 per hour on unseen vehicles. These are unlabeled alert rates, not false alarms.

**Our proposed contribution.** One question links both datasets: does an alarm threshold keep its promised rate when operating conditions shift? We will calibrate physics-structured residual detectors per operating regime using conformal p-values, and test them on LiU across driving cycles against elapsed-time and regime-only controls. We then apply the same calibration to unseen VED vehicles. The hypothesis fails if a control matches the detector or calibration does not reduce alarms.

**Remaining limitations.** One engine; about one hour of healthy FTP-75 data, so intervals stay wide; the LiU archive is not yet hash-matched to the official release; VED has no labels; and no real-car fault can be claimed from any of this.

## 14. Papers to read, in priority order

Read the first four before freezing the protocol; they define the gap D1 claims and the strongest competing solutions.

| Priority | Paper | Why it matters for this thesis |
| --- | --- | --- |
| 1 | [Coursey et al. 2025, DX'25 winner](https://doi.org/10.4230/OASIcs.DX.2025.15) | Author-stated failure on a new driving cycle; the baseline D1 must beat |
| 2 | [Jung et al. 2025, six solutions, CEP 164:106427](https://doi.org/10.1016/j.conengprac.2025.106427) | Peer-reviewed benchmark reference; six methods and their limits |
| 3 | [Rogowski & Sztyber-Betley 2026, DX'26 solution](https://doi.org/10.4230/OASIcs.DX.2026.15) | Describes the 41-file FTP-75 + WLTP release; strongest current scores; warm-up rule to test against a timing control |
| 4 | [Jung & Westny 2026, NODE ensembles (DX'26 abstract)](https://doi.org/10.4230/OASIcs.DX.2026.19); journal: MSSP 242, 113599 | OOD and training-density effects on thresholds; closest prior work to D1's calibration idea |
| 5 | [Jung, Frisk, Krysander 2024, LiU-ICE benchmark](https://arxiv.org/html/2408.13269v1) | Dataset definition, signals, fault mechanism, model |
| 6 | [Mohammadi et al. 2025, probabilistic ML diagnosis](https://arxiv.org/pdf/2509.18810) | Ensemble uncertainty + adaptive thresholds on LiU-ICE; numbers to compare with |
| 7 | [Bates et al. 2023, conformal p-values](https://doi.org/10.1214/22-AOS2244) | Theory for the calibration layer and its limits |
| 8 | [Kapoor & Narayanan 2023, leakage](https://doi.org/10.1016/j.patter.2023.100804) | Vocabulary and checklist for the shortcut and leakage chapter |
| 9 | [Wu & Keogh 2021, flawed anomaly benchmarks](https://doi.org/10.1109/TKDE.2021.3112126) | Why a fixed 120 s onset is a benchmark-design risk |
| 10 | [Oh, LeBlanc, Peng, VED](https://doi.org/10.1109/TITS.2020.3035596) ([arXiv](https://arxiv.org/pdf/1905.02081)) | VED signals, intervals, availability, de-identification |
| 11 | [Che et al. 2018, GRU-D](https://doi.org/10.1038/s41598-018-24271-9) | Time-aware baseline for D3 |
| 12 | [Hojjati et al. 2026, EngineAD](https://arxiv.org/pdf/2603.25955.pdf) | Real engine anomaly labels and cross-vehicle variability; context for VED limits |
| 13 | [Pill, Jung et al. 2025, DX'25 benchmarks](https://doi.org/10.4230/OASIcs.DX.2025.14) | Official metric definitions for the secondary comparison |

## 15. Unresolved evidence and required files

The single most important open item is the SHA-256 comparison of our LiU archive with the official `trainingdata_2027.zip`. The second is that this review used G8 reports, not the audit packs themselves, so every G-number here is second-hand until the packs are re-opened.

### Data provenance

- [ ] Download `trainingdata_2027.zip`; record date and SHA-256; compare file names with the 41 in \[G1\] `liu_provenance.json` (G8 U1).
- [ ] Find an organiser document that states the DX'26 training/validation composition. Only a solution paper (Rogowski 2026) describes the 41 files.
- [ ] Check whether the DX'25 hidden "city" cycle is the same FTP75city2 data now in our archive.
- [ ] Ask the organisers about the page's contradictions ("eight datasets", "WLTP in all datasets") and its "July 18th, 2027" update note.
- [ ] Locate `VED_Static_Data_ICE&HEV.xlsx`; reconcile 263 ICE + 1 diesel + 93 HEV with the publisher's 264 / 92; extract displacement and fuel per vehicle (G8 U2).

### Our own evidence

- [ ] Re-open `CLAUDE_G8_CORE_AUDIT_PACK.zip` and `CLAUDE_G8_RESEARCH_HISTORY_PACK.zip` to re-verify every number cited in Section 7 against saved outputs.
- [ ] Keep raw `trainingdata.zip` and `VED_DynamicData_Part1.7z` with recorded hashes; no LiU or VED number can be recomputed without them.
- [ ] Corrected LiU reporting note (G8 C1): per-fold thresholds vs calibration maximum, time-only thresholds vs run length, LONO\_2 = LONO\_3.

### Literature still to close

- [ ] Full text of Jung & Westny, MSSP 242, 113599 (journal DOI not verified here).
- [ ] Venue and results of Corrini et al. 2025 (quadratic-entropy classifier).
- [ ] Whether Mohammadi et al. 2025 (arXiv:2509.18810) has been published.
- [ ] A final search for any VED health or anomaly paper before submission.

### Facts the directions depend on

- [ ] Fuel-trim column population in VED Part 1 (D5).
- [ ] Whether VED absolute load behaves as ECU-derived from MAF (D5 risk).
- [ ] Exact FTP75 healthy exposure in hours (sets the width of every D1 alarm-rate interval).

### Approvals

- [ ] Supervisor's written choice of thesis structure (Section 9).
- [ ] Approval of new runs E1/E2 before any training or re-scoring.

### Other sources consulted

- [LiU-ICE download and competition page](https://vehsys.gitlab-pages.liu.se/diagnostic_competition/)
- [VED GitHub repository](https://github.com/gsoh/VED)
- G8 documents supplied by the user: `G8_COMPLETE_PROJECT_AUDIT.md`, `G8_CLAIMS_VERIFICATION.md`, `G8_NEXT_ACTION_PLAN.md`, `G8_INTEGRATION_RISK_REGISTER.csv`, `G8_MODEL_AND_DATASET_MATRIX.csv`, `G8_FILE_INVENTORY.csv`.
