"""G1 Toyota source-contract audit. Does not fit models or modify other datasets.

Run: python scripts/audit_toyota_g1.py --data-zip /path/to/carOBD-master.zip
Every nonblank CSV row must have 27 or 28 fields (28th must be empty).
Missing values count as out-of-range for the three requested physical checks.
"""
from __future__ import annotations
import argparse
import csv
import io
import json
import sys
import zipfile
import warnings
from collections import Counter
from pathlib import Path
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.adapters.toyota import SENSORS, load

RANGES={'ENGINE_RPM ()':(0,8000), 'COOLANT_TEMPERATURE ()':(-40,150), 'CONTROL_MODULE_VOLTAGE ()':(9,16)}

def audit_archive(archive:Path)->dict:
    inventories=[]; bad_width=[]; bad_header=[]; bad_physical=[]; malformed=[]; nulls=[]
    field_count=Counter(); files_by_dominant=Counter(); blank_counts=Counter()
    with zipfile.ZipFile(archive) as z:
        files=sorted(p for p in z.namelist() if '/obdiidata/' in p and p.endswith('.csv'))
        for path in files:
            name=Path(path).name
            widths=Counter(); blanks=0; nonempty_extras=[]; file_bad=[]
            with z.open(path) as bf:
                reader=csv.reader(io.TextIOWrapper(bf,encoding='utf-8-sig',newline=''))
                header=next(reader)
                hdr_len=len(header)
                for original_line_number,raw in enumerate(reader,start=2):
                    if not raw:
                        blanks+=1
                        continue
                    width=len(raw); widths[width]+=1; field_count[width]+=1
                    invalid=width not in (27,28) or (width==28 and raw[27].strip()!='')
                    if invalid:
                        issue={'recording':name,'line':original_line_number,'data_fields':width,
                               'last_field_if_extra':raw[27] if width==28 else None}
                        malformed.append(issue); file_bad.append(issue)
            if hdr_len!=27:
                bad_header.append({'recording':name,'header_fields':hdr_len})
            if file_bad:
                bad_width.append({'recording':name,'bad_data_rows':len(file_bad),
                                  'observed_widths':dict(sorted(widths.items()))})
            dominant=widths.most_common(1)[0][0] if widths else 0
            files_by_dominant[dominant]+=1
            # Keep the required exact 'index_col=False' in the adapter and independent audit.
            with warnings.catch_warnings():
                warnings.simplefilter('ignore',pd.errors.ParserWarning)
                df=pd.read_csv(z.open(path),index_col=False)
            if len(df)!=sum(widths.values()):
                raise AssertionError(f'{name}: parsed {len(df)} vs {sum(widths.values())} nonblank records')
            metrics={}; row_joint=np.ones(len(df),dtype=bool)
            for sensor,(low,high) in RANGES.items():
                if sensor not in df:
                    valid=np.zeros(len(df),dtype=bool)
                else:
                    values=pd.to_numeric(df[sensor],errors='coerce')
                    valid=values.between(low,high).to_numpy()
                ratio=float(valid.mean())
                metrics[sensor]={'valid_rows':int(valid.sum()),'fraction':ratio,'passes_95_percent':ratio>=.95}
                row_joint &= valid
                if ratio<.95:
                    bad_physical.append({'recording':name,'sensor':sensor,'valid_fraction':ratio})
            # The 11-feature canonical model has exactly two truncated missing values.
            for raw_name in SENSORS:
                if raw_name in df:
                    miss=pd.to_numeric(df[raw_name],errors='coerce').isna()
                    for i in np.flatnonzero(miss.to_numpy()):
                        nulls.append({'recording':name,'row_zero_based':int(i),'sensor':raw_name})
            inventories.append({'recording':name,'header_fields':hdr_len,
                 'nonblank_rows':len(df),'blank_rows':blanks,'dominant_data_fields':dominant,
                 'data_field_counts':json.dumps(dict(sorted(widths.items()))),
                 'field_contract_pass':hdr_len==27 and not file_bad,
                 'rpm_in_range_fraction':metrics['ENGINE_RPM ()']['fraction'],
                 'coolant_in_range_fraction':metrics['COOLANT_TEMPERATURE ()']['fraction'],
                 'voltage_in_range_fraction':metrics['CONTROL_MODULE_VOLTAGE ()']['fraction'],
                 'joint_three_signals_in_range_fraction':float(row_joint.mean()),
                 'physical_contract_pass':all(item['passes_95_percent'] for item in metrics.values())})
        # The user requested drive9 first 3 rows from before and after parsing.
        target=next(x for x in files if x.endswith('/drive9.csv'))
        with z.open(target) as bf:
            reader=csv.reader(io.TextIOWrapper(bf,encoding='utf-8-sig',newline=''))
            head=next(reader);raw=[next(reader) for _ in range(3)]
        with warnings.catch_warnings():
            warnings.simplefilter('ignore',pd.errors.ParserWarning)
            before=pd.read_csv(z.open(target)).head(3).reset_index(drop=True)
            after=pd.read_csv(z.open(target),index_col=False).head(3).reset_index(drop=True)
        comparison=[]
        for i in range(3):
            r={'row_zero_based':i,'raw_field_count':len(raw[i]),'raw_trailing_field':repr(raw[i][-1])}
            for sensor in ('ENGINE_RUN_TINE ()',*RANGES.keys(),'VEHICLE_SPEED ()'):
                j=head.index(sensor)
                r[sensor+'__raw']=raw[i][j].strip()
                r[sensor+'__before']=before.at[i,sensor]
                r[sensor+'__after']=after.at[i,sensor]
            comparison.append(r)
    failures={'header_failures':bad_header,'data_field_count_failures':bad_width,
              'physical_range_failures':bad_physical,'malformed_rows':malformed,
              'missing_selected_feature_values':nulls}
    return {'recordings':len(files),'rows':sum(x['nonblank_rows'] for x in inventories),
            'strict_source_field_contract_pass':not (bad_header or bad_width),
            'range_95_percent_contract_pass':not bad_physical,
            'range_rule':'Each of RPM [0,8000], coolant [-40,150], voltage [9,16] inclusive must pass for >=95% of rows per recording; missing is a failure for that row.',
            'data_fields_per_file_by_dominant_width':dict(sorted(files_by_dominant.items())),
            'total_nonblank_rows_by_field_width':dict(sorted(field_count.items())),
            'files_with_schema_failures':[x['recording'] for x in inventories if not x['field_contract_pass']],
            'files_with_range_failures':[x['recording'] for x in inventories if not x['physical_contract_pass']],
            'recording_inventory':inventories,'exceptions':failures,
            'drive9_first_three_rows':comparison}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--data-zip',required=True)
    ap.add_argument('--enforce-source-contract',action='store_true',help='Exit 2 if any file contains data widths other than 27 or 28')
    args=ap.parse_args();r=audit_archive(Path(args.data_zip))
    out=ROOT/'reports';out.mkdir(parents=True,exist_ok=True)
    pd.DataFrame(r['recording_inventory']).to_csv(out/'G1_toyota_129_field_and_range_inventory.csv',index=False)
    pd.DataFrame(r['drive9_first_three_rows']).to_csv(out/'G1_toyota_drive9_first3_before_after.csv',index=False)
    (out/'G1_toyota_raw_contract_audit.json').write_text(json.dumps(r,indent=2,allow_nan=False))
    (out/'G1_toyota_failed_recordings.json').write_text(json.dumps({k:r[k] for k in ('files_with_schema_failures','files_with_range_failures')},indent=2))
    print(json.dumps({'recordings':r['recordings'],'rows':r['rows'],
     'strict_source_field_contract_pass':r['strict_source_field_contract_pass'],
     'range_95_percent_contract_pass':r['range_95_percent_contract_pass'],
     'per_file_dominant_widths':r['data_fields_per_file_by_dominant_width'],
     'row_field_widths':r['total_nonblank_rows_by_field_width'],
     'schema_failing_recordings':r['files_with_schema_failures'],
     'range_failing_recordings':r['files_with_range_failures'],
     'missing_selected_features':r['exceptions']['missing_selected_feature_values']},indent=2))
    if args.enforce_source_contract and not r['strict_source_field_contract_pass']:
        print('STRICT_SOURCE_FIELD_CONTRACT_FAILED: upstream source exceptions disclosed; see G1_toyota_failed_recordings.json',file=sys.stderr)
        raise SystemExit(2)
if __name__=='__main__':main()
