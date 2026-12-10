"""Read-only inference replay for original LiU CSVs, no retraining or vehicle control."""
import argparse,csv,json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
import joblib,numpy as np,torch
from torch.utils.data import DataLoader
from src.liu import inventory,load_sessions,FEATURES
from src.temporal import WindowDataset,CausalCNN,GRUDetector
from src.evaluation import event_metrics

def main():
 p=argparse.ArgumentParser();p.add_argument('--data-zip',required=True)
 p.add_argument('--session',default='ftp75city2_NF');p.add_argument('--model',choices=['random_forest','isolation_forest','cnn','gru'],default='random_forest')
 p.add_argument('--output',default='reports/replay_predictions.csv')
 a=p.parse_args();sessions=load_sessions(a.data_zip,{a.session});s=sessions[a.session]
 scaler=joblib.load(root/'artifacts/models/liu_scaler.joblib')
 if a.model in ['random_forest','isolation_forest']:
  d=json.loads((root/'reports/liu_classical_metrics.json').read_text())
  threshold=d['models'][a.model]['threshold'];x=scaler.transform(s.x)
  if a.model=='random_forest':
   clf=joblib.load(root/'artifacts/models/liu_rf.joblib');score=clf.predict_proba(x)[:,1]
  else:
   clf=joblib.load(root/'artifacts/models/liu_iforest.joblib');score=-clf.decision_function(x)
  t=s.time;label=s.label; persistence=10
 else:
  d=json.loads((root/'reports/liu_dl_metrics.json').read_text());threshold=d['dl_models'][a.model]['validation_threshold']
  saved=torch.load(root/f'artifacts/models/liu_{a.model}.pth',map_location='cpu',weights_only=True)
  cls=CausalCNN if a.model=='cnn' else GRUDetector
  model=cls(len(FEATURES));model.load_state_dict(saved['state_dict']);model.eval()
  ds=WindowDataset(sessions,[s.name],scaler,window=20,stride=5)
  loader=DataLoader(ds,batch_size=512,shuffle=False,num_workers=0)
  scores=[]
  with torch.inference_mode():
   for x,y in loader:scores.append(torch.sigmoid(model(x)).numpy())
  score=np.concatenate(scores);t=np.array([ds.provenance(i)[1] for i in range(len(ds))]);label=np.array([ds.provenance(i)[2] for i in range(len(ds))]);persistence=2
 pred=np.asarray(score>=threshold,dtype=np.uint8)
 from types import SimpleNamespace
 record=SimpleNamespace(name=s.name,fault_type=s.fault_type,onset=s.onset,time=t)
 summary=event_metrics(record,pred,minimum_samples=persistence)
 output=Path(a.output)
 if not output.is_absolute():output=root/output
 output.parent.mkdir(parents=True,exist_ok=True)
 with output.open('w',newline='') as f:
  writer=csv.writer(f);writer.writerow(['session','time_s','model','score','alert','ground_truth_label_for_research_evaluation_only'])
  writer.writerows(zip([s.name]*len(t),t,[a.model]*len(t),score,pred,label))
 print(json.dumps({'output':str(output),'rows':len(t),'threshold':threshold,'event_summary':summary},indent=2))
if __name__=='__main__':main()
