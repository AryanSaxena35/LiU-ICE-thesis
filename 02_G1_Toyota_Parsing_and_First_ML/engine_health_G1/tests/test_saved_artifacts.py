import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import joblib,torch
from src.temporal import CausalCNN,GRUDetector
class SavedArtifactTests(unittest.TestCase):
 def test_classical_models_load(self):
  for f in ['liu_iforest.joblib','liu_rf.joblib','liu_scaler.joblib']:
   p=ROOT/'artifacts/models'/f
   self.assertTrue(p.is_file(),str(p))
   self.assertIsNotNone(joblib.load(p))
 def test_dl_checkpoints_load(self):
  for name,cls in [('cnn',CausalCNN),('gru',GRUDetector)]:
   p=ROOT/f'artifacts/models/liu_{name}.pth'
   self.assertTrue(p.is_file(),str(p))
   ckpt=torch.load(p,map_location='cpu',weights_only=True)
   net=cls(10);net.load_state_dict(ckpt['state_dict']);net.eval()
   with torch.inference_mode():
    y=net(torch.zeros((1,20,10)))
   self.assertTrue(torch.isfinite(y).all())
if __name__=='__main__':unittest.main()
