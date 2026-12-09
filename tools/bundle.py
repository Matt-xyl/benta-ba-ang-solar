"""Build a private clean ZIP and internal SHA-256 manifest. Only allowlisted project content."""
import hashlib,json,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];ARCHIVE='benta-ba-ang-solar-research-v1'
def acceptable(f):
    p=f.relative_to(ROOT)
    if any(s.startswith('.') for s in p.parts) and str(p) not in ('.gitignore','.gitattributes'):return False
    if any(s in ('__pycache__','dist') for s in p.parts):return False
    if len(p.parts)==1:return p.name in ('README.md','.gitattributes','.gitignore','requirements-review.txt')
    extensions={'data':{'.json','.csv'},'artifacts':{'.png','.svg','.csv','.json','.pdf','.html'},'examples':{'.json'},
                'docs':{'.md'},'solar':{'.py'},'tests':{'.py'},'tools':{'.py'}}
    return p.parts[0] in extensions and f.suffix.lower() in extensions[p.parts[0]]
def main():
    out=ROOT/'dist';out.mkdir(exist_ok=True);zpath=out/(ARCHIVE+'-institutional-r02.zip'); manifest={}
    for name in ['README.md','docs/INTERVIEW.md','docs/INDEPENDENT_QA.md','docs/MODEL.md','docs/TARIFFS.md','docs/FIGURE_REVIEW.md','docs/DESIGN_QA.md','docs/INDEPENDENT_SOURCE_AUDIT.md','artifacts/Benta-ba-ang-Solar-Research-Brief.pdf','artifacts/Benta-ba-ang-Solar-Technical-Companion.html','artifacts/source-audit.json']:
        if not (ROOT/name).is_file():raise ValueError('missing release evidence: '+name)
    with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for f in sorted(ROOT.rglob('*')):
            if not f.is_file() or not acceptable(f):continue
            n=f.relative_to(ROOT).as_posix();b=f.read_bytes();manifest[n]=hashlib.sha256(b).hexdigest()
            z.writestr(ARCHIVE+'/'+n,b)
        z.writestr(ARCHIVE+'/SHA256SUMS.txt',''.join(v+'  '+k+'\n' for k,v in manifest.items()))
    print(f'{len(manifest)} hash-listed files plus manifest; {zpath.stat().st_size:,} bytes')
    print('SHA-256:',hashlib.sha256(zpath.read_bytes()).hexdigest())
if __name__=='__main__':main()
