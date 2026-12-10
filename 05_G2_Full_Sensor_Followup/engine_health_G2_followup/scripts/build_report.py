from __future__ import annotations
import json,csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
r=json.loads((ROOT/'reports/expanded_full_sensor_metrics.json').read_text())
original='''# G2/G2b LiU-ICE full-sensor follow-up — actual run

**Scope:** Only G2/G2b LiU-ICE. No other datasets. No new model architecture, no CNN/GRU. **Existing saved RF checkpoints reused, not retrained**; the established Ridge MAF-residual method was refitted with all non-target measured signals, and analogously targeted to PIM as expressly requested.

## Input data contract

LiU original CSV has **11 columns**: `time` + 10 measured signals. `time` is excluded from sensor-feature models and used only for the separate `time_only` control, source onset and event timing.

| Raw CSV column | G2/G2b RF and IF | Original G2b MAF residual | Expanded MAF residual | Expanded PIM residual |
|---|---|---|---|---|
'''
lines=[original]
raw=r['raw_columns'];orig=['engine_speed','intake_manifold_pressure','throttle_position']
for c in raw:
    if c=='time': vals=['No','No','No','No']
    else:
        vals=['Yes','Target (MAF)' if c=='air_mass_flow' else 'Predictor' if c in orig else 'No',
              'Target' if c=='air_mass_flow' else 'Predictor',
              'Target' if c=='intake_manifold_pressure' else 'Predictor']
    lines.append('| '+c+' | '+' | '.join(vals)+' |\n')
lines.append('''
G2 original MAF residual used RPM/MAP and their interaction; G2b original residual used RPM, MAP, throttle plus interactions. No original residual used PIC as an input.

## Fault-family observability (input availability, NOT performance)

| Family | Physically affected signal | RF/IF 10-sensor | Original G2b MAF residual | Expanded residual |
|---|---|---|---|---|
| PIC | `Intercooler_pressure` | Directly included | **Unobservable directly**: PIC omitted from input | PIC predictor in both regressors; indirect, not PIC target |
| PIM | `intake_manifold_pressure` | Directly included | Input predictor, no PIM-target residual | PIM residual target; also predictor of MAF |
| WAF | `air_mass_flow` | Directly included | MAF residual target | MAF residual target; predictor in PIM residual |
| IML | Physical intake leak, no direct leak sensor | Airpath sensor effects possible | Indirect | Indirect; no guaranteed observability |

**Warning:** Input availability never guarantees that an injected fault produces detectable residuals. A regression using many redundant/affected inputs can even learn to reconstruct faulty target values. `injected_fuel_mass`, throttle and wastegate may themselves be controller responses to a fault. This remains an empirical data-driven residual, not a physical mass-balance model.

## Same source-supported split and calibration

- Original 41 recordings: 3 nominal + 38 faulty; all fault onsets exact from original metadata.
- Three G2b LONO folds: `085,090,095` fault magnitudes training, `105` only healthy pre-onset calibration, `110,115` held-out test; IML 4mm train and 6mm test.
- Additional cycle holdout: WLTP train/calibration, FTP75 test.
- Threshold derived solely from nominal and pre-onset segments in the calibration recordings. No post-onset or test data for threshold selection.
- Observed alarm budget: **1 event/hour at calibration**; 10 consecutive flagged samples and 30-second refractory, unchanged from G2b. This is not a guaranteed population false-alarm limit.
- Only alarm runs **starting at or after** metadata onset count as fault detection. Delays measured from source onset to trigger, with undetected faults counted as misses, not zero-delay detections.

## Full post-onset detection results, time-only included

`Detections` means *at any time after onset*, NOT within 60 seconds. Medians refer only to detected cases and are inappropriate alone to summarize missed cases.

| Fold | Model | Detected faults | All verified healthy alarms/hour | 95% Poisson CI | Median detected delay (s) |
|---|---|---|---:|---|---:|
''')
for f in r['folds']:
 for model,m in f['models'].items():
  a=m['test_aggregate'];ci=a['all_healthy_rate_95pct_poisson_ci'];md=a['detection_delay_distribution_seconds']['median'];text='not detected' if md is None else f'{md:.1f}'
  lines.append(f"| {f['id']} | {model} | {a['faults_detected']}/{a['faults_tested']} | {a['all_healthy_false_alarms_per_hour']:.2f} | {ci[0]:.2f}–{ci[1]:.2f} | {text} |\n")
lines.append('''
## Fault-family detection, by fold

Each LONO tests 4 PIC, 4 PIM, 4 WAF and 1 IML recording. The cycle holdout tests 6 each of PIC, PIM and WAF; **no IML recording exists for FTP75**, so IML is **not evaluated** there. LONO test fault recordings repeat across nominal rotations: counts across LONO folds must **not** be treated as independent trials.

| Fold | Model | PIC | PIM | WAF | IML |
|---|---|---:|---:|---:|---:|
''')
for f in r['folds']:
 for model,m in f['models'].items():
  vals=[]
  for fam in ('pic','pim','waf','iml'):
   entries=m['by_fault_family'].get(fam,[])
   vals.append('N/E' if not entries else f"{sum(bool(e['post_onset_detection']) for e in entries)}/{len(entries)}")
  lines.append(f"| {f['id']} | {model} | "+' | '.join(vals)+' |\n')
lines.append('''
## Findings and limitations

1. **RF was already an all-10-sensor classifier.** Its held-out performance and thresholds reproduce original G2b results from unchanged RF checkpoints; there was no missing PIC input in RF.
2. Expanded MAF and PIM residuals improve some individual fold detection counts, but outcomes vary sharply by held-out nominal recording and cycle. False-alarm confidence bounds are broad because available healthy hours are small.
3. **No IML leaks detected** in the three held-out 6mm examples (same recording re-used across LONO folds); 4mm is the sole training leak. Cannot claim leak detection.
4. In the explicit WLTP→FTP75 holdout, RF detects 8/18 (time-only 0/18), but detected median delay ~241s. The detailed LONO results and long residual delays do not demonstrate a reliably low-latency operating fault detector.
5. **sensor-based detection not demonstrated** as a consistent, operationally validated advantage over time-only across splits and fault families. Individual split wins are exploratory, not conclusive.
6. Nominal/pre-onset event CIs use the independent-Poisson approximation; real alarms can be temporally dependent. The 1/h empirical calibration rate is not certified on unseen conditions.

## Artifact and execution status

| Requirement | Code implemented | Executed | Result validated |
|---|---|---|---|
| Exact G2/G2b sensor inventory | Yes | Yes | Yes, source inspected |
| Fault-family observability mapping | Yes | Yes | Sensor inclusion verified; actual observability unproven |
| RF all-10-sensor saved model reuse | Yes | Yes | Yes, checkpoints hash-verified |
| Healthy-fitted full-input MAF/PIM Ridge residuals | Yes | Yes | Numerically; not physically validated |
| Same G2b session/fault magnitude splits | Yes | Yes | Yes |
| Healthy-only <=1/h calibration | Yes | Yes | Empirically on calibration; not true rate certified |
| Time-only and fault-family/per-recording evaluation | Yes | Yes | Numerically, exploratory |
| Robust deployed fault detection | No | No | No |

## Reproduction commands

From repository root, with external original `trainingdata.zip` available:

```bash
python -m pip install -r requirements.txt
python scripts/run_followup.py --data-zip /path/to/trainingdata.zip
LIU_DATA_ZIP=/path/to/trainingdata.zip python -m unittest discover -s tests -v
```

Existing RF/IF model checkpoint files are packaged unchanged. `scripts/run_followup.py` does **not** fit RF or Isolation Forest; it loads existing models, refits the requested Ridge residuals only, calibrates each score against healthy validation segments, and evaluates test recordings. No other data or model type is used.

Full outputs: `reports/fault_family_detection.csv`, `reports/per_recording.csv`, `reports/fold_model_summary.csv`, `reports/expanded_full_sensor_metrics.json`, `artifacts/logs/G2_full_sensor_followup_run.log`.
''')
(ROOT/'reports/G2_FOLLOWUP_REPORT.md').write_text(''.join(lines),encoding='utf8')
print('Report generated',ROOT/'reports/G2_FOLLOWUP_REPORT.md')
