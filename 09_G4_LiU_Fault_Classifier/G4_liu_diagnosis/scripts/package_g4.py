from pathlib import Path
import zipfile,json,hashlib,os
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT.parent/'Engine_Health_G4_LiU_Fault_Family_Diagnosis.zip'
files=sorted(p for p in ROOT.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
manifest=[]
for p in files:
    if p.name=='MANIFEST.json':continue
    b=p.read_bytes();manifest.append({'path':str(p.relative_to(ROOT)).replace('\\','/'),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
(ROOT/'MANIFEST.json').write_text(json.dumps({'package':'G4_LiU_only','data_not_included':'trainingdata.zip',
'file_count':len(manifest),'files':manifest},indent=2))
files=sorted(p for p in ROOT.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
with zipfile.ZipFile(OUT,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
    for p in files:z.write(p,Path(ROOT.name)/p.relative_to(ROOT))
with zipfile.ZipFile(OUT) as z:
    bad=z.testzip();assert bad is None,bad
    assert len(z.namelist())==len(files)
    pkg=json.loads(z.read(f'{ROOT.name}/MANIFEST.json'))
    for item in pkg['files']:
        b=z.read(f'{ROOT.name}/{item["path"]}')
        assert hashlib.sha256(b).hexdigest()==item['sha256']
print('PACKAGE VERIFIED',OUT,'files',len(files),'bytes',OUT.stat().st_size)
