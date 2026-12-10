"""Small reproducible causal CNN/GRU benchmark; lazy windows; no cross-session leakage."""
import argparse,hashlib,json,os,platform,sys,time
from datetime import datetime,timezone
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
import joblib,numpy as np,torch
from torch import nn
from torch.utils.data import DataLoader
from src.liu import FEATURES,inventory,make_split,load_sessions
from src.temporal import WindowDataset,CausalCNN,GRUDetector
from src.evaluation import metrics,event_metrics
from sklearn.metrics import balanced_accuracy_score

SEED=20261120


def score_model(model,loader):
    model.eval();out=[]
    with torch.inference_mode():
        for x,y in loader:
            probs=torch.sigmoid(model(x)).cpu().numpy()
            out.append(probs)
    return np.concatenate(out)


def best_threshold(y,score):
    options=np.unique(np.quantile(score,np.linspace(0.01,0.99,99)))
    options=np.r_[0.,options,1.]
    values=[balanced_accuracy_score(y,(score>=a).astype(np.uint8)) for a in options]
    i=int(np.argmax(values))
    return float(options[i]),float(values[i])


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--data-zip',required=True)
    parser.add_argument('--epochs',type=int,default=3);parser.add_argument('--train-per-label-session',type=int,default=800)
    parser.add_argument('--batch-size',type=int,default=256);parser.add_argument('--score-stride',type=int,default=5)
    args=parser.parse_args()
    torch.set_num_threads(2);torch.manual_seed(SEED);np.random.seed(SEED)
    t0=time.monotonic();os.makedirs(root/'artifacts/models',exist_ok=True);os.makedirs(root/'reports',exist_ok=True)
    info=inventory(args.data_zip);splits=make_split(info)['splits']
    sessions=load_sessions(args.data_zip)
    scaler=joblib.load(root/'artifacts/models/liu_scaler.joblib')
    window=20 # 20 observed rows, 19 temporal gaps ~0.95 sec at 20 Hz
    train=WindowDataset(sessions,splits['train'],scaler,window,5,args.train_per_label_session,SEED)
    val=WindowDataset(sessions,splits['valid'],scaler,window,args.score_stride)
    test=WindowDataset(sessions,splits['test'],scaler,window,args.score_stride)
    y_val=np.asarray([val.provenance(i)[2] for i in range(len(val))],dtype=np.uint8)
    y_test=np.asarray([test.provenance(i)[2] for i in range(len(test))],dtype=np.uint8)
    print('WINDOW_DATASETS',len(train),len(val),len(test),flush=True)
    train_loader=DataLoader(train,batch_size=args.batch_size,shuffle=True,num_workers=0)
    val_loader=DataLoader(val,batch_size=512,shuffle=False,num_workers=0)
    test_loader=DataLoader(test,batch_size=512,shuffle=False,num_workers=0)
    history={}; results={}
    for model_name,cls in [('cnn',CausalCNN),('gru',GRUDetector)]:
        torch.manual_seed(SEED)
        net=cls(len(FEATURES))
        opt=torch.optim.Adam(net.parameters(),lr=0.001)
        counts=np.bincount(np.asarray([train.provenance(i)[2] for i in range(len(train))],dtype=np.uint8),minlength=2)
        weight=torch.tensor(float(counts[0]/max(counts[1],1)))
        loss_fn=nn.BCEWithLogitsLoss(pos_weight=weight)
        history[model_name]=[]
        print('DL_TRAIN_START',model_name,'parameters',sum(p.numel() for p in net.parameters()),flush=True)
        for epoch in range(args.epochs):
            net.train();cum=0.0;n=0
            for x,y in train_loader:
                opt.zero_grad(set_to_none=True)
                z=net(x);loss=loss_fn(z,y);loss.backward();opt.step()
                cum+=loss.item()*len(y);n+=len(y)
            history[model_name].append({'epoch':epoch+1,'train_loss':float(cum/n)})
            print('DL_EPOCH',model_name,epoch+1,'train_loss',round(cum/n,5),flush=True)
        val_score=score_model(net,val_loader)
        threshold,val_balacc=best_threshold(y_val,val_score)
        test_score=score_model(net,test_loader)
        pred=(test_score>=threshold).astype(np.uint8)
        res=metrics(y_test,pred,test_score)
        event_rows=[];ix=0
        for name in splits['test']:
            s=sessions[name]
            sel=np.arange(window-1,s.n,args.score_stride)
            p_s=pred[ix:ix+len(sel)]
            # Score output every 5 original time steps; adapted minimal alert samples (2 = 0.5sec @4Hz)
            from types import SimpleNamespace
            ss=SimpleNamespace(name=s.name,fault_type=s.fault_type,onset=s.onset,time=s.time[sel])
            event_rows.append(event_metrics(ss,p_s,minimum_samples=2))
            ix+=len(sel)
        assert ix==len(pred)
        model_path=root/f'artifacts/models/liu_{model_name}.pth'
        torch.save({'state_dict':net.state_dict(),'features':FEATURES,'architecture':model_name,
                    'window_observations':window,'score_stride_observations':args.score_stride,
                    'seed':SEED},model_path)
        loaded=torch.load(model_path,map_location='cpu',weights_only=True)
        check=cls(len(FEATURES));check.load_state_dict(loaded['state_dict']);check.eval()
        results[model_name]={'test':res,'validation_threshold':threshold,'validation_balanced_accuracy':val_balacc,
                             'test_events':event_rows,'parameter_count':sum(p.numel() for p in net.parameters())}
        print('DL_RESULT',model_name,'macro_f1',round(res['macro_f1'],5),'bal_acc',round(res['balanced_accuracy'],5),'fault_f1',round(res['fault_f1'],5),'normal_recall',round(res['normal_recall'],5),flush=True)
    # Same sampled endpoints as DL for fair comparison with classical baseline.
    classical=joblib.load(root/'artifacts/models/liu_rf.joblib')
    iforest=joblib.load(root/'artifacts/models/liu_iforest.joblib')
    raw_x=[];times=[]
    for name in splits['test']:
        s=sessions[name];sel=np.arange(window-1,s.n,args.score_stride)
        raw_x.append(scaler.transform(s.x[sel]));times.append(s.time[sel])
    X_test=np.vstack(raw_x);t_test=np.concatenate(times)
    raw_val=[]
    for name in splits['valid']:
        s=sessions[name];sel=np.arange(window-1,s.n,args.score_stride)
        raw_val.append(scaler.transform(s.x[sel]))
    X_val=np.vstack(raw_val)
    bmodels={}
    bmodels['always_fault']=metrics(y_test,np.ones_like(y_test))
    bmodels['always_normal']=metrics(y_test,np.zeros_like(y_test))
    # Keep original classical thresholds trained and calibrated on full 20Hz validation in train_classical.py.
    old=json.loads((root/'reports/liu_classical_metrics.json').read_text())
    thresh={key:old['models'][key]['threshold'] for key in ['random_forest','isolation_forest','time_only']}
    bmodels['time_only']=metrics(y_test,(t_test>=thresh['time_only']).astype(np.uint8))
    bmodels['random_forest']=metrics(y_test,(classical.predict_proba(X_test)[:,1]>=thresh['random_forest']).astype(np.uint8))
    bmodels['isolation_forest']=metrics(y_test,(-iforest.decision_function(X_test)>=thresh['isolation_forest']).astype(np.uint8))
    report={'execution_status':'EXECUTED','date_utc':datetime.now(timezone.utc).isoformat(),
           'window_observations':window,'approx_window_seconds':0.95,'source_observation_rate_hz':20,
           'score_stride_observations':args.score_stride,'score_rate_hz':20/args.score_stride,
           'threshold_selection':'maximum validation balanced accuracy, no test tuning',
           'training_sample_limit_per_class_session':args.train_per_label_session,'epochs':args.epochs,
           'note':'Compare all models using the same sampled 4Hz prediction endpoints; raw window remains 20Hz; event alarm persistence set to 2 output samples.',
           'history':history,'dl_models':results,'classical_models_same_endpoints':bmodels,
           'runtime_seconds':round(time.monotonic()-t0,2)}
    (root/'reports/liu_dl_metrics.json').write_text(json.dumps(report,indent=2,allow_nan=False))
    print('DL_EXECUTION_COMPLETED',round(time.monotonic()-t0,2),'sec',flush=True)
if __name__=='__main__': main()
