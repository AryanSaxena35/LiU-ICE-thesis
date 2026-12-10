# LiU-ICE Engine Fault Diagnosis — M.Tech Thesis

M.Tech (Artificial Intelligence) thesis work, MANIT Bhopal — Aryan Saxena.

Machine-learning and deep-learning experiments on the **LiU-ICE** engine air-path fault benchmark
(41 recordings: 38 fault-related, 3 nominal; 10 numeric sensor/actuator signals at ~20 Hz; WLTP and FTP75 driving cycles).
The thesis direction follows the LiU-ICE benchmark paper (Control Engineering Practice, 2025) and its stated future directions.

> **Status:** preliminary. Results below are single saved runs used for the seminar review, not final thesis claims.

## Repository layout

| Folder | What it contains |
|---|---|
| `02_G1_Toyota_Parsing_and_First_ML/engine_health_G1` | First LiU-ICE runs: binary fault detection with classical ML (RF, Isolation Forest) and compact CNN / GRU; time-only baseline (also contains the earlier Toyota carOBD parsing work) |
| `03_G2_LiU_Detection/engine_health_G2` | Event-based detection protocol: recording-disjoint splits, nominal-only calibration, alarm-rate evaluation |
| `04_G2b_LiU_PreOnset/engine_health_G2b` | Healthy pre-onset segments used as additional nominal data |
| `05_G2_Full_Sensor_Followup/engine_health_G2_followup` | Full-sensor follow-up of G2 |
| `09_G4_LiU_Fault_Classifier/G4_liu_diagnosis` | Fault-family diagnosis (PIC / PIM / WAF) on post-onset segments, leave-one-magnitude-out folds, unknown-fault rejection |
| `evidence/` | Saved logs, metrics and plots behind the seminar's preliminary-results slides (see `evidence/README.txt`) |
| `docs/seminar/` | Seminar deck (v8) |
| `docs/` | Project report, research-gap notes, dataset → model mapping, source archive checksums |

Each gate folder has its own `README.md`, `requirements.txt`, `scripts/`, `src/`, `tests/`, saved models under `artifacts/` and results under `reports/`.

## Preliminary results (seminar)

1. **Binary fault detection (G1):** a *time-only* baseline that sees no sensor values beat the sensor-based RF, Isolation Forest, CNN and GRU on the held-out split — most induced faults start near 120 s, so elapsed time is a shortcut. This is a benchmark-design warning. See `evidence/EXPERIMENT_REPORT.md`.
2. **Fault-family diagnosis (G4):** Random Forest correctly classified 27 of 36 PIC/PIM/WAF fault recordings, **given a known fault onset** on one bench engine. Not autonomous detection. See `09_G4_LiU_Fault_Classifier/G4_liu_diagnosis/reports/G4_REPORT.md`; 13/13 unit tests pass (`evidence/G4_tests.log`).
3. **Residual pilot:** Ridge residuals trained on WLTP and replayed on FTP75 (`evidence/06_Ridge_pilot_replay_original_plot.png`); original standalone run log not located.

Known limitations: only 3 nominal recordings, laboratory fault injection on one engine, scripted driving cycles, two intake-leak sessions. Details in each gate's `STATUS.md` / reports.

## Data (not included)

The original LiU-ICE `trainingdata.zip` is **not** in this repo. Obtain it from the LiU-ICE benchmark release, then point the scripts at it, e.g.

```powershell
py -m pip install -r requirements.txt
$env:LIU_ICE_DATA_ZIP="C:\data\trainingdata.zip"
py -m unittest discover -s tests -v
py scripts/run_g4.py --data-zip "C:\data\trainingdata.zip"
```

Expected archive checksums are in `docs/00_SOURCE_INTEGRITY.csv`.
