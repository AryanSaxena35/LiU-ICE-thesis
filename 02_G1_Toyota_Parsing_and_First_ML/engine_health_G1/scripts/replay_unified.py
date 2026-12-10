"""Replay raw Toyota/LiU ZIP recordings or one extracted VED CSV through domain-safe registry."""
from __future__ import annotations
import argparse,sys,json,zipfile
from pathlib import Path
import pandas as pd
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
from src.inference import infer

def main():
    p=argparse.ArgumentParser();p.add_argument('--dataset',choices=['toyota','ved','liu'],required=True)
    p.add_argument('--data-zip');p.add_argument('--session');p.add_argument('--csv');p.add_argument('--vehicle-id',type=int)
    p.add_argument('--output',required=True)
    args=p.parse_args()
    if args.csv:
        df=pd.read_csv(args.csv)
    else:
        if not args.data_zip or not args.session:p.error('For ZIP input provide --data-zip and --session')
        if args.dataset=='ved':p.error('VED replay uses an extracted --csv path')
        folder='carOBD-master/obdiidata/' if args.dataset=='toyota' else 'trainingdata/'
        with zipfile.ZipFile(args.data_zip) as z:
            df=pd.read_csv(z.open(folder+args.session+'.csv'),index_col=False) if args.dataset=='toyota' else pd.read_csv(z.open(folder+args.session+'.csv'))
    result,out=infer(args.dataset,df,vehicle_id=args.vehicle_id)
    dest=Path(args.output);dest.parent.mkdir(parents=True,exist_ok=True)
    out.to_csv(dest,index=False)
    dest.with_suffix('.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({'execution_status':'EXECUTED','csv':str(dest),'summary':result},indent=2))
if __name__=='__main__':main()
