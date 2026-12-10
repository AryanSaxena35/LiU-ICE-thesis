"""Independently reload original raw recordings and persisted models to reproduce G2b events.

This is a second post-run execution, not a claim of statistical generalization.
"""
import argparse,json,sys,math,time,hashlib
from pathlib import Path
import joblib,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.liu import inventory,load_sessions
from src.g2b_protocol import healthy_preonset,score_recording,calibration_threshold,aggregate

def near(a,b):
    return a==b if a is None or b is None else math.isclose(a,b,rel_tol=1e-8,abs_tol=1e-7)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--data-zip',required=True);args=ap.parse_args()
    p=json.loads((ROOT/'reports/G2b_executed_metrics.json').read_text())
    split=json.loads((ROOT/'reports/G2b_exact_recording_splits.json').read_text())
    assert p['execution_status']=='EXECUTED'
    with open(args.data_zip,'rb') as file:assert hashlib.file_digest(file,'sha256').hexdigest()==p['archive_sha256']
    sessions=load_sessions(args.data_zip)
    assert len(sessions)==41
    model_reloads=0;event_rows_checked=0;threshold_calibrations_recomputed=0
    for item in p['folds']:
        f=next(f for f in split['folds'] if f['id']==item['fold'])
        fitted=joblib.load(ROOT/item['model_artifact']);model_reloads+=1
        approved_train=set(f['train_nominal']+f['train_faults'])
        approved_cal=set(f['calibration_nominal']+f['calibration_fault_preonsets'])
        approved_test=set(f['test_nominal']+f['test_faults'])
        assert not(approved_train&approved_cal or approved_train&approved_test or approved_cal&approved_test)
        assert set(fitted.healthy_fit_recordings)==set(f['train_nominal']+f['train_faults'])
        cal=[sessions[n] for n in f['calibration_nominal']]+[healthy_preonset(sessions[n]) for n in f['calibration_fault_preonsets']]
        assert all(x.onset is None and not x.label.any() for x in cal)
        for model,saved in item['models'].items():
            chk=calibration_threshold([(s,fitted.score(s,model)) for s in cal])
            for key in ['threshold','calibration_hours','calibration_rate_per_hour']:
                assert near(chk[key],saved['threshold'][key]),(item['fold'],model,key,chk[key],saved['threshold'][key])
            threshold_calibrations_recomputed+=1
            recalced=[]
            for record in saved['per_recording']:
                s=sessions[record['recording']]
                recalced_item=score_recording(s,fitted.score(s,model),saved['threshold']['threshold'])
                assert recalced_item['false_alarms']==record['false_alarms']
                assert recalced_item['post_onset_detection']==record['post_onset_detection']
                assert near(recalced_item['detection_delay_seconds'],record['detection_delay_seconds'])
                assert recalced_item['straddling_alarm_excluded']==record['straddling_alarm_excluded']
                if s.onset is not None and recalced_item['post_onset_detection']:
                    assert recalced_item['detection_delay_seconds']>=0
                    assert any(e['start_s']>=s.onset for e in recalced_item['events'])
                recalced.append(recalced_item)
                event_rows_checked+=1
            old=saved['test_aggregate'];new=aggregate(recalced)
            for key in ['faults_detected','faults_missed','all_verified_healthy_false_events','all_verified_healthy_hours']:
                assert near(old[key],new[key]),(item['fold'],model,key)
    validation={'status':'VALIDATION_EXECUTED_PASS','raw_dataset':'LiU-ICE only',
        'model_reloads':model_reloads,'threshold_calibrations_recomputed':threshold_calibrations_recomputed,
        'per_recording_model_evaluations_recomputed':event_rows_checked,'source_recordings':len(sessions),
        'notes':'Full independent rescore of all persisted G2b fold/model/test recording combinations; threshold calibration recalculated from original healthy source segments. Verifies execution reproducibility, not physical diagnosis validity.'}
    (ROOT/'reports/G2b_execution_validation.json').write_text(json.dumps(validation,indent=2))
    print(json.dumps(validation,indent=2))

if __name__=='__main__':main()
