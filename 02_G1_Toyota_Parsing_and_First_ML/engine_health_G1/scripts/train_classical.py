"""Execute reproducible real LiU-ICE baselines with held-out recordings.

Metrics from full held-out recordings, not reused historical outputs.
Version 0.1; no inference/deployment validity asserted.
"""
from __future__ import annotations
import argparse,hashlib,json,os,platform,sys,time
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import scipy,sklearn
from sklearn.ensemble import IsolationForest,RandomForestClassifier
from sklearn.preprocessing import StandardScaler
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from src.liu import FEATURES,inventory,make_split,load_sessions
from src.evaluation import metrics,event_metrics

SEED=20261120
RNG=np.random.default_rng(SEED)


def join_sessions(sessions, names):
    return (np.concatenate([sessions[n].x for n in names]),
            np.concatenate([sessions[n].label for n in names]),
            np.concatenate([sessions[n].time for n in names]))


def stratified_training_sample(sessions,names, max_per_label_per_session=1500):
    """Sample training records only, at most 1500/class/session, without crossing recordings."""
    xs=[];ys=[];counts={}
    for name in names:
        s=sessions[name]
        for cls in [0,1]:
            indices=np.flatnonzero(s.label==cls)
            if len(indices)==0: continue
            # Choice without replacement, deterministic RNG, sort to avoid hidden leakage.
            ids=np.sort(RNG.choice(indices,size=min(max_per_label_per_session,len(indices)),replace=False))
            xs.append(s.x[ids]);ys.append(s.label[ids]);counts[name+':'+str(cls)]=len(ids)
    return np.vstack(xs),np.concatenate(ys),counts


def best_threshold(val_labels,val_score, name):
    """Select validation threshold to maximize balanced accuracy; never inspect test labels."""
    candidates=np.unique(np.quantile(val_score,np.linspace(0.01,0.99,99)))
    candidates=np.r_[-np.inf,candidates,np.inf]
    from sklearn.metrics import balanced_accuracy_score
    scores=[balanced_accuracy_score(val_labels,(val_score>=q).astype('uint8')) for q in candidates]
    k=int(np.argmax(scores))
    return float(candidates[k]),float(scores[k])


def all_predictions(scores,threshold):
    return np.asarray(scores>=threshold,dtype=np.uint8)


def main():
    p=argparse.ArgumentParser();p.add_argument('--data-zip',required=True);p.add_argument('--max-samples-per-class-session',type=int,default=1500)
    args=p.parse_args()
    started=time.monotonic()
    (root/'reports').mkdir(exist_ok=True);(root/'artifacts/models').mkdir(parents=True,exist_ok=True)
    info=inventory(args.data_zip); split=make_split(info)
    (root/'reports/split_manifest.json').write_text(json.dumps(split,indent=2))
    print('DATA_READ_START',flush=True)
    sessions=load_sessions(args.data_zip)
    for partition in ['train','valid','test']:
        names=split['splits'][partition]
        print('SPLIT',partition,'recordings',len(names),'samples',sum(sessions[n].n for n in names),'fault prevalence',round(sum(int(sessions[n].label.sum()) for n in names)/sum(sessions[n].n for n in names),5),flush=True)
    # Training-only scaler, fit on all train normal intervals and the one nominal recording
    normal_train=np.vstack([sessions[n].x[sessions[n].label==0] for n in split['splits']['train']])
    scaler=StandardScaler().fit(normal_train)
    joblib.dump(scaler,root/'artifacts/models/liu_scaler.joblib')
    X_tr,y_tr,counts=stratified_training_sample(sessions,split['splits']['train'],args.max_samples_per_class_session)
    X_tr=scaler.transform(X_tr)
    print('SUPERVISED_TRAIN_SAMPLES',len(y_tr),dict(zip(*np.unique(y_tr,return_counts=True))),flush=True)
    X_val,y_val,t_val=join_sessions(sessions,split['splits']['valid'])
    X_val=scaler.transform(X_val)
    X_test,y_test,t_test=join_sessions(sessions,split['splits']['test'])
    X_test=scaler.transform(X_test)
    print('DATA_READ_COMPLETE',round(time.monotonic()-started,2),'sec',flush=True)
    # Fit IF on deterministic subsample of actual nominal train recording only
    raw_nom=sessions['wltp_NF'].x
    ids=RNG.choice(len(raw_nom),size=min(30000,len(raw_nom)),replace=False)
    iforest=IsolationForest(n_estimators=100,max_samples=1024,contamination='auto',n_jobs=2,random_state=SEED)
    print('FIT_IFOREST_START',flush=True)
    iforest.fit(scaler.transform(raw_nom[ids]))
    joblib.dump(iforest,root/'artifacts/models/liu_iforest.joblib')
    print('FIT_IFOREST_DONE',round(time.monotonic()-started,2),'sec',flush=True)
    # Supervised RF; class weights reflect sampled labels, not test prevalence
    rf=RandomForestClassifier(n_estimators=100,max_depth=10,min_samples_leaf=20,
                              class_weight='balanced_subsample',n_jobs=2,random_state=SEED)
    print('FIT_RF_START',flush=True)
    rf.fit(X_tr,y_tr)
    joblib.dump(rf,root/'artifacts/models/liu_rf.joblib')
    print('FIT_RF_DONE',round(time.monotonic()-started,2),'sec',flush=True)
    # Pre-spec'd untrained trivial controls and time-only control.
    # Fault-onset times in this benchmark cluster near 120s, so time predictor is an important shortcut test.
    experiments={}
    experiments['always_normal']={'test':np.zeros(len(y_test),dtype=np.uint8),'validation':np.zeros(len(y_val),dtype=np.uint8),'threshold':None}
    experiments['always_fault']={'test':np.ones(len(y_test),dtype=np.uint8),'validation':np.ones(len(y_val),dtype=np.uint8),'threshold':None}
    # Fit only validation time threshold, with 25-second step; purposely non-sensitive to measured engine sensors.
    from sklearn.metrics import balanced_accuracy_score
    thresholds=np.arange(30,301,5)
    val_acc=[balanced_accuracy_score(y_val,(t_val>=thr).astype('uint8')) for thr in thresholds]
    best_t=int(thresholds[int(np.argmax(val_acc))])
    experiments['time_only']={'test':(t_test>=best_t).astype(np.uint8),'validation':(t_val>=best_t).astype(np.uint8),'threshold_seconds':best_t,'validation_balanced_accuracy':float(max(val_acc))}
    print('SCORE_IFOREST_START',flush=True)
    if_val=-iforest.decision_function(X_val);if_test=-iforest.decision_function(X_test)
    if_thr,if_val_ba=best_threshold(y_val,if_val,'iforest')
    experiments['isolation_forest']={'test':all_predictions(if_test,if_thr),'validation':all_predictions(if_val,if_thr),'threshold':if_thr,'validation_balanced_accuracy':if_val_ba,'test_score':if_test}
    print('SCORE_RF_START',flush=True)
    rf_val=rf.predict_proba(X_val)[:,1];rf_test=rf.predict_proba(X_test)[:,1]
    rf_thr,rf_val_ba=best_threshold(y_val,rf_val,'rf')
    experiments['random_forest']={'test':all_predictions(rf_test,rf_thr),'validation':all_predictions(rf_val,rf_thr),'threshold':rf_thr,'validation_balanced_accuracy':rf_val_ba,'test_score':rf_test}
    print('EVALUATE_START',flush=True)
    outputs={}
    events={}
    row_preds=[]
    for model,d in experiments.items():
        scores=d.get('test_score')
        outputs[model]={'test':metrics(y_test,d['test'],scores), 'validation':metrics(y_val,d['validation']),
                        'threshold':d.get('threshold',d.get('threshold_seconds')),
                        'validation_balanced_accuracy':d.get('validation_balanced_accuracy')}
        events[model]=[]
        ix=0
        for sess_name in split['splits']['test']:
            session=sessions[sess_name]
            predicted=d['test'][ix:ix+session.n]
            event=event_metrics(session,predicted,minimum_samples=10)
            events[model].append(event)
            row_preds.append(pd.DataFrame({'session':sess_name,'model':model,'t':session.time,
                                           'truth':session.label,'pred':predicted}))
            ix+=session.n
        if ix!=len(y_test): raise AssertionError('Prediction alignment issue')
        print('METRIC',model,'macroF1',round(outputs[model]['test']['macro_f1'],4),'bal_acc',round(outputs[model]['test']['balanced_accuracy'],4),
              'faultF1',round(outputs[model]['test']['fault_f1'],4),'normal_recall',round(outputs[model]['test']['normal_recall'],4),flush=True)
    report={'experiment':'liu_ice_classical_v1','execution_status':'EXECUTED','date_utc':datetime.now(timezone.utc).isoformat(),
            'data_archive_sha256':hashlib.file_digest(open(args.data_zip,'rb'),'sha256').hexdigest(),
            'split_policy':'predefined disjoint recording IDs; nominal WLTP train+valid, FTP75city2 nominal test; no test tuning',
            'features':FEATURES,'features_units':'raw dataset numeric units; see original source documentation, no unit harmonization applied',
            'seed':SEED,'scaler_fit':'all training-partition label-0 rows only',
            'rf_train_sample_counts':counts,'validation_threshold_selection':'max validation balanced accuracy',
            'alarm_persistence_samples':10,'experimental_weaknesses':['Only three full nominal runs; test nominal is unseen FTP75 driving cycle.',
             'Recorded fault classes may share scripted driving profiles across train/test.',
             'Only two IML sessions; one train and one test, no IML validation.',
             'Point-based ML models lack temporal context.',
             'Sample-level pooled F1 may favor class prevalence; report macro-F1, balanced accuracy, events.',
             'No demonstrated transfer to road cars.'],
            'versions':{'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__, 'sklearn':sklearn.__version__},
            'models':outputs,'test_events':events,'runtime_seconds':round(time.monotonic()-started,3)}
    (root/'reports/liu_classical_metrics.json').write_text(json.dumps(report,indent=2,allow_nan=False))
    pd.concat(row_preds,ignore_index=True).to_csv(root/'reports/liu_test_predictions.csv.gz',index=False,compression='gzip')
    # check inference serialization
    for f in ['liu_iforest.joblib','liu_rf.joblib','liu_scaler.joblib']:
        loaded=joblib.load(root/'artifacts/models'/f)
        assert loaded is not None
    print('EXECUTION_COMPLETED',round(time.monotonic()-started,2),'sec',flush=True)
if __name__=='__main__': main()
