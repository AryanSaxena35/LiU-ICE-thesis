"""Binary evaluation with explicit sample metrics and separate event-level alerts."""
import numpy as np
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support, balanced_accuracy_score, average_precision_score, roc_auc_score

def metrics(y, predicted, score=None):
    y=np.asarray(y,dtype=np.uint8)
    predicted=np.asarray(predicted,dtype=np.uint8)
    cm=confusion_matrix(y,predicted,labels=[0,1])
    p,r,f,_=precision_recall_fscore_support(y,predicted,labels=[0,1],zero_division=0)
    output={"samples":int(len(y)),"fault_prevalence":float(y.mean()),
            "tn":int(cm[0,0]),"fp":int(cm[0,1]),"fn":int(cm[1,0]),"tp":int(cm[1,1]),
            "normal_precision":float(p[0]),"normal_recall":float(r[0]),"normal_f1":float(f[0]),
            "fault_precision":float(p[1]),"fault_recall":float(r[1]),"fault_f1":float(f[1]),
            "macro_f1":float(f.mean()),"balanced_accuracy":float(balanced_accuracy_score(y,predicted))}
    if score is not None and len(np.unique(y))==2:
        output['average_precision']=float(average_precision_score(y,score))
        output['roc_auc']=float(roc_auc_score(y,score))
    return output

def persistent_alerts(pred, minimum_samples=10):
    """Alerts turn on only after N consecutive positive samples; off when negative.
    This is intentionally fixed a priori, rather than tuned on test data.
    """
    pred=np.asarray(pred,dtype=np.uint8)
    alarm=np.zeros_like(pred)
    run=0
    for i,v in enumerate(pred):
        if v: run+=1
        else: run=0
        if run>=minimum_samples: alarm[i]=1
    return alarm

def event_metrics(session, pred, minimum_samples=10, detect_window_seconds=60.0):
    alert=persistent_alerts(pred,minimum_samples)
    starts=np.flatnonzero((alert==1)&(np.r_[0,alert[:-1]]==0))
    start_times=session.time[starts]
    if session.onset is None:
        normal_hours=max((session.time[-1]-session.time[0])/3600,1e-12)
        return {'session':session.name,'fault_type':'nominal','nominal_alarm_events':int(len(starts)),
                'nominal_hours':float(normal_hours),'nominal_alarm_events_per_hour':float(len(starts)/normal_hours),
                'detected_within_60s':None,'latency_seconds':None}
    onset=session.onset
    early=start_times[start_times<onset]
    pre_h=max((onset-session.time[0])/3600,1e-12)
    new_after=start_times[(start_times>=onset)&(start_times<=onset+detect_window_seconds)]
    detected=len(new_after)>0
    return {'session':session.name,'fault_type':session.fault_type,'onset_seconds':float(onset),
            'pre_fault_alarm_events':int(len(early)),'pre_fault_hours':float(pre_h),
            'pre_fault_alarm_events_per_hour':float(len(early)/pre_h),
            'detected_within_60s':bool(detected),
            'latency_seconds':float(new_after[0]-onset) if detected else None,
            'alarm_active_at_onset':bool(alert[np.searchsorted(session.time,onset)]) if np.searchsorted(session.time,onset)<len(alert) else False}
