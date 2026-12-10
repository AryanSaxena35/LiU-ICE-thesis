"""Re-fit SAME ridge residual method, expanded to all available non-target sensors.

Two target signals are modelled independently: MAF and PIM. Input 'time'
is EXCLUDED to avoid the injection-timing shortcut. Fit on healthy
TRAIN recordings only; never on calibration/test or post-fault training rows.
"""
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from src.liu import FEATURES

class ExpandedMAFPIMResidual:
    def __init__(self, ridge_alpha=10.0):
        self.targets={'maf_residual_all_sensors':FEATURES.index('air_mass_flow'),
                      'pim_residual_all_sensors':FEATURES.index('intake_manifold_pressure')}
        self.models={};self.scalers={};self.med={};self.mad={};self.predictors={}
        self.alpha=float(ridge_alpha)
    def fit(self,healthy,cap_per_recording=1100,seed=20261120):
        rng=np.random.default_rng(seed)
        selected=[]
        for s in healthy:
            if s.onset is not None or np.any(s.label):
                raise ValueError('Residual fit must be nominal or isolated healthy pre-onset only')
            take=np.sort(rng.choice(s.n,min(s.n,cap_per_recording),replace=False))
            selected.append(s.x[take].astype(np.float64))
        H=np.concatenate(selected)
        for tag,target in self.targets.items():
            pred=[k for k in range(len(FEATURES)) if k!=target]
            self.predictors[tag]=pred
            scaler=StandardScaler().fit(H[:,pred]); model=Ridge(alpha=self.alpha).fit(scaler.transform(H[:,pred]),H[:,target])
            resid=H[:,target]-model.predict(scaler.transform(H[:,pred]))
            med=float(np.median(resid));mad=float(np.median(np.abs(resid-med)))
            if mad<1e-8:mad=float(np.std(resid)) or 1.
            self.models[tag]=model;self.scalers[tag]=scaler;self.med[tag]=med;self.mad[tag]=mad
        self.fit_recordings=[s.name for s in healthy]
        return self
    def score(self,s,tag):
        if tag=='maf_pim_combined_residual':
            return np.maximum(self.score(s,'maf_residual_all_sensors'),self.score(s,'pim_residual_all_sensors'))
        if tag not in self.targets:raise KeyError(tag)
        target=self.targets[tag];pred=self.predictors[tag]
        resid=s.x[:,target]-self.models[tag].predict(self.scalers[tag].transform(s.x[:,pred]))
        return np.abs(resid-self.med[tag])/self.mad[tag]
    def describe(self):
        return {key:{'target':FEATURES[self.targets[key]],'predictors':[FEATURES[i] for i in pred],
                     'train_healthy_recordings':self.fit_recordings,'ridge_alpha':self.alpha,'training_residual_median':self.med[key],
                     'training_residual_MAD':self.mad[key]} for key,pred in self.predictors.items()}
