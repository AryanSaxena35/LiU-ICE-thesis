"""Train and evaluate Toyota *unlabeled* anomaly monitoring, recording-disjoint."""
import argparse,sys,json,hashlib,joblib,time,platform
from pathlib import Path
import numpy as np,pandas as pd
from sklearn.ensemble import IsolationForest,RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import RobustScaler
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
from src.adapters.toyota import FEATURES,load,session_split
SEED=20261120

def runs(pred,persistence=3):
    from src.evaluation import persistent_alerts
    alert=persistent_alerts(pred,persistence)
    return int(np.sum((alert==1) & (np.r_[0,alert[:-1]]==0)))

def main():
    p=argparse.ArgumentParser();p.add_argument('--data-zip',required=True);args=p.parse_args()
    started=time.monotonic();data=load(args.data_zip);parts=session_split(data)
    print('TOYOTA_LOADED',len(data),sum(map(len,data.values())),flush=True)
    audit_path=root/'reports/G1_toyota_raw_contract_audit.json'
    if not audit_path.exists():
        raise RuntimeError('Run scripts/audit_toyota_g1.py first; source audit required for G1 training')
    audit=json.loads(audit_path.read_text())
    if audit['recordings']!=129 or audit['files_with_range_failures']:
        raise ValueError('G1 physical-source contract failed; refuse training')
    # The four raw field-width exceptions are known and recorded. The trailing
    # missing columns are not used by this unchanged 11-feature model.
    missing_rows=[(k,int(data[k][FEATURES].isna().any(axis=1).sum())) for k in data]
    missing_rows={k:n for k,n in missing_rows if n>0}
    old=json.loads((root/'reports/INVALIDATED_toyota_metrics.json').read_text())
    if parts!=old['splits']:
        raise AssertionError('G1 must use exactly the old recording-disjoint partition')
    print('SAME_SPLIT_VERIFIED', {k:len(v) for k,v in parts.items()}, 'INCOMPLETE_ROWS',missing_rows,flush=True)
    train=pd.concat([data[k] for k in parts['train']],ignore_index=True)
    valid=pd.concat([data[k] for k in parts['valid']],ignore_index=True)
    imp=SimpleImputer(strategy='median');scale=RobustScaler()
    X=scale.fit_transform(imp.fit_transform(train[FEATURES]))
    Xv=scale.transform(imp.transform(valid[FEATURES]))
    rng=np.random.default_rng(SEED);sel=rng.choice(len(X),min(60000,len(X)),replace=False)
    model=IsolationForest(n_estimators=160,max_samples=256,contamination='auto',random_state=SEED,n_jobs=2)
    model.fit(X[sel]);score_val=-model.decision_function(Xv)
    # Calibration on independent unlabeled validation only; this sets anomaly-score budget,
    # not a verified false-positive rate.
    threshold=float(np.quantile(score_val,.95))
    results=[];sum_flags=0;sum_rows=0
    for name in parts['test']:
        df=data[name];xx=scale.transform(imp.transform(df[FEATURES]));scores=-model.decision_function(xx)
        pred=(scores>=threshold).astype(np.uint8);n=int(pred.sum());events=runs(pred)
        sum_rows+=len(df);sum_flags+=n
        results.append({'session':name,'regime':str(df['regime'].iloc[0]),'samples':len(df),
                        'flagged_samples':n,'flagged_fraction':float(n/len(df)),
                        'distinct_alarm_events_persist_3':events,
                        'events_per_1000_samples':float(1000*events/len(df)),
                        'events_per_hour_IF_1Hz':float(3600*events/len(df))})
    summary=pd.DataFrame(results).groupby('regime').agg(recordings=('session','count'),samples=('samples','sum'),
                 flagged_samples=('flagged_samples','sum'),alarm_events=('distinct_alarm_events_persist_3','sum')).reset_index()
    summary['flagged_fraction']=summary.flagged_samples/summary.samples
    summary['events_per_1000_samples']=1000*summary.alarm_events/summary.samples
    summary['events_per_hour_IF_1Hz']=3600*summary.alarm_events/summary.samples
    out=root/'reports';out.mkdir(exist_ok=True);(root/'artifacts/models').mkdir(parents=True,exist_ok=True)
    joblib.dump({'imputer':imp,'scaler':scale,'model':model,'features':FEATURES,'threshold':threshold,
                 'alert_persistence_samples':3,'provenance':'Toyota carOBD G1 corrected parser, recording-disjoint split, unlabeled'},root/'artifacts/models/toyota_monitor_G1_corrected.joblib')
    pd.DataFrame(results).to_csv(out/'toyota_session_results.csv',index=False)
    summary.to_csv(out/'toyota_regime_results.csv',index=False)
    report={'execution_status':'EXECUTED','release':'G1 corrected parser',
      'imputer_fit_partition':'train_only','scaler_fit_partition':'train_only','dataset':'Toyota carOBD (unlabeled, not confirmed failure-free)',
      'row_count':sum(map(len,data.values())),'recording_count':len(data),'features':FEATURES,
      'splits':parts,'threshold':threshold,'calibration':'95th percentile of independent validation score distribution',
      'test_samples':sum_rows,'test_flagged_samples':sum_flags,'test_flagged_fraction':float(sum_flags/sum_rows),
      'test_regimes':summary.to_dict(orient='records'),
      'same_exact_recording_splits_as_invalidated_release':True,
      'source_schema_exception_files':audit['files_with_schema_failures'],
      'source_physical_range_failure_files':audit['files_with_range_failures'],
      'incomplete_feature_rows_by_recording':missing_rows,
      'incomplete_feature_row_policy':'Median imputation from train recordings only, using SimpleImputer; no rows dropped',
      'rate_warning':'Events/hour computed only IF recordings are sampled uniformly at 1 Hz; actual elapsed-time timestamps not validated. Do NOT call them false alarms.',
      'interpretation':'Anomaly alarms on unlabeled telemetry, not physical fault detection or calibrated false positives.',
      'data_sha256':hashlib.file_digest(open(args.data_zip,'rb'),'sha256').hexdigest(),
      'runtime_seconds':round(time.monotonic()-started,2)}
    (out/'toyota_metrics.json').write_text(json.dumps(report,indent=2,allow_nan=False))
    print('TOYOTA_TRAINING_COMPLETE',json.dumps({'test_flagged_fraction':report['test_flagged_fraction'],'per_regime':report['test_regimes']}),flush=True)

if __name__=='__main__':main()
