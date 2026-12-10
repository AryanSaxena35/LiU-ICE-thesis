import io,sys,unittest,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.liu import metadata_from_zip
class MetadataParserTests(unittest.TestCase):
 def test_missing_or_malformed_onset_rejected(self):
  raw=io.BytesIO()
  with zipfile.ZipFile(raw,'w') as z:
   z.writestr('trainingdata/wltp_fault_time.txt','Filename Fault time >=\nwltp_fiml_4mm BAD_TIMESTAMP\n')
   z.writestr('trainingdata/ftp75city2_fault_time.txt','Filename Fault time >=\n')
  raw.seek(0)
  with zipfile.ZipFile(raw) as z:
   with self.assertRaises(ValueError):metadata_from_zip(z)
 def test_leak_alias(self):
  raw=io.BytesIO()
  with zipfile.ZipFile(raw,'w') as z:
   z.writestr('trainingdata/wltp_fault_time.txt','Filename Fault time >=\nwltp_fiml_4mm 118.50\n')
   z.writestr('trainingdata/ftp75city2_fault_time.txt','Filename Fault time >=\n')
  raw.seek(0)
  with zipfile.ZipFile(raw) as z:self.assertEqual(metadata_from_zip(z)['wltp_f_iml_4mm'],118.5)
if __name__=='__main__':unittest.main()
