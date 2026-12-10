"""Full VED Part 1 ingestion plus vehicle-disjoint unlabeled monitoring. CPU, low RAM."""
import sys,json,hashlib,argparse,time,joblib
from collections import Counter
from pathlib import Path
import numpy as np,pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import RobustScaler
from sklearn.impute import SimpleImputer
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
from src.adapters.ved import ArchiveStream,stream_csv_bytes,stream_csv_file,FEATURES,eligible
SEED=20261120

def static_records(path=None,json_path=None):
 if json_path:
  d=json.loads(Path(json_path).read_text())['entries']
  return {int(k):{'Vehicle Type':v['vehicle_type'],'Engine Configuration & Displacement':v['engine_configuration']} for k,v in d.items()}
 if path is None:raise ValueError('Need --static or --static-json')
 # Optional spreadsheet-native conversion. Pre-exported static-json works with plain pip dependencies.
 from artifact_tool import Blob,SpreadsheetFile
 wb=SpreadsheetFile.import_xlsx(Blob.load(str(path)))
 v=wb.worksheets.get_item_at(0).get_range('A1:G358').values
 return {int(r[0]):dict(zip(v[0],r)) for r in v[1:] if r[0] is not None}

def main():
 p=argparse.ArgumentParser();p.add_argument('--archive');p.add_argument('--csv-dir');p.add_argument('--static');p.add_argument('--static-json');args=p.parse_args()
 if bool(args.archive)==bool(args.csv_dir):p.error('Specify one of --archive and --csv-dir')
 if bool(args.static)==bool(args.static_json):p.error('Specify one of --static or --static-json')
 t0=time.monotonic();met=static_records(args.static,args.static_json);categories={k:eligible(v) for k,v in met.items()}
 rng=np.random.default_rng(SEED);vehicle_ids=set();rows_per_category=Counter();coverage=Counter();weeks=[];samples=[]
 if args.archive:streams=ArchiveStream(args.archive)
 else:streams=((str(p),None) for p in sorted(Path(args.csv_dir).rglob('*.csv')))
 for filename,blocks in streams:
  rows=0;candidate_rows=0;weekcounts=Counter();sample_count=0
  iterator=stream_csv_bytes(blocks) if blocks is not None else stream_csv_file(filename)
  for df in iterator:
   rows+=len(df);ids=pd.to_numeric(df['VehId'],errors='coerce').astype('Int64')
   vehicle_ids.update(int(i) for i in ids.dropna().unique())
   kinds=ids.map(lambda v:categories.get(int(v),'unmatched') if pd.notna(v) else 'unmatched')
   for k,v in kinds.value_counts().to_dict().items():rows_per_category[k]+=int(v);weekcounts[k]+=int(v)
   cand=kinds.eq('ice_fuel_unverified');candidate_rows+=int(cand.sum())
   if not cand.any():continue
   subset=df.loc[cand,['VehId']+FEATURES].copy()
   subset[FEATURES]=subset[FEATURES].apply(pd.to_numeric,errors='coerce')
   for c in FEATURES:coverage[c]+=int(subset[c].notna().sum())
   # Fixed sampling from candidate ICE rows; avoids materializing entire archive
   select=rng.random(len(subset))<.01
   sample=subset.loc[select].dropna(subset=FEATURES)
   if len(sample):samples.append(sample.astype({'VehId':'int32'}));sample_count+=len(sample)
  weeks.append({'file':Path(filename).name,'rows':rows,'ice_candidate_rows':candidate_rows,'category_counts':dict(weekcounts),'complete_sample_rows':sample_count})
  print('VED_WEEK',len(weeks),Path(filename).name,rows,flush=True)
 if args.archive and len(weeks)!=22:raise RuntimeError(f'Expected 22 weekly files, got {len(weeks)}')
 if not samples:raise RuntimeError('No eligible complete rows from original VED CSVs')
 table=pd.concat(samples,ignore_index=True);v=table.VehId.unique();rng.shuffle(v)
 a=int(len(v)*.7);b=int(len(v)*.85);parts={'train':set(v[:a]),'valid':set(v[a:b]),'test':set(v[b:])}
 train=table[table.VehId.isin(parts['train'])];valid=table[table.VehId.isin(parts['valid'])];test=table[table.VehId.isin(parts['test'])]
 imp=SimpleImputer(strategy='median');scaler=RobustScaler()
 Xtr=scaler.fit_transform(imp.fit_transform(train[FEATURES]));Xv=scaler.transform(imp.transform(valid[FEATURES]));Xt=scaler.transform(imp.transform(test[FEATURES]))
 clf=IsolationForest(n_estimators=120,max_samples=256,n_jobs=2,random_state=SEED,contamination='auto').fit(Xtr)
 threshold=float(np.quantile(-clf.decision_function(Xv),.95));flags=-clf.decision_function(Xt)>=threshold
 model_file=root/'artifacts/models/ved_ice_candidate_monitor.joblib'
 joblib.dump({'model':clf,'scaler':scaler,'imputer':imp,'features':FEATURES,'threshold':threshold,'eligibility':'ICE candidate; petrol unverified'},model_file)
 out=root/'reports';out.mkdir(exist_ok=True)
 per=test[['VehId']].copy();per['flag']=flags
 perf=per.groupby('VehId',as_index=False).agg(samples=('flag','size'),flagged=('flag','sum'))
 perf['fraction']=perf.flagged/perf.samples;perf.to_csv(out/'ved_heldout_vehicle_results.csv',index=False)
 pd.DataFrame([{k:v for k,v in w.items() if k!='category_counts'} for w in weeks]).to_csv(out/'ved_weekly_inventory.csv',index=False)
 report={'execution_status':'EXECUTED','weekly_csv_count':len(weeks),'rows_total':sum(x['rows'] for x in weeks),'category_row_counts':dict(rows_per_category),'weekly':weeks,'static_vehicles':len(met),
         'seen_candidate_ice_vehicles':sum(categories.get(k)=='ice_fuel_unverified' for k in vehicle_ids),
         'seen_unmatched_vehicles':sum(k not in categories for k in vehicle_ids),
         'candidate_sensor_coverage':{k:float(n/max(rows_per_category['ice_fuel_unverified'],1)) for k,n in coverage.items()},
         'feature_names':FEATURES,'sample_rate':.01,'complete_sample_rows':len(table),
         'vehicle_split':{k:sorted(map(int,p)) for k,p in parts.items()},
         'test_samples':len(test),'test_flagged_fraction':float(flags.mean()),
         'data_archive_sha256':hashlib.file_digest(open(args.archive,'rb'),'sha256').hexdigest() if args.archive else None,
         'limitations':['ICE does not prove gasoline.','No ground-truth engine faults: anomaly flags cannot be termed false positives.',
                        'Random 1 percent sampling is not vehicle-balanced.','Unknown/unmatched VehIds excluded.'],
         'runtime_seconds':round(time.monotonic()-t0,2)}
 (out/'ved_metrics.json').write_text(json.dumps(report,indent=2,allow_nan=False))
 print('VED_EXECUTION_COMPLETE',json.dumps({'weeks':len(weeks),'rows':report['rows_total'],'candidate_rows':rows_per_category['ice_fuel_unverified'],'heldout_flagged_fraction':report['test_flagged_fraction']}),flush=True)
if __name__=='__main__':main()
