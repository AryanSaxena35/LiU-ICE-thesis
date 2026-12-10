import json,os,unittest
from pathlib import Path
import numpy as np,joblib
from src.liu import FEATURES,RAW_COLUMNS,inventory,load_sessions
from src.g2b_protocol import build_folds,score_recording
from src.expanded_residuals import ExpandedMAFPIMResidual
P=Path(__file__).resolve().parents[1]

class VerifyG2Followup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r=json.loads((P/'reports/expanded_full_sensor_metrics.json').read_text())
        cls.raw=os.environ.get('LIU_DATA_ZIP','')
    def test_status_four_folds(self):
        self.assertEqual(self.r['status'],'EXECUTED')
        self.assertEqual(len(self.r['folds']),4)
        self.assertEqual(len(self.r['sensor_columns']),10)
    def test_ten_raw_signal_columns(self):
        self.assertEqual(RAW_COLUMNS[0],'time')
        self.assertEqual(FEATURES,RAW_COLUMNS[1:])
        self.assertNotIn('time',FEATURES)
    def test_recordings_disjoint(self):
        for f in self.r['folds']:
            a=set(f['train_nominal']+f['train_faults']);b=set(f['calibration_nominal']+f['calibration_fault_preonsets']);c=set(f['test_nominal']+f['test_faults'])
            self.assertFalse(a&b or a&c or b&c)
    def test_rf_checkpoints_unchanged(self):
        import hashlib
        for f in self.r['folds']:
            p=P/'artifacts/models'/f"{f['id']}_G2b_models.joblib"
            with open(p,'rb') as fh:
                h=hashlib.file_digest(fh,'sha256').hexdigest()
            self.assertEqual(h,f['rf_original_model_sha256'])
            original=joblib.load(p)
            self.assertEqual(original.rf.n_features_in_,10)
            self.assertEqual(original.sensor_scaler.n_features_in_,10)
    def test_residuals_exclude_targets(self):
        for f in self.r['folds']:
            p=P/'artifacts/models'/f"{f['id']}_MAF_PIM_expanded_residuals.joblib"
            model=joblib.load(p)
            for d in model.describe().values():
                self.assertEqual(len(d['predictors']),9)
                self.assertNotIn(d['target'],d['predictors'])
                self.assertEqual(set(d['predictors']+[d['target']]),set(FEATURES))
    def test_healthy_only_threshold_and_budget(self):
        for f in self.r['folds']:
            for m in f['models'].values():
                c=m['threshold'];self.assertTrue(c['nominal_only'])
                self.assertLessEqual(c['calibration_rate_per_hour'],1.0)
                self.assertGreater(c['calibration_hours'],0)
    def test_no_prealarm_counted_as_fault(self):
        # Detection delay is defined from the first event that STARTS after source onset.
        for f in self.r['folds']:
            for m in f['models'].values():
                a=m['test_aggregate']
                self.assertEqual(a['faults_detected']+a['faults_missed'],a['faults_tested'])
                self.assertTrue(all(d>=0 for d in a['detection_delay_distribution_seconds']['values_seconds']))
    def test_family_denominators(self):
        for f in self.r['folds']:
            for m in f['models'].values():
                fam=m['by_fault_family'];den=sum(len(fam.get(k,[])) for k in ('pic','pim','waf','iml'))
                self.assertEqual(den,m['test_aggregate']['faults_tested'])
    def test_rf_and_time_baselines_reproduce_g2b(self):
        ref=json.loads((P/'reports/reference_G2b_executed_metrics.json').read_text())
        for now,prior in zip(self.r['folds'],ref['folds']):
            self.assertEqual(now['id'],prior['fold'])
            for model in ('random_forest','time_only'):
                a=now['models'][model]['test_aggregate']
                b=prior['models'][model]['test_aggregate']
                self.assertEqual(a['faults_detected'],b['faults_detected'])
                self.assertAlmostEqual(a['all_healthy_false_alarms_per_hour'],b['all_healthy_false_alarms_per_hour'])
                self.assertAlmostEqual(now['models'][model]['threshold']['threshold'],prior['models'][model]['threshold']['threshold'])

    def test_source_onsets_if_attached(self):
        if not self.raw or not Path(self.raw).exists():self.skipTest('Set LIU_DATA_ZIP for source verification')
        info=inventory(self.raw)
        self.assertEqual(len(info),41)
        self.assertEqual(sum(r['onset_seconds'] is not None for r in info),38)
        self.assertEqual(len(build_folds(info)),4)

if __name__=='__main__':unittest.main()
