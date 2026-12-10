"""G1 Toyota regression tests: source contracts, corrected decoding, artifact quarantine.

Run with TOYOTA_DATA_ZIP=/path/to/carOBD-master.zip to execute source-data tests.
The upstream raw archive contains known nonconforming field widths; tests assert
that they are DETECTED and disclosed, not falsely declared compliant.
"""
import json
import os
import unittest
import zipfile
from pathlib import Path
import joblib
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0,str(ROOT))
from src.adapters.toyota import load,SENSORS,FEATURES,session_split
from src.inference import REGISTRY,load_model,infer
from scripts.audit_toyota_g1 import audit_archive

DATA_ZIP=os.environ.get('TOYOTA_DATA_ZIP','')

class ToyotaG1Regression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not DATA_ZIP or not Path(DATA_ZIP).exists():
            raise unittest.SkipTest('TOYOTA_DATA_ZIP absent; original source archive required')
        cls.audit=audit_archive(Path(DATA_ZIP))
        cls.rows={r['recording']:r for r in cls.audit['recording_inventory']}

    def test_all_129_csv_headers_are_27_fields(self):
        self.assertEqual(len(self.rows),129)
        for name,r in self.rows.items():
            with self.subTest(recording=name):
                self.assertEqual(r['header_fields'],27)

    def test_every_csv_row_width_27_or_28_and_disclose_upstream_failures(self):
        # Check every recording. Four upstream files have at least one malformed
        # nonblank row; strict source-compliance is explicitly NOT achieved.
        known={'idle1.csv','live16.csv','live6.csv','ufpe4.csv'}
        failures=set(self.audit['files_with_schema_failures'])
        self.assertEqual(failures,known)
        self.assertEqual(len(self.rows),129)
        for name,r in self.rows.items():
            with self.subTest(recording=name):
                self.assertEqual(r['field_contract_pass'],name not in known)
        self.assertEqual(self.rows['live6.csv']['dominant_data_fields'],24)
        self.assertEqual(self.audit['data_fields_per_file_by_dominant_width'],{24:1,27:7,28:121})

    def test_each_recording_rpm_coolant_voltage_at_least_95percent_valid(self):
        self.assertEqual(self.audit['files_with_range_failures'],[])
        for name,r in self.rows.items():
            with self.subTest(recording=name):
                for signal in ('rpm','coolant','voltage'):
                    self.assertGreaterEqual(r[signal+'_in_range_fraction'],.95)
                self.assertTrue(r['physical_contract_pass'])

    def test_drive9_raw_columns_restored_no_implicit_index(self):
        with zipfile.ZipFile(DATA_ZIP) as z:
            f='carOBD-master/obdiidata/drive9.csv'
            good=pd.read_csv(z.open(f),index_col=False)
            old=pd.read_csv(z.open(f))
        self.assertEqual(good.index[:3].tolist(),[0,1,2])
        self.assertEqual(float(good.loc[0,'COOLANT_TEMPERATURE ()']),68.0)
        self.assertAlmostEqual(float(good.loc[0,'CONTROL_MODULE_VOLTAGE ()']),12.324)
        self.assertNotEqual(float(old.iloc[0]['COOLANT_TEMPERATURE ()']),68.0)
        self.assertAlmostEqual(float(old.iloc[0]['CONTROL_MODULE_VOLTAGE ()']),0.0)

    def test_two_incomplete_source_rows_detected_and_train_imputer_used(self):
        missing=self.audit['exceptions']['missing_selected_feature_values']
        self.assertEqual({x['recording'] for x in missing},{'idle1.csv','live16.csv'})
        self.assertEqual({x['row_zero_based'] for x in missing if x['recording']=='idle1.csv'},{1212})
        self.assertEqual({x['row_zero_based'] for x in missing if x['recording']=='live16.csv'},{3081})
        # All six missing feature cells occur in two source rows.
        self.assertEqual(len(missing),6)
        model=load_model('toyota')
        data=load(DATA_ZIP)
        parts=session_split(data)
        self.assertEqual(len(parts['train']),77)
        for name in ('idle1','live16'):
            x=data[name][FEATURES]
            imputed=model['imputer'].transform(x)
            self.assertTrue(np.isfinite(imputed).all())

    def test_same_exact_recording_disjoint_splits(self):
        data=load(DATA_ZIP)
        parts=session_split(data)
        old=json.loads((ROOT/'reports/INVALIDATED_toyota_metrics.json').read_text())
        new=json.loads((ROOT/'reports/toyota_metrics.json').read_text())
        self.assertEqual(parts,old['splits'])
        self.assertEqual(parts,new['splits'])
        self.assertEqual([len(parts[k]) for k in ('train','valid','test')],[77,26,26])
        all_items=sum(parts.values(),[])
        self.assertEqual(len(all_items),len(set(all_items)))

    def test_old_artifacts_quarantined_and_registry_never_serves_them(self):
        for name in ('toyota_monitor.joblib',):
            self.assertFalse((ROOT/'artifacts/models'/name).exists())
            self.assertTrue((ROOT/'artifacts/models'/('INVALIDATED_'+name)).exists())
        for name in ('toyota_metrics.json','toyota_session_results.csv','toyota_regime_results.csv',
                     'replay_toyota_drive1.csv','replay_toyota_drive1.json'):
            self.assertTrue((ROOT/'reports'/('INVALIDATED_'+name)).exists())
        self.assertEqual(REGISTRY['toyota']['artifact'],'toyota_monitor_G1_corrected.joblib')
        self.assertNotIn('INVALIDATED_', REGISTRY['toyota']['artifact'])
        obj=load_model('toyota')
        self.assertEqual(obj['features'],FEATURES)
        self.assertIn('G1 corrected',obj['provenance'])

    def test_corrected_api_inference_uses_new_only(self):
        from fastapi.testclient import TestClient
        from src.api import app
        data=load(DATA_ZIP)
        rec=data['drive9'][FEATURES].iloc[0:12].copy()
        rec=rec.fillna(rec.median())
        summary,outputs=infer('toyota',rec)
        self.assertEqual(summary['samples'],12)
        self.assertTrue(np.isfinite(outputs['score']).all())
        client=TestClient(app)
        models=client.get('/models')
        self.assertEqual(models.status_code,200)
        self.assertEqual(models.json()['models']['toyota']['artifact'],'toyota_monitor_G1_corrected.joblib')
        result=client.post('/infer',json={'dataset':'toyota','records':rec.to_dict(orient='records')})
        self.assertEqual(result.status_code,200, result.text)
        self.assertEqual(result.json()['summary']['samples'],12)

if __name__=='__main__':unittest.main()
