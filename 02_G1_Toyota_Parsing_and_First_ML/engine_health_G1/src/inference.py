"""Strict dataset-aware inference. NEVER transfer a laboratory diagnosis model to a car.
Outputs anomaly indications, not verified mechanical defects or safety advice.
"""
from __future__ import annotations
import json
from functools import lru_cache
from pathlib import Path
import joblib,numpy as np,pandas as pd
from .evaluation import persistent_alerts
from .liu import FEATURES as LIU_FEATURES
from .adapters.toyota import SENSORS as TOYOTA_RAW
from .adapters.ved import FEATURES as VED_FEATURES

ROOT=Path(__file__).resolve().parents[1]
REGISTRY={
 'toyota':{'artifact':'toyota_monitor_G1_corrected.joblib','origin':'Toyota carOBD corrected field alignment (G1), unlabeled','function':'unlabeled_anomaly_monitor',
           'vehicle_scope':'single-car recording corpus, not verified across vehicles'},
 'ved':{'artifact':'ved_ice_candidate_monitor.joblib','origin':'VED conventional ICE candidate (petrol NOT verified)',
        'function':'unlabeled_anomaly_monitor','vehicle_scope':'explicitly eligible metadata vehicles only'},
 'liu':{'artifact':'liu_rf.joblib','origin':'LiU-ICE laboratory engine fault benchmark',
        'function':'exploratory_binary_bench_fault_detection','vehicle_scope':'engine test bench only, NEVER road-car diagnosis'}}

@lru_cache(maxsize=8)
def load_model(dataset):
    if dataset not in REGISTRY:raise ValueError(f'Unsupported dataset {dataset!r}')
    path=ROOT/'artifacts/models'/REGISTRY[dataset]['artifact']
    if not path.exists():raise FileNotFoundError(f'Validated local model artifact missing: {path.name}')
    if dataset in ('toyota','ved'):return joblib.load(path)
    classical=json.loads((ROOT/'reports/liu_classical_metrics.json').read_text())
    return {'model':joblib.load(path),'scaler':joblib.load(ROOT/'artifacts/models/liu_scaler.joblib'),
            'features':LIU_FEATURES,'threshold':classical['models']['random_forest']['threshold'],
            'alert_persistence_samples':10}

@lru_cache(maxsize=1)
def ved_eligible_ids():
    data=json.loads((ROOT/'reports/ved_vehicle_eligibility.json').read_text())['entries']
    return {int(k) for k,v in data.items() if v['category']=='ice_fuel_unverified'}

def _numeric_frame(df,requested):
    missing=set(requested)-set(df.columns)
    if missing:raise ValueError(f'Missing required sensors: {sorted(missing)}')
    x=df[requested].apply(pd.to_numeric,errors='coerce')
    if not np.isfinite(x.to_numpy(dtype='float64')).all():
        raise ValueError('Sensor values must be real finite numbers (no null/non-numeric/NaN)')
    return x

def infer(dataset:str,df:pd.DataFrame,*,vehicle_id:int|None=None):
    if dataset not in REGISTRY:raise ValueError(f'Dataset {dataset!r} unsupported')
    if len(df)<1:raise ValueError('At least one sample is required')
    obj=load_model(dataset)
    if dataset=='toyota':
        # Accept real carOBD raw column names or the canonical internal schema, not partial PIDs.
        if set(TOYOTA_RAW).issubset(df.columns):df=df.rename(columns=TOYOTA_RAW)
        X=_numeric_frame(df,obj['features'])
        z=obj['scaler'].transform(obj['imputer'].transform(X))
        scores=-obj['model'].decision_function(z)
    elif dataset=='ved':
        if vehicle_id is None:raise ValueError('VED requires VehId from source static metadata')
        if int(vehicle_id) not in ved_eligible_ids():
            raise ValueError(f'VehId={vehicle_id} not eligible; requires ICE candidate, not marked HEV/diesel/unknown')
        if 'VehId' in df.columns:
            ids=pd.to_numeric(df['VehId'],errors='coerce')
            if not (ids==int(vehicle_id)).all():raise ValueError('VehId values do not match authorized vehicle_id')
        X=_numeric_frame(df,obj['features'])
        z=obj['scaler'].transform(obj['imputer'].transform(X))
        scores=-obj['model'].decision_function(z)
    else:
        X=_numeric_frame(df,obj['features'])
        z=obj['scaler'].transform(X.to_numpy(dtype='float32'))
        scores=obj['model'].predict_proba(z)[:,1]
    flag=(scores>=float(obj['threshold'])).astype('uint8')
    persist=int(obj.get('alert_persistence_samples',3))
    alert=persistent_alerts(flag,persist)
    starts=np.flatnonzero((alert==1)&(np.r_[0,alert[:-1]]==0))
    output=pd.DataFrame({'score':scores,'flag':flag,'persistent_alert':alert})
    result={'dataset':dataset,'source_scope':REGISTRY[dataset]['origin'],
       'task':REGISTRY[dataset]['function'],'samples':len(df),'flagged_samples':int(flag.sum()),
       'flagged_fraction':float(flag.mean()),'distinct_alarm_events':int(len(starts)),
       'event_start_indices':starts.tolist(),'threshold':float(obj['threshold']),
       'sample_rate_status':'not established by this inference interface',
       'limitations':['An alert is NOT a confirmed mechanical failure.',
        'No sensor schema is transferred across different source domains.',
        'Hardware/vehicle deployment is NOT validated.']}
    if dataset=='liu':
        report_model=ROOT/'artifacts/models/liu_fault_family_rf.joblib'
        if report_model.exists():
            cls=joblib.load(report_model)
            if cls['features'] != LIU_FEATURES:raise ValueError('Fault-family model schema mismatch')
            probs=cls['model'].predict_proba(X.to_numpy(dtype='float32'))
            top=probs.argmax(axis=1)
            names=[cls['classes'][int(cls['model'].classes_[j])] for j in top]
            output['experimental_fault_family']=names
            result['diagnostic_label_warning']='EXPLORATORY BENCHMARK ONLY: limited held-out macro F1, NOT verified car fault isolation.'
    return result,output
