"""G4: LiU ICE POST-ONSET fault-family diagnosis only; no detection task.
Only post-onset segments are labelled for training/evaluation; *healthy* TRAIN
pre-onset intervals may be used for fitting the G2b-style residual regressor.
"""
from __future__ import annotations
from collections import Counter
import re
import numpy as np
from scipy.stats import binomtest
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset
from .liu import FEATURES

FAMILIES = ('pic','pim','waf','iml')
MAGNITUDES = ('085','090','095','105','110','115')
SEED=20261120
MAF = FEATURES.index('air_mass_flow')
PIM = FEATURES.index('intake_manifold_pressure')

def magnitude(name):
    if '_f_iml_' in name: return re.search(r'_f_iml_(\d+mm)',name).group(1)
    m=re.search(r'_f_(?:pic|pim|waf)_(\d+)$',name)
    return m.group(1) if m else None

def make_splits(sessions):
    """6 LOMO folds: one numeric magnitude across all 3 families and both cycles is test;
    another numeric magnitude is val; the rest are train. The two IML magnitudes
    alternate train/test, never both in a partition. IML is repeated, not independent.
    """
    rows=[s for s in sessions.values() if s.fault_type!='nominal']
    folds=[]
    for i, hold in enumerate(MAGNITUDES):
        val=MAGNITUDES[(i+1)%len(MAGNITUDES)]
        iml_test='6mm' if i%2==0 else '4mm'
        split={'train':[], 'valid':[], 'test':[]}
        for s in rows:
            mag=magnitude(s.name)
            if s.fault_type=='iml': part='test' if mag==iml_test else 'train'
            else: part='test' if mag==hold else 'valid' if mag==val else 'train'
            split[part].append(s.name)
        for k in split:split[k].sort()
        flat=sum(split.values(),[])
        assert len(flat)==38 and len(flat)==len(set(flat))
        for name in split['train']+split['valid']:
            if magnitude(name)==hold:raise AssertionError('held magnitude in fit/validation')
        folds.append(dict(id=f'LOMO_{hold}',holdout_magnitude=hold,valid_magnitude=val,
                    iml_test_magnitude=iml_test,**split))
    return folds

def post_samples(s, step=10, max_per_session=None, rng=None):
    ids=np.flatnonzero(s.time>=s.onset)[::step]
    if max_per_session is not None and len(ids)>max_per_session:
        if rng is None: rng=np.random.default_rng(SEED)
        ids=np.sort(rng.choice(ids,max_per_session,replace=False))
    return ids

class G2ExpandedResiduals:
    """Same G2 full-sensor follow-up Ridge method: target MAF and PIM,
    each predicted by the other nine available measured sensors.
    Fit exclusively on pre-onset portions of TRAIN fault recordings.
    """
    def __init__(self):
        self.models={};self.scalers={};self.centers={};self.scales={}
    def fit(self,sessions,train_names,seed=SEED):
        rng=np.random.default_rng(seed)
        H=[]
        for name in train_names:
            s=sessions[name]; ids=np.flatnonzero(s.time<s.onset)
            if len(ids)>1000:ids=np.sort(rng.choice(ids,1000,replace=False))
            H.append(s.x[ids].astype(np.float64))
        H=np.concatenate(H)
        for tag,target in [('maf',MAF),('pim',PIM)]:
            others=[j for j in range(len(FEATURES)) if j!=target]
            sc=StandardScaler().fit(H[:,others]);rg=Ridge(alpha=10.0).fit(sc.transform(H[:,others]),H[:,target]);
            r=H[:,target]-rg.predict(sc.transform(H[:,others])); center=np.median(r); mad=np.median(np.abs(r-center));
            self.models[tag]=(target,others,rg);self.scalers[tag]=sc;self.centers[tag]=float(center);self.scales[tag]=float(max(mad,1e-7))
        self.healthy_fit_recordings=train_names[:]
        return self
    def transform(self,X):
        out=[]
        for tag in ('maf','pim'):
            target,others,rg=self.models[tag]
            resid=X[:,target]-rg.predict(self.scalers[tag].transform(X[:,others]));
            out.append(np.clip((resid-self.centers[tag])/self.scales[tag],-100.,100.))
        return np.column_stack(out).astype(np.float32)

def vote(predictions, probs, classes):
    """Recording level majority vote; ties broken by mean class probability."""
    counts=Counter(str(x) for x in predictions)
    top=max(counts.values()); winners=[c for c in classes if counts.get(c,0)==top]
    if len(winners)==1:return winners[0]
    avg=np.asarray(probs).mean(axis=0)
    return max(winners,key=lambda c:avg[list(classes).index(c)])

def stable_correct_delay(t,pred,true,onset,persistence_s=10.):
    """First contiguous 10 real-time seconds of the true-family prediction.
    Clock is used solely to time output persistence/delay, never model input.
    If no such run, return None. Includes no observations before onset.
    """
    t=np.asarray(t); pred=np.asarray(pred)
    start=None;last=None
    for ti,pr in zip(t,pred):
        if pr==true:
            if start is None or (last is not None and ti-last>1.5):start=float(ti)
            if ti-start >= persistence_s: return max(0.,float(ti)-float(onset))
            last=float(ti)
        else:start=None;last=None
    return None

def sample_training(sessions,names,cap=600,step=10,seed=SEED):
    rng=np.random.default_rng(seed)
    X=[];y=[]
    for name in names:
        s=sessions[name]; ix=post_samples(s,step,cap,rng)
        X.append(s.x[ix]);y.extend([s.fault_type]*len(ix))
    return np.concatenate(X),np.array(y)

class TinyCNN(nn.Module):
    def __init__(self,d=10,k=4):
        super().__init__()
        self.net=nn.Sequential(nn.Conv1d(d,16,5,padding=0),nn.ReLU(),
            nn.Conv1d(16,16,3,padding=0),nn.ReLU(),nn.AdaptiveAvgPool1d(1),nn.Flatten(),nn.Linear(16,k))
    def forward(self,x):
        # model receives strictly past+current; no elapsed time feature
        x=x.transpose(1,2)
        x=nn.functional.pad(x,(4,0));x=self.net[0](x);x=self.net[1](x)
        x=nn.functional.pad(x,(2,0));x=self.net[2](x)
        return self.net[3:](x)

def make_windows(s,scaler,window=20,step=10,cap=None,rng=None):
    # Step 10 raw samples ~0.5 sec, 20 resampled steps ~10 sec.
    # No pre-onset data are input: sequence begins at first post-onset observation.
    ids=np.flatnonzero(s.time>=s.onset)[::step]
    if len(ids)<window:return np.empty((0,window,len(FEATURES)),np.float32),np.empty(0)
    ends=np.arange(window-1,len(ids))
    if cap is not None and len(ends)>cap:
        if rng is None:rng=np.random.default_rng(SEED)
        ends=np.sort(rng.choice(ends,cap,replace=False))
    # Window only within one recording and post-onset.
    X= np.stack([s.x[ids[e-window+1:e+1]] for e in ends]).astype(np.float32)
    X=scaler.transform(X.reshape(-1,len(FEATURES))).reshape(X.shape).astype(np.float32)
    return X,s.time[ids[ends]]

def train_cnn(sessions,fold,seed=SEED,epochs=3):
    torch.set_num_threads(min(2,torch.get_num_threads()))
    torch.manual_seed(seed)
    Xtrain,ytrain=sample_training(sessions,fold['train'],cap=600,step=10,seed=seed)
    sc=StandardScaler().fit(Xtrain)
    rng=np.random.default_rng(seed)
    chunks=[];labels=[]
    for name in fold['train']:
        s=sessions[name];X,t=make_windows(s,sc,cap=120,rng=rng)
        chunks.append(X);labels.extend([FAMILIES.index(s.fault_type)]*len(X))
    X=np.concatenate(chunks);y=np.array(labels,dtype=np.int64)
    dl=DataLoader(TensorDataset(torch.from_numpy(X),torch.from_numpy(y)),batch_size=128,shuffle=True)
    model=TinyCNN();opt=torch.optim.Adam(model.parameters(),lr=0.003,weight_decay=1e-3)
    train_curve=[]
    for epoch in range(epochs):
        model.train(); loss_total=0;count=0
        for xb,yb in dl:
            opt.zero_grad();lg=model(xb);loss=nn.functional.cross_entropy(lg,yb);loss.backward();opt.step()
            loss_total+=float(loss.item())*len(xb);count+=len(xb)
        train_curve.append(loss_total/max(count,1))
    model.eval()
    return model,sc,train_curve

@torch.no_grad()
def predict_cnn(s,model,sc):
    X,t=make_windows(s,sc)
    probs=[]
    model.eval()
    for i in range(0,len(X),512):probs.append(torch.softmax(model(torch.from_numpy(X[i:i+512])),dim=1).numpy())
    prob=np.concatenate(probs) if probs else np.empty((0,4))
    return t,prob
