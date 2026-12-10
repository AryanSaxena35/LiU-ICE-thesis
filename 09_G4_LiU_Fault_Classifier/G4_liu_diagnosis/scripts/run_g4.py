#!/usr/bin/env python3
"""Execute G4 fault-family diagnosis only. Raw LiU-ICE ZIP is not repackaged."""
import sys, os, json, csv, hashlib, time
from pathlib import Path
from collections import Counter, defaultdict
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix, accuracy_score, balanced_accuracy_score, classification_report
from sklearn.preprocessing import StandardScaler
import joblib, torch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.liu import inventory, load_sessions, FEATURES
from src.g4 import FAMILIES,MAGNITUDES,magnitude,make_splits,post_samples,stable_correct_delay,vote,sample_training,G2ExpandedResiduals,train_cnn,predict_cnn,SEED


def dump_json(path,obj):
    with open(path,'w') as f:json.dump(obj,f,indent=2,allow_nan=False)
def write_csv(path,rows):
    if not rows:return
    cols=list(dict.fromkeys(k for row in rows for k in row))
    with open(path,'w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=cols);writer.writeheader();writer.writerows(rows)
def hfile(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for ch in iter(lambda:f.read(1<<20),b''):h.update(ch)
    return h.hexdigest()

def fit_rf(sessions,names,residual=None,seed=SEED):
    X,y=sample_training(sessions,names,cap=550,step=10,seed=seed)
    scaler=StandardScaler().fit(X)
    feat=scaler.transform(X)
    if residual is not None:feat=np.column_stack((feat,residual.transform(X)))
    rf=RandomForestClassifier(n_estimators=65,max_depth=12,min_samples_leaf=8,
                class_weight='balanced_subsample',n_jobs=2,random_state=seed)
    rf.fit(feat,y)
    return rf,scaler

def pred_rf(s,rf,sc,residual=None):
    # Ensure same RF and CNN inference endpoints: end of each 20-point causal window.
    ix=post_samples(s,step=10)[19:]
    X=s.x[ix]
    feat=sc.transform(X)
    if residual is not None:feat=np.column_stack((feat,residual.transform(X)))
    return s.time[ix], rf.predict_proba(feat),np.asarray(rf.classes_)

def record_metrics(s,t,prob,classes,model,fold):
    labels=classes[np.argmax(prob,axis=1)]
    recpred=vote(labels,prob,classes)
    delay=stable_correct_delay(t,labels,s.fault_type,s.onset,persistence_s=10.)
    conf=float(np.max(prob.mean(axis=0)))
    return {'fold':fold,'model':model,'recording':s.name,'cycle':s.cycle,'magnitude':magnitude(s.name),
           'actual_family':s.fault_type,'predicted_family':recpred,'correct_recording':int(recpred==s.fault_type),
           'post_onset_windows':int(len(t)),'stable_correct_delay_seconds':None if delay is None else round(delay,3),
           'stable_correct_achieved':int(delay is not None),'vote_max_mean_confidence':round(conf,6)}

def summarise(rows,model,fold):
    a=[r for r in rows if r['model']==model and r['fold']==fold]
    conf=confusion_matrix([r['actual_family'] for r in a],[r['predicted_family'] for r in a],labels=FAMILIES)
    fs={f:{'n_recordings':sum(r['actual_family']==f for r in a),
            'correct':sum(r['correct_recording'] for r in a if r['actual_family']==f),
            'recall':(sum(r['correct_recording'] for r in a if r['actual_family']==f)/max(1,sum(r['actual_family']==f for r in a)))} for f in FAMILIES}
    d=[r['stable_correct_delay_seconds'] for r in a if r['stable_correct_delay_seconds'] is not None]
    return {'fold':fold,'model':model,'test_n_recordings':len(a),
            'accuracy_recording':float(np.mean([r['correct_recording'] for r in a])),
            'confusion_rows_true_cols_pred':conf.tolist(),'families':fs,
            'n_with_10s_stable_correct_prediction':len(d),'median_stable_delay_seconds':float(np.median(d)) if d else None,
            'delay_seconds_all_detections':d}

def execute(archive):
    tstart=time.time()
    reports=ROOT/'reports';arte=ROOT/'artifacts';reports.mkdir(exist_ok=True);arte.mkdir(exist_ok=True)
    print('LOAD original archive',archive,flush=True)
    info=inventory(archive);sessions=load_sessions(archive)
    assert len(sessions)==41
    diag={k:s for k,s in sessions.items() if s.onset is not None}
    assert len(diag)==38
    folds=make_splits(diag)
    dump_json(reports/'G4_exact_recording_splits.json',folds)
    dump_json(reports/'G4_source_inventory.json',info)
    print('LOADED 41 original files; 38 fault recordings; 6 strict magnitude folds',flush=True)
    allrecords=[];allsummary=[]
    for i,fold in enumerate(folds):
        fold_start=time.time();print(f"[{i+1}/6] {fold['id']} train={len(fold['train'])}, val={len(fold['valid'])}, test={len(fold['test'])}",flush=True)
        tr=fold['train'];te=fold['test']
        healthy_residual=G2ExpandedResiduals().fit(diag,tr,seed=SEED+i)
        rf,sc=fit_rf(diag,tr,None,SEED+i)
        rfr,scr=fit_rf(diag,tr,healthy_residual,SEED+i)
        cnn,cnnsc,losses=train_cnn(diag,fold,seed=SEED+i,epochs=3)
        joblib.dump({'model':rf,'scaler':sc,'train_recordings':tr,'features':FEATURES},arte/f"{fold['id']}_RF10.joblib",compress=3)
        joblib.dump({'model':rfr,'scaler':scr,'residual':healthy_residual,'train_recordings':tr,'features':FEATURES},arte/f"{fold['id']}_RF10_residual.joblib",compress=3)
        torch.save({'state_dict':cnn.state_dict(),'features':FEATURES,'classes':FAMILIES,'train_recordings':tr,
           'scaler_mean':cnnsc.mean_.tolist(),'scaler_scale':cnnsc.scale_.tolist(),'losses':losses},arte/f"{fold['id']}_tinyCNN.pth")
        major=Counter(diag[n].fault_type for n in tr).most_common();maxct=major[0][1]
        maj=next(c for c in FAMILIES if dict(major).get(c,0)==maxct)
        for name in te:
            s=diag[name]
            # post-onset matching endpoints; no sensor-free time inference.
            t0,prob0,cls=pred_rf(s,rf,sc)
            t1,prob1,cls1=pred_rf(s,rfr,scr,healthy_residual)
            t2,prob2=predict_cnn(s,cnn,cnnsc)
            assert len(t0)==len(t1)==len(t2) and np.allclose(t0,t1) and np.allclose(t0,t2)
            for mn,tt,pp,cc in [('RF_10',t0,prob0,cls),('RF_10_plus_residual',t1,prob1,cls1),
                                 ('Tiny_CNN',t2,prob2,np.asarray(FAMILIES))]:
                allrecords.append(record_metrics(s,tt,pp,cc,mn,fold['id']))
            # Recording-level baseline: zero sensor input, constant majority class.
            a=np.zeros((len(t0),len(FAMILIES)),np.float32);a[:,FAMILIES.index(maj)]=1
            allrecords.append(record_metrics(s,t0,a,np.asarray(FAMILIES),'Majority_class',fold['id']))
            # Uniform random prediction, one uniform draw per recording (not 1000 independent windows).
            rng=np.random.default_rng(SEED+i*10000+sum(map(ord,name)))
            rand=FAMILIES[int(rng.integers(0,len(FAMILIES)))];b=np.zeros_like(a);b[:,FAMILIES.index(rand)]=1
            allrecords.append(record_metrics(s,t0,b,np.asarray(FAMILIES),'Random_uniform_per_recording',fold['id']))
        for m in ['RF_10','RF_10_plus_residual','Tiny_CNN','Majority_class','Random_uniform_per_recording']:
            allsummary.append(summarise(allrecords,m,fold['id']))
        print(f"fold complete in {time.time()-fold_start:.1f}s; RF10 acc={allsummary[-5]['accuracy_recording']:.3f}, RF+R acc={allsummary[-4]['accuracy_recording']:.3f}, CNN acc={allsummary[-3]['accuracy_recording']:.3f}",flush=True)
    write_csv(reports/'G4_per_recording_postonset.csv',allrecords)
    dump_json(reports/'G4_fold_metrics_confusions.json',allsummary)
    print('LOFO unknown-family experiments',flush=True)
    unknown=[]; unknown_splits=[]
    for i,unknown_family in enumerate(FAMILIES):
        known=[s for s in diag.values() if s.fault_type!=unknown_family]
        unk=[s for s in diag.values() if s.fault_type==unknown_family]
        # Calibration: reserve one magnitude, 115, within each known sensor-fault family;
        # IML uses its only independent spare 6mm for validation if it is a known class.
        val=[];tr=[]
        for s in known:
            isval=(magnitude(s.name)=='115') if s.fault_type!='iml' else (magnitude(s.name)=='6mm')
            (val if isval else tr).append(s.name)
        assert set(tr).isdisjoint(val) and set(tr).isdisjoint([s.name for s in unk]) and set(val).isdisjoint([s.name for s in unk])
        X,y=sample_training(diag,tr,cap=650,seed=SEED+100+i)
        sc=StandardScaler().fit(X)
        rf=RandomForestClassifier(n_estimators=65,max_depth=12,min_samples_leaf=8,
                                  class_weight='balanced_subsample',n_jobs=2,random_state=SEED+100+i).fit(sc.transform(X),y)
        # Confidence based on recording-aggregated max class mean probability. Zero access to unknown family.
        val_rows=[]
        for name in val:
            t,pr,cls=pred_rf(diag[name],rf,sc);v=float(pr.mean(axis=0).max())
            val_rows.append({'recording':name,'true_family':diag[name].fault_type,'max_mean_probability':v})
        threshold=float(np.quantile([r['max_mean_probability'] for r in val_rows],.10))
        # test all unseen unknown recordings and known validation as negative controls.
        for name in [s.name for s in unk]+val:
            s=diag[name];t,pr,classes=pred_rf(s,rf,sc)
            pmeans=pr.mean(axis=0);pos=int(np.argmax(pmeans));proposed=str(classes[pos]);conf=float(pmeans[pos]);rejected=bool(conf < threshold)
            unknown.append({'unknown_held_out_family':unknown_family,'recording':name,'true_family':s.fault_type,
              'is_heldout_unknown':s.fault_type==unknown_family,'predicted_known_family':proposed,
              'max_mean_probability':round(conf,6),'validation_derived_reject_threshold':round(threshold,6),
              'rejected_unknown':int(rejected),'confident_wrong_known_family':int(s.fault_type==unknown_family and not rejected),
              'final_output':'UNKNOWN' if rejected else proposed})
        unknown_splits.append({'unknown_family':unknown_family,'train':sorted(tr),'calibration_known':sorted(val),
                               'unknown_test':sorted([s.name for s in unk]),'threshold_known_validation_only':threshold,
                               'known_validation':val_rows})
        print(f"LOFO {unknown_family} unknown rejected {sum(r['rejected_unknown'] for r in unknown if r['unknown_held_out_family']==unknown_family and r['is_heldout_unknown'])}/{len(unk)}, threshold {threshold:.3f}",flush=True)
    write_csv(reports/'G4_unknown_family_rejection.csv',unknown)
    dump_json(reports/'G4_unknown_family_splits.json',unknown_splits)
    # aggregate unique recording accounting; IML remains only 2 actual cases
    aggreg=[]
    for model in ['Majority_class','Random_uniform_per_recording','RF_10','RF_10_plus_residual','Tiny_CNN']:
        for fam in FAMILIES:
            r=[x for x in allrecords if x['model']==model and x['actual_family']==fam]
            distinct=len(set(x['recording'] for x in r));n=len(r);correct=sum(x['correct_recording'] for x in r)
            delay=[x['stable_correct_delay_seconds'] for x in r if x['stable_correct_delay_seconds'] is not None]
            aggreg.append({'model':model,'family':fam,'fold_recording_evaluations':n,'distinct_test_recordings':distinct,
                'correct_majority_votes':correct,'accuracy_per_fold_recording_evaluation':round(correct/n,6) if n else None,
                'stable_correct_count':len(delay),'stable_delay_median_seconds':round(float(np.median(delay)),3) if delay else None,
                'reliable_iml_estimate':False if fam=='iml' else None})
    write_csv(reports/'G4_family_counts_and_recalls.csv',aggreg)
    # overall per split plus summary
    overall={}
    for m in ['Majority_class','Random_uniform_per_recording','RF_10','RF_10_plus_residual','Tiny_CNN']:
        r=[x for x in allrecords if x['model']==m]
        overall[m]={'recording_evaluations':len(r),'correct':sum(x['correct_recording'] for x in r),
                    'accuracy':float(np.mean([x['correct_recording'] for x in r])),
                    'macro_family_recall':float(np.mean([np.mean([x['correct_recording'] for x in r if x['actual_family']==f]) for f in FAMILIES])),
                    'iml_note':'IML two recordings are reused in six folds; not six independent examples'}
    dump_json(reports/'G4_execution_summary.json',{'data_sha256':hfile(archive),'sensors':FEATURES,
      'no_elapsed_time_feature':True,'classification_post_onset_only':True,
      'split_n_folds':len(folds),'folds':folds,'model_comparison':overall,'duration_seconds':time.time()-tstart,
      'limitations':['No independent engines or independent randomized fault injection; repeated scripted cycles',
          'Only 2 physical IML recordings, non-independent fold repeats',
          'Post-onset-only diagnosis assumes external detector has already located fault',
          'Family recognition accuracy and stability not real car diagnostic accuracy',
          'CNN fixed 3 epochs, small architecture not optimized']})
    print('COMPLETED',time.time()-tstart,'sec',flush=True)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--data-zip',required=True);args=p.parse_args()
    execute(Path(args.data_zip))
