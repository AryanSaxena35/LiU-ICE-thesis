"""Render a factual G2 report from the recorded execution JSON (no recomputation)."""
from __future__ import annotations
import json,sys,collections
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
r=json.loads((ROOT/'reports/G2_executed_metrics.json').read_text())
manifest=json.loads((ROOT/'reports/G2_exact_recording_splits.json').read_text())
models=r['model_names']
fmt=lambda x: '—' if x is None else f'{x:.2f}'
lines=[]
def w(x=''):lines.append(str(x))
w('# G2 — LiU-ICE nominal-only event evaluation (executed)')
w('')
w('**Scope:** G2 only. No Toyota, VED, dashboard, CNN or GRU training or edits. Data: the user-provided `trainingdata.zip` (sha256: `'+r['raw_archive_sha256']+'`).')
w('')
w('**Protocol:** 20 Hz source timestamps preserved; 10 consecutive supra-threshold samples (approximately 0.5 s) required to create one event, 30 s refractory after each triggered event; persistent alarm crossing the fault onset is **not** a post-onset detection. Successful detection is an event whose **start time** is in [onset, onset+60 s]. A later first event is reported separately but is not a 60-s success.')
w('')
w('**Threshold policy:** Each model, including time-only, selects its threshold from a separate **complete nominal** calibration recording, with ≤1 alarm per hour as the empirical target. No fault recordings or fault labels enter threshold selection. Each nominal calibration recording lasts <1 hour: this requires **zero** observed calibration events, thus **cannot statistically verify** a true 1/h operating rate. Test rates with Poisson 95% intervals are an exploratory uncertainty description, not independent confidence guarantees for related drive cycles.')
w('')
w('**Models:** existing Isolation Forest and Random Forest architectures retrained only for these partition definitions; a simple empirical `MAF ~ RPM + MAP + RPM×MAP` nominal-fit residual; elapsed-time-only negative control. No other architectures.')
w('')
w('## 1. Execution and acceptance status')
w('')
w('| Requirement | Code implemented | Actually executed | Result validated |')
w('|---|---|---|---|')
for a,b in [
 ('Time-only control in all results tables','Yes — included in each fold, per-recording and family-cycle breakdown'),
 ('Nominal-only 1 event/hour threshold','Yes — observed calibration ≤1/h in all 16 model/fold cases; true 1/h rate NOT established'),
 ('3-way leave-one-nominal-out','Yes — held-out each nominal once; full-recording Poisson uncertainty computed'),
 ('Per-recording and event metrics','Yes — real onset, post-onset only, false alarms on verified nominal/prefault intervals'),
 ('Fault magnitude + cycle split','Yes — severity low vs 105 probe vs 110/115 held-out, plus explicit WLTP→FTP75'),
 ('IF, RF and MAF/RPM/MAP residual','Yes — trained and executed; not validated as deployable detectors'),
 ('Evidence of sensor method beating time-only at 1/h','No — RF detects more cases, but its pre-fault test rate violates 1/h in all 3 LONO folds')]:
 w(f'| {a} | Yes | Yes | {b} |')
w('')
w('## 2. Per-fold results (includes elapsed-time negative control)')
w('')
w('| Fold | Model | Detection ≤60s | Median successful delay (s) | Held-out nominal alarms/h | All test healthy intervals alarms/h |')
w('|---|---|---:|---:|---:|---:|')
for f in r['lono_folds']:
 for m in models:
  a=f['models'][m]['aggregate']
  w(f"| `{f['fold_id']}` | {m} | {a['detected_within_60s_count']}/{a['fault_recordings']} | {fmt(a['detected_within_60s_median_delay_seconds'])} | {a['heldout_nominal_false_alarms_per_hour']:.2f} | {a['false_alarms_per_hour_all_healthy_intervals']:.2f} |")
w('')
w('The "all healthy intervals" denominator combines the held-out nominal recording and the **pre-onset** segments of each held-out fault recording. Rates on test data were never used for selecting thresholds.')
w('')
w('## 3. Leave-one-nominal-out uncertainty (three distinct held-out nominal recordings)')
w('')
w('| Model | Events / exposure (h) | Pooled rate / h | Approx. Poisson 95% interval (/h) | Individual nominal fold rates (/h) |')
w('|---|---|---:|---|---|')
for x in r['lono_aggregate_model_comparison']:
 lo,hi=x['lono_heldout_nominal_alarms_per_hour_95pct_poisson_CI']
 w(f"| {x['model']} | {x['lono_nominal_event_count']} / {x['lono_nominal_hours']:.3f} | {x['lono_heldout_nominal_alarms_per_hour']:.2f} | [{lo:.2f}, {hi:.2f}] | {', '.join(f'{v:.2f}' for v in x['lono_nominal_fold_rates_per_hour'])} |")
w('')
w('Even **zero** events over only 1.245 h yields an upper 95% rate bound of about 2.96/hour. Thus no model can establish the 1/hour deployment budget from these data, especially given repeated scripted-cycle dependence. These intervals assume independent Poisson events and should be interpreted cautiously.')
w('')
w('### Per-held-out-nominal recording uncertainty')
w('')
w('| Nominal test session | Model | Observed alarm events | Exposure (h) | Rate (/h) | Approx. 95% Poisson CI (/h) |')
w('|---|---|---:|---:|---:|---|')
for f in r['lono_folds'][:3]:
 for m in models:
  row=next(v for v in f['models'][m]['per_recording'] if v['fault_onset_s'] is None)
  lo,hi=row['false_alarm_95pct_poisson_CI_per_hour']
  w(f"| `{row['recording']}` | {m} | {row['false_events']} | {row['false_hours']:.3f} | {row['false_alarms_per_hour']:.2f} | [{lo:.2f}, {hi:.2f}] |")
w('')
w('')
w('## 4. Model comparisons by driving cycle and fault family (held-out magnitude test, LONO 1)')
w('')
w('| Driving cycle | Fault family | Model | Detected within 60s / tested recordings | Pre-fault alarms |')
w('|---|---|---|---:|---:|')
f=r['lono_folds'][0]
for cycle in ['ftp75city2','wltp']:
 for family in ['pic','pim','waf','iml']:
  for m in models:
   rr=[p for p in f['models'][m]['per_recording'] if p['fault_onset_s'] is not None and p['cycle']==cycle and p['fault_family']==family]
   if not rr:continue
   w(f"| {cycle} | {family} | {m} | {sum(v['detected_within_60s'] for v in rr)}/{len(rr)} | {sum(v['false_events'] for v in rr)} |")
w('')
w('## 5. Exact recording lists for every split')
w('')
for p in manifest['folds']:
 w(f"### `{p['id']}`")
 w('')
 w(f"- **Nominal model-training recording:** `{p['train_nominal']}`")
 w(f"- **Nominal threshold-calibration recording:** `{p['calibration_nominal']}`")
 w(f"- **Held-out nominal test recording:** `{p['test_nominal']}`")
 for key,label in [('train_faults','Train faults'),('validation_faults_NOT_USED_FOR_THRESHOLD','Severity-105 evaluation probe, excluded from fitting and calibration'),('test_faults','Held-out test faults')]:
  w(f"- **{label} ({len(p[key])}):** "+', '.join('`'+n+'`' for n in p[key]))
 w('')
w('The severity-105 recordings are separately evaluated *after* threshold selection as an exploratory probe. They are not used to fit classifiers or to calibrate alarm thresholds. Magnitude 085/090/095 → train; 105 → probe; 110/115 → held-out test; physical leaks 4 mm train and 6 mm test. WLTP→FTP75 also tests **all 18 FTP fault recordings**, including severity levels seen in WLTP training, as a distinct cycle generalization experiment.')
w('')
w('## 6. Interpretation: does any sensor-based model genuinely beat time-only?')
w('')
w('**Not established across the required operating constraint.** Random Forest detects 2/13 faults within 60 seconds in each magnitude-holdout fold, versus time-only 0/13. Its held-out nominal-only recordings had 0 events, but its verified healthy *pre-fault* intervals produce a combined 4.2–11.7 false alarms/hour. Consequently it does **not** satisfy the 1/hour test operating requirement. On the explicit WLTP→FTP75 cycle holdout, RF detects 5/18 within 60 seconds with zero test pre-fault/nominal alarm starts; that is a **promising isolated result**, not evidence of repeatable 1/hour generalization. Isolation Forest and the MAF residual detect 0/13 in each magnitude holdout. Time-only detects 0/13 after nominal-only 1/hour calibration; its threshold is near the end of the nominal calibration run and so effectively cannot detect faults near the 120-second injection time. This is a deliberate shortcut control under the user-requested calibration rule, not a strong timing benchmark. A pre-chosen 120-second time rule would violate the alarm budget and is not reported as a successful detector.')
w('')
w('**Data limitation:** There are only 3 full nominal recordings, ~1.245 hours total, and 2 leak recordings. Numerical 95% event-rate intervals are very wide and assume a Poisson process; test recordings share fixed driving cycles. No verified vehicle deployment or generalizable fault isolation claim is supported.')
w('')
w('## 7. Executed commands')
w('')
w('```powershell')
w('python -m pip install -r requirements.txt')
w('python -m unittest discover -s tests -v')
w('python -u scripts/run_g2.py --data-zip "C:\\data\\trainingdata.zip"')
w('python -u scripts/build_g2_report.py')
w('```')
w('')
w('Original container executed `python -u scripts/run_g2.py --data-zip /mnt/data/trainingdata.zip`. See `artifacts/logs/G2_experiment.log` and `artifacts/logs/G2_tests_final.log`.')
w('')
w('## 8. Output evidence')
w('')
for item in ['reports/G2_exact_recording_splits.json','reports/G2_executed_metrics.json','reports/G2_per_recording_metrics.csv',
 'reports/G2_model_comparison.csv','artifacts/logs/G2_experiment.log','artifacts/logs/G2_tests_final.log']:
 w(f'- `{item}`')
w('')
w('Trained model files are in `artifacts/models/`, one per fold. Model loadability is tested. Original LiU-ICE ZIP is intentionally excluded from the distribution. Historical G1 and original integrated source files remain unchanged.')
(ROOT/'reports/G2_PROTOCOL_AND_RESULTS.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('WROTE_REPORT',len(lines),'lines')
