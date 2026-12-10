import argparse,hashlib,json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
from src.liu import inventory, make_split

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--data-zip',required=True);a=parser.parse_args()
    manifest=inventory(a.data_zip); splits=make_split(manifest)
    (root/'reports').mkdir(exist_ok=True)
    hasher=hashlib.sha256()
    with open(a.data_zip,'rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):hasher.update(block)
    (root/'reports/liu_provenance.json').write_text(json.dumps({'source_sha256':hasher.hexdigest(),'source_file':Path(a.data_zip).name,'recordings':manifest},indent=2))
    (root/'reports/split_manifest.json').write_text(json.dumps(splits,indent=2))
    print('Verified:',len(manifest),'recordings;',sum(m['onset_seconds'] is not None for m in manifest),'fault onsets')
    print('SHA256:',hasher.hexdigest())
    print('Split counts:',splits['counts'])
if __name__=='__main__':main()
