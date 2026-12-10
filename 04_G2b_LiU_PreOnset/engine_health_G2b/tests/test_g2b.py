"""G2b protocol tests; no Toyota/VED imports; run with -m unittest discover."""
import os, sys, json, unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.liu import inventory,load_sessions,Session
from src.g2b_protocol import (build_folds,healthy_preonset,event_times,score_recording,
    calibration_threshold,exact_poisson_ci,aggregate)
from src.g2b_models import airpath_features,G2bModels

class ProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive=Path(os.environ.get('LIU_DATA_ZIP','/mnt/data/trainingdata.zip'))
        cls.info=inventory(cls.archive)
        cls.s=load_sessions(cls.archive)
        cls.folds=build_folds(cls.info)
    def test_41_recordings_38_onsets(self):
        self.assertEqual(len(self.info),41)
        self.assertEqual(sum(m['onset_seconds'] is not None for m in self.info),38)
        self.assertEqual(self.s['wltp_f_iml_4mm'].onset,118.5)
        self.assertEqual(self.s['wltp_f_iml_6mm'].onset,117.55)
        self.assertEqual(self.s['wltp_f_pim_090'].onset,190.0)
    def test_group_splits_no_source_overlap(self):
        self.assertEqual(len(self.folds),4)
        for f in self.folds:
            a=set(f['train_nominal']+f['train_faults']);b=set(f['calibration_nominal']+f['calibration_fault_preonsets']);c=set(f['test_nominal']+f['test_faults'])
            self.assertFalse(a&b or a&c or b&c)
    def test_exact_magnitude_partition(self):
        for f in self.folds[:3]:
            self.assertEqual((len(f['train_faults']),len(f['calibration_fault_preonsets']),len(f['test_faults'])),(19,6,13))
            self.assertIn('wltp_f_iml_4mm',f['train_faults'])
            self.assertIn('wltp_f_iml_6mm',f['test_faults'])
    def test_nominal_test_rotations(self):
        self.assertEqual(set(f['test_nominal'][0] for f in self.folds[:3]),{'wltp_NF','wltp_NF_2','ftp75city2_NF'})
    def test_preonset_only(self):
        s=self.s['wltp_f_pim_090'];t=healthy_preonset(s)
        self.assertTrue(np.all(t.time<190.0));self.assertTrue(np.all(t.label==0));self.assertIsNone(t.onset)
    def test_preonset_reject_nominal(self):
        with self.assertRaises(ValueError):healthy_preonset(self.s['wltp_NF'])
    def test_calibration_disallows_faults(self):
        s=self.s['wltp_f_iml_4mm']
        with self.assertRaises(ValueError):calibration_threshold([(s,np.zeros(s.n))])
    def test_calibration_observed_budget(self):
        s=self.s['ftp75city2_NF'];score=np.arange(s.n,dtype=float)
        c=calibration_threshold([(s,score)])
        self.assertLessEqual(c['calibration_rate_per_hour'],1.0)
        self.assertTrue(c['nominal_only'])
    def test_event_is_recording_local_and_consecutive(self):
        t=np.arange(80,dtype=float)/20
        score=np.r_[np.zeros(10),np.ones(12),np.zeros(25),np.ones(12),np.zeros(21)]
        ev=event_times(t,score,.5,refractory=0)
        self.assertEqual(len(ev),2)
        self.assertAlmostEqual(ev[0]['start_s'],.5)
        self.assertAlmostEqual(ev[0]['trigger_s'],.95)
    def test_preonset_event_not_detected(self):
        t=np.arange(100)/20
        s=Session('trial','wltp','pic',2.,t,np.zeros((100,10),np.float32),(t>=2).astype(np.uint8))
        # score begins before fault and triggers after onset
        score=np.r_[np.zeros(34),np.ones(66)]
        m=score_recording(s,score,.5)
        self.assertFalse(m['post_onset_detection'])
        self.assertEqual(m['straddling_alarm_excluded'],1)
    def test_postonset_event_correct_delay(self):
        t=np.arange(100)/20
        s=Session('trial','wltp','pic',2.,t,np.zeros((100,10),np.float32),(t>=2).astype(np.uint8))
        score=np.r_[np.zeros(44),np.ones(56)]
        m=score_recording(s,score,.5)
        self.assertTrue(m['post_onset_detection'])
        self.assertAlmostEqual(m['detection_delay_seconds'],(44+9)/20-2.0)
    def test_delay_distribution_counts_misses(self):
        t=np.arange(100)/20
        s=Session('trial','wltp','pic',2.,t,np.zeros((100,10),np.float32),(t>=2).astype(np.uint8))
        a=score_recording(s,np.zeros(100),.5)
        b=score_recording(s,np.r_[np.zeros(44),np.ones(56)],.5)
        summary=aggregate([a,b])
        self.assertEqual((summary['faults_detected'],summary['faults_missed']),(1,1))
        self.assertEqual(len(summary['detection_delay_distribution_seconds']['values_seconds']),1)
    def test_poisson_zero_not_zero_upper_bound(self):
        self.assertGreater(exact_poisson_ci(0,1.)[1],3.0)
    def test_residual_uses_throttle(self):
        x=np.ones((2,10),np.float32)
        from src.g2b_models import THROTTLE
        a=airpath_features(x);x[:,THROTTLE]=3.
        b=airpath_features(x)
        self.assertEqual(a.shape,(2,6));self.assertFalse(np.allclose(a,b))
    def test_executed_artifacts_if_present(self):
        metrics=ROOT/'reports/G2b_executed_metrics.json'
        if not metrics.exists():self.skipTest('Results not yet executed')
        payload=json.loads(metrics.read_text())
        if payload['execution_status']!='EXECUTED':self.skipTest('Results in-progress')
        self.assertEqual(len(payload['folds']),4)
        for fold in payload['folds']:
            for name,obs in fold['models'].items():
                self.assertLessEqual(obs['threshold']['calibration_rate_per_hour'],1.)
                self.assertEqual(obs['test_aggregate']['faults_tested'],len(fold['test_sources'])-1)
            self.assertTrue((ROOT/fold['model_artifact']).exists())
        self.assertTrue((ROOT/'reports/G2b_MAF_residual_distribution.png').exists())

if __name__=='__main__':unittest.main()
