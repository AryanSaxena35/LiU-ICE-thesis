"""Independent hard-gate for actually persisted milestones; no invented model runs."""
import json,hashlib,joblib,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
from src.inference import load_model
required={
 'sources':['src/liu.py','src/adapters/toyota.py','src/adapters/ved.py','src/inference.py','src/api.py','src/static/dashboard.html'],
 'models':['artifacts/models/liu_rf.joblib','artifacts/models/liu_iforest.joblib',
          'artifacts/models/liu_cnn.pth','artifacts/models/liu_gru.pth','artifacts/models/liu_fault_family_rf.joblib',
          'artifacts/models/toyota_monitor_G1_corrected.joblib','artifacts/models/ved_ice_candidate_monitor.joblib'],
 'results':['reports/liu_classical_metrics.json','reports/liu_dl_metrics.json','reports/liu_robustness_metrics.json',
            'reports/liu_diagnosis_metrics.json','reports/toyota_metrics.json','reports/ved_metrics.json',
            'reports/ved_weekly_inventory.csv','reports/ved_vehicle_eligibility.json']}
for group,files in required.items():
 for f in files:
  p=root/f
  if not p.is_file() or p.stat().st_size==0:raise AssertionError(f'MISSING {group} {f}')
print('REQUIRED_ARTIFACTS_PRESENT',sum(map(len,required.values())))
for name in ('toyota','ved','liu'):assert load_model(name)
print('THREE_DOMAIN_MODELS_LOADABLE')
liu=json.loads((root/'reports/liu_classical_metrics.json').read_text())
toyota=json.loads((root/'reports/toyota_metrics.json').read_text())
ved=json.loads((root/'reports/ved_metrics.json').read_text())
robust=json.loads((root/'reports/liu_robustness_metrics.json').read_text())
assert ved['rows_total']==10236957 and ved['weekly_csv_count']==22
assert toyota['row_count']==304299 and toyota['recording_count']==129
assert len(robust['records'])==6
assert sum(ved['category_row_counts'].values())==ved['rows_total']
all_ids=sum(ved['vehicle_split'].values(),[]);assert len(all_ids)==len(set(all_ids))
assert len(set(sum(toyota['splits'].values(),[])))==129
assert 'time_only' in liu['models']
print('REPORTED_DATASET_COUNTS_AND_SPLITS_VERIFIED')
print('MILESTONE_VERIFY_PASS')
