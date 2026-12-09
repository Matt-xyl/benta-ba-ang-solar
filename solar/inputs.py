"""Read a pinned, validated Manila/DOE data snapshot. Never impute missing hours or rates."""
import calendar, csv, hashlib, json
from datetime import datetime,timedelta,timezone
from fractions import Fraction as Q
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data'
TZ=timezone(timedelta(hours=8))
def verify_inputs(data=DATA):
    manifest=json.loads((data/'observation_sources.json').read_text(encoding='utf8'))
    for item in manifest['datasets']:
        if hashlib.sha256((data/item['file']).read_bytes()).hexdigest()!=item['file_sha256']:raise ValueError('snapshot hash mismatch: '+item['file'])
    return manifest
def ghi_hours(year=2025,data=DATA):
    start=datetime(year,1,1,tzinfo=TZ); rows=[];nextdt=start
    with (data/f'nasa_manila_{year}.csv').open(encoding='utf8') as f:
        for r in csv.DictReader(f):
            dt=datetime.fromisoformat(r['manila_hour'])
            if dt.utcoffset()!=timedelta(hours=8) or dt!=nextdt:raise ValueError(f'missing/duplicate/wrong timezone: {dt}')
            v=Q(r['ghi_Wh_m2'])
            if not 0<=v<=1800:raise ValueError('missing, negative or unphysical irradiance')
            rows.append((dt,v));nextdt+=timedelta(hours=1)
    if nextdt!=datetime(year+1,1,1,tzinfo=TZ):raise ValueError('expected full calendar year')
    return rows
def pv_months(kw='2',performance_ratio='0.8',ac_cap=None,year=2025,data=DATA):
    kw=Q(kw);pr=Q(performance_ratio);cap=kw if ac_cap is None else Q(ac_cap)
    if kw<=0 or not 0<pr<=1 or cap<=0:raise ValueError('invalid array power, PR or AC cap')
    result={}
    for dt,v in ghi_hours(year,data):
        result.setdefault(dt.strftime('%Y-%m'),[]).append(min(cap,v*kw*pr/1000))
    return result
def doe_series(name,data=DATA):
    if name not in ('residential','generation'):raise ValueError('unsupported class')
    with (data/f'doe_meralco_{name}.csv').open(encoding='utf8') as f:
        out={}
        for r in csv.DictReader(f):
            k=r['month'];v=r['PHP_per_kWh']
            if k in out or r['status'] not in ('missing','observed') or bool(v)!=(r['status']=='observed'):raise ValueError('invalid DOE record')
            out[k]=Q(v) if v else None
        return out
