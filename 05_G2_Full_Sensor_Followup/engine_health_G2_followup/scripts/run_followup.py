"""G2 follow-up: Reuse original all-10-sensor RF, refit existing ridge-residual
method with all other available sensor inputs, same G2b heldout splits and
nominal/pre-onset-only fixed 1/h event threshold. NO new architecture or DL.
Usage: python scripts/run_followup.py --data-zip /path/trainingdata.zip
"""
from __future__ import annotations
import argparse,csv,hashlib,json,sys,time,platform,os
from datetime import datetime,timezone
from pathlib import Path
import numpy as np, pandas as pd, joblib, sklearn, scipy
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.liu import FEATURES,RAW_COLUMNS,load_sessions,inventory
from src.g2b_protocol import build_folds,healthy_preonset,calibration_threshold,score_recording,aggregate,exact_poisson_ci
from src.expanded_residuals import ExpandedMAFPIMResidual
MODELS=['time_only','random_forest','maf_residual_all_sensors','pim_residual_all_sensors','maf_pim_combined_residual']

def sha256(file):
    h=hashlib.sha256()
    with open(file,'rb') as f:
        for buf in iter(lambda:f.read(2**20),b''):h.update(buf)
    return h.hexdigest()

def save(path,obj):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('w',encoding='utf8') as f:json.dump(obj,f,indent=2,allow_nan=False)

def label_family(fam):
    return {'pic':'PIC','pim':'PIM','waf':'WAF','iml':'IML','nominal':'Nominal'}.get(fam,str(fam).upper())

def row_summary(result):
    agg=result['test_aggregate'];return {
       'fold':result['fold'],'model':result['model'],'n_fault_recordings':agg['faults_tested'],
       'detected_anytime':agg['faults_detected'],'missed':agg['faults_missed'],
       'event_detection_rate':agg['event_detection_rate'],
       'median_delay_seconds_detected_only':agg['detection_delay_distribution_seconds']['median'],
       'all_verified_healthy_alarms_per_hour':agg['all_healthy_false_alarms_per_hour'],
       'all_verified_healthy_alarm_95pct_ci':agg['all_healthy_rate_95pct_poisson_ci'],
       'heldout_nominal_alarms_per_hour':agg['heldout_nominal_false_alarms_per_hour'],
       'heldout_nominal_alarm_95pct_ci':agg['heldout_nominal_rate_95pct_poisson_ci'],
       'calibration_alarm_per_hour':result['threshold']['calibration_rate_per_hour'],
       'calibration_threshold':result['threshold']['threshold']}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--data-zip',required=True);a=ap.parse_args()
    start=time.monotonic();info=inventory(a.data_zip);sessions=load_sessions(a.data_zip)
    folds=build_folds(info)
    report={'scope':'LiU-ICE G2/G2b follow-up only','status':'RUNNING','created_utc':datetime.now(timezone.utc).isoformat(),
      'raw_archive_sha256':sha256(a.data_zip),'raw_columns':RAW_COLUMNS,'sensor_columns':FEATURES,
      'time_only_input':'time minus first timestamp (no sensors)',
      'rf_original_training_input_columns':FEATURES,
      'if_original_training_input_columns':FEATURES,
      'existing_G2b_residual_target':'air_mass_flow',
      'existing_G2b_residual_predictors':['engine_speed','intake_manifold_pressure','throttle_position'],
      'extended_residual_type':'same Ridge(alpha=10), two separate targets (MAF/PIM), all remaining 9 signals as predictors; score=max of normalized component residuals for combined',
      'calibration_policy':'Same G2b: 10 consecutive abnormal samples (~0.45 seconds at 20Hz), 30-second refractory; 1 observed event/hour budget using only independent nominal and source-verified healthy pre-onset calibration recordings; no fault-postonset labels for threshold',
      'note':'Faults may remain unobservable in a statistical/operational sense even when affected sensor is in model input. All models exploratory.',
      'folds':[]}
    print('START',len(info),'recordings',len(FEATURES),'sensors','total_rows',sum(s.n for s in sessions.values()),flush=True)
    frows=[];rrows=[];overall=[]
    for f in folds:
        key=f['id'];print('FOLD',key,flush=True)
        mpath=ROOT/'artifacts/models'/f'{key}_G2b_models.joblib'
        base=joblib.load(mpath)
        assert base.rf.n_features_in_==len(FEATURES)==10
        train_healthy=[sessions[n] for n in f['train_nominal']]+[healthy_preonset(sessions[n]) for n in f['train_faults']]
        cal_healthy=[sessions[n] for n in f['calibration_nominal']]+[healthy_preonset(sessions[n]) for n in f['calibration_fault_preonsets']]
        for sess in cal_healthy:
            assert sess.onset is None and not np.any(sess.label)
        # Explicitly REUSE saved all-10-sensor RF. Only the EXISTING Ridge residual
        # method is refit with expanded predictors as requested by user.
        residual=ExpandedMAFPIMResidual().fit(train_healthy)
        rpath=ROOT/'artifacts/models'/f'{key}_MAF_PIM_expanded_residuals.joblib'
        joblib.dump(residual,rpath,compress=3)
        residual=joblib.load(rpath)
        assert all(t not in rec['predictors'] for rec in residual.describe().values() for t in [rec['target']])
        def score(sess,model):
            if model in ('time_only','random_forest'):return base.score(sess,model)
            return residual.score(sess,model)
        fm={'id':key,'protocol':f['protocol'],'train_nominal':f['train_nominal'],
            'train_faults':f['train_faults'],'calibration_nominal':f['calibration_nominal'],
            'calibration_fault_preonsets':f['calibration_fault_preonsets'],
            'test_nominal':f['test_nominal'],'test_faults':f['test_faults'],
            'rf_original_model_sha256':sha256(mpath),'expanded_residual_sha256':sha256(rpath),
            'residual_input_details':residual.describe(),'models':{}}
        for model in MODELS:
            thresh=calibration_threshold([(s,score(s,model)) for s in cal_healthy])
            rows=[]
            for n in f['test_nominal']+f['test_faults']:
                s=sessions[n];r=score_recording(s,score(s,model),thresh['threshold'])
                rows.append(r)
                rrows.append({'fold':key,'model':model,'recording':n,'cycle':r['cycle'],
                              'family':label_family(r['fault_family']),'magnitude':r['severity'],
                              'onset_seconds':r['onset_seconds'],'detected_postonset':r['post_onset_detection'],
                              'delay_seconds':r['detection_delay_seconds'],'false_alarms_preonset_or_nominal':r['false_alarms'],
                              'healthy_hours':r['healthy_hours'],'false_alarms_per_hour':r['false_alarms_per_hour'],
                              'straddling_excluded':r['straddling_alarm_excluded']})
            aggregate_metrics=aggregate(rows)
            detail={'fold':key,'model':model,'threshold':thresh,'test_aggregate':aggregate_metrics,
                 'by_fault_family':{fam:[r for r in rows if r['fault_family']==fam] for fam in ('pic','pim','waf','iml')}}
            fm['models'][model]=detail
            overall.append(row_summary(detail))
            for fam in ('pic','pim','waf','iml'):
                xs=[r for r in rows if r['fault_family']==fam]
                if not xs:continue
                detected=[r for r in xs if r['post_onset_detection']]
                delays=[r['detection_delay_seconds'] for r in detected]
                frows.append({'fold':key,'model':model,'family':label_family(fam),
                      'n_fault_recordings':len(xs),'detected':len(detected),'missed':len(xs)-len(detected),
                      'detection_rate':len(detected)/len(xs),'median_delay_seconds_detected_only':float(np.median(delays)) if delays else None,
                      'all_delays_detected_seconds':json.dumps(delays),
                      'event_is_after_source_onset':True})
            print('  MODEL',model,'detect',aggregate_metrics['faults_detected'],'/',aggregate_metrics['faults_tested'],
                'heldout_healthy_rate',round(aggregate_metrics['all_healthy_false_alarms_per_hour'],3),
                'calibration',thresh['calibration_events'],'events',flush=True)
        report['folds'].append(fm)
        save(ROOT/'reports/expanded_full_sensor_metrics.json',report)
    # Write outputs
    for fname,records in [('per_recording.csv',rrows),('fault_family_detection.csv',frows),('fold_model_summary.csv',overall)]:
        with (ROOT/'reports'/fname).open('w',newline='',encoding='utf8') as w:
            wr=csv.DictWriter(w,fieldnames=list(records[0].keys()));wr.writeheader();wr.writerows(records)
    report['execution_runtime_seconds']=round(time.monotonic()-start,3)
    report['completed_utc']=datetime.now(timezone.utc).isoformat()
    report['status']='EXECUTED'
    report['versions']={'python':platform.python_version(),'scikit_learn':sklearn.__version__,'numpy':np.__version__,'pandas':pd.__version__,'scipy':scipy.__version__}
    save(ROOT/'reports/expanded_full_sensor_metrics.json',report)
    print('COMPLETE',report['execution_runtime_seconds'],'seconds',flush=True)

if __name__=='__main__':main()
