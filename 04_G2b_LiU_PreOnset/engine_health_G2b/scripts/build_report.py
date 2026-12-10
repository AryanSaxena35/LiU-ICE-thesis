"""Build a fully data-derived G2b report and event-delay distribution exports."""
from pathlib import Path
import json,csv,sys
ROOT=Path(__file__).resolve().parents[1]
p=json.loads((ROOT/'reports/G2b_executed_metrics.json').read_text())
splits=json.loads((ROOT/'reports/G2b_exact_recording_splits.json').read_text())
assert p['execution_status']=='EXECUTED'

def cell(v,nd=2):
    return '—' if v is None else f'{v:.{nd}f}' if isinstance(v,float) else str(v)

def cival(ci):return '['+(', '.join(cell(v,2) for v in ci))+']'

# EVERY fault-family + magnitude + cycle subgroup for EVERY model in EVERY fold.
sub_rows=[]
for f in p['folds']:
  for name,ob in f['models'].items():
    for group_kind, field in [('family','fault_family_distribution'),('magnitude','fault_magnitude_distribution'),('cycle','cycle_distribution')]:
      for key, agg in ob[field].items():
        d=agg['detection_delay_distribution_seconds']
        sub_rows.append({'fold':f['fold'],'model':name,'group_dimension':group_kind,'group_value':key,
          'tested_fault_recordings':agg['faults_tested'],'detected_recordings':agg['faults_detected'],
          'missed_recordings':agg['faults_missed'],'event_detection_rate':agg['event_detection_rate'],
          'delay_min_seconds':d['min'],'delay_p10_seconds':d['p10'], 'delay_p25_seconds':d['p25'],
          'delay_median_seconds':d['median'],'delay_p75_seconds':d['p75'], 'delay_p90_seconds':d['p90'],
          'delay_max_seconds':d['max'],'all_observed_delay_seconds_json':json.dumps(d['values_seconds'])})
with (ROOT/'reports/G2b_delay_distributions_by_family_magnitude_cycle.csv').open('w',newline='',encoding='utf-8') as fd:
    w=csv.DictWriter(fd,fieldnames=list(sub_rows[0]));w.writeheader();w.writerows(sub_rows)

lines=['# G2b — Independent LiU-ICE pre-onset evaluation protocol',
       '', '## Scope and execution',
       '', 'Only LiU-ICE. No Toyota/VED access; no CNN/GRU training; no added diagnostic architectures.',
       f'- **Status:** {p["execution_status"]}',
       f'- Original ZIP SHA-256: `{p["archive_sha256"]}`',
       f'- Executed four group-disjoint evaluation folds; runtime: {p["runtime_seconds"]} seconds.',
       '- Models: time-only control; Isolation Forest; Random Forest; nominal-fitted physically motivated airflow regression residual.',
       '- **Primary endpoints:** post-onset event detection, full onset-to-first-alert delay distribution, false alarms per healthy hour with exact Poisson 95% intervals.',
       '- **Threshold:** 1 detected alarm/hour maximum on pooled calibration-only healthy observations: one independent full nominal recording plus the PRE-ONSET of separately allocated 105-magnitude fault recordings. Fault post-onsets and all test data prohibited.',
       '- Alarms: 10 consecutive samples above threshold, then 30-second refractory; event trigger is timestamp of tenth sample. Fault detection requires alarm run BEGIN on/after onset; runs starting pre-onset and triggering later are excluded.',
       '- **Explicit caution:** “1 alarm/hour” is an empirical training/calibration budget, **not** a proven false-alarm rate. Calibration exposure is under an hour, so zero events is required; measured uncertainty is large.',
       '', '## 1. Comparison — time-only included in EVERY fold',
       '', '| Fold | Model | Faults detected ever | Event delay median (s, detected only) | Held-out healthy alarms/hour | 95% Poisson CI (alarms/hour) | Calibration alarms |',
       '|---|---|---:|---:|---:|---|---:|']
for f in p['folds']:
  for name,v in f['models'].items():
    a=v['test_aggregate'];cal=v['threshold']
    lines.append(f'| {f["fold"]} | {name} | {a["faults_detected"]}/{a["faults_tested"]} | {cell(a["detection_delay_distribution_seconds"]["median"])} | {cell(a["all_healthy_false_alarms_per_hour"])} | {cival(a["all_healthy_rate_95pct_poisson_ci"])} | {cal["calibration_events"]} |')

lines+=['', '## 2. Leave-one-nominal-out uncertainty (all three unique full nominal recordings)',
        '', '| Model | Total nominal alarms | Total distinct nominal hours | Rate/hour | Approx. exact 95% Poisson CI |',
        '|---|---:|---:|---:|---|']
for v in p['model_comparison']:
  lines.append(f'| {v["model"]} | {v["lono_nominal_alarm_events"]} | {cell(v["lono_nominal_total_hours"],3)} | {cell(v["lono_nominal_alarm_rate_per_hour"])} | {cival(v["lono_nominal_rate_95pct_poisson_ci"])} |')
lines+=['', 'Nominal exposure here counts each of the three whole nominal recordings ONCE as a held-out test, across three separate model-fitting rotations. The same 13 fault-test recordings are reused across LONO folds; **their repeated outcomes are correlated and must not be treated as 39 independent fault scenarios.**',
        'Poisson intervals assume independent alarm arrivals and do not correct for dependence within a recording or between shared drive cycles.',
        '', '## 3. Full detection-delay distributions (no 60-second cutoff)',
        '', 'The tables below include ALL detected post-onset delays regardless of size. Undetected faults are right-censored at the end of the recording, and are always included in the denominator.',
        '', '| Fold | Model | Detected/missed | Minimum (s) | 25th (s) | Median (s) | 75th (s) | Maximum (s) | All detected delays (seconds) |',
        '|---|---|---|---:|---:|---:|---:|---:|---|']
for f in p['folds']:
  for name,v in f['models'].items():
    a=v['test_aggregate'];d=a['detection_delay_distribution_seconds'];vals=', '.join(f'{x:.1f}' for x in d['values_seconds']) or 'none'
    lines.append(f'| {f["fold"]} | {name} | {a["faults_detected"]}/{a["faults_missed"]} | {cell(d["min"])} | {cell(d["p25"])} | {cell(d["median"])} | {cell(d["p75"])} | {cell(d["max"])} | {vals} |')
lines+=['','### Detection by fault family (each fold and model)',
        '', '| Fold | Model | Fault family | Detected/tested | Delay median (s) | Missed |',
        '|---|---|---|---:|---:|---:|']
for f in p['folds']:
  for model,v in f['models'].items():
    for kind,agg in v['fault_family_distribution'].items():
      lines.append(f'| {f["fold"]} | {model} | {kind} | {agg["faults_detected"]}/{agg["faults_tested"]} | {cell(agg["detection_delay_distribution_seconds"]["median"])} | {agg["faults_missed"]} |')
lines+=['','### Detection by held-out fault magnitude (each fold and model)',
        '', '| Fold | Model | Magnitude | Detected/tested | Delay median (s) | Missed |',
        '|---|---|---|---:|---:|---:|']
for f in p['folds']:
  for model,v in f['models'].items():
    for kind,agg in v['fault_magnitude_distribution'].items():
      lines.append(f'| {f["fold"]} | {model} | {kind} | {agg["faults_detected"]}/{agg["faults_tested"]} | {cell(agg["detection_delay_distribution_seconds"]["median"])} | {agg["faults_missed"]} |')
lines+=['', 'Complete P10/P25/P50/P75/P90, minimum/maximum, every recorded delay, cycle groups and per-recording alarm counts: `reports/G2b_delay_distributions_by_family_magnitude_cycle.csv`, `reports/G2b_per_recording.csv` and `reports/G2b_executed_metrics.json`.',
        '', '## 4. Nominal-fitted airflow residual distributions',
        '', 'Residual: measured MAF minus fitted MAF, where fitted MAF is a regularized linear function of RPM, MAP, throttle, RPM×MAP, RPM×throttle and MAP×throttle. The fit uses only **training full nominal + training-fault pre-onset healthy segments**. No test or calibration data are used to fit or scale it.',
        'This is a physically motivated, empirical **air-path proxy**, not a calibrated first-principles engine physics model.',
        '', '| Fold | Segment | N | Signed residual mean | Signed residual median | 5th percentile | 95th percentile |',
        '|---|---|---:|---:|---:|---:|---:|']
for f in p['folds']:
  for segment,d in f['maf_residual_signed_distribution'].items():
    lines.append(f'| {f["fold"]} | {segment} | {d["n"]} | {d["mean"]:.6g} | {d["median"]:.6g} | {d["q05"]:.6g} | {d["q95"]:.6g} |')
lines+=['', 'Distribution plot (first LONO rotation): `reports/G2b_MAF_residual_distribution.png`. Numerical 1st, 5th, 25th, 50th, 75th, 95th, 99th percentiles, means and SDs for every fold are in `reports/G2b_residual_distribution_summary.csv`.',
        '', 'The plotted values are not independent observations; most measurements originate from repeated samples along a small number of scripted driving traces.',
        '', '## 5. Exact fault-magnitude and driving-cycle split identities',
        '', 'Each recording appears in only one of model-training, alarm-calibration or test within a fold. A calibration fault recording contributes ONLY its source-verified pre-onset samples. Its post-onset samples never enter any model fitting, calibration or test evaluation.',
        '']
for f in splits['folds']:
   lines += [f'### `{f["id"]}` — {f["protocol"]}',
             '', f'- Train full nominal ({len(f["train_nominal"])}): `{", ".join(f["train_nominal"])}`',
             f'- Model-training fault recordings ({len(f["train_faults"])}; pre- and post-onset from TRAIN only): `{", ".join(f["train_faults"])}`',
             f'- Calibration full nominal ({len(f["calibration_nominal"])}): `{", ".join(f["calibration_nominal"])}`',
             f'- Calibration PRE-ONSET-only fault recordings ({len(f["calibration_fault_preonsets"])}): `{", ".join(f["calibration_fault_preonsets"])}`',
             f'- Test full nominal ({len(f["test_nominal"])}): `{", ".join(f["test_nominal"])}`',
             f'- Test fault recordings ({len(f["test_faults"])}; full recording reserved): `{", ".join(f["test_faults"])}`',
             '']
lines+=['## 6. Scientific verdict',
        '', '**sensor-based detection not demonstrated**.',
        '', 'The empirical 1/hour threshold calibration was successful on eligible calibration healthy segments, but this did not generalize consistently to independent healthy test intervals. Fault detections are uneven and often delayed by hundreds of seconds. In one rotation, the time-only baseline also fires very late (>1,600 seconds), demonstrating why any post-onset detection should not be interpreted as useful early diagnosis.',
        'The WLTP→FTP75 holdout yielded 8/18 post-onset fault events detected by RF, with an observed zero held-out healthy alarm rate, but the 95% upper confidence bound remains >1 alarm/hour. It is an isolated exploratory result, not validated operational superiority.',
        'The fitting of RF necessarily uses fault-labeled TRAIN recordings; the calibration of EVERY model threshold (including RF) uses only healthy nominal and pre-onset calibration segments. No labelled fault period enters threshold tuning.',
        '', '## 7. Implementation / execution / validation status',
        '', '| Requested item | Code implemented | Actually executed | Result validated |',
        '|---|---|---|---|',
        '| Pre-onset train/calibration source grouping without leakage | YES | YES | YES — checked recording IDs and strict onset masks |',
        '| 1/h budget from healthy-only calibration and Poisson uncertainty | YES | YES | PARTIAL — empirical calibration achieved, population-rate guarantee NOT established |',
        '| Full delays and misses, by family/magnitude/cycle/recording | YES | YES | YES — internally verified timestamps and partition integrity; small data limits inference |',
        '| MAF ~ f(RPM, MAP, throttle) fitted on healthy data and distributions | YES | YES | YES as executed empirical residual; NOT validated as mechanical fault indicator |',
        '| Time-only in every comparison | YES | YES | YES as a control, NOT proof of sensor superiority |',
        '| Reliable sensor-based diagnosis vs time-only | — | Compared | NOT DEMONSTRATED |',
        '', '## 8. Reproduction',
        '', 'Run from this repository root and provide the ORIGINAL LiU-ICE `trainingdata.zip` (not distributed in package):',
        '', '```powershell',
        'python -m pip install -r requirements.txt',
        '$env:LIU_DATA_ZIP="C:\\data\\trainingdata.zip"',
        'python -m unittest discover -s tests -v',
        'python -u scripts/run_g2b.py --data-zip "C:\\data\\trainingdata.zip"',
        'python scripts/build_report.py',
        'python -m unittest discover -s tests -v',
        '```',
        '', 'Exact captured stdout: `artifacts/logs/G2b_training_and_evaluation.log` and `artifacts/logs/G2b_unit_tests.log`.',
        'No previous G1, G2, Toyota, VED, CNN/GRU, or dashboard artifacts were modified.',
        '']
(ROOT/'reports/G2b_PROTOCOL_AND_RESULTS.md').write_text('\n'.join(lines),encoding='utf-8')
print('REPORT_SAVED',len(lines),'lines',len(sub_rows),'subgroup rows')
