import sys,unittest,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.temporal import WindowDataset,CausalCNN,GRUDetector
from src.liu import Session
from sklearn.preprocessing import StandardScaler
class TemporalTests(unittest.TestCase):
    def setUp(self):
        self.a=Session('a','x','nominal',None,np.arange(10)*.05,np.arange(100,dtype=np.float32).reshape(10,10),np.zeros(10,dtype=np.uint8))
        self.b=Session('b','x','fault',.1,np.arange(8)*.05,np.arange(80,dtype=np.float32).reshape(8,10)+1000,np.ones(8,dtype=np.uint8))
        self.ds=WindowDataset({'a':self.a,'b':self.b},['a','b'],StandardScaler().fit(self.a.x),window=4,stride=1)
    def test_no_windows_cross_sessions(self):
        self.assertEqual(len(self.ds),(10-3)+(8-3))
        for i in range(len(self.ds)):
            x,y=self.ds[i]
            name,t,label=self.ds.provenance(i)
            self.assertEqual(int(y.item()),label)
            self.assertEqual(x.shape,(4,10))
            # numpy source indexing must stay inside its own recording
            self.assertIn(name,{'a','b'})
    def test_causal_model_shapes(self):
        import torch
        for model in [CausalCNN(10),GRUDetector(10)]:
            out=model(torch.zeros((2,20,10)))
            self.assertEqual(tuple(out.shape),(2,))
    def test_causality(self):
        import torch
        torch.manual_seed(0)
        model=CausalCNN(10).eval()
        a=torch.randn(1,20,10);b=a.clone();b[:,0,0]+=1e5
        # CNN receptive field is last 5 steps; earliest value must not influence output
        with torch.no_grad():self.assertAlmostEqual(float(model(a).item()),float(model(b).item()),places=5)
if __name__=='__main__':unittest.main()
