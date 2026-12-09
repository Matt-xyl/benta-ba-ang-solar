"""Refresh independently published observations; no accounts, telemetry, or credentials."""
from pathlib import Path
from urllib.request import Request, urlopen
from datetime import datetime, timezone, timedelta
import csv, io, json, calendar, argparse, hashlib, tempfile
from urllib.parse import urlencode
ROOT=Path(__file__).resolve().parents[1]
DOE="https://docs.google.com/spreadsheets/d/1oGc1iGpacELS6tkHjesvAeKZo8v2iv4UkYFY04e0p-I/export?format=csv&gid="
NASA="https://power.larc.nasa.gov/api/temporal/hourly/point"
def fetch(url):
    import time
    for n in range(3):
        try:
            with urlopen(Request(url,headers={'User-Agent':'SolarResearch/1.0'}),timeout=90) as f: return f.read()
        except Exception:
            if n==2: raise
            time.sleep(2**n)
def shab(raw):return hashlib.sha256(raw).hexdigest()
def write_json(path,obj):path.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
def nasa(dest,year):
    url=NASA+'?'+urlencode(dict(parameters='ALLSKY_SFC_SW_DWN',community='RE',longitude='120.98',latitude='14.60',start=f'{year-1}1231',end=f'{year}1231',format='JSON',**{'time-standard':'UTC'}))
    raw=fetch(url);j=json.loads(raw)
    key='ALLSKY_SFC_SW_DWN';series=j['properties']['parameter'][key]
    unit=j['parameters'][key]['units']
    if unit not in ('Wh/m^2','W/m^2'): raise RuntimeError(f'Unsupported NASA unit: {unit}')
    data={}
    for k,v in sorted(series.items()):
        h=datetime.strptime(k,'%Y%m%d%H')+timedelta(hours=8)
        if h.year!=year:continue
        if not 0<=v<=1800: raise ValueError((k,v))
        data[h.isoformat(timespec='minutes')+'+08:00']=v
    if len(data)!=sum(calendar.monthrange(year,i)[1] for i in range(1,13))*24:raise ValueError('missing NASA hours')
    fn=dest/f'nasa_manila_{year}.csv'
    with fn.open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f);w.writerow(['manila_hour','ghi_Wh_m2']);w.writerows(data.items())
    return {'url':url,'raw_sha256':shab(raw),'file':fn.name,'file_sha256':shab(fn.read_bytes()),'source_unit':unit,'records':len(data),'lon':120.98,'lat':14.60,'source':j['header'].get('sources'), 'time_standard':'UTC converted to UTC+08:00','attribution':'NASA POWER Project, NASA Langley Research Center'}
def doe(dest,gid,name):
    raw=fetch(DOE+gid);rows=list(csv.reader(io.StringIO(raw.decode('utf-8-sig'))))
    ix=next(i for i,r in enumerate(rows) if any('MERALCO'==c.strip().upper() for c in r))
    head=rows[:ix];record=rows[ix]
    # Historical source publishes separate Year (merged cells) and month header rows.
    date_row=next(r for r in head if sum(1 for x in r if x[:3].title() in list(calendar.month_abbr)[1:])>=12)
    import re
    out=[]
    for i,mon in enumerate(date_row):
        match=re.fullmatch(r'([A-Za-z]{3})-(\d{2}|\d{4})',mon.strip())
        if match:
            m=match[1].title(); y=int(match[2]); y=y+2000 if y<100 else y
            if m not in list(calendar.month_abbr)[1:]:raise ValueError(mon)
            val=(record[i] if i<len(record) else '').strip()
            try:n=float(val); status='observed'
            except ValueError:n=None; status='missing'
            out.append((f'{y:04}-{list(calendar.month_abbr).index(m):02}',n,status))
    if not out or len(set(d for d,v,status in out))!=len(out):raise ValueError('ambiguous DOE layout')
    fn=dest/f'doe_meralco_{name}.csv'
    with fn.open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f);w.writerow(['month','PHP_per_kWh','status']);w.writerows(out)
    return {'url':DOE+gid,'raw_sha256':shab(raw),'file':fn.name,'file_sha256':shab(fn.read_bytes()),'records':len(out),'missing':sum(x[-1]=='missing' for x in out),'attribution':'Philippine Department of Energy, electricity prices, MERALCO row only; summary not settlement rate'}
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True);parser.add_argument('--year',type=int,default=2025)
    a=parser.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    rows=[nasa(a.out,a.year),doe(a.out,'0','residential'),doe(a.out,'714337242','generation')]
    write_json(a.out/'observation_sources.json',{'schema_version':1,'fetched_utc':datetime.now(timezone.utc).isoformat(),'datasets':rows});print([(x['file'],x['records']) for x in rows])
if __name__=='__main__':main()
