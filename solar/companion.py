"""Build a single-file, offline HTML edition of the methods and evidence notes."""
import argparse
from pathlib import Path
from html import escape
import re
from .inputs import ROOT

SECTIONS=[
 ('model','Identification model','MODEL.md'),
 ('tariffs','Tariff reconstruction','TARIFFS.md'),
 ('data-audit','Independent source audit','INDEPENDENT_SOURCE_AUDIT.md'),
 ('red-team','Independent solver checks','INDEPENDENT_QA.md'),
 ('figures','Data plates','FIGURE_REVIEW.md'),
 ('interview','Defense notes','INTERVIEW.md'),
]
CSS="""
:root{--paper:#fcfbf7;--ink:#202421;--muted:#555b56;--rust:#853f30;--rule:#d8dad2;--line:#aeb3ab;--serif:Georgia,'Times New Roman',serif;--sans:Arial,sans-serif;--mono:Consolas,monospace;scroll-behavior:smooth;color-scheme:light}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:17px/1.56 var(--sans);font-variant-numeric:tabular-nums;font-feature-settings:'tnum'}
::selection{background:#eaddd8;color:var(--ink)}
a{color:var(--rust);text-underline-offset:3px;text-decoration-thickness:1px}
a:focus-visible{outline:2px solid var(--rust);outline-offset:4px}
a:hover{text-decoration-thickness:2px}
header,main,footer{width:min(1136px,100% - 80px);margin:auto}
.mast{display:flex;justify-content:space-between;gap:24px;border-bottom:1px solid var(--line);margin:32px 0 55px;padding-bottom:12px;color:var(--muted);font:700 12px/1.4 var(--sans);letter-spacing:.08em;text-transform:uppercase}
h1,h2,h3,h4{font-family:var(--serif);font-weight:400;line-height:1.11;margin:0 0 .55em}
h1{font-size:clamp(38px,6vw,68px);letter-spacing:-.035em}
h2{font-size:36px;letter-spacing:-.025em}
h3{font-size:26px}
h4{font-size:21px}
p{max-width:75ch;margin:.8em 0 1em}
header p{font-size:20px;line-height:1.42;max-width:58ch;margin:0 0 38px}
header .ref{font-size:14px;color:var(--muted);margin-bottom:38px}
main{display:grid;grid-template-columns:minmax(168px,22%) minmax(0,1fr);gap:44px;align-items:start;border-top:1px solid var(--line)}
aside{position:sticky;top:26px;padding:30px 0 20px;font-size:14px}
aside h2{font:700 12px/1.3 var(--sans);letter-spacing:.07em;text-transform:uppercase;color:var(--muted);margin:0 0 16px}
nav ol{padding:0;list-style:none;margin:0} nav a{display:block;border-bottom:1px solid var(--rule);padding:8px 0;color:var(--ink);text-decoration:none}
nav a:hover{text-decoration:underline}
section{padding:36px 0 44px;border-bottom:1px solid var(--line);scroll-margin-top:20px}
section h3{margin-top:1.2em}
section ul,section ol{padding:0 0 0 1.3rem}
li{max-width:78ch;margin:.5em 0}
span.math-notation{font-family:var(--serif);font-style:italic}
code{font:0.87em var(--mono);overflow-wrap:anywhere}
pre{background:#f0ede5;border:1px solid var(--rule);padding:15px 18px;margin:22px 0;overflow-x:auto;max-width:100%;white-space:pre-wrap}
.table-scroll{overflow:auto;max-width:100%}
table{width:100%;border-collapse:collapse;margin:16px 0 28px;font-size:14px;text-align:left;font-variant-numeric:tabular-nums}
th,td{vertical-align:top;border-bottom:1px solid var(--rule);padding:10px 16px 10px 0}
th{border-bottom:1px solid var(--line);font-size:12px;text-transform:uppercase;letter-spacing:.035em;color:var(--muted)}
td.num,th.num{text-align:right;padding-right:10px}
td.num{white-space:nowrap}
figure{margin:24px 0;padding:8px 0 20px;border-bottom:1px solid var(--rule)}
img{display:block;width:100%;height:auto}
figcaption{margin-top:9px;font-size:14px;color:var(--muted)}
footer{padding:24px 0 40px;font-size:13px;color:var(--muted)}
@media(max-width:760px){header,main,footer{width:calc(100% - 36px)}main{display:block}aside{position:static;padding:24px 0;border-bottom:1px solid var(--line)}nav ol{display:grid;grid-template-columns:1fr 1fr;gap:0 12px}.mast{margin-bottom:36px}th,td{padding:7px 7px 7px 0}th{font-size:10.5px;letter-spacing:0}#tariffs table{table-layout:fixed}#tariffs th:first-child{width:36%}#tariffs th,#tariffs td{overflow-wrap:anywhere}#tariffs td.num{white-space:normal}}
@media(max-width:380px){nav ol{display:block}.mast{display:block}.mast span{display:block;margin-top:4px}}
@media(prefers-reduced-motion:reduce){:root{scroll-behavior:auto}}
@page{size:A4;margin:17mm}
@media print{body{background:white;font-size:11pt} header,main,footer{width:auto}main{display:block}aside{position:static}nav ol{display:flex;flex-wrap:wrap;gap:5px 16px}main section{break-before:page}figure,tr{break-inside:avoid}a{color:var(--ink)}}
"""
def heading(section,body):
    from bs4 import BeautifulSoup
    tree=BeautifulSoup(body,'html.parser')
    for el in tree.find_all(re.compile(r'^h[1-5]$')):
        el.name='h'+str(int(el.name[1:])+1)
        if el.get('id'):el['id']=section+'-'+el['id']
    for a in tree.select('a[href^="#"]'):
        a['href']='#'+section+'-'+a['href'][1:]
    chapters={name:k for k,_,name in SECTIONS}
    for a in tree.select('a[href]'):
        target=a['href'];p,_,fragment=target.partition('#')
        if p in chapters:
            a['href']='#'+chapters[p]+('-'+fragment if fragment else '')
        elif p and '://' not in p and not p.startswith('../'):
            a['href']='../docs/'+p+('#'+fragment if fragment else '')
    for table in tree.select('table'):
        all_rows=table.select('tr')
        for h in table.select('th'):h['scope']='col'
        for i in range(len(all_rows[0].select('th,td'))):
            t=[r.select('th,td')[i] for r in all_rows[1:]]
            if t and all(re.fullmatch(r'[\s₱$%≥≤0-9.,:/+\-–−()]+',c.get_text(strip=True)) for c in t):
                for r in all_rows:r.select('th,td')[i]['class']='num'
        w=tree.new_tag('div',attrs={'class':'table-scroll','tabindex':'0','role':'region','aria-label':'Evidence table'})
        table.wrap(w)
    return str(tree)
def main():
    import markdown,base64
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,default=ROOT/'artifacts');a=p.parse_args()
    articles=[];entries=[]
    for key,title,name in SECTIONS:
        src=ROOT/'docs'/name
        if not src.is_file():continue
        project=src.read_text('utf8')
        # Only the few inline tariff equations use Markdown dollar delimiters.
        # Native text and Unicode operators keep the companion genuinely offline.
        if key=='tariffs':
            eq=lambda m:'<span class="math-notation">'+escape(m[1].replace(r'\le','≤'))+'</span>'
            project=project.replace('Independent grid | Exact to centavo | Maximum absolute residual','Examples | Exact to centavo | Max. error').replace('specification/development','specification / development')
            project=re.sub(r'(?<!\$)\$([^\n$]+)\$(?!\$)',eq,project)
        rendered=heading(key,markdown.markdown(project,extensions=['extra','sane_lists','toc']))
        if key=='figures':
            for id,desc in (
              ('01-savings-envelope','Monthly savings-range intervals, with April highlighted and a diamond for constant hourly demand.'),
              ('02-tariff-cliff','April cash savings jumps from an unattained 2,859.68 pesos to 3,089.36 pesos at 50 kWh onsite.'),
              ('03-credit-bank','Solid bars show cash paid. Hatched bars show carried credit magnitude against the zero line.')):
               raw=(a.out/('figure-'+id+'.svg')).read_bytes()
               rendered+=f'<figure><img alt="{escape(desc,quote=True)}" src="data:image/svg+xml;base64,{base64.b64encode(raw).decode()}"><figcaption>{escape(desc)}</figcaption></figure>'
        entries.append(f'<li><a href="#{key}">{escape(title)}</a></li>')
        articles.append(f'<section id="{key}">{rendered}</section>')
    site=('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
     '<meta name="description" content="Offline technical companion to Benta ba ang Solar?">'
     '<title>Benta ba ang Solar? | Technical companion</title><style>'+CSS+'</style></head><body>'
     '<header><div class="mast">Benta ba ang Solar?<span>Manila / Historical research</span></div>'
     '<h1>Technical companion</h1><p>The proofs, source checks and assumptions behind the 2025 rooftop-solar savings bounds.</p>'
     '<p class="ref"><a href="Benta-ba-ang-Solar-Research-Brief.pdf">Open the six-page research brief</a> · Private review edition</p></header>'
     '<main><aside><nav aria-label="Technical companion chapters"><h2>Contents</h2><ol>' + ''.join(entries) +
     '</ol></nav></aside><article aria-label="Technical companion text">' + ''.join(articles) +
     '</article></main><footer>Historical analysis. No forecast, warranty or present-tense tariff quote.</footer></body></html>')
    (a.out/'Benta-ba-ang-Solar-Technical-Companion.html').write_text(site,encoding='utf8')
if __name__=='__main__':main()
