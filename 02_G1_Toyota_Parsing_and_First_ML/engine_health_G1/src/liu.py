"""LiU-ICE dataset adapter. No guessed labels, session IDs are original recording stems."""
from __future__ import annotations
import io, re, zipfile
from dataclasses import dataclass
from pathlib import Path
import numpy as np
import pandas as pd

RAW_COLUMNS = ['time','Intercooler_pressure','intercooler_temperature','intake_manifold_pressure','air_mass_flow','engine_speed','throttle_position','wastegate_position','injected_fuel_mass','ambient_pressure','ambient_temperature']
FEATURES = [c for c in RAW_COLUMNS if c != 'time']

@dataclass
class Session:
    name: str
    cycle: str
    fault_type: str
    onset: float | None
    time: np.ndarray
    x: np.ndarray
    label: np.ndarray
    @property
    def n(self): return len(self.time)


def metadata_from_zip(z: zipfile.ZipFile):
    out = {}
    for name in ['wltp_fault_time.txt','ftp75city2_fault_time.txt']:
        lines = z.read('trainingdata/'+name).decode('utf-8-sig').splitlines()
        for line in lines[1:]:
            parts = line.strip().split()
            if not parts: continue
            if len(parts) < 2: raise ValueError(f'Unparseable onset line: {line!r}')
            key = parts[0].lower().replace('fiml','f_iml')
            if key in out: raise ValueError(f'Duplicate onset metadata {key}')
            out[key] = float(parts[-1])
    return out


def inventory(archive: str | Path):
    with zipfile.ZipFile(archive) as z:
        csv_files = sorted(n for n in z.namelist() if n.startswith('trainingdata/') and n.endswith('.csv') and not '/._' in n)
        onsets = metadata_from_zip(z)
        report = []
        actual_fault_keys = set()
        for path in csv_files:
            name = Path(path).stem
            is_nf = '_nf' in name.lower()
            if not is_nf:
                key = name.lower()
                if key not in onsets: raise ValueError(f'Missing exact onset for {name}')
                actual_fault_keys.add(key)
            family = 'nominal' if is_nf else name.split('_f_')[1].split('_')[0]
            report.append({'session': name,'cycle': 'ftp75city2' if name.startswith('ftp75city2') else 'wltp',
                           'fault_family':family,'onset_seconds':None if is_nf else onsets[name.lower()],
                           'source_csv':path})
        if set(onsets) != actual_fault_keys: raise ValueError(f'Orphan metadata keys: {set(onsets)-actual_fault_keys}')
        if len(csv_files)!=41 or len(actual_fault_keys)!=38: raise ValueError(f'Unexpected recording counts {len(csv_files)} / {len(actual_fault_keys)}')
        return report


def load_sessions(archive: str | Path, names: set[str] | None = None):
    manifest = inventory(archive)
    selected = [m for m in manifest if names is None or m['session'] in names]
    out = {}
    with zipfile.ZipFile(archive) as z:
        for entry in selected:
            with z.open(entry['source_csv']) as fh: df = pd.read_csv(fh)
            if df.columns.tolist() != RAW_COLUMNS:
                raise ValueError(f'Unexpected schema in {entry["session"]}: {df.columns.tolist()}')
            if df.isna().any().any(): raise ValueError(f'NaNs in original file {entry["session"]}')
            t = df['time'].to_numpy(dtype=np.float64)
            if np.any(np.diff(t)<=0): raise ValueError(f'Non-monotonic/duplicate time in {entry["session"]}')
            x = df[FEATURES].to_numpy(dtype=np.float32)
            if not np.isfinite(x).all(): raise ValueError(f'Nonfinite features in {entry["session"]}')
            onset = entry['onset_seconds']
            y = np.zeros(len(t),dtype=np.uint8) if onset is None else (t>=onset).astype(np.uint8)
            out[entry['session']] = Session(entry['session'],entry['cycle'],entry['fault_family'],onset,t,x,y)
    return out


def make_split(info: list[dict]):
    """Pre-registered deterministic grouped split: 1 NF per split, 20/9/9 faulty.

    Within each cycle+fault family, severity IDs split train/val/test by a fixed rotation.
    Two IML recordings: 4mm train, 6mm test (no val leak). A single additional
    WLTP PIC test ID moves to train for 20/9/9 balance. This is NOT an iid split.
    """
    groups={}
    for m in info:
        if m['fault_family'] == 'nominal': continue
        groups.setdefault((m['cycle'],m['fault_family']), []).append(m['session'])
    parts={'train':['wltp_NF'], 'valid':['wltp_NF_2'], 'test':['ftp75city2_NF']}
    keys=sorted(k for k in groups if k[1]!='iml')
    assert len(keys)==6,keys
    for i, k in enumerate(keys):
        group=sorted(groups[k]); assert len(group)==6,group
        parts['train'] += group[:3]
        if i%2==0:
            parts['valid'] += group[3:5]; parts['test'] += group[5:]
        else:
            parts['valid'] += group[3:4]; parts['test'] += group[4:]
    parts['train'].append('wltp_f_iml_4mm')
    parts['test'].append('wltp_f_iml_6mm')
    # Swap one severity test example to train to get precisely 20 fault train.
    moved='wltp_f_pic_115'
    if moved not in parts['test']: raise AssertionError(f'Expected {moved} test before swap')
    parts['test'].remove(moved); parts['train'].append(moved)
    allnames=[m['session'] for m in info]
    flat=sum(parts.values(),[])
    if len(flat)!=len(set(flat)) or set(flat)!=set(allnames): raise AssertionError('Split overlap or omission')
    counts={k:{'nominal':sum('_NF' in n for n in v),'fault':sum('_f_' in n for n in v)} for k,v in parts.items()}
    assert counts=={'train':{'nominal':1,'fault':20},'valid':{'nominal':1,'fault':9},'test':{'nominal':1,'fault':9}},counts
    return {'splits':parts,'counts':counts, 'strategy':'Fixed stratified-by-driving-cycle-and-fault-family recording-level split; test nominal is FTP75 (cycle shift), small data limitations',
            'notes':['All 3 nominal recordings are independently allocated 1/1/1; training has additional verified pre-fault intervals.',
                     'Only one leakage example occurs in train and one in test; unseen leak-magnitude test is exploratory.',
                     'Repeated deterministic driving cycles may correlate across independent recording files.',
                     'Do not claim broad vehicle or engine generalization.']}
