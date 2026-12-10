import csv,json,sys
from pathlib import Path
import numpy as np
from sklearn.metrics import confusion_matrix
ROOT=Path(__file__).resolve().parents[1]; REP=ROOT/'reports'
rows=list(csv.DictReader((REP/'G4_per_recording_postonset.csv').read_text().splitlines()))
unknown=list(csv.DictReader((REP/'G4_unknown_family_rejection.csv').read_text().splitlines()))
meta=json.loads((REP/'G4_execution_summary.json').read_text());folds=meta['folds'];families=['pic','pim','waf','iml']
models=['Majority_class','Random_uniform_per_recording','RF_10','RF_10_plus_residual','Tiny_CNN']
rng=np.random.default_rng(20261120)
truth=[r['actual_family'] for r in rows if r['model']=='RF_10']
# uniform prediction per recording, 10,000 independent seeded repetitions
mc=(rng.integers(0,4,size=(10000,len(truth)))==np.array([families.index(a) for a in truth])[None,:]).mean(axis=1)
chance={'expected_random_per_class_accuracy':.25,'seeded_single_run_accuracy':meta['model_comparison']['Random_uniform_per_recording']['accuracy'],
'monte_carlo_draws':10000,'monte_carlo_mean_accuracy':float(mc.mean()),
'monte_carlo_q025_accuracy':float(np.quantile(mc,.025)),'monte_carlo_q975_accuracy':float(np.quantile(mc,.975))}
(REP/'G4_random_chance_baseline.json').write_text(json.dumps(chance,indent=2))
formatf=lambda v: 'N/E' if v is None else f'{v:.3f}'
lines=[]
def add(s=''):lines.append(s)
add('# G4 — LiU-ICE post-onset fault-family diagnosis')
add('**Executed 2026-11-20. Scope: LiU-ICE only.** No Toyota, VED, G5 or engine-fault *detection* experiment; no elapsed-time input feature. This evaluates fault family *conditional on the fault already being present*.')
add('')
add('## Exact data/task contract')
add('- Source: uploaded original `trainingdata.zip`; 41 recordings (3 nominal + **38 fault**). The 3 nominal recordings are **not used for family-classification inputs**.')
add('- Classes: **PIC 12 recordings, PIM 12, WAF 12, IML 2**. Every classification test observation occurs after the original recording-specific fault-onset timestamp; no pre-onset classifier labels are included.')
add('- Ten measured sensors: `Intercooler_pressure`, `intercooler_temperature`, `intake_manifold_pressure`, `air_mass_flow`, `engine_speed`, `throttle_position`, `wastegate_position`, `injected_fuel_mass`, `ambient_pressure`, `ambient_temperature`. **`time` is not an input feature** (it is used only to locate post-onset data and compute durations).')
add('- Classifiers: Random Forest (10 raw sensors); Random Forest (10 raw sensors + 2 G2-style Ridge residual features for MAF and PIM); tiny **causal 1D-CNN** (10 raw sensors, fixed 3 epochs). Both residual target regressors fit **exclusively on healthy pre-onset segments of TRAIN recordings**, never validation/test.')
add('- RF inputs are evaluated at the same endpoints as the CNN: 20-step past-only windows after decimating 20 Hz by ten (approximately 2 Hz); thus CNN temporal context approximately 10 seconds. No window crosses onset or a recording boundary. RF is pointwise at the same endpoint.')
add('- Recording vote: majority family over all post-onset evaluated endpoints; ties broken by mean class probability. Stability delay: elapsed **seconds from onset to CONFIRMATION** of 10 continuous seconds of correct family predictions; if never sustained, N/E. Earliest possible confirmation is approximately 20 seconds after onset due to context warmup and persistence.')
add('')
add('## Exact magnitude and recording disjoint protocol')
add('Six folds: for PIC/PIM/WAF, the test magnitude is excluded from both train and validation across **both** driving cycles. One other whole magnitude goes to validation, remaining four to training. IML has only two examples (4 mm and 6 mm) and the opposite IML magnitude is held out in alternating folds; those two recordings repeat across folds. Their six fold-evaluations **are not six independent leak cases**. All exact recording names are in `reports/G4_exact_recording_splits.json`.')
add('')
add('| Fold | Test magnitude, PIC/PIM/WAF | Validation magnitude | IML test | Train faults | Val faults | Test faults |')
add('|---|---|---|---|---:|---:|---:|')
for f in folds:add(f"| {f['id']} | {f['holdout_magnitude']} | {f['valid_magnitude']} | {f['iml_test_magnitude']} | {len(f['train'])} | {len(f['valid'])} | {len(f['test'])} |")
add('')
add('Validation recordings remain entirely held out, with fixed model hyperparameters; no validation/test fault rows are used for supervised fitting. These 6 folds are related training experiments and not independent random trials.')
add('')
add('## Primary results: 36 distinct sensor-fault recordings (no repeated IML)')
add('This is the primary recording-level evaluation. PIC, PIM and WAF each contribute **12 unique recordings**, and each is tested exactly once at its held-out fault magnitude. IML results are kept separate because only two distinct cases exist.')
add('| Model | Correct unique recordings | Recording-family accuracy |')
add('|---|---:|---:|')
for model in models:
  subset=[r for r in rows if r['model']==model and r['actual_family']!='iml']
  num=sum(int(r['correct_recording']) for r in subset)
  add(f'| {model} | {num}/36 | {num/36:.3f} |')
add('')
add('**Caveat:** unique recordings may still share the same programmed driving-cycle trajectories. Six magnitude folds are not six independent vehicle studies.')
add('')
add('## Supplementary: 42 fold-recording evaluations (IML repeats)')
add('| Model | Correct / 42 fold-recording evaluations | Accuracy | Macro family recall* |')
add('|---|---:|---:|---:|')
for m in models:
  r=meta['model_comparison'][m]
  add(f"| {m} | {r['correct']}/{r['recording_evaluations']} | {r['accuracy']:.3f} | {r['macro_family_recall']:.3f} |")
add('')
add('*The 42 evaluations contain **38 distinct fault recordings** (36 standard-magnitude files tested once and only **2 IML files tested three times each**); do not treat all 42 as independent. Macro mean is per family over these repeated-fold evaluations, **not** a statistically reliable IML recall estimate.*')
add(f"- Uniform-random **per-class theoretical expectation = 25%**. Seeded single random baseline produced {meta['model_comparison']['Random_uniform_per_recording']['correct']}/42 = {meta['model_comparison']['Random_uniform_per_recording']['accuracy']:.3f}; 10,000 seeded Monte Carlo draws yielded mean {chance['monte_carlo_mean_accuracy']:.3f}, central 95% range {chance['monte_carlo_q025_accuracy']:.3f}–{chance['monte_carlo_q975_accuracy']:.3f}. Random baseline has no sensor data.")
add('- Deterministic majority-class training prior resolves the PIC/PIM/WAF training-class count tie to **PIC**, yielding 12/42, rather than claiming a privileged majority class.')
add('')
add('### Family-wise counts and recall (recording votes)')
add('| Model | PIC (12) | PIM (12) | WAF (12) | IML (2 unique, repeated 6 evaluations) |')
add('|---|---|---|---|---|')
for m in models:
  fs=[]
  for f in families:
    a=[r for r in rows if r['model']==m and r['actual_family']==f];fs.append(f"{sum(int(r['correct_recording']) for r in a)}/{len(a)}")
  add(f"| {m} | {' | '.join(fs)} |")
add('')
add('**IML recall: NOT EVALUABLE RELIABLY.** Only two independent recordings (4 mm, 6 mm) from one cycle; each is evaluated repeatedly with different fitted models. A 6/6 fold result means **only two unique leaks**. It is not evidence of reliable physical leak diagnosis.')
add('')
add('### Confusion matrix — sixfold aggregated recording votes')
add('Rows = actual, columns = predicted in order **PIC, PIM, WAF, IML**. IML rows repeat both physical files three times; all other families are unique.')
for m in ['RF_10','RF_10_plus_residual','Tiny_CNN']:
  a=[r for r in rows if r['model']==m]
  mat=confusion_matrix([r['actual_family'] for r in a],[r['predicted_family'] for r in a],labels=families)
  add(f'\n**{m}**')
  add('| Actual \\ Predicted | PIC | PIM | WAF | IML |')
  add('|---|---:|---:|---:|---:|')
  for f,rr in zip(families,mat):add(f"| {f.upper()} | {' | '.join(map(str,rr))} |")
add('')
add('### Stable correct-family recognition delay')
add('| Model | 10-second-stable correct recognitions / 42 | Median confirmation delay among those achieving it |')
add('|---|---:|---:|')
for m in models:
  a=[r for r in rows if r['model']==m]
  d=np.array([float(r['stable_correct_delay_seconds']) for r in a if r['stable_correct_delay_seconds']]);add(f'| {m} | {len(d)}/42 | {float(np.median(d)):.2f} seconds |' if len(d) else f'| {m} | 0/42 | N/E |')
add('')
add('**Caution:** transient correct predictions can satisfy the 10-second stability condition even when the full-recording majority vote is wrong. Delay is conditional on a sustained correct run and does not measure *fault onset detection*. Full per-recording delays (or missed sustained identification) are in `G4_per_recording_postonset.csv`.')
add('')
add('## Unknown-family rejection — leave one entire family out')
add('A separate Random Forest is trained on the other family labels, keeping all held-out unknown-family recordings completely unseen. A low-confidence `UNKNOWN` threshold is set using **known-family validation recordings only**, at the 10th percentile of the validation *recording-mean maximum class probability*. No unknown examples used for training or thresholding. Exact lists in `G4_unknown_family_splits.json`.')
add('| Omitted family | Unique unknown recordings | Rejected as UNKNOWN | Confidently assigned a wrong known family | Known validation accepted |')
add('|---|---:|---:|---:|---:|')
for fam in families:
  a=[r for r in unknown if r['unknown_held_out_family']==fam and r['is_heldout_unknown']=='True']
  b=[r for r in unknown if r['unknown_held_out_family']==fam and r['is_heldout_unknown']=='False']
  reject=sum(int(r['rejected_unknown']) for r in a); knownaccept=sum(not int(r['rejected_unknown']) for r in b)
  add(f'| {fam.upper()} | {len(a)} | {reject}/{len(a)} | {len(a)-reject}/{len(a)} | {knownaccept}/{len(b)} |')
add('')
add('**Unknown-fault rejection fails particularly for WAF and IML.** A large share of omitted-family cases receive confidently wrong known-family predictions. Calibration uses very few known recordings, so confidence thresholds and results are exploratory only.')
add('')
add('## Methodological limits and verdict')
add('- **No time feature enters any model**, but models can still learn *operating phase* indirectly from other correlated sensors and the repeatable scripted WLTP/FTP75 driving cycles. Magnitude holdout does not prove new-engine, new-cycle or real-car generalization.')
add('- Models were fixed small baselines, not tuned across independent datasets; the CNN had three epochs on capped windows. No class-level calibration of RF probabilities was established.')
add('- This is **fault-family identification conditional on known post-onset state**. It says nothing about first detecting an unknown fault in normal driving, or an autonomous combined detector+classifier.')
add('- Small source cohort and repeated IML testing mean confidence claims should be limited; data are engine-bench recordings rather than real petrol passenger-car faults.')
add('- **Conclusion:** The 10-sensor RF outperforms majority and uniform-random baselines on held-out known magnitude experiments. Adding G2 Ridge residual features does **not** improve this benchmark. Small CNN underperforms RF. Unknown-family rejection is **not reliable**, and physical IML recall is **not evaluable reliably**. This is controlled diagnosis evidence only, **NOT deployment-validated fault diagnosis**.')
add('')
add('## Code implemented / actually executed / result validated')
add('| Item | Code implemented | Actually executed | Result validated |')
add('|---|---|---|---|')
for item,valid in [
 ('Original CSV/onset and exact splits','Yes'),('Post-onset 4-family RF benchmark','Computationally, not externally'),
 ('Training-only fitted MAF/PIM residuals','Computationally, not externally'),
 ('Causal tiny CNN','Computationally, not externally'),
 ('Recording-vote, confusion and stable-delay metrics','Numerically'),
 ('Uniform-random and majority baselines','Numerically'),
 ('Leave-one-family-out UNKNOWN rejection','Numerically; weak confidence'),
 ('IML reliable fault recall','No: only 2 independent cases'),
 ('Real petrol-car family diagnosis','No: no real-car validation')]:
   implemented='No' if item in ['IML reliable fault recall','Real petrol-car family diagnosis'] else 'Yes'
   executed='No' if item in ['IML reliable fault recall','Real petrol-car family diagnosis'] else 'Yes'
   add(f'| {item} | {implemented} | {executed} | {valid} |')
add('')
add('## Exact execution commands')
add('```powershell')
add('python -m pip install -r requirements.txt')
add('python scripts/run_g4.py --data-zip "C:\\data\\trainingdata.zip"')
add('python scripts/build_report.py')
add('python -m unittest discover -s tests -v')
add('```')
add('Actual CPU execution log: `logs/G4_training_and_evaluation.log`. Automated tests output: `logs/G4_tests.log`. Checkpoints for each of the six folds (`*.joblib`, `*.pth`) and exact test splits in the included package. Original raw dataset provided separately.')
(REP/'G4_REPORT.md').write_text('\n'.join(lines)+'\n')
print('REPORT WRITTEN',REP/'G4_REPORT.md')
