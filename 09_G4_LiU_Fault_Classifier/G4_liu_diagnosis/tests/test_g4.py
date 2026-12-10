import csv,json,sys,unittest
from pathlib import Path
import numpy as np, joblib, torch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.liu import inventory,load_sessions,RAW_COLUMNS,FEATURES
from src.g4 import FAMILIES,MAGNITUDES,make_splits,magnitude,post_samples,stable_correct_delay,G2ExpandedResiduals,TinyCNN,make_windows

class G4Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import os
        archive=Path(os.environ.get('LIU_ICE_DATA_ZIP','/mnt/data/trainingdata.zip'))
        cls.arc=archive if archive.exists() else None
        cls.report=json.loads((ROOT/'reports/G4_execution_summary.json').read_text())
        cls.splits=json.loads((ROOT/'reports/G4_exact_recording_splits.json').read_text())
        cls.rows=list(csv.DictReader((ROOT/'reports/G4_per_recording_postonset.csv').read_text().splitlines()))
        cls.folds={f['id']:f for f in cls.splits}
        cls.sessions=load_sessions(archive) if archive.exists() else None
    def test_01_n_recordings(self):
        self.assertEqual(len(self.report['sensors']),10)
        self.assertEqual(len(self.report['folds']),6)
        if self.sessions: self.assertEqual(len(self.sessions),41)
    def test_02_no_time_feature(self):
        self.assertNotIn('time',FEATURES)
        self.assertEqual(len(FEATURES),10)
    def test_03_strict_disjoint(self):
        for f in self.splits:
            a,b,c=(set(f[k]) for k in ('train','valid','test'))
            self.assertFalse(a&b or a&c or b&c)
            self.assertEqual(len(a|b|c),38)
    def test_04_leave_magnitude_out(self):
        for f in self.splits:
            mag=f['holdout_magnitude']
            self.assertEqual(len([x for x in f['test'] if magnitude(x)==mag]),6)
            self.assertFalse(any(magnitude(n)==mag for n in f['train']+f['valid']))
            self.assertEqual(len([x for x in f['test'] if 'iml' in x]),1)
            self.assertEqual(len(f['test']),7)
    def test_05_not_cross_recording_windows(self):
        if not self.sessions:self.skipTest('original dataset not mounted')
        s=self.sessions['wltp_f_iml_4mm']
        idx=post_samples(s,step=10)
        self.assertTrue(np.all(s.time[idx] >=s.onset))
        X,t=make_windows(s, __import__('sklearn.preprocessing',fromlist=['StandardScaler']).StandardScaler().fit(s.x[:300]))
        self.assertEqual(len(t),len(idx)-19)
        self.assertEqual(X.shape[1],20)
        self.assertGreaterEqual(float(t.min()),float(s.onset))
    def test_06_stability_confirmation_time(self):
        t=np.arange(120.,141.,1.); p=np.array(['pic']*len(t))
        self.assertEqual(stable_correct_delay(t,p,'pic',120.,10.),10.)
        self.assertIsNone(stable_correct_delay(t,['waf']*len(t),'pic',120.))
    def test_07_replayed_all_folds(self):
        self.assertEqual(len(self.rows),6*7*5)
        for f in self.folds:
            for model in ('RF_10','RF_10_plus_residual','Tiny_CNN','Majority_class','Random_uniform_per_recording'):
                self.assertEqual(sum(row['fold']==f and row['model']==model for row in self.rows),7)
    def test_08_only_post_onset_metrics(self):
        for r in self.rows:
            self.assertGreater(int(r['post_onset_windows']),0)
            d=r['stable_correct_delay_seconds']
            if d:self.assertGreaterEqual(float(d),0.)
    def test_09_model_checkpoint_load(self):
        for f in self.folds:
            b=joblib.load(ROOT/'artifacts'/f'{f}_RF10.joblib')
            r=joblib.load(ROOT/'artifacts'/f'{f}_RF10_residual.joblib')
            c=torch.load(ROOT/'artifacts'/f'{f}_tinyCNN.pth',map_location='cpu',weights_only=False)
            self.assertEqual(len(b['features']),10)
            self.assertEqual(len(r['residual'].healthy_fit_recordings),len(self.folds[f]['train']))
            self.assertEqual(len(c['train_recordings']),len(self.folds[f]['train']))
            self.assertEqual(len(c['losses']),3)
    def test_10_residual_fit_no_test_recording(self):
        for f in self.folds:
            r=joblib.load(ROOT/'artifacts'/f'{f}_RF10_residual.joblib')
            self.assertEqual(set(r['residual'].healthy_fit_recordings),set(self.folds[f]['train']))
            self.assertFalse(set(r['residual'].healthy_fit_recordings)&set(self.folds[f]['test']))
    def test_11_unknown_threshold_heldout(self):
        splits=json.loads((ROOT/'reports/G4_unknown_family_splits.json').read_text())
        for f in splits:
            self.assertFalse(set(f['train'])&set(f['calibration_known']))
            self.assertFalse(set(f['train'])&set(f['unknown_test']))
            self.assertFalse(set(f['calibration_known'])&set(f['unknown_test']))
    def test_12_source_inventory(self):
        if not self.arc:self.skipTest('original dataset not mounted')
        s=inventory(self.arc)
        self.assertEqual(len(s),41)
        self.assertEqual(sum(x['fault_family']=='iml' for x in s),2)
        self.assertEqual(sum(x['fault_family']=='nominal' for x in s),3)
    def test_13_checkpoint_reproduces_recording_vote(self):
        if not self.sessions:self.skipTest('original dataset not mounted')
        from scripts.run_g4 import pred_rf
        from src.g4 import vote,predict_cnn
        from sklearn.preprocessing import StandardScaler
        f=self.splits[0]; s=self.sessions[f['test'][0]]; f_id=f['id']
        b=joblib.load(ROOT/'artifacts'/f'{f_id}_RF10.joblib')
        t,p,classes=pred_rf(s,b['model'],b['scaler'])
        pred=vote(classes[p.argmax(axis=1)],p,classes)
        row=next(x for x in self.rows if x['fold']==f_id and x['model']=='RF_10' and x['recording']==s.name)
        self.assertEqual(row['predicted_family'],pred)
        c=torch.load(ROOT/'artifacts'/f'{f_id}_tinyCNN.pth',map_location='cpu',weights_only=False)
        net=TinyCNN();net.load_state_dict(c['state_dict']);sc=StandardScaler();sc.mean_=np.array(c['scaler_mean']);sc.scale_=np.array(c['scaler_scale']);sc.n_features_in_=10
        tc,pc=predict_cnn(s,net,sc)
        self.assertTrue(np.allclose(t,tc))
        predc=vote(np.array(FAMILIES)[pc.argmax(axis=1)],pc,np.array(FAMILIES))
        rowc=next(x for x in self.rows if x['fold']==f_id and x['model']=='Tiny_CNN' and x['recording']==s.name)
        self.assertEqual(rowc['predicted_family'],predc)
if __name__=='__main__':unittest.main()
