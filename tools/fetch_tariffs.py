"""Reproduce the 2025 numeric series and benchmark fixtures from source PDFs.
Optional dependency for this tool only: PyMuPDF. Model itself is stdlib.
Usage: python tools/fetch_tariffs.py --cache PATH [--download] [--check]
Nothing is downloaded unless --download is passed. Only the 36 pinned source
files are read. Place the external cache outside the project; do not publish it.
"""
from argparse import ArgumentParser
from decimal import Decimal as D
from pathlib import Path
from hashlib import sha256
import json, re, urllib.request

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
VAL = r'\(?\d[\d,]*\.\d+\)?'

def num(s):
    return s.replace('(', '-').replace(')', '').replace(',', '')

def get_row(s, band):
    line = re.search(r'^\s*'+band+r'\s+([^\n]+)',s,re.M).group(1)
    return [num(v) for v in re.findall(VAL,line)]

def rates(s, month):
    bandrows = [get_row(s,x) for x in ['101 TO 200 KWH','201 TO 300 KWH','301 TO 400 KWH','OVER 400 KWH']]
    if month == '2025-01':
        keys = 'generation power_act_reduction transmission system_loss d supply_energy supply_fixed meter_energy meter_fixed lifeline_subsidy senior_subsidy property_tax uc1 uc2 uc3 uc4 fit_all'.split()
    else:
        keys = 'generation transmission system_loss d supply_energy supply_fixed meter_energy meter_fixed adjustment reset lifeline_subsidy senior_subsidy property_tax uc1 uc2 uc3 uc4 fit_all'.split()
    assert all(len(row) == len(keys) for row in bandrows), (month,bandrows,keys)
    d = dict(zip(keys,bandrows[0]))
    bands=[row[keys.index('d')] for row in bandrows]; del d['d']
    d['universal']=str(sum((D(d.pop('uc'+str(j))) for j in range(1,5)),D(0)))
    for k in ['adjustment','reset','power_act_reduction']:
        d.setdefault(k,'0')
    vats = {label.lower().replace(' charges','').replace(' ','_'): str(D(v)/100) for label,v in re.findall(r'^\s*(Generation|Transmission|System Loss|Other Charges)\s+(\d+\.\d+)%',s,re.M)}
    assert len(vats)==4, vats
    return {'rates':d,'distribution':bands,'vat':vats}

def typical(s):
    q={}
    for line in s.split('For Non-Lifeline Customers',1)[1].splitlines():
        m=re.match(r'^\s*(\d[\d,]*)\s+',line)
        if m:
            k=m.group(1).replace(',','')
            q[k]=num(re.findall(VAL,line)[-1])
            if k=='5000': break
    assert list(map(int,q)) == [50,70,100,200,300,400,500,600,700,800,900,1000,1500,3000,5000], q
    return q

def main():
    import pymupdf
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('--cache',required=True,type=Path)
    ap.add_argument('--download',action='store_true')
    ap.add_argument('--check',action='store_true',help='Compare without overwriting derived JSON')
    args=ap.parse_args()
    if args.cache.resolve().is_relative_to(ROOT): ap.error('Keep source PDFs outside the project')
    args.cache.mkdir(parents=True,exist_ok=True)
    paths=json.loads((DATA/'tariffs_sources_2025.json').read_text(encoding='utf-8'))
    rateset={};checks={}; exports={}
    for m,k,u,digest in sorted(paths):
        path=args.cache/(m+'-'+k+'.pdf')
        if not path.exists() and args.download:
            with urllib.request.urlopen(u,timeout=60) as fd: path.write_bytes(fd.read())
        buf=path.read_bytes()
        if sha256(buf).hexdigest()!=digest: raise ValueError(f'Official source checksum changed: {m} {k}. Manual review required.')
        with pymupdf.open(stream=buf,filetype='pdf') as doc: s=doc[0].get_text(sort=True)
        if k=='rates': rateset[m]=rates(s,m)
        elif k=='bill': checks[m]=typical(s)
        elif k=='gen':
            line=re.search(r'^\s*TOTAL\s+100[^\n]+',s,re.M).group()
            exports[m]=num(re.findall(VAL,line)[-1])
        else: raise ValueError(k)
    for m,t in rateset.items():
        t['export_rate']=exports[m]
        # Benchmark's local tax column is blank in January, 0.5% in Feb-Dec.
        t['benchmark_lft']='0' if m=='2025-01' else '0.005'
    for filename,obj in [('tariffs_2025.json',{'months':rateset}),('tariffs_benchmarks_2025.json',{'months':checks})]:
        f=DATA/filename
        if args.check:
            assert json.loads(f.read_text(encoding='utf-8'))==obj, filename+' differs'
        else: f.write_text(json.dumps(obj,indent=2)+'\n',encoding='utf-8')
    print(f'{len(paths)} hashes verified; {len(rateset)} tariff schedules; {sum(map(len,checks.values()))} independent benchmark cells.')

if __name__=='__main__': main()
