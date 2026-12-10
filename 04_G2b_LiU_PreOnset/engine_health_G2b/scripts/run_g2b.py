"""Execute G2b ONLY. python -u scripts/run_g2b.py --data-zip /absolute/trainingdata.zip

Uses existing original LiU-ICE source ZIP, never touches Toyota/VED or G1/G2.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, platform, sys, time
from pathlib import Path
from datetime import datetime, timezone
from collections import defaultdict
import joblib,numpy as np,pandas as pd,scipy,sklearn
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.liu import inventory,load_sessions
from src.g2b_protocol import (build_folds,healthy_preonset,MODEL_NAMES,calibration_threshold,
    score_recording,aggregate,exact_poisson_ci)
from src.g2b_models import G2bModels,distribution

def save_json(path,obj):
    Path(path).write_text(json.dumps(obj,indent=2,allow_nan=False),encoding='utf-8')

def sha256(file):
    h=hashlib.sha256()
    with open(file,'rb') as fh:
        for b in iter(lambda:fh.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def family_groups(rows):
    groups=defaultdict(list)
    for r in rows:
        if r['onset_seconds'] is not None:
            groups[f"{r['cycle']}|{r['fault_family']}|{r['severity']}"].append(r)
    return {key:aggregate(group) for key,group in sorted(groups.items())}

def subgroup(rows,key):
    groups=defaultdict(list)
    for r in rows:
        if r['onset_seconds'] is not None:groups[str(r[key])].append(r)
    return {name:aggregate(rs) for name,rs in sorted(groups.items())}

def make_residual_plot(fold_id,pre_distribution_groups,figpath):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(9,5.2))
    # Quantile-clipped density to make tails visually readable; full numerical quantiles in CSV/JSON.
    concat=np.concatenate([a for a in pre_distribution_groups.values() if len(a)])
    bound=np.percentile(np.abs(concat),99.5)
    for label,arr in pre_distribution_groups.items():
        if len(arr):
            hist,bins=np.histogram(np.clip(arr,-bound,bound),bins=65,range=(-bound,bound),density=True)
            ax.stairs(hist,bins,label=label)
    ax.set_xlabel('Signed MAF residual (original MAF numerical units)')
    ax.set_ylabel('Density')
    ax.set_title(f'{fold_id} — nominal-fitted MAF residual, diagnosis only')
    ax.legend(fontsize=8)
    fig.tight_layout();fig.savefig(figpath,dpi=135);plt.close(fig)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--data-zip',required=True)
    args=parser.parse_args()
    t0=time.monotonic()
    info=inventory(args.data_zip)
    sessions=load_sessions(args.data_zip)
    folds=build_folds(info)
    archive_sha=sha256(args.data_zip)
    print('G2B_RAW_SHA256',archive_sha,flush=True)
    print('G2B_ONSETS',len(info),sum(m['onset_seconds'] is not None for m in info),'SAMPLES',sum(s.n for s in sessions.values()),flush=True)
    save_json(ROOT/'reports/G2b_exact_recording_splits.json',{
        'source_archive_sha256':archive_sha,'fault_onset_sources':['trainingdata/wltp_fault_time.txt','trainingdata/ftp75city2_fault_time.txt'],
        'recording_disjoint_rule':'Each source recording is exclusively train, calibration or test within each fold. Train pre-onset and post-onset are SAME training file; calibration pre-onset never used in fitting; test untouched.',
        'folds':folds})
    result={'experiment':'G2b_LIU_preonset_healthy_grouped_alarm_eval','execution_status':'RUNNING',
      'started_utc':datetime.now(timezone.utc).isoformat(), 'archive_sha256':archive_sha,
      'feature_spec':'All 10 LiU-ICE sensors for Isolation Forest / Random Forest; physically motivated MAF residual uses RPM/MAP/throttle and interactions.',
      'alarm_policy':{'calibration_source':'Independent nominal recording AND pre-onset of separate calibration-only fault recordings, no post-onset or test data',
                      'target_events_per_hour':1.0,'persistence_samples':10,'nominal_sampling_nominal_hz':20,
                      'refractory_seconds':30.0,'false_alarm_budget_is_observed_calibration_target_not_population_guarantee':True,
                      'alarm_qualifies_as_fault_detection':'Alarm run starts ON OR AFTER source-supported onset and its trigger occurs afterward. Pre-onset/straddling runs are excluded.'},
      'models':MODEL_NAMES,'folds':[],
      'limitations':['Only three whole nominal LiU recordings; repeats across folds are correlated.',
                     'Poisson CIs assume independent event arrivals and may understate dependent/correlated alerts.',
                     'A calibration budget <=1/h does not certify actual operational rate <=1/h.',
                     'Unseen fault severity and cycle experiments cannot prove real-car generalization.',
                     'MAF residual is a healthy-fitted empirical airpath proxy, not a calibrated first-principles physics engine model.']}
    all_records=[];residual_records=[]
    for f in folds:
        train_healthy=[sessions[n] for n in f['train_nominal']]+[healthy_preonset(sessions[n]) for n in f['train_faults']]
        cal_healthy=[sessions[n] for n in f['calibration_nominal']]+[healthy_preonset(sessions[n]) for n in f['calibration_fault_preonsets']]
        print('FOLD_START',f['id'],'train_healthy_sources',len(train_healthy),'cal_healthy_sources',len(cal_healthy),'fault_test',len(f['test_faults']),flush=True)
        models=G2bModels().fit(train_healthy,[sessions[n] for n in f['train_faults']])
        p=ROOT/'artifacts/models'/f'{f["id"]}_G2b_models.joblib'
        joblib.dump(models,p,compress=3)
        models=joblib.load(p)
        assert all(s.onset is None and np.all(s.label==0) for s in cal_healthy)
        tr_res=np.concatenate([models.signed_residual(s) for s in train_healthy])
        ca_res=np.concatenate([models.signed_residual(s) for s in cal_healthy])
        t_names=f['test_nominal']+f['test_faults']
        t_healthy=[sessions[n] for n in f['test_nominal']]+[healthy_preonset(sessions[n]) for n in f['test_faults']]
        te_res=np.concatenate([models.signed_residual(s) for s in t_healthy])
        post_res=np.concatenate([models.signed_residual(s)[s.time>=s.onset] for n in f['test_faults'] for s in [sessions[n]]])
        residual_groups={'train_healthy':tr_res,'calibration_healthy':ca_res,'test_healthy':te_res,'test_post_fault':post_res}
        dists={k:distribution(v) for k,v in residual_groups.items()}
        for name,d in dists.items():residual_records.append({'fold':f['id'],'subset':name,**d})
        if f==folds[0]:
            # cap plotted subset while preserving reproducible fixed selection.
            rng=np.random.default_rng(20261120)
            arr={name:v[np.sort(rng.choice(len(v),min(len(v),16000),replace=False))] for name,v in residual_groups.items()}
            make_residual_plot(f['id'],arr,ROOT/'reports/G2b_MAF_residual_distribution.png')
        fold={'fold':f['id'],'protocol':f['protocol'],'train_nominal':f['train_nominal'],
              'calibration_nominal':f['calibration_nominal'],'test_nominal':f['test_nominal'],
              'model_artifact':str(p.relative_to(ROOT)),
              'train_healthy_sources':[s.name for s in train_healthy],
              'calibration_healthy_sources':[s.name for s in cal_healthy],
              'test_sources':t_names, 'maf_residual_signed_distribution':dists,'models':{}}
        for model in MODEL_NAMES:
            cscore=[models.score(s,model) for s in cal_healthy]
            cal=calibration_threshold(list(zip(cal_healthy,cscore)))
            test_rows=[score_recording(sessions[n],models.score(sessions[n],model),cal['threshold']) for n in t_names]
            for row in test_rows:
                all_records.append({'fold':f['id'],'protocol':f['protocol'],'model':model,
                                   'recording':row['recording'],'cycle':row['cycle'],'family':row['fault_family'],
                                   'magnitude':row['severity'],'onset_seconds':row['onset_seconds'],
                                   'detected':row['post_onset_detection'],'delay_seconds':row['detection_delay_seconds'],
                                   'false_events':row['false_alarms'],'healthy_hours':row['healthy_hours'],
                                   'false_alarms_per_hour':row['false_alarms_per_hour'],
                                   'post_onset_observation_seconds':row['post_onset_observation_seconds'],
                                   'straddling_excluded':row['straddling_alarm_excluded']})
            summ=aggregate(test_rows)
            family=subgroup(test_rows,'fault_family')
            mag=subgroup(test_rows,'severity')
            cycles=subgroup(test_rows,'cycle')
            fold['models'][model]={'threshold':cal,'test_aggregate':summ,'fault_family_distribution':family,
                                   'fault_magnitude_distribution':mag,'cycle_distribution':cycles,
                                   'per_recording':test_rows}
            print('FOLD_RESULT',f['id'],model,'detected',summ['faults_detected'],'/',summ['faults_tested'],
                  'all_healthy_rate',round(summ['all_healthy_false_alarms_per_hour'],3),
                  'CI',list(round(v,3) for v in summ['all_healthy_rate_95pct_poisson_ci']),
                  'median_delay',summ['detection_delay_distribution_seconds']['median'],
                  'cal_hours',round(cal['calibration_hours'],3),'cal_events',cal['calibration_events'],flush=True)
        result['folds'].append(fold)
        save_json(ROOT/'reports/G2b_executed_metrics.json',result)
    # Repeated fault test recordings across LONO; report rotations separately, never pseudo-independent pooled intervals.
    comparison=[]
    for model in MODEL_NAMES:
        L=[fo['models'][model]['test_aggregate'] for fo in result['folds'][:3]]
        ct=sum(x['heldout_nominal_false_events'] for x in L)
        hr=sum(x['heldout_nominal_hours'] for x in L)
        comparison.append({'model':model,
            'lono_nominal_unique_recordings_tested':3,'lono_nominal_total_hours':hr,
            'lono_nominal_alarm_events':ct,'lono_nominal_alarm_rate_per_hour':ct/hr,
            'lono_nominal_rate_95pct_poisson_ci':exact_poisson_ci(ct,hr),
            'lono_fold_event_detection_rates':[x['event_detection_rate'] for x in L],
            'lono_fold_all_healthy_alarm_rates':[x['all_healthy_false_alarms_per_hour'] for x in L],
            'lono_fold_all_healthy_alarm_95pct_ci':[x['all_healthy_rate_95pct_poisson_ci'] for x in L],
            'cycle_holdout_detection_rate':result['folds'][3]['models'][model]['test_aggregate']['event_detection_rate'],
            'cycle_holdout_all_healthy_alarm_rate':result['folds'][3]['models'][model]['test_aggregate']['all_healthy_false_alarms_per_hour']})
    result['model_comparison']=comparison
    result['executed_utc']=datetime.now(timezone.utc).isoformat()
    result['runtime_seconds']=round(time.monotonic()-t0,3)
    result['execution_status']='EXECUTED'
    result['versions']={'python':platform.python_version(),'numpy':np.__version__,
                        'pandas':pd.__version__,'scipy':scipy.__version__,'sklearn':sklearn.__version__}
    save_json(ROOT/'reports/G2b_executed_metrics.json',result)
    with open(ROOT/'reports/G2b_per_recording.csv','w',newline='',encoding='utf-8') as fd:
        w=csv.DictWriter(fd,fieldnames=all_records[0].keys());w.writeheader();w.writerows(all_records)
    with open(ROOT/'reports/G2b_residual_distribution_summary.csv','w',newline='',encoding='utf-8') as fd:
        w=csv.DictWriter(fd,fieldnames=residual_records[0].keys());w.writeheader();w.writerows(residual_records)
    with open(ROOT/'reports/G2b_model_comparison.csv','w',newline='',encoding='utf-8') as fd:
        cols=['model','lono_nominal_alarm_events','lono_nominal_total_hours','lono_nominal_alarm_rate_per_hour',
              'lono_nominal_rate_95pct_poisson_ci','lono_fold_event_detection_rates',
              'lono_fold_all_healthy_alarm_rates','cycle_holdout_detection_rate','cycle_holdout_all_healthy_alarm_rate']
        w=csv.DictWriter(fd,fieldnames=cols,extrasaction='ignore');w.writeheader();w.writerows(comparison)
    print('G2B_EXECUTED',result['runtime_seconds'],'seconds',flush=True)

if __name__=='__main__':main()
