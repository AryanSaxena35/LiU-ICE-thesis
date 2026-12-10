"""G2b: existing IF/RF models, plus nominal-fitted physically motivated MAF residual.
No CNN/GRU, no other vehicle datasets. No fault data in scaler or residual fits.
"""
from __future__ import annotations
import numpy as np
from sklearn.ensemble import IsolationForest,RandomForestClassifier
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from src.liu import FEATURES,Session

RPM=FEATURES.index('engine_speed')
MAP=FEATURES.index('intake_manifold_pressure')
MAF=FEATURES.index('air_mass_flow')
THROTTLE=FEATURES.index('throttle_position')
SEED=20261120

def airpath_features(x):
    x=np.asarray(x,dtype=np.float64)
    rpm=x[:,RPM];mp=x[:,MAP];thr=x[:,THROTTLE]
    return np.column_stack((rpm,mp,thr,rpm*mp,rpm*thr,mp*thr))

class G2bModels:
    def __init__(self):
        self.sensor_scaler=StandardScaler()
        self.airpath_scaler=StandardScaler()
        self.airpath_model=Ridge(alpha=10.0)
        self.iforest=None;self.rf=None;self.residual_median=None;self.residual_mad=None
    def fit(self,healthy:list[Session],fault_train:list[Session],healthy_max_per_recording=1100,
            supervised_max_per_recording_per_class=700):
        rng=np.random.default_rng(SEED)
        if not healthy or not fault_train:raise ValueError('Missing eligible training sessions')
        # Group-balanced healthy examples: one nominal and every eligible pre-onset.
        h=[]
        for s in healthy:
            if s.onset is not None or np.any(s.label!=0):raise ValueError('Healthy fit requires nominal/pre-onset only')
            ids=np.sort(rng.choice(s.n,min(s.n,healthy_max_per_recording),replace=False))
            h.append(s.x[ids])
        H=np.concatenate(h,axis=0)
        self.sensor_scaler.fit(H)
        XS=self.sensor_scaler.transform(H)
        self.iforest=IsolationForest(n_estimators=65,max_samples=512,contamination='auto',
                                     random_state=SEED,n_jobs=2).fit(XS)
        # Supervised RF may learn from post-onset parts of TRAINING recordings.
        rs=[];ys=[]
        for s in list(healthy)+list(fault_train):
            for label in (0,1):
                inds=np.flatnonzero(s.label==label)
                if len(inds)==0:continue
                pick=np.sort(rng.choice(inds,min(len(inds),supervised_max_per_recording_per_class),replace=False))
                rs.append(s.x[pick]);ys.append(s.label[pick])
        self.rf=RandomForestClassifier(n_estimators=65,max_depth=10,min_samples_leaf=15,
            class_weight='balanced_subsample',n_jobs=2,random_state=SEED).fit(
                self.sensor_scaler.transform(np.vstack(rs)),np.concatenate(ys))
        self.airpath_scaler.fit(airpath_features(H))
        self.airpath_model.fit(self.airpath_scaler.transform(airpath_features(H)),H[:,MAF])
        signed=H[:,MAF]-self.airpath_model.predict(self.airpath_scaler.transform(airpath_features(H)))
        self.residual_median=float(np.median(signed))
        self.residual_mad=float(np.median(np.abs(signed-self.residual_median)))
        if self.residual_mad<1e-8:self.residual_mad=float(np.std(signed)) or 1.0
        self.healthy_fit_recordings=[s.name for s in healthy]
        return self
    def signed_residual(self,s):
        return s.x[:,MAF] - self.airpath_model.predict(self.airpath_scaler.transform(airpath_features(s.x)))
    def score(self,s,model):
        if model=='time_only':return np.asarray(s.time-s.time[0],dtype=np.float64)
        if model=='isolation_forest':return -self.iforest.decision_function(self.sensor_scaler.transform(s.x))
        if model=='random_forest':return self.rf.predict_proba(self.sensor_scaler.transform(s.x))[:,1]
        if model=='maf_rpm_map_throttle_residual':return np.abs(self.signed_residual(s)-self.residual_median)/self.residual_mad
        raise KeyError(model)

def distribution(values):
    a=np.asarray(values,dtype=np.float64)
    return {'n':int(len(a)),'mean':float(np.mean(a)),'std':float(np.std(a)),
            'q01':float(np.percentile(a,1)),'q05':float(np.percentile(a,5)),
            'q25':float(np.percentile(a,25)),'median':float(np.median(a)),
            'q75':float(np.percentile(a,75)),'q95':float(np.percentile(a,95)),
            'q99':float(np.percentile(a,99))}
