"""Only requested models: Isolation Forest, Random Forest, and a simple MAF/RPM/MAP residual.
No CNN/GRU nor other datasets are accessed here.
"""
import numpy as np
from sklearn.ensemble import IsolationForest,RandomForestClassifier
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
from src.liu import FEATURES

RF_SEED=20261120
RPM=FEATURES.index('engine_speed')
MAP=FEATURES.index('intake_manifold_pressure')
MAF=FEATURES.index('air_mass_flow')

def residual_features(x):
    """Empirical airflow residual proxy, NOT a calibrated engine physics equation."""
    rpm=np.asarray(x[:,RPM],dtype=np.float64)
    map_=np.asarray(x[:,MAP],dtype=np.float64)
    return np.column_stack([rpm,map_,rpm*map_])

class Models:
    def __init__(self):
        self.scaler=StandardScaler()
        self.iforest=None;self.rf=None;self.airflow_regressor=None;self.residual_scale=None
    def fit(self,train_nom,train_fault_sessions,max_per_session=800):
        rng=np.random.default_rng(RF_SEED)
        self.scaler.fit(train_nom.x)
        Xnom=self.scaler.transform(train_nom.x)
        idx=rng.choice(len(Xnom),min(12000,len(Xnom)),replace=False)
        self.iforest=IsolationForest(n_estimators=65,max_samples=512,random_state=RF_SEED,contamination='auto',n_jobs=2).fit(Xnom[idx])
        # Supervised RF: nominal examples + explicitly pre- and post-onset fault train recordings.
        xx=[];yy=[]
        for s in [train_nom]+list(train_fault_sessions):
            for cls in (0,1):
                indices=np.flatnonzero(s.label==cls)
                if len(indices)==0:continue
                selected=np.sort(rng.choice(indices,min(max_per_session,len(indices)),replace=False))
                xx.append(s.x[selected]);yy.append(s.label[selected])
        X=np.vstack(xx);y=np.concatenate(yy)
        self.rf=RandomForestClassifier(n_estimators=65,max_depth=10,min_samples_leaf=15,class_weight='balanced_subsample',n_jobs=2,random_state=RF_SEED).fit(self.scaler.transform(X),y)
        # Airflow law-inspired residual: nominal MAF ~= a RPM + b MAP + c RPM*MAP + d
        self.airflow_regressor=LinearRegression().fit(residual_features(train_nom.x),train_nom.x[:,MAF])
        resid=np.abs(train_nom.x[:,MAF]-self.airflow_regressor.predict(residual_features(train_nom.x)))
        self.residual_scale=float(np.median(np.abs(resid-np.median(resid))))
        if self.residual_scale<=1e-9:self.residual_scale=1.
        return self
    def score(self,s,model):
        if model=='time_only':return np.asarray(s.time,dtype=np.float64)
        if model=='isolation_forest':return -self.iforest.decision_function(self.scaler.transform(s.x))
        if model=='random_forest':return self.rf.predict_proba(self.scaler.transform(s.x))[:,1]
        if model=='maf_rpm_map_residual':
            return np.abs(s.x[:,MAF]-self.airflow_regressor.predict(residual_features(s.x)))/self.residual_scale
        raise KeyError(model)
