"""Execute G2 only. Usage: python scripts/run_g2.py --data-zip /path/trainingdata.zip

No editing of previous repository; no Toyota/VED files; no DL training.
"""
from __future__ import annotations
import argparse,csv,hashlib,json,platform,sys,time
from collections import defaultdict
from datetime import datetime,timezone
from pathlib import Path
import joblib,numpy as np,sklearn,scipy,pandas
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.liu import inventory,load_sessions,FEATURES
from src.protocol import make_rotations,calibrate_threshold,record_metrics,exact_poisson_rate_ci,BUDGET_PER_HOUR,PERSISTENCE,REFRACTORY_SECONDS
from src.models import Models
MODEL_NAMES=['time_only','isolation_forest','random_forest','maf_rpm_map_residual']

def jsonsave(path,data):
    Path(path).write_text(json.dumps(data,indent=2,allow_nan=False),encoding='utf-8')

def overall(rows):
    faulty=[x for x in rows if x['fault_onset_s'] is not None]
    healthy=[x for x in rows if x['fault_onset_s'] is None]
    alarms=sum(x['false_events'] for x in rows)
    hours=sum(x['false_hours'] for x in rows)
    healthy_alarms=sum(x['false_events'] for x in healthy)
    healthy_hours=sum(x['false_hours'] for x in healthy)
    delays=[x['first_post_onset_delay_s'] for x in faulty if x['first_post_onset_delay_s'] is not None]
    detections=sum(x['detected_within_60s'] for x in faulty)
    prompt_delays=[x['first_post_onset_delay_s'] for x in faulty if x['detected_within_60s']]
    return {'fault_recordings':len(faulty),'detected_within_60s_count':int(detections),
        'detection_rate_within_60s':float(detections/len(faulty)) if faulty else None,
        'first_post_onset_delay_seconds_median_detected_only':float(np.median(delays)) if delays else None,
        'detected_within_60s_median_delay_seconds':float(np.median(prompt_delays)) if prompt_delays else None,
        'missed_ever_count':sum(not x['detected_ever_after_onset'] for x in faulty),
        'false_alarms_on_all_verified_healthy_intervals':alarms,
        'all_verified_healthy_hours':hours,
        'false_alarms_per_hour_all_healthy_intervals':alarms/hours if hours else None,
        'all_healthy_intervals_rate_95pct_poisson_CI_per_hour':exact_poisson_rate_ci(alarms,hours),
        'heldout_nominal_false_alarms':healthy_alarms,'heldout_nominal_hours':healthy_hours,
        'heldout_nominal_false_alarms_per_hour':healthy_alarms/healthy_hours if healthy_hours else None,
        'heldout_nominal_rate_95pct_poisson_CI_per_hour':exact_poisson_rate_ci(healthy_alarms,healthy_hours),
        'delay_censoring_notice':'Delay median excludes undetected events; always read with event detection fraction'}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--data-zip',required=True);args=ap.parse_args()
    t0=time.monotonic();info=inventory(args.data_zip)
    sessions=load_sessions(args.data_zip)
    folds=make_rotations(info)
    target={'metadata_version':'G2_v1_predeclared','archive_sha256':hashlib.file_digest(open(args.data_zip,'rb'),'sha256').hexdigest(),
        'timestamp_utc':datetime.now(timezone.utc).isoformat(),
        'split_policy':'LONO: 1 train nominal, 1 independent threshold-calibration nominal, 1 heldout nominal. Fault severity 085/090/095 -> train, 105 -> held out from fitting and threshold selection (descriptive only), 110/115 -> test, IML 4mm train / 6mm test. Explicit WLTP->FTP75 cycle-heldout run.',
        'folds':folds}
    jsonsave(ROOT/'reports/G2_exact_recording_splits.json',target)
    print('INVENTORY_VERIFIED',len(info),'ONSET_MATCHED',sum(m['onset_seconds'] is not None for m in info),flush=True)
    print('FOLDS',len(folds),flush=True)
    result={'experiment':'G2_LIU_ICE_nominal_only_alarm_calibration','execution_status':'RUNNING',
            'started_utc':datetime.now(timezone.utc).isoformat(),
            'raw_archive_sha256':target['archive_sha256'],
            'model_names':MODEL_NAMES,
            'alarm_policy':{'budget_alarms_per_hour':BUDGET_PER_HOUR,'persistence_samples':PERSISTENCE,
                            'refractory_seconds':REFRACTORY_SECONDS,'detect_window_seconds':60,
                            'score_comparator':'strictly greater than threshold','threshold_source':'ONE NOMINAL CALIBRATION RECORDING PER FOLD; NO FAULT LABELS'},
            'feature_names':FEATURES,'lono_folds':[],
            'notes':['Fault onset times are ground truth from original text metadata; only alarms STARTING AFTER onset count as detection.',
                     'No threshold tuning with labelled fault data; no CNN or GRU retraining.',
                     'Single nominal calibration recording duration <=0.51 hour: a nominal-only 1/h budget requires ZERO measured events, gives very poor statistical resolution.',
                     'RF is supervised using only predefined train-fault files and train nominal; test fault severity is withheld.',
                     'Physics residual is a linear MAF~RPM+MAP+RPM*MAP proxy, NOT a validated first-principles engine model.',
                     'Fault recordings of same scripted cycle may be correlated. Rotations share fault files; not four independent replications.']}
    csvrows=[]
    for i,p in enumerate(folds):
        print('FOLD_START',p['id'],'train',len(p['train_recordings']),'test',len(p['test_recordings']),flush=True)
        models=Models().fit(sessions[p['train_nominal']],[sessions[n] for n in p['train_faults']])
        # Versioned G2 models; DO NOT overwrite historical G1/ML checkpoints.
        modelpath=ROOT/f'artifacts/models/{p["id"]}_G2_models.joblib'
        joblib.dump(models,modelpath,compress=3)
        reloaded=joblib.load(modelpath)
        assert len(reloaded.score(sessions[p['calibration_nominal']],'random_forest'))==sessions[p['calibration_nominal']].n
        fold={'fold_id':p['id'],'protocol':p['protocol'],'train_nominal':p['train_nominal'],
              'calibration_nominal':p['calibration_nominal'],'heldout_nominal':p['test_nominal'],
              'train_faults':p['train_faults'],'validation_faults_untouched':p['validation_faults_NOT_USED_FOR_THRESHOLD'],
              'test_faults':p['test_faults'],'model_artifact':str(modelpath.relative_to(ROOT)), 'models':{}}
        for model in MODEL_NAMES:
            calibr=sessions[p['calibration_nominal']]
            cscore=reloaded.score(calibr,model)
            threshold=calibrate_threshold(calibr,cscore)
            rows=[]
            for name in p['test_recordings']:
                s=sessions[name]
                score=reloaded.score(s,model)
                out=record_metrics(s,score,threshold['threshold'])
                rows.append(out)
                csvrows.append({'fold':p['id'],'protocol':p['protocol'],'model':model,
                                **{k:v for k,v in out.items() if k not in ('all_alarm_times_s','post_onset_event_times_s',
                                                                           'false_alarm_95pct_poisson_CI_per_hour')}})
            fold['models'][model]={'threshold':threshold,'aggregate':overall(rows),'per_recording':rows}
            agg=fold['models'][model]['aggregate']
            print('RESULT',p['id'],model,'detect60',f'{agg["detected_within_60s_count"]}/{agg["fault_recordings"]}',
                  'nominal_test_alarms_per_h',round(agg['heldout_nominal_false_alarms_per_hour'],3),
                  'all_healthy_alarms_per_h',round(agg['false_alarms_per_hour_all_healthy_intervals'],3),flush=True)
        # Validation fault severities are held out and evaluated only as a diagnostic probe.
        # They NEVER influence threshold or hyperparameter decisions.
        fold['validation_fault_magnitude_105_exploratory']={}
        for model in MODEL_NAMES:
            thresh=fold['models'][model]['threshold']['threshold']
            probe=[record_metrics(sessions[n],reloaded.score(sessions[n],model),thresh)
                   for n in p['validation_faults_NOT_USED_FOR_THRESHOLD']]
            fold['validation_fault_magnitude_105_exploratory'][model]={'aggregate':overall(probe),'per_recording':probe}
        result['lono_folds'].append(fold)
        # Crash-safe checkpoint of finished folds.
        jsonsave(ROOT/'reports/G2_executed_metrics.json',result)
    # Pooled unique held-out nominal: only the three LONO runs; exclude duplicate cycle-heldout.
    results=[]
    for model in MODEL_NAMES:
        folds_lono=result['lono_folds'][:3]
        heldout=[f['models'][model]['aggregate'] for f in folds_lono]
        total_n=sum(a['heldout_nominal_false_alarms'] for a in heldout)
        total_h=sum(a['heldout_nominal_hours'] for a in heldout)
        detections=[a['detection_rate_within_60s'] for a in heldout]
        results.append({'model':model,'lono_nominal_event_count':total_n,'lono_nominal_hours':total_h,
           'lono_heldout_nominal_alarms_per_hour':total_n/total_h,
           'lono_heldout_nominal_alarms_per_hour_95pct_poisson_CI':exact_poisson_rate_ci(total_n,total_h),
           'lono_nominal_fold_rates_per_hour':[a['heldout_nominal_false_alarms_per_hour'] for a in heldout],
           'lono_detection_rate_60s_per_fold':detections,
           'lono_mean_detection_rate_60s_exploratory':float(np.mean(detections)),
           'cross_cycle_detection_rate_60s':result['lono_folds'][-1]['models'][model]['aggregate']['detection_rate_within_60s'],
           'cross_cycle_nominal_alarm_rate_per_hour':result['lono_folds'][-1]['models'][model]['aggregate']['heldout_nominal_false_alarms_per_hour']})
    result['lono_aggregate_model_comparison']=results
    result['execution_status']='EXECUTED'
    result['runtime_seconds']=round(time.monotonic()-t0,3)
    result['versions']={'python':platform.python_version(),'numpy':np.__version__,'sklearn':sklearn.__version__,
                        'scipy':scipy.__version__,'pandas':pandas.__version__}
    jsonsave(ROOT/'reports/G2_executed_metrics.json',result)
    with open(ROOT/'reports/G2_per_recording_metrics.csv','w',newline='',encoding='utf-8') as fh:
        w=csv.DictWriter(fh,fieldnames=list(csvrows[0]));w.writeheader();w.writerows(csvrows)
    with open(ROOT/'reports/G2_model_comparison.csv','w',newline='',encoding='utf-8') as fh:
        w=csv.DictWriter(fh,fieldnames=list(results[0]));w.writeheader()
        for rec in results:w.writerow({k:json.dumps(v) if isinstance(v,list) else v for k,v in rec.items()})
    print('G2_COMPLETE',round(time.monotonic()-t0,2),'s',flush=True)

if __name__=='__main__':main()
