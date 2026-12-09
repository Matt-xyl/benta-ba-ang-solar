import requests,concurrent.futures, pathlib,sys,json,hashlib
from pathlib import Path
base=Path(sys.argv[1])
here=Path(__file__).resolve().parent
cache=here/'private-cache';cache.mkdir(exist_ok=True)
d=base/'data'
jobs=[(m+'-'+k+'.pdf',u,h) for m,k,u,h in json.loads((d/'tariffs_sources_2025.json').read_text())] + [(a['file']+'.raw',a['url'],a['raw_sha256']) for a in json.loads((d/'observation_sources.json').read_text())['datasets']]
def run(job):
 n,u,h=job
 try:
  if not (cache/n).exists():
   r=requests.get(u,timeout=(15,80),headers={'User-Agent':'P5ResearchReproduction/1.0'})
   r.raise_for_status();(cache/n).write_bytes(r.content)
  b=(cache/n).read_bytes();sha=hashlib.sha256(b).hexdigest();return n,len(b),h==sha,sha
 except Exception as e:return n,0,False,str(e)
with concurrent.futures.ThreadPoolExecutor(6) as ex:out=list(ex.map(run,jobs))
(here/'fetch.json').write_text(json.dumps(out,indent=2));print([(x[0],x[1],x[2]) for x in out]);print([x for x in out if not x[2]][:3])