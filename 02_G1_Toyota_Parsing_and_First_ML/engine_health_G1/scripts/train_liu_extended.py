"""Additional LiU-ICE analyses: fault-family classification & nominal holdout sensitivity.
All results are exploratory engine-bench results, not verified in-car diagnosis.
"""
import sys,os,json,time,hashlib,argparse,joblib
from pathlib import Path
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report,confusion_matrix,balanced_accuracy_score,accuracy_score,f1_score
from sklearn.preprocessing import StandardScaler
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
from src.liu import load_sessions,inventory,make_split,FEATURES
from src.evaluation import metrics
SEED=20261120
CATEGORIES=['normal','pic','pim','waf','iml']

def indices_sample(s,n_normal=700,n_fault=1300,rng=None):
    ids=[]
    for c,k in [(0,n_normal),(1,n_fault)]:
        ix=np.flatnonzero(s.label==c)
        if len(ix):ids.extend(rng.choice(ix,min(k,len(ix)),replace=False).tolist())
    return np.asarray(sorted(ids),dtype=np.int32)

def extended_features(x):
    # Exploratory physically motivated regime-normalized ratios, computed per row.
    # LiU-ICE RAW FEATURES indices reflect src.liu.FEATURES.
    j={k:i for i,k in enumerate(FEATURES)}
    air=x[:,j['air_mass_flow']];rpm=x[:,j['engine_speed']]
    dp=x[:,j['Intercooler_pressure']]-x[:,j['intake_manifold_pressure']]
    ratio=air/np.maximum(rpm,300.)
    return np.column_stack([x,ratio,dp]).astype('float32')

def dataset(sessions,names,rng=None,sample=False,stride=10,supervised_type=False,features='base'):
    x=[];y=[];t=[];ids=[]
    for name in names:
        s=sessions[name]
        ix=indices_sample(s,rng=rng) if sample else np.arange(0,s.n,stride)
        x.append(extended_features(s.x[ix]) if features=='engineered' else s.x[ix]);
        if supervised_type:
            labels=np.where(s.label[ix]==1,0 if s.fault_type=='nominal' else CATEGORIES.index(s.fault_type),0)
        else:labels=s.label[ix]
        y.append(labels);t.append(s.time[ix]);ids.extend([name]*len(ix))
    return np.vstack(x),np.concatenate(y),np.concatenate(t),ids

def threshold(y,proba):
    q=np.linspace(.05,.95,37)
    z=[balanced_accuracy_score(y,proba>=v) for v in q]
    return float(q[int(np.argmax(z))])

def main():
    args=argparse.ArgumentParser();args.add_argument('--data-zip',required=True);cfg=args.parse_args()
    t0=time.monotonic();sessions=load_sessions(cfg.data_zip);split=make_split(inventory(cfg.data_zip))['splits']
    rng=np.random.default_rng(SEED)
    # Distinct fault-family diagnosis. Held-out fault magnitudes remain out of training.
    Xtr,ytr,_,_=dataset(sessions,split['train'],rng=rng,sample=True,supervised_type=True)
    Xte,yte,ts,rec=dataset(sessions,split['test'],stride=10,supervised_type=True)
    clf=RandomForestClassifier(n_estimators=110,max_depth=13,min_samples_leaf=15,
                  class_weight='balanced_subsample',n_jobs=2,random_state=SEED).fit(Xtr,ytr)
    pred=clf.predict(Xte)
    diag=classification_report(yte,pred,labels=range(5),target_names=CATEGORIES,output_dict=True,zero_division=0)
    confusion=confusion_matrix(yte,pred,labels=range(5)).tolist()
    majority=int(np.bincount(ytr,minlength=5).argmax());trivial=np.full_like(yte,majority)
    report={'execution_status':'EXECUTED','task':'LiU-ICE fault family classification (NOT validated passenger car diagnosis)',
       'classes':CATEGORIES,'features':FEATURES,'split':split,'train_samples':len(ytr),'test_samples':len(yte),
       'test_class_counts':dict(zip(CATEGORIES,np.bincount(yte,minlength=5).astype(int).tolist())),
       'model_accuracy':float(accuracy_score(yte,pred)),'model_macro_f1':float(f1_score(yte,pred,average='macro',labels=range(5),zero_division=0)),
       'majority_baseline_macro_f1':float(f1_score(yte,trivial,average='macro',labels=range(5),zero_division=0)),
       'classification_report':diag,'confusion_matrix_order_normal_pic_pim_waf_iml':confusion,
       'limitations':['Only 1 IML recording train and 1 test; no IML validation.','File-level split does not remove repeated scripted-cycle confounding.',
                      'Only bench-injected known faults; generalization to real petrol passenger car NOT proven.']}
    modelpath=root/'artifacts/models/liu_fault_family_rf.joblib'
    joblib.dump({'model':clf,'features':FEATURES,'classes':CATEGORIES,'split':split,'source':'LiU-ICE bench'},modelpath)
    check=joblib.load(modelpath);assert len(check['model'].predict(Xte[:7]))==7
    (root/'reports/liu_diagnosis_metrics.json').write_text(json.dumps(report,indent=2,allow_nan=False))
    print('LIU_DIAGNOSIS',json.dumps({'macro_f1':report['model_macro_f1'],'baseline':report['majority_baseline_macro_f1'],'normal_recall':diag['normal']['recall'],'per_fault_recall':{k:diag[k]['recall'] for k in CATEGORIES[1:]}}),flush=True)
    # Fold sensitivity: same faulty recording split, rotate full nominal session among train/valid/test.
    nominal=['wltp_NF','wltp_NF_2','ftp75city2_NF'];faultparts={k:[n for n in arr if n not in nominal] for k,arr in split.items()}
    records=[]
    for fold in range(3):
        splitfold={'train':[nominal[fold]]+faultparts['train'],
                   'valid':[nominal[(fold+1)%3]]+faultparts['valid'],
                   'test':[nominal[(fold+2)%3]]+faultparts['test']}
        assert len(set(sum(splitfold.values(),[])))==41
        for feature_kind in ['base','engineered']:
            rng=np.random.default_rng(SEED+fold)
            A,b,_,_=dataset(sessions,splitfold['train'],rng=rng,sample=True,features=feature_kind)
            Av,bv,tv,_=dataset(sessions,splitfold['valid'],stride=15,features=feature_kind)
            At,bt,tt,rr=dataset(sessions,splitfold['test'],stride=15,features=feature_kind)
            # Features include no time; time-only explicit negative-control model
            m=RandomForestClassifier(n_estimators=65,max_depth=10,min_samples_leaf=25,
                    class_weight='balanced_subsample',n_jobs=2,random_state=SEED).fit(A,b)
            ps=m.predict_proba(Av)[:,1];thr=threshold(bv,ps)
            scores=m.predict_proba(At)[:,1];pred=(scores>=thr).astype('uint8')
            threshold_values=np.arange(30.,301.,5.)
            time_t=float(threshold_values[int(np.argmax([balanced_accuracy_score(bv,tv>=v) for v in threshold_values]))])
            tpred=(tt>=time_t).astype('uint8')
            met=metrics(bt,pred,scores);tem=metrics(bt,tpred)
            nominal_rec=splitfold['test'][0]
            mask=np.array([n==nominal_rec for n in rr])
            records.append({'fold':fold,'features':feature_kind,'nominal_train':splitfold['train'][0],
               'nominal_valid':splitfold['valid'][0],'nominal_test':nominal_rec,
               'threshold':thr,'test_samples':len(bt),'test_fault_prevalence':float(bt.mean()),
               'rf_macro_f1':met['macro_f1'],'rf_balanced_accuracy':met['balanced_accuracy'],
               'rf_nominal_recall':met['normal_recall'],'heldout_nominal_flagged_fraction':float(pred[mask].mean()),
               'time_only_macro_f1':tem['macro_f1'],'time_only_balanced_accuracy':tem['balanced_accuracy'],
               'time_threshold_seconds':time_t})
            print('LIU_SENSITIVITY',fold,feature_kind,'rf_macro',round(met['macro_f1'],3),'time_macro',round(tem['macro_f1'],3),flush=True)
    sens={'execution_status':'EXECUTED','description':'Three nominal-session rotations, fixed fault-session split; exploratory sensitivity, no revised test protocol chosen after inspecting results.',
          'records':records,'engineered_feature_names':FEATURES+['air_mass_flow_per_engine_speed','intercooler_minus_manifold_pressure'],
          'limitations':['Nominal WLTP_NF and WLTP_NF_2 may have correlated cycle trajectories.','Test fault recordings fixed across folds.',
                        'Engineered features are exploratory; not evidence of causal fault attribution.'],
          'runtime_seconds':round(time.monotonic()-t0,2)}
    (root/'reports/liu_robustness_metrics.json').write_text(json.dumps(sens,indent=2,allow_nan=False))
    print('LIU_EXTENDED_COMPLETE',round(time.monotonic()-t0,2),flush=True)
if __name__=='__main__':main()
