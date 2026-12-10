import sys,os,unittest,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.liu import inventory,make_split,metadata_from_zip
from src.evaluation import metrics,persistent_alerts,event_metrics
import zipfile

class IntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.zip_path=Path(os.getenv('LIU_ZIP',str(ROOT.parent/'trainingdata.zip')))
        if not cls.zip_path.exists(): raise unittest.SkipTest('Raw LiU archive not provided; set LIU_ZIP')
        cls.info=inventory(cls.zip_path)
    def test_41_and_38(self):
        self.assertEqual(len(self.info),41)
        self.assertEqual(sum(m['onset_seconds'] is not None for m in self.info),38)
    def test_intake_leak_onset(self):
        times={m['session']:m['onset_seconds'] for m in self.info}
        self.assertEqual(times['wltp_f_iml_4mm'],118.50)
        self.assertEqual(times['wltp_f_iml_6mm'],117.55)
        self.assertEqual(times['wltp_f_pim_090'],190.0)
    def test_split_disjoint(self):
        p=make_split(self.info)['splits']; sets=list(map(set,p.values()))
        self.assertEqual(sum(len(s) for s in sets),41)
        self.assertEqual(len(set.union(*sets)),41)
        self.assertTrue(all(not (sets[i]&sets[j]) for i in range(3) for j in range(i+1,3)))
    def test_trivial_baseline(self):
        y=np.array([0]*50+[1]*950)
        m=metrics(y,np.ones(len(y),dtype=np.uint8))
        self.assertGreater(m['fault_f1'],0.97)
        self.assertEqual(m['normal_recall'],0)
    def test_persistence(self):
        p=np.array([0,1,1,0,1,1,1,0,0]); a=persistent_alerts(p,3)
        self.assertEqual(a.tolist(),[0,0,0,0,0,0,1,0,0])
if __name__=='__main__':unittest.main(verbosity=2)
