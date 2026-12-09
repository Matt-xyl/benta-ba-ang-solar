"""Rebuild the portrait research dossier and standalone vector plates from local evidence."""
import argparse,csv,json
from datetime import datetime,timezone
from pathlib import Path
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from .inputs import ROOT
from .visuals import (style,plt,tx,rule,SERIF,SANS,NUM,INK,MUTED,RUST,HAIR,GRID,
                      SOURCE,range_chart,cliff_chart,bank_chart,april_values,amount,draw)
PAGE=(8.27,11.69)
L,R,X=.091,.909,.515
URLS={
'Meralco rate archive':'https://www.meralco.com.ph/governance/regulatory/rates-archive',
'NASA POWER hourly API':'https://power.larc.nasa.gov/docs/services/api/temporal/hourly/',
'DOE electricity monitor':'https://doe.gov.ph/data-and-prices/electricity',
'ERC Annex A, sections 13–14':'https://www.meralco.com.ph/uploads/documents/solar/source-library-2026-10-01/045845f7f8b6854484438f77358283622c4ab8503afeb93851c8879e6eb82dab.pdf#page=12',
}

def text_width(s,size,family,weight='normal'):
    if not s:return 0
    return TextPath((0,0),s,size=size,prop=FontProperties(family=family,weight=weight)).get_extents().xmax
def wrap(s,t,size=10.25,font=SANS,weight='normal'):
    max_pt=t*PAGE[0]*72
    lines=[]
    for para in s.split('\n'):
        buf=''
        for word in para.split():
            cand=(buf+' '+word).strip()
            if buf and text_width(cand,size,font,weight)>max_pt:
                lines.append(buf);buf=word
            else:buf=cand
        lines.append(buf)
    return '\n'.join(lines)
def para(f,x,y,s,*,width=None,size=10.25,color=INK,font=SANS,weight='normal',**opts):
    width=R-x if width is None else width
    return tx(f,x,y,wrap(s,width,size,font,weight),size=size,color=color,font=font,weight=weight,**opts)
def label(f,x,y,s,*,size=8.4,color=MUTED,align='left'):
    return tx(f,x,y,s,size=size,color=color,weight='bold',align=align)
def meter(f,x,y,s,color=INK,size=11):
    return tx(f,x,y,s,size=size,font=NUM,color=color,align='right')
def page(n,topic,title=None,deck=None):
    f=plt.figure(figsize=PAGE)
    tx(f,L,.961,'BENTA BA ANG SOLAR?',size=8.1,weight='bold')
    tx(f,R,.961,'MANILA  /  HISTORICAL RESEARCH',size=8.1,color=MUTED,align='right')
    rule(f,L,.939,R)
    rule(f,L,.060,R)
    tx(f,L,.044,topic,size=8.0,color=MUTED)
    meter(f,R,.044,f'{n:02d}  /  06',size=8)
    if title is not None:tx(f,L,.900,title,font=SERIF,size=32)
    if deck is not None:para(f,L,.839,deck,size=10.7,color=MUTED)
    return f
def foot(f,s):
    para(f,L,.104,s,size=8.15,color=MUTED)
def column(f,x,y,title,body,w=.375):
    tx(f,x,y,title,font=SERIF,size=16)
    para(f,x,y-.035,body,width=w,size=9.85)
def table(f,top,rows,headers,positions,*,step=.039,numeric=None,emph=None):
    if numeric is None:numeric=set(range(1,len(positions)))
    for i,(x,h) in enumerate(zip(positions,headers)):label(f,x,top,h,align='right' if i in numeric else 'left')
    for k,row in enumerate(rows):
        y=top-.029-step*k
        rule(f,L,y+.008,R,GRID,.55)
        for i,(x,s) in enumerate(zip(positions,row)):
            c=RUST if emph is not None and k in emph else INK
            if i in numeric:meter(f,x,y,str(s),color=c,size=9.75)
            else:tx(f,x,y,str(s),size=9.75,color=c)
    rule(f,L,top-.020-step*len(rows),R,HAIR,.55)
def cover(rows,z):
    f=page(1,'Executive finding')
    tx(f,L,.878,'Benta ba ang Solar?',font=SERIF,size=44)
    tx(f,L,.793,'What a monthly bill can and cannot prove',font=SERIF,size=23)
    para(f,L,.727,'A model of rooftop solar savings that tests what is possible before it guesses what is typical. Twelve Meralco billing periods, real historical irradiance, and a chronological credit ledger.',size=11.0)
    rule(f,L,.636,R,INK,.85)
    label(f,L,.609,'APRIL REFERENCE CASE')
    para(f,L,.574,'450 kWh of household demand; 2 kWp horizontal array; 4 kW load limit. A modeled 326.473 kWh of solar generation. Ordinary non-lifeline account, with export credits under the stated scenario.',width=.361,size=10.2)
    label(f,R,.609,'CONTINUOUS CASH-BILL REDUCTION',align='right')
    ar=rows[3]
    meter(f,R,.556,'₱'+amount(ar['minimum_saving_PHP'])+'–₱'+amount(ar['maximum_saving_PHP']),size=20)
    tx(f,R,.512,'Bounds, not a forecast or probability interval.',size=8.6,color=MUTED,align='right')
    rule(f,L,.467,R,INK,.85)
    tx(f,L,.439,'Three claims, three tests',font=SERIF,size=19)
    table(f,.386,[
        ('Above the upper bound','₱5,500.00','Ruled out'),
        ('Inside the envelope, at a tariff gap','₱3,000.00','Ruled out'),
        ('Flat load, hourly netting','₱'+amount(ar['flat_hourly_net_PHP']),'One feasible case'),
    ],('Claim type','PHP saved','Outcome'),(L,.681,R),step=.051,numeric={1,2},emph={1})
    para(f,L,.183,'The range is useful precisely because the two endpoints come from explicit feasible load paths. An installer estimate is not confirmed simply because it falls between them.',size=10.7)
    foot(f,'Historical research only. No private bills observed; no equipment price, household payback or current tariff estimate.')
    return f
def estimates(rows,z):
    f=page(2,'Monthly range','The unknown is timing',
           'The same load total permits very different amounts of onsite use. Each segment brackets the feasible extrema under that month’s tariff. Some values inside may be impossible.')
    range_chart(f,[.134,.414,.765,.344],rows,portrait=True)
    para(f,L,.359,'Filled circles mark achievable extrema. Diamonds show the different assumption of constant demand with hourly netting. April is singled out because solar generation peaks in this run.',size=8.8,color=MUTED)
    r=rows[3]
    table(f,.274,[('April baseline: no PV',amount(r['baseline_PHP'])),
        ('Hourly load fixed, within-hour mismatch',amount(r['flat_fine_min_PHP'])+' – '+amount(r['flat_fine_max_PHP'])),
        ('Average retail rate × solar production',amount(r['naive_avg_rate_PHP']))],
          ('Illustration','PHP'),(L,R),step=.043,emph={2})
    delta=float(r['maximum_saving_PHP'])-float(r['naive_avg_rate_PHP'])
    foot(f,f'The average-rate shortcut undershoots the feasible maximum by ₱{delta:,.2f}, so it is not a safe upper bound. '+SOURCE)
    return f
def threshold(rows,z):
    f=page(3,'Distribution step','The missing savings values',
           'At 400 kWh of grid imports, the distribution rate changes on every unit, not merely the last one.')
    label(f,L,.750,'MONTHLY CASH-BILL REDUCTION  /  PHP')
    cliff_chart(f,[.158,.388,.737,.331])
    _,before,after=april_values()
    table(f,.294,[('Just below 50 kWh onsite usage',f'{float(before):,.2f}','Limit only'),
        ('Exactly 50 kWh onsite usage',f'{float(after):,.2f}','Attained'),('Size of the bill step',f'{float(after-before):,.2f}','At 400 kWh imported')],
      ('April boundary reading','PHP','Status'),(L,.666,R),step=.045,numeric={1,2},emph={2})
    foot(f,'Exact amounts are tested branch by branch. The continuous case above is not a guarantee about a utility’s meter or individual account.')
    return f
def credit(rows,z):
    f=page(4,'Chronological settlement','The balance carries forward',
           'A month with leftover export credit can reduce a later bill. Summing one-month savings after resetting credit does not reproduce that sequence.')
    bank_chart(f,[.127,.403,.769,.331],z)
    para(f,L,.354,'The line marks zero. Hatched bars show the magnitude of carried credit below it, not negative payments. Alternating demand is an illustrative stress case, not a household sample.',size=8.8,color=MUTED)
    a=z['annual']['carryover_stress_4kw_80_650']
    table(f,.279,[('Keep bank across months',amount(a['minimum']['saving_bound_PHP']),amount(a['maximum']['saving_bound_PHP'])),
      ('Reset bank every month',amount(a['incorrect_sum_separately_settled_min_PHP']),amount(a['incorrect_sum_separately_settled_max_PHP']))],
      ('Stress scenario','Minimum PHP','Maximum PHP'),(L,.697,R),step=.049,emph={1})
    para(f,L,.153,'The ending bank is excluded from the cash-savings figure. A credit is not a payment to the customer.',size=9.4)
    foot(f,'4 kWp array; 80/650 kWh alternating demand; no battery or credit payout; least-saving feasible path. '+SOURCE)
    return f
def audit_rows(audit):
    counts={row['check']:(row['passed'],row['total']) for row in audit['checks']}
    def show(n):return '{:,} / {:,}'.format(*counts[n])
    dw=[counts['doe_meralco_'+k+'.csv date/value/missingness'] for k in ('residential','generation')]
    states=sum(audit['exhaustive_grid_states'].values())
    return [('Meralco tariff fields and example totals',show('Normalized Meralco tariff cells')+'  |  '+show('Ordinary-bill table cells')),
        ('NASA local timestamp / irradiance pairs',show('NASA local hour and irradiance pairs')),
        ('DOE date / value / missingness fields','{:,} / {:,}'.format(*map(sum,zip(*dw)))),
        ('Metered states priced, without pruning',f'{states:,}')]
def evidence(rows,z,audit):
    f=page(5,'Independent verification','What was actually checked',
           'Utility examples, gridded irradiance and hypothetical customer cash flows are different types of evidence.')
    tx(f,L,.745,'Historical retail bill reconciliation',font=SERIF,size=18)
    table(f,.693,[('Jan–Jun: specification','90 / 90','0.00'),
      ('Jul–Dec: chronological holdout','68 / 90','0.10'),
      ('All utility examples','158 / 180','0.10')],
      ('Benchmark','Exact centavos','Worst miss PHP'),(L,.704,R),step=.046,emph={1})
    column(f,L,.506,'Why July and September miss',
      'Example line items imply more system-loss rate precision than the public four-decimal schedules disclose. The source model does not back-solve coefficients to pass the holdout.')
    column(f,X,.506,'Keep the failure visible',
      'Ordinary bills are centavo-matched in ten months, not twelve. Strict mode refuses July and September. None of these examples is a net-metered customer invoice.')
    rule(f,L,.334,R)
    tx(f,L,.306,'Independent source extraction',font=SERIF,size=17)
    if audit:
        table(f,.257,audit_rows(audit),('Independent check','Agreement'),(L,R),step=.029)
        para(f,L,.107,'NASA observation values match exactly; its raw API response hash does not. This is a finished historical research build, not customer-invoice certification or public-release clearance.',size=8.2,color=MUTED)
    else:
        para(f,L,.259,'The original build checked 36 Meralco source PDFs, 8,760 consecutive NASA POWER hours and two DOE historical series. Independent red-team enumeration tested the exact search, but is not an external source-data re-extraction.',size=9.85)
        para(f,L,.160,'Independent source review has not yet been incorporated; do not interpret these checks as certification.',size=9.5,color=RUST)
    if not audit:foot(f,'Read the reproducible audit materials for exact extraction counts, observed discrepancies and absence of customer-level ground truth.')
    return f
def methods(rows,z):
    f=page(6,'Methods, citations and use','How to defend the result',
           'The model gives a range because the unknown coincidence of load and solar is part of the problem, not a nuisance to smooth away.')
    column(f,L,.751,'1. Bound physical overlap',
       'Use a fixed hourly irradiance total and power caps. The extreme cases put demand opposite generation or align them. With only monthly demand, allocate within the same caps. Feasible load paths witness both ends.')
    column(f,X,.751,'2. Preserve tariff jumps',
       'Evaluate every affine billing band separately and keep one-sided limits distinct from attained points. An exact 0.001 kWh grid also supports separate centavo postings and an exhaustive-equivalent search.')
    column(f,L,.584,'3. Carry credit in order',
       'The period’s eligible bill draws down credits before cash is paid. For a fixed sequence, the largest cumulative shortfall sets total eligible cash. A quoted payback also needs equipment cost and dates.')
    column(f,X,.584,'4. State what is missing',
       'NASA POWER is not a roof meter. No orientation survey, shade model, billing read dates, customer-specific eligibility, private settlement statement or financing data was used.')
    rule(f,L,.412,R)
    tx(f,L,.381,'Primary material and replication',font=SERIF,size=17)
    for i,(x,u) in enumerate(URLS.items()):
       col=i//2;dy=i%2
       tx(f,(L,X)[col],.324-.031*dy,x,size=9.3,color=RUST,url=u)
    para(f,L,.236,'Rebuild using the documented offline CLI, published-rate inputs and source ledger. The local archive includes a manifest, verification instructions, branch witnesses and interview notes.',size=9.8)
    foot(f,'Private portfolio review copy. Verify source rights and reproduce the argument before external distribution.')
    return f
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=ROOT/'artifacts')
    p.add_argument('--audit',type=Path,default=ROOT/'artifacts'/'source-audit.json')
    p.add_argument('--no-plates',action='store_true')
    a=p.parse_args();d=a.out
    with (d/'monthly_results.csv').open(encoding='utf8') as h:rows=list(csv.DictReader(h))
    z=json.loads((d/'research_results.json').read_text('utf8'))
    if len(rows)!=12 or [r['month'] for r in rows]!=[f'2025-{m:02d}' for m in range(1,13)]:
        p.error('the historical dossier expects all 12 ordered 2025 flagship months')
    if any(z['april_checks'][key] for key in ('quote_3000_has_witness','quote_5500_has_witness')):
        p.error('April claim checks no longer support the dossier claims')
    audit=json.loads(a.audit.read_text('utf8')) if a.audit.exists() else None
    style()
    meta=dict(Title='Benta ba ang Solar? | Historical methods and evidence',Author='Private research review copy',
          Subject='Partial-identification bounds, Meralco tariffs and NASA POWER irradiance',Creator='Benta ba ang Solar? | reproducible PDF generator')
    meta.update({k:datetime(2026,12,9,tzinfo=timezone.utc) for k in ('CreationDate','ModDate')})
    with PdfPages(d/'Benta-ba-ang-Solar-Research-Brief.pdf',metadata=meta) as pdf:
        for func in (cover,estimates,threshold,credit):
           f=func(rows,z);pdf.savefig(f);plt.close(f)
        f=evidence(rows,z,audit);pdf.savefig(f);plt.close(f)
        f=methods(rows,z);pdf.savefig(f);plt.close(f)
    if not a.no_plates:draw(d,rows,z)
if __name__=='__main__':main()
