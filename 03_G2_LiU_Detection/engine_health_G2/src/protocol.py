"""G2 fixed evaluation protocol: onset-only ground truth, nominal-only alarm calibration.

The 1/hr budget is an *empirical calibration target*, not a confidence-guaranteed
operating false alarm rate. Recordings shorter than 1 hour force zero calibration
alarms. Alarm events use a 10-sample persistence and 30-second refractory period.
"""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np
from scipy.stats import chi2

SEED=20261120
PERSISTENCE=10
REFRACTORY_SECONDS=30.0
BUDGET_PER_HOUR=1.0
DETECT_WINDOW_SECONDS=60.0
NOMINAL=['ftp75city2_NF','wltp_NF','wltp_NF_2']

def severity(name):
    if '_f_iml_' in name: return name.rsplit('_',1)[-1]  # 4mm, 6mm
    if '_f_' not in name:return 'nominal'
    return name.rsplit('_',1)[-1]

def magnitude_parts(manifest):
    """Train low 85/90/95; validate 105; test high 110/115; IML 4mm train, 6mm test."""
    x={'train':[],'valid':[],'test':[]}
    for m in manifest:
        if m['fault_family']=='nominal': continue
        n=m['session'];sev=severity(n)
        if sev in ('085','090','095','4mm'): group='train'
        elif sev=='105':group='valid'
        elif sev in ('110','115','6mm'):group='test'
        else:raise ValueError(f'Unexpected fault severity: {n} {sev}')
        x[group].append(n)
    x={k:sorted(v) for k,v in x.items()}
    assert [len(x[k]) for k in ('train','valid','test')]==[19,6,13],x
    assert len(set(sum(x.values(),[])))==38
    return x

def make_rotations(manifest):
    fault=magnitude_parts(manifest)
    # train_nom, calibration_nom, test_nom: disjoint by construction.
    ordering=[('wltp_NF','wltp_NF_2','ftp75city2_NF'),
              ('ftp75city2_NF','wltp_NF_2','wltp_NF'),
              ('ftp75city2_NF','wltp_NF','wltp_NF_2')]
    ret=[]
    for i,(train,cal,test) in enumerate(ordering):
        ret.append({'id':f'LONO_{i+1}_{test}', 'protocol':'magnitude_holdout',
            'train_nominal':train,'calibration_nominal':cal,'test_nominal':test,
            'train_faults':fault['train'],'validation_faults_NOT_USED_FOR_THRESHOLD':fault['valid'],
            'test_faults':fault['test'],
            'train_recordings':[train]+fault['train'],
            'calibration_recordings':[cal],
            'test_recordings':[test]+fault['test']})
    # Explicit cycle-OOD experiment in addition to severity-holdout LONO.
    # Test ALL FTP fault severities because WLTP-only fit has no FTP reference.
    manifest_faults=[m['session'] for m in manifest if m['fault_family']!='nominal']
    cycle_train=sorted(n for n in fault['train'] if n.startswith('wltp_'))
    cycle_valid=sorted(n for n in fault['valid'] if n.startswith('wltp_'))
    cycle_test=sorted(n for n in manifest_faults if n.startswith('ftp75city2_'))
    ret.append({'id':'CYCLE_WLTP_to_FTP75','protocol':'cycle_holdout',
        'train_nominal':'wltp_NF','calibration_nominal':'wltp_NF_2','test_nominal':'ftp75city2_NF',
        'train_faults':cycle_train,'validation_faults_NOT_USED_FOR_THRESHOLD':cycle_valid,
        'test_faults':cycle_test,
        'train_recordings':['wltp_NF']+cycle_train,
        'calibration_recordings':['wltp_NF_2'],
        'test_recordings':['ftp75city2_NF']+cycle_test})
    for p in ret:
        ts=set(p['train_recordings']);cs=set(p['calibration_recordings']);zs=set(p['test_recordings'])
        assert not ts&cs and not ts&zs and not cs&zs
        assert p['train_nominal'] in ts and p['calibration_nominal'] in cs and p['test_nominal'] in zs
    return ret

def events_from_scores(time,score,threshold, persistence=PERSISTENCE, refractory_s=REFRACTORY_SECONDS):
    """One event after N consecutive above-threshold samples and refractory seconds.

    A continuously active anomaly cannot generate a second event at fault onset.
    """
    t=np.asarray(time,dtype=float);s=np.asarray(score,dtype=float)
    if len(t)!=len(s):raise ValueError('Time and score length differ')
    if len(t)>1 and np.any(np.diff(t)<=0):raise ValueError('Non-monotone time')
    if not np.isfinite(s).all():raise ValueError('Nonfinite anomaly score')
    x=s>threshold
    run=0;last_event=-np.inf;emitted=False;out=[]
    for i,flag in enumerate(x):
        if not flag:
            run=0;emitted=False;continue
        run+=1
        if run>=persistence and not emitted:
            # No double counting continuously active alarms; suppress triggers in cooldown.
            emitted=True
            if t[i]-last_event>=refractory_s:
                out.append(float(t[i]));last_event=t[i]
    return out

def duration_hours(session,stop_at=None):
    end=session.time[-1] if stop_at is None else min(stop_at, session.time[-1])
    return max(0.,float(end-session.time[0]))/3600.

def calibrate_threshold(session,score,budget=BUDGET_PER_HOUR):
    """Calibration intentionally accepts NO fault labels or fault recordings.
    Select minimum candidate that results in <= budget events/hr. If all candidates
    violate, use max(score)+epsilon, which may trivially disable detection.
    """
    if session.onset is not None:
        raise ValueError("Threshold calibration forbidden on fault/onset-labelled sessions")
    values=np.asarray(score,dtype=np.float64)
    if not np.isfinite(values).all() or len(values)!=len(session.time):raise ValueError('Invalid nominal scores')
    quantiles=np.r_[0.,np.linspace(.1,.99,90),np.linspace(.9901,.9999,99),1.]
    candidates=np.unique(np.quantile(values,quantiles))
    last=float(np.max(values));candidates=np.unique(np.r_[candidates,np.nextafter(last,np.inf)])
    hours=duration_hours(session)
    if hours<=0:raise ValueError('Nominal duration zero')
    for threshold in candidates:
        n=len(events_from_scores(session.time,values,float(threshold)))
        if n/hours<=budget:
            return {'threshold':float(threshold),'events_on_calibration':int(n),
                    'calibration_hours':hours,'calibration_alarm_rate':n/hours,
                    'target_alarm_events_per_hour':budget,
                    'calibration_can_establish_budget':False,
                    'reason':'Single nominal recording <1 hour: zero observed events required for <=1/h; not evidence of true 1/h false-alarm rate'}
    raise AssertionError('Unreachable threshold search')

def exact_poisson_rate_ci(count,hours,alpha=.05):
    if hours<=0:return [None,None]
    lo=0. if count==0 else .5*chi2.ppf(alpha/2,2*count)/hours
    hi=.5*chi2.ppf(1-alpha/2,2*(count+1))/hours
    return [float(lo),float(hi)]

def record_metrics(session,score,threshold):
    ev=events_from_scores(session.time,score,threshold)
    onset=session.onset
    if onset is None:
        hours=duration_hours(session)
        return {'recording':session.name,'cycle':session.cycle,'fault_family':'nominal','severity':'nominal',
            'fault_onset_s':None,'false_events':len(ev),'false_hours':hours,
            'false_alarms_per_hour':len(ev)/hours,'false_alarm_95pct_poisson_CI_per_hour':exact_poisson_rate_ci(len(ev),hours),
            'all_alarm_times_s':ev,'post_onset_event_times_s':[],
            'detected_within_60s':None,'first_post_onset_delay_s':None,'detected_ever_after_onset':None}
    early=[v for v in ev if v<onset]
    late=[v for v in ev if v>=onset]
    in_window=[v for v in late if v<=onset+DETECT_WINDOW_SECONDS]
    hours=duration_hours(session,stop_at=onset)
    return {'recording':session.name,'cycle':session.cycle,'fault_family':session.fault_type,
        'severity':severity(session.name),'fault_onset_s':float(onset),
        'false_events':len(early),'false_hours':hours,'false_alarms_per_hour':len(early)/hours,
        'false_alarm_95pct_poisson_CI_per_hour':exact_poisson_rate_ci(len(early),hours),
        'all_alarm_times_s':ev,'post_onset_event_times_s':late,
        'detected_within_60s':bool(in_window),
        'first_post_onset_delay_s':None if not late else float(late[0]-onset),
        'detected_ever_after_onset':bool(late)}
