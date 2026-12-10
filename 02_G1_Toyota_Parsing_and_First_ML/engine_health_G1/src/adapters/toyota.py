"""Toyota carOBD raw ZIP loader. Unlabeled telemetry: never assign healthy/fault ground truth."""
from __future__ import annotations
import zipfile,io,re,warnings
from pathlib import Path
import numpy as np
import pandas as pd

SENSORS={
 'ENGINE_RPM ()':'engine_rpm', 'VEHICLE_SPEED ()':'vehicle_speed',
 'THROTTLE ()':'throttle', 'ENGINE_LOAD ()':'engine_load',
 'COOLANT_TEMPERATURE ()':'coolant_temperature',
 'INTAKE_MANIFOLD_PRESSURE ()':'intake_manifold_pressure',
 'INTAKE_AIR_TEMP ()':'intake_air_temperature',
 'SHORT_TERM_FUEL_TRIM_BANK_1 ()':'short_term_fuel_trim',
 'LONG_TERM_FUEL_TRIM_BANK_1 ()':'long_term_fuel_trim',
 'TIMING_ADVANCE ()':'timing_advance',
 'CONTROL_MODULE_VOLTAGE ()':'module_voltage',
}
FEATURES=list(SENSORS.values())
REGIMES=('idle','drive','live','long','ufpe')

def regime(stem):
    for prefix in REGIMES:
        if stem.lower().startswith(prefix):return prefix
    raise ValueError(f'Unexpected Toyota recording name {stem}')

def load(archive):
    out={}
    with zipfile.ZipFile(archive) as z:
        files=sorted(p for p in z.namelist() if '/obdiidata/' in p and p.endswith('.csv'))
        for path in files:
            name=Path(path).stem
            with warnings.catch_warnings():
                # Raw 28-field rows have a trailing empty field despite 27 headers.
                # Its loss is intentional; raw anomalies are separately audited.
                warnings.simplefilter("ignore",pd.errors.ParserWarning)
                data=pd.read_csv(z.open(path),index_col=False)
            missing=set(SENSORS)-set(data.columns)
            if missing:raise ValueError(f'{name}: missing raw headers {missing}')
            x=data[list(SENSORS)].rename(columns=SENSORS).apply(pd.to_numeric,errors='coerce')
            x['recording']=name
            x['regime']=regime(name)
            x['sample_index']=np.arange(len(x),dtype='int32')
            out[name]=x
    if len(out)!=129:raise ValueError(f'Expected 129 Toyota recordings; read {len(out)}')
    return out

def session_split(series,seed=20261120):
    """Predefined random state; stratification by recording prefix, never by row."""
    rng=np.random.default_rng(seed)
    partitions={'train':[],'valid':[],'test':[]}
    for prefix in REGIMES:
        ids=sorted(k for k in series if regime(k)==prefix)
        ids=list(np.asarray(ids)[rng.permutation(len(ids))])
        n=len(ids); n_test=max(1,int(round(.2*n))); n_val=max(1,int(round(.2*n)))
        if n_test+n_val>=n:raise ValueError(f'Insufficient recordings for regime {prefix}')
        partitions['test']+=ids[:n_test];partitions['valid']+=ids[n_test:n_test+n_val];partitions['train']+=ids[n_test+n_val:]
    assert set(sum(partitions.values(),[]))==set(series)
    assert len(sum(partitions.values(),[]))==len(set(sum(partitions.values(),[])))
    return partitions
