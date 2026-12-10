"""Integration, model scope, data-loader, validation and read-only adapter checks."""
import sys,io,unittest
from pathlib import Path
import numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.inference import REGISTRY,load_model,infer,ved_eligible_ids
from src.adapters.ved import stream_csv_bytes,eligible
from src.adapters.toyota import SENSORS,FEATURES,session_split
from src.obd_interface import SensorSample,ReplayOnlyOBDSource

class IntegrationTests(unittest.TestCase):
    def test_model_registry_loads_all_three(self):
        self.assertEqual(set(REGISTRY),{'toyota','ved','liu'})
        for k in REGISTRY:
            self.assertIsNotNone(load_model(k))
    def test_toyota_raw_headers_inference(self):
        o=load_model('toyota')
        vals={raw:float(o['imputer'].statistics_[i]) for i,raw in enumerate(SENSORS)}
        summary,rows=infer('toyota',pd.DataFrame([vals]*12))
        self.assertEqual(len(rows),12)
        self.assertEqual(summary['task'],'unlabeled_anomaly_monitor')
        self.assertIn('persistent_alert',rows.columns)
    def test_toyota_missing_sensor_fails_closed(self):
        with self.assertRaisesRegex(ValueError,'Missing required sensors'):
            infer('toyota',pd.DataFrame([{'ENGINE_RPM ()':1000}]))
    def test_toyota_nonfinite_rejected(self):
        vals={c:1.0 for c in FEATURES}; vals[FEATURES[0]]=float('nan')
        with self.assertRaisesRegex(ValueError,'finite'):
            infer('toyota',pd.DataFrame([vals]))
    def test_ved_rejects_unknown_vehicle(self):
        features={k:1.0 for k in load_model('ved')['features']}
        with self.assertRaisesRegex(ValueError,'not eligible'):
            infer('ved',pd.DataFrame([features]),vehicle_id=999999)
    def test_ved_rejects_mismatched_vehicle_id(self):
        valid=next(iter(ved_eligible_ids()))
        features={k:1.0 for k in load_model('ved')['features']}
        with self.assertRaisesRegex(ValueError,'do not match'):
            infer('ved',pd.DataFrame([dict(features,VehId=-100)]),vehicle_id=valid)
    def test_ved_known_ice_candidate_allowed_with_disclaimer(self):
        valid=next(iter(ved_eligible_ids()))
        features={k:1.0 for k in load_model('ved')['features']}
        summary,rows=infer('ved',pd.DataFrame([dict(features,VehId=valid)]),vehicle_id=valid)
        self.assertEqual(summary['samples'],1)
        self.assertIn('ICE candidate',summary['source_scope'])
    def test_liu_diagnosis_always_experimental(self):
        obj=load_model('liu')
        values={k:float(i) for i,k in enumerate(obj['features'])}
        summary,df=infer('liu',pd.DataFrame([values]))
        self.assertIn('bench_fault_detection',summary['task'])
        self.assertIn('BENCHMARK ONLY',summary['diagnostic_label_warning'])
    def test_api_valid_toyota_payload(self):
        from fastapi.testclient import TestClient
        from src.api import app
        bundle=load_model('toyota')
        row={raw:float(bundle['imputer'].statistics_[i]) for i,raw in enumerate(SENSORS)}
        response=TestClient(app).post('/infer',json={'dataset':'toyota','records':[row,row]})
        self.assertEqual(response.status_code,200,response.text)
        payload=response.json()
        self.assertEqual(payload['summary']['samples'],2)
        self.assertEqual(len(payload['predictions']),2)
        self.assertEqual(payload['summary']['task'],'unlabeled_anomaly_monitor')
    def test_ved_streaming_handles_split_rows(self):
        raw=b'VehId,Vehicle Speed[km/h],Engine RPM[RPM],MAF[g/sec],Absolute Load[%]\n2,20,2000,10,30\n2,25,2200,11,40\n'
        chunks=[raw[:17],raw[17:78],raw[78:90],raw[90:]]
        result=pd.concat(list(stream_csv_bytes(chunks)),ignore_index=True)
        self.assertEqual(len(result),2)
        self.assertEqual(result['Engine RPM[RPM]'].tolist(),[2000,2200])
    def test_fuel_status_not_guessed(self):
        self.assertEqual(eligible({'Vehicle Type':'ICE','Engine Configuration & Displacement':'8-DSL 6.7L'}),'explicit_diesel')
        self.assertEqual(eligible({'Vehicle Type':'ICE','Engine Configuration & Displacement':'4-FI 1.5L'}),'ice_fuel_unverified')
        self.assertEqual(eligible({'Vehicle Type':'HEV'}),'hybrid')
        self.assertEqual(eligible(None),'unmatched')
    def test_read_only_obd_replay_contract(self):
        samples=[SensorSample(0.,'0C',1000.,'rpm'),SensorSample(.1,'0D',30.,'km/h')]
        src=ReplayOnlyOBDSource(samples)
        self.assertEqual(src.supported_pids(),{'0C','0D'})
        self.assertEqual(list(src.observations()),samples)
    def test_api_health_models_and_reject_incompatible(self):
        from fastapi.testclient import TestClient
        from src.api import app
        client=TestClient(app)
        self.assertEqual(client.get('/health').status_code,200)
        self.assertFalse(client.get('/health').json()['vehicle_controls_enabled'])
        self.assertEqual(len(client.get('/models').json()['models']),3)
        self.assertEqual(client.get('/dashboard').status_code,200)
        self.assertIn('Engine Health Research',client.get('/dashboard').text)
        r=client.post('/infer',json={'dataset':'toyota','records':[{'ENGINE_RPM ()':1200.0}]})
        self.assertEqual(r.status_code,422)
    def test_toyota_recording_stratification(self):
        series={f'{reg}{i}':None for reg in ('idle','drive','live','long','ufpe') for i in range(10)}
        s=session_split(series)
        self.assertEqual({k:len(v) for k,v in s.items()},{'train':30,'valid':10,'test':10})

if __name__=='__main__':unittest.main(verbosity=2)
