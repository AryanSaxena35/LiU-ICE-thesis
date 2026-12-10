"""Optional FastAPI JSON inference service. Read-only, no CAN/OBD control commands."""
from __future__ import annotations
from fastapi import FastAPI,HTTPException
from fastapi.responses import HTMLResponse
from pathlib import Path
from pydantic import BaseModel,Field
import pandas as pd
from .inference import infer,REGISTRY
app=FastAPI(title='Engine Health Research — Experimental Read-only API',version='0.2.0')

class InferenceRequest(BaseModel):
    dataset:str
    vehicle_id:int|None=None
    records:list[dict[str,float]]=Field(min_length=1,max_length=2000)

@app.get('/health')
def health():return {'status':'ok','service':'experimental research inference','vehicle_controls_enabled':False}

@app.get('/models')
def models():return {'models':REGISTRY,'warning':'No model here is validated for vehicle safety or consumer diagnostics.'}

@app.post('/infer')
def post_infer(payload:InferenceRequest):
    try:
        result,rows=infer(payload.dataset,pd.DataFrame(payload.records),vehicle_id=payload.vehicle_id)
    except (ValueError,FileNotFoundError) as exc:
        raise HTTPException(status_code=422,detail=str(exc)) from exc
    return {'summary':result,'predictions':rows.to_dict(orient='records')}

@app.get('/dashboard',response_class=HTMLResponse)
def dashboard():
    return (Path(__file__).parent/'static/dashboard.html').read_text(encoding='utf8')
