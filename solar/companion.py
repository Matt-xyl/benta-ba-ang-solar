"""Build a single-file, offline HTML edition of the methods and evidence notes."""
import argparse
from pathlib import Path
from html import escape
import re
from .inputs import ROOT
from .reading_face import FONT_WOFF, NOTICE
from .companion_plates import original_svg

SECTIONS=[
 ('model','Identification model','MODEL.md'),
 ('tariffs','Tariff reconstruction','TARIFFS.md'),
 ('data-audit','Independent source audit','INDEPENDENT_SOURCE_AUDIT.md'),
 ('red-team','Independent solver checks','INDEPENDENT_QA.md'),
 ('figures','Data plates','FIGURE_REVIEW.md'),
 ('interview','Defense notes','INTERVIEW.md'),
]
CSS = "@font-face{font-family:Savings Text;src:url(data:font/woff;base64,"+FONT_WOFF+") format('woff');font-weight:400;font-style:normal;font-display:swap}" + """
:root{--paper:#fbfcfc;--ink:#172327;--muted:#425359;--rust:#983e30;--rule:#ced5d5;--line:#879697;--serif:'Savings Text',Georgia,serif;--sans:'Segoe UI',Arial,sans-serif;--mono:Consolas,'Courier New',monospace;color-scheme:light;scrollbar-color:var(--line) var(--paper)}
*{box-sizing:border-box}
body{margin:0;color:var(--ink);background:var(--paper);font:17px/1.58 var(--sans);font-variant-numeric:tabular-nums}
::selection{background:#f3d9c9;color:var(--ink)}
a{color:var(--rust);text-underline-offset:.19em;text-decoration-thickness:1px}a:hover{text-decoration-thickness:2px}
:focus-visible{outline:3px solid var(--rust);outline-offset:3px}
header,main,footer{width:min(1160px,calc(100% - 88px));margin-inline:auto}
.mast{display:flex;justify-content:space-between;align-items:baseline;gap:16px;padding:24px 0 12px;border-bottom:1px solid var(--line);font-size:15px}
.mast a{color:var(--muted)}
.cover{display:grid;grid-template-columns:minmax(0,.87fr) minmax(0,1.13fr);gap:clamp(32px,4vw,64px);align-items:center;padding:clamp(36px,4vw,64px) 0}
h1,h2,h3,h4{font-family:var(--serif);font-weight:400;line-height:1.13;margin:0 0 .6em;text-wrap:balance}
h1{font-size:clamp(44px,5vw,68px);letter-spacing:-.03em;line-height:1.04}
h2{font-size:clamp(29px,3vw,39px);letter-spacing:-.02em}
h3{font-size:25px}h4{font-size:21px}
p{max-width:68ch;margin:.75em 0 1em}
.cover p{max-width:41ch;margin:0;line-height:1.48}
.chart{margin:0;padding:0;border:0;max-width:100%}
.chart svg{display:block;width:100%;height:auto;overflow:visible}
.chart text{font-family:var(--mono);fill:var(--ink);font-size:18px}
.chart .quoted{fill:var(--rust);font-weight:600}
.chart .tick{fill:var(--muted);font-size:16px}
.chart figcaption{border-top:1px solid var(--rule);margin:8px 0 0;padding-top:8px}
main{display:grid;grid-template-columns:minmax(180px,22%) minmax(0,1fr);gap:clamp(24px,4vw,56px);align-items:start;border-top:1px solid var(--line)}
aside{position:sticky;top:12px;padding:32px 0 16px;font-size:15px}
aside h2{font:500 17px/1.4 var(--sans);margin:0 0 8px}
nav ol{padding:0;list-style:none;margin:0}nav li{margin:0}
nav a{display:block;color:var(--ink);text-decoration:none;border-bottom:1px solid var(--rule);padding:8px 0}
nav a:hover{text-decoration:underline}
section{padding:32px 0 48px;border-bottom:1px solid var(--line);scroll-margin-top:12px}
section h3{margin-top:1.3em}section ul,section ol{padding-inline-start:1.35rem}li{max-width:72ch;margin:.5em 0}
span.math-notation{font-family:var(--serif);font-style:italic}
code{font:0.9em var(--mono);overflow-wrap:anywhere}pre{background:#eef1f1;padding:16px;margin:20px 0;overflow-x:auto;max-width:100%;white-space:pre-wrap}
.table-scroll{overflow:auto;max-width:100%}
table{width:100%;border-collapse:collapse;margin:16px 0 24px;font-size:15px;text-align:left;font-variant-numeric:tabular-nums}
th,td{vertical-align:top;border-bottom:1px solid var(--rule);padding:8px 12px 8px 0}
th{font-weight:600;border-color:var(--line)}td.num,th.num{text-align:right;padding-right:8px}td.num{white-space:nowrap}
figure{margin:24px 0;padding-bottom:16px;border-bottom:1px solid var(--rule)}img{display:block;width:100%;height:auto}
figcaption,footer{font-size:15px;line-height:1.45;color:var(--muted)}figcaption{margin-top:8px}footer{padding:24px 0 40px}
@media(max-width:800px){.chart text{font-size:21px}.chart .tick{font-size:18px}header,main,footer{width:calc(100% - 40px)}.cover{grid-template-columns:1fr;gap:24px;padding:32px 0}.chart{max-width:38rem}main{display:block}aside{position:static;padding:20px 0;border-bottom:1px solid var(--line)}nav ol{display:grid;grid-template-columns:1fr 1fr;gap:0 16px}nav a{min-height:44px}.mast{padding:12px 0;align-items:center}.mast a{display:inline-flex;align-items:center;min-height:44px}th,td{padding:8px 4px 8px 0}#tariffs table{table-layout:fixed}#tariffs th:first-child{width:36%}#tariffs th,#tariffs td{overflow-wrap:anywhere}#tariffs td.num{white-space:normal}}
@media(max-width:380px){.chart text{font-size:24px}.chart .tick{font-size:21px}header,main,footer{width:calc(100% - 32px)}h1{font-size:40px}.mast{font-size:14px}nav ol{grid-template-columns:1fr}}
@page{size:A4;margin:17mm}@media print{body{background:white;font-size:11pt}header,main,footer{width:auto}.cover{display:block;padding:18px 0}.chart{max-width:125mm}.mast,aside{display:none}main{display:block}section{break-before:page}figure,tr{break-inside:avoid}a{color:var(--ink)}}
"""

def april_figure():
    """Detail of the gap at the 400 kWh tariff step in the historical continuous case."""
    from .april_claim import april
    from .ledger import cents
    from decimal import Decimal
    month=april()
    # The branch just below 50 kWh of onsite use ends in an open limit.
    lower_branch=next(piece for piece in month.components() if piece.a<piece.b==50)
    baseline=month.curve.bill(month.total)
    left=baseline-month.fixed-max(0,lower_branch.vb)
    right=baseline-month.settle_at(50,0).cash_due
    if month.quote(left) is not None or month.quote(right) is None or month.quote(3000) is not None:
        raise ValueError("April data no longer support the illustrated gap")
    # Crop the axis so the discontinuity is visible; use exact source values for geometry.
    x=lambda pesos: f"{float(18+(pesos-2750)*444/450):.3f}"
    show=lambda pesos: f"₱{Decimal(cents(pesos)):,.2f}"
    a,b,t=x(left),x(right),x(3000)
    return f"""<figure class="chart"><svg viewBox="0 0 480 156" role="img" aria-labelledby="gap-title gap-desc">
<title id="gap-title">A gap in attainable April savings</title>
<desc id="gap-desc">The plotted portion runs from ₱2,750 to ₱3,200. The open endpoint rounds to {show(left)}. The closed endpoint rounds to {show(right)}. The ₱3,000 quote lies between them.</desc>
<g fill="none" stroke="#879697"><path d="M18 111H462"/><path d="M18 106v10m444-10v10"/></g>
<g stroke="#172327" stroke-width="5" fill="none"><path d="M18 78H{a}"/><path d="M{b} 78H462"/></g>
<circle cx="{a}" cy="78" r="6" fill="#fbfcfc" stroke="#172327" stroke-width="3"/><circle cx="{b}" cy="78" r="6" fill="#172327"/>
<path d="M{t} 38V111" fill="none" stroke="#983e30" stroke-width="2" stroke-dasharray="4 5"/>
<g text-anchor="middle"><text class="quoted" x="{t}" y="28">₱3,000</text>
<text x="{a}" y="62">{show(left)}</text><text x="{b}" y="62">{show(right)}</text></g>
<text class="tick" x="18" y="137">₱2,750</text><text class="tick" x="462" y="137" text-anchor="end">₱3,200</text>
</svg><figcaption>April savings near the tariff step. The open circle marks a limit the model approaches; the filled circle marks a saving it reaches. Labels round to the nearest centavo.</figcaption></figure>"""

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
    a.out.mkdir(parents=True,exist_ok=True)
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
               raw=original_svg(id)
               rendered+=f'<figure><img alt="{escape(desc,quote=True)}" src="data:image/svg+xml;base64,{base64.b64encode(raw).decode()}"><figcaption>{escape(desc)}</figcaption></figure>'
        entries.append(f'<li><a href="#{key}">{escape(title)}</a></li>')
        articles.append(f'<section id="{key}">{rendered}</section>')
    site=('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
     '<meta name="description" content="Offline technical companion to Benta ba ang Solar?">'
     '<title>Benta ba ang Solar? | Technical companion</title><style>'+CSS+'</style></head><body>'
     '<template id="embedded-font-license"><pre>'+escape(NOTICE).replace(' \n','&#32;\n')+'</pre></template>'
     '<header><div class="mast"><span>Benta ba ang Solar?</span><a href="Benta-ba-ang-Solar-Research-Brief.pdf">Research brief (PDF)</a></div>'
     '<div class="cover"><div><h1>Why ₱3,000 is missing</h1><p>Take a 450 kWh Meralco bill and a 2 kWp array in Manila. Under the April 2025 tariff, when imports fall to 400 kWh the distribution rate changes on every imported unit. That jump skips a saving of exactly ₱3,000.</p></div>'+april_figure()+'</div></header>'
     '<main><aside><nav aria-label="Technical companion chapters"><h2>In this companion</h2><ol>' + ''.join(entries) +
     '</ol></nav></aside><article aria-label="Technical companion text">' + ''.join(articles) +
     '</article></main><footer>These calculations use historical rates. They do not predict a future bill or guarantee savings.</footer></body></html>')
    (a.out/'Benta-ba-ang-Solar-Technical-Companion.html').write_bytes(site.encode('utf8'))
if __name__=='__main__':main()
