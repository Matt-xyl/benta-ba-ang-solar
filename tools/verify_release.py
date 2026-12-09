"""Inspect the private bundle in a temporary tree; replay hashes, offline controls and suite."""
from __future__ import annotations
import argparse,hashlib,json,os,re,subprocess,sys,tempfile,zipfile
from pathlib import Path,PurePosixPath

def digest(b):return hashlib.sha256(b).hexdigest()
def verify(zpath):
  with tempfile.TemporaryDirectory(prefix='solar-release-check-') as tmp:
    with zipfile.ZipFile(zpath) as z:
      paths=z.namelist()
      if len(paths)!=len(set(paths)) or any(not x.startswith('benta-ba-ang-solar-research-v1/') or '\\' in x or '..' in PurePosixPath(x).parts or ':' in x for x in paths):raise ValueError('unexpected archive topology')
      if z.testzip() is not None:raise ValueError('archive CRC failed')
      z.extractall(tmp)
    rt=Path(tmp)/'benta-ba-ang-solar-research-v1'
    expected={}
    for ln in (rt/'SHA256SUMS.txt').read_text(encoding='utf8').splitlines():
      h,k=ln.split('  ',1);expected[k]=h
    actual={f.relative_to(rt).as_posix():digest(f.read_bytes()) for f in rt.rglob('*') if f.is_file() and f.name!='SHA256SUMS.txt'}
    if actual!=expected:raise ValueError('unexpected, missing or changed file')
    bad=[]
    for f in [rt/'README.md',*(rt/'docs').glob('*.md')]:
      for u in re.findall(r'\[[^\]\n]*\]\(([^)\s]+)\)',f.read_text('utf8')):
        if '://' not in u and not u.startswith('#') and not (f.parent/u.split('#')[0]).exists():bad.append((f.name,u))
    if bad:raise ValueError('missing linked files: '+str(bad))
    auditf=rt/'artifacts'/'source-audit.json'
    if auditf.is_file():
      audit=json.loads(auditf.read_text('utf8'))
      stats={r['check']:(r['passed'],r['total']) for r in audit['checks']}
      assert stats['NASA local hour and irradiance pairs']==(8760,8760)
      assert stats['Normalized Meralco tariff cells']==(300,300)
      assert stats['Nominal ordinary bills all months']==(158,180)
      assert sum(audit['exhaustive_grid_states'].values())==3700715
      # Evidence of independent replay is documented; this offline check does
      # not re-download Meralco, DOE or NASA data.
    print(f'PASS package CRC, {len(expected)} SHA-256 entries, local Markdown links, bundled audit anchors.')
    env={**os.environ,'PYTHONIOENCODING':'utf-8','PYTHONDONTWRITEBYTECODE':'1'}
    def call(*args):subprocess.run([sys.executable,*args],cwd=rt,env=env,check=True)
    call('-m','pytest','-q','--tb=short','-p','no:cacheprovider')
    outputs=Path(tmp)/'replay'
    call('-m','solar','--no-plots','--out',str(outputs))
    for fn in ('research_results.json','monthly_results.csv','monthly_witnesses.csv'):
      if (outputs/fn).read_text('utf8')!=(rt/'artifacts'/fn).read_text('utf8'):raise ValueError(fn+' replay mismatch')
    for name,expected_name in [('case','metered_april'),('ledger_stress','metered_ledger_stress')]:
      dest=outputs/(name+'.json');call('-m','solar.case',str(rt/'examples'/(name+'.json')),'--out',str(dest))
      if json.loads(dest.read_text('utf8'))!=json.loads((rt/'artifacts'/(expected_name+'.json')).read_text('utf8')):raise ValueError(name+' replay mismatch')
    print('PASS numerical replay of both annual continuous experiments and both metered scenarios.')
if __name__=='__main__':
  p=argparse.ArgumentParser(description=__doc__);p.add_argument('zip',type=Path);verify(p.parse_args().zip)
