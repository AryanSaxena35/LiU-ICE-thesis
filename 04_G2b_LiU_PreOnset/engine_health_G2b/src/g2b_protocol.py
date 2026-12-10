"""Pre-registered G2b protocol: event-based, strict recording-level separation.

The 1/h budget is an empirical CALIBRATION target, not an upper confidence
bound. Nominal-only and source-verified pre-onset segments are eligible.
Fault labels / post-onset signals never determine a threshold.
"""
from __future__ import annotations
from dataclasses import replace
from scipy.stats import chi2
import numpy as np
from src.liu import Session

SEED=20261120
PERSISTENCE_SAMPLES=10
REFRACTORY_SECONDS=30.0
BUDGET_PER_HOUR=1.0
MODEL_NAMES=['time_only','isolation_forest','random_forest','maf_rpm_map_throttle_residual']
NOMINAL=['ftp75city2_NF','wltp_NF','wltp_NF_2']

def severity(name):
    return 'nominal' if '_f_' not in name else name.rsplit('_',1)[-1]

def fault_partitions(info):
    """Hold out fault magnitudes 110/115, and leakage 6mm; 105 for calibration PRE-ONSET ONLY."""
    p={'train':[],'calibration':[],'test':[]}
    for m in info:
        if m['fault_family']=='nominal':continue
        n=m['session'];sev=severity(n)
        if sev in ('085','090','095','4mm'):dest='train'
        elif sev=='105':dest='calibration'
        elif sev in ('110','115','6mm'):dest='test'
        else:raise ValueError(f'Unexpected severity: {n}')
        p[dest].append(n)
    for k in p:p[k]=sorted(p[k])
    if [len(p[k]) for k in ('train','calibration','test')]!=[19,6,13]:raise AssertionError(p)
    return p

def build_folds(info):
    fp=fault_partitions(info)
    ordered=[('wltp_NF','wltp_NF_2','ftp75city2_NF'),
             ('ftp75city2_NF','wltp_NF_2','wltp_NF'),
             ('ftp75city2_NF','wltp_NF','wltp_NF_2')]
    result=[]
    for i,(train_n,cal_n,test_n) in enumerate(ordered,1):
        result.append({'id':f'LONO_{i}_{test_n}','protocol':'fault_magnitude_holdout',
            'train_nominal':[train_n],'train_faults':fp['train'],
            'calibration_nominal':[cal_n],'calibration_fault_preonsets':fp['calibration'],
            'test_nominal':[test_n],'test_faults':fp['test'],
            'calibration_fault_postonsets':'EXCLUDED',
            'split_note':'Each source recording contributes to EXACTLY one partition; calibration fault files contribute only pre-onset signals.'})
    mf={m['session']:m for m in info};wl=lambda ls:[n for n in ls if mf[n]['cycle']=='wltp']
    ftp_faults=sorted(m['session'] for m in info if m['cycle']=='ftp75city2' and m['fault_family']!='nominal')
    result.append({'id':'CYCLE_WLTP_to_FTP75','protocol':'cycle_holdout',
       'train_nominal':['wltp_NF'],'train_faults':wl(fp['train']),
       'calibration_nominal':['wltp_NF_2'],'calibration_fault_preonsets':wl(fp['calibration']),
       'test_nominal':['ftp75city2_NF'],'test_faults':ftp_faults,
       'calibration_fault_postonsets':'EXCLUDED',
       'split_note':'All FTP fault magnitudes held out; WLTP 105 pre-onset calibration only. No FTP calibration signals.'})
    for f in result:
        train=set(f['train_nominal']+f['train_faults']);cal=set(f['calibration_nominal']+f['calibration_fault_preonsets']);test=set(f['test_nominal']+f['test_faults'])
        if train&cal or train&test or cal&test:raise AssertionError(f'Overlapping recordings: {f["id"]}')
        if not test or not cal:raise AssertionError('Empty split')
    return result

def healthy_preonset(s:Session):
    if s.onset is None:raise ValueError('Requires source-verified fault onset')
    keep=s.time<s.onset
    if not keep.any():raise ValueError(f'No verified healthy segment for {s.name}')
    return replace(s, time=s.time[keep], x=s.x[keep],label=s.label[keep],onset=None)

def duration_hours(time):
    return max(0.,float(time[-1]-time[0])/3600) if len(time)>1 else 0.

def event_times(time,score,threshold,persistence=PERSISTENCE_SAMPLES,refractory=REFRACTORY_SECONDS):
    """Distinct ALARM STARTS: return both first abnormal sample and triggered sample.

    An anomaly beginning before a fault and triggering after onset is NOT a
    legitimate post-onset detection. This is deliberately conservative.
    """
    t=np.asarray(time,dtype=np.float64); sc=np.asarray(score,dtype=np.float64)
    if len(t)!=len(sc):raise ValueError('Lengths differ')
    if len(t)>1 and not np.all(np.diff(t)>0):raise ValueError('Non-monotonic time')
    if not np.isfinite(sc).all():raise ValueError('Non-finite score')
    marked=sc>threshold
    transitions=np.diff(np.r_[False,marked,False].astype(np.int8))
    starts=np.flatnonzero(transitions==1);ends=np.flatnonzero(transitions==-1)
    out=[];last=-np.inf
    for start,end in zip(starts,ends):
        if end-start<persistence:continue
        trigger=int(start+persistence-1)
        if t[trigger]-last>=refractory:
            out.append({'start_s':float(t[start]),'trigger_s':float(t[trigger])})
            last=t[trigger]
    return out

def exact_poisson_ci(n,h,alpha=.05):
    if h<=0:return [None,None]
    return [0. if n==0 else float(.5*chi2.ppf(alpha/2,2*n)/h),float(.5*chi2.ppf(1-alpha/2,2*(n+1))/h)]

def calibration_threshold(pool,budget=BUDGET_PER_HOUR):
    """Only healthy segments accepted; pool is list[tuple[Session, np.ndarray]].

    Pre-registered threshold grid: calibration-data score quantiles. Select
    lowest score threshold with <=1 event/hour on aggregate eligible duration.
    More stringent candidates can split alarm runs; we search the grid rather
    than relying on binary monotonicity.
    """
    if not pool:raise ValueError('Empty calibration pool')
    for s,score in pool:
        if s.onset is not None or np.any(s.label!=0):raise ValueError('Cannot calibrate with fault-labelled values')
        if len(score)!=s.n:raise ValueError('Score length mismatch')
    hours=sum(duration_hours(s.time) for s,_ in pool)
    if hours<=0:raise ValueError('Zero calibration time')
    values=np.concatenate([sc for _,sc in pool])
    qq=np.unique(np.r_[0.,np.linspace(.05,.95,91),np.linspace(.9505,.9995,99),.9999,.99999,1.])
    candidate=np.unique(np.r_[np.quantile(values,qq),np.nextafter(np.max(values),np.inf)])
    for thr in candidate:
        ne=sum(len(event_times(s.time,sc,float(thr))) for s,sc in pool)
        if ne/hours<=budget:
            return {'threshold':float(thr),'calibration_events':int(ne),
                'calibration_hours':hours,'calibration_rate_per_hour':ne/hours,
                'calibration_rate_95pct_poisson_ci':exact_poisson_ci(ne,hours),
                'nominal_only':True,'target_events_per_hour':budget,'calibration_recording_count':len(pool),
                'observed_budget_met':True,'upper_95pct_budget_certified':exact_poisson_ci(ne,hours)[1]<=budget,
                'threshold_at_or_above_calibration_max':bool(float(thr)>=float(np.max(values)))}
    raise AssertionError('No feasible calibration threshold')

def score_recording(s,score,thr):
    events=event_times(s.time,score,thr)
    if s.onset is None:
        dur=duration_hours(s.time);n=len(events)
        return {'recording':s.name,'cycle':s.cycle,'fault_family':'nominal','severity':'nominal',
                'onset_seconds':None,'events':events,'false_alarms':n,'healthy_hours':dur,
                'false_alarms_per_hour':n/dur if dur else None,'post_onset_detection':None,
                'detection_delay_seconds':None,'straddling_alarm_excluded':0,
                'post_onset_observation_seconds':None}
    early=[e for e in events if e['trigger_s']<s.onset]
    straddle=[e for e in events if e['start_s']<s.onset<=e['trigger_s']]
    late=[e for e in events if e['start_s']>=s.onset and e['trigger_s']>=s.onset]
    first=late[0]['trigger_s'] if late else None
    healthy_h=max(0.,s.onset-float(s.time[0]))/3600
    return {'recording':s.name,'cycle':s.cycle,'fault_family':s.fault_type,'severity':severity(s.name),
            'onset_seconds':float(s.onset),'events':events,'false_alarms':len(early),'healthy_hours':healthy_h,
            'false_alarms_per_hour':len(early)/healthy_h if healthy_h else None,
            'post_onset_detection':bool(late),
            'detection_delay_seconds':None if first is None else float(first-s.onset),
            'straddling_alarm_excluded':len(straddle),
            'post_onset_observation_seconds':float(s.time[-1]-s.onset)}

def aggregate(rows):
    f=[r for r in rows if r['onset_seconds'] is not None]
    healthy=[r for r in rows if r['onset_seconds'] is None]
    event_count=sum(r['false_alarms'] for r in rows);hrs=sum(r['healthy_hours'] for r in rows)
    only_n=sum(r['false_alarms'] for r in healthy); only_h=sum(r['healthy_hours'] for r in healthy)
    ds=np.array([r['detection_delay_seconds'] for r in f if r['detection_delay_seconds'] is not None],dtype=float)
    dist={'count_detected':len(ds),'count_missed':len(f)-len(ds),'min':None,'p10':None,'p25':None,
          'median':None,'p75':None,'p90':None,'max':None,'values_seconds':ds.tolist(),
          'censoring_note':'Delays are conditional on detection. Missed faults right-censored at recording end; always report together with misses.'}
    if len(ds):
        for key,p in [('min',0),('p10',10),('p25',25),('median',50),('p75',75),('p90',90),('max',100)]:dist[key]=float(np.percentile(ds,p))
    return {'faults_tested':len(f),'faults_detected':len(ds),'faults_missed':len(f)-len(ds),
            'event_detection_rate':len(ds)/len(f) if f else None,'detection_delay_distribution_seconds':dist,
            'all_verified_healthy_false_events':event_count,'all_verified_healthy_hours':hrs,
            'all_healthy_false_alarms_per_hour':event_count/hrs if hrs else None,
            'all_healthy_rate_95pct_poisson_ci':exact_poisson_ci(event_count,hrs),
            'heldout_nominal_false_events':only_n,'heldout_nominal_hours':only_h,
            'heldout_nominal_false_alarms_per_hour':only_n/only_h if only_h else None,
            'heldout_nominal_rate_95pct_poisson_ci':exact_poisson_ci(only_n,only_h),
            'straddling_events_excluded':sum(r['straddling_alarm_excluded'] for r in f)}
