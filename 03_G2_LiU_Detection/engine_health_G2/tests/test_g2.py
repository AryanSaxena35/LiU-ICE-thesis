import sys,unittest,os,json,joblib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from src.liu import inventory
from src.protocol import make_rotations,events_from_scores,calibrate_threshold,record_metrics,exact_poisson_rate_ci
from dataclasses import dataclass
ARCHIVE=Path(os.environ.get('LIU_ICE_ZIP',str(Path(__file__).resolve().parents[2]/'trainingdata.zip')))
ROOT=Path(__file__).resolve().parents[1]
@dataclass
class S:
    time:np.ndarray
    onset:float|None=None
    name:str='mock'
    cycle:str='wltp'
    fault_type:str='pic'
class G2(unittest.TestCase):
    @unittest.skipUnless(ARCHIVE.exists(), "Original LiU-ICE ZIP not provided; set LIU_ICE_ZIP")
    def test_manifest_complete(self):
        p=inventory(ARCHIVE)
        self.assertEqual(len(p),41)
        self.assertEqual(sum(m['onset_seconds'] is not None for m in p),38)
        onset={m['session']:m['onset_seconds'] for m in p}
        self.assertEqual(onset['wltp_f_iml_4mm'],118.5)
        self.assertEqual(onset['wltp_f_iml_6mm'],117.55)
    @unittest.skipUnless(ARCHIVE.exists(), "Original LiU-ICE ZIP not provided; set LIU_ICE_ZIP")
    def test_splits_no_overlap_and_magnitude(self):
        folds=make_rotations(inventory(ARCHIVE))
        self.assertEqual(len(folds),4)
        for f in folds:
            a,b,c=map(lambda k:set(f[k]),('train_recordings','calibration_recordings','test_recordings'))
            self.assertFalse(a&b|a&c|b&c)
        for f in folds[:3]:
            self.assertEqual(len(f['train_faults']),19)
            self.assertEqual(len(f['test_faults']),13)
            self.assertTrue(all(x.rsplit('_',1)[-1] in ('085','090','095','4mm') for x in f['train_faults']))
            self.assertTrue(all(x.rsplit('_',1)[-1] in ('110','115','6mm') for x in f['test_faults']))
        self.assertTrue(all(n.startswith('ftp75city2_') for n in folds[3]['test_recordings']))
        self.assertTrue(all(n.startswith('wltp_') for n in folds[3]['train_recordings']))
    def test_event_post_onset_only(self):
        s=S(time=np.arange(0,120,.05),onset=60.,name='wltp_f_pic_095')
        scores=np.zeros(len(s.time));scores[(s.time>=50)&(s.time<55)]=1
        m=record_metrics(s,scores,.5)
        self.assertGreater(m['false_events'],0)
        self.assertFalse(m['detected_within_60s'])
        self.assertIsNone(m['first_post_onset_delay_s'])
    def test_post_onset_detection_latency(self):
        s=S(time=np.arange(0,120,.05),onset=60.,name='wltp_f_pic_095')
        scores=np.zeros(len(s.time));scores[(s.time>=61)&(s.time<70)]=1
        m=record_metrics(s,scores,.5)
        self.assertTrue(m['detected_within_60s'])
        self.assertTrue(1.4 <= m['first_post_onset_delay_s'] <= 1.55)
    def test_pre_onset_alert_continuity_is_not_detection(self):
        s=S(time=np.arange(0,120,.05),onset=60.,name='wltp_f_pic_095')
        scores=np.zeros(len(s.time));scores[(s.time>=55)&(s.time<75)]=1
        m=record_metrics(s,scores,.5)
        self.assertFalse(m['detected_within_60s'])
        self.assertGreater(m['false_events'],0)
    def test_nominal_only_threshold_with_budget(self):
        s=S(time=np.arange(0,1800,.05),onset=None,name='wltp_NF')
        scores=np.ones(len(s.time));scores[::40]=2
        q=calibrate_threshold(s,scores)
        e=events_from_scores(s.time,scores,q['threshold'])
        self.assertLessEqual(len(e)/(1800/3600),1)
        self.assertTrue(q['calibration_can_establish_budget'] is False)
    def test_calibration_rejects_fault_session(self):
        s=S(time=np.arange(0,60,.05),onset=20.,name="wltp_f_pic_095")
        with self.assertRaises(ValueError):calibrate_threshold(s,np.zeros(len(s.time)))
    def test_poisson_ci_when_zero(self):
        low,high=exact_poisson_rate_ci(0,.5)
        self.assertEqual(low,0.)
        self.assertGreater(high,1.)
    def test_executed_artifacts_and_calibration(self):
        filename=ROOT/"reports/G2_executed_metrics.json"
        self.assertTrue(filename.exists())
        obj=json.loads(filename.read_text())
        self.assertEqual(obj["execution_status"],"EXECUTED")
        self.assertEqual(len(obj["lono_folds"]),4)
        for f in obj["lono_folds"]:
            self.assertNotEqual(f["train_nominal"],f["calibration_nominal"])
            self.assertNotEqual(f["calibration_nominal"],f["heldout_nominal"])
            art=ROOT/f["model_artifact"]
            self.assertTrue(art.exists(),art)
            x=joblib.load(art)
            self.assertIsNotNone(x.rf)
            for m in obj["model_names"]:
                v=f["models"][m]["threshold"]
                self.assertLessEqual(v["calibration_alarm_rate"],1.0)
                self.assertEqual(v["events_on_calibration"],0)
                self.assertGreater(f["models"][m]["aggregate"]["fault_recordings"],0)
    def test_time_only_needed_for_all_models(self):
        from scripts.run_g2 import MODEL_NAMES
        self.assertEqual(set(MODEL_NAMES),{'time_only','isolation_forest','random_forest','maf_rpm_map_residual'})
if __name__=='__main__':unittest.main()
