"""Institutional data plates. Charts are shared by PDF, SVG and PNG exports."""
from pathlib import Path
from fractions import Fraction as Q
from calendar import month_abbr
import matplotlib as mpl
mpl.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.ticker import FuncFormatter
from matplotlib.lines import Line2D

PAPER="#FCFBF7";INK="#202421";MUTED="#555B56";RUST="#853F30";GRID="#D8DAD2";HAIR="#AEB3AB";SHADE="#EEEAE0";BANK="#82918B"
SERIF="STIXGeneral";SANS="DejaVu Sans";NUM="DejaVu Sans Mono"
SOURCE="Meralco historical rate schedules and NASA POWER hourly irradiance (2025)."
IDENTITY="Benta ba ang Solar?  /  Historical methods and evidence"

def style(paper=PAPER):
    mpl.rcParams.update({
        'font.family':SANS,'font.size':9,'text.color':INK,'axes.labelcolor':INK,'axes.edgecolor':HAIR,
        'xtick.color':MUTED,'ytick.color':MUTED,'axes.facecolor':paper,'figure.facecolor':paper,
        'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False,
        'axes.axisbelow':True,'axes.unicode_minus':True,'figure.dpi':180,
        'pdf.fonttype':42,'pdf.use14corefonts':False,'svg.fonttype':'path','svg.hashsalt':'benta-solar-institutional-r02',
    })

def rule(f,x,y,to,fg=HAIR,lw=.65):
    f.add_artist(Line2D([x,to],[y,y],transform=f.transFigure,color=fg,linewidth=lw,solid_capstyle='butt'))
def tx(f,x,y,s,*,size=10,color=INK,font=SANS,weight='normal',align='left',**opts):
    return f.text(x,y,s,fontfamily=font,fontsize=size,color=color,fontweight=weight,
                  ha=align,va='top',linespacing=1.35,**opts)
def amount(v):
    return f'{float(v):,.2f}'
def scale(x,_):
    return f'{x:,.0f}'
def axes(f,box):
    a=f.add_axes(box)
    a.tick_params(axis='both',length=0,pad=6,labelsize=8.3)
    return a

def range_chart(f,box,rows,*,portrait=False):
    a=axes(f,box)
    a.set_xlim(1000,5250);a.set_ylim(11.7,-.75)
    a.set_xticks([1000,2000,3000,4000,5000])
    a.xaxis.set_major_formatter(FuncFormatter(scale))
    a.set_yticks(range(12),[*month_abbr[1:]])
    a.set_xlabel('Reduction in one cash bill (PHP)',fontsize=9.2,labelpad=9)
    for label in a.get_xticklabels():label.set_fontfamily(NUM)
    a.xaxis.grid(color=GRID,lw=.55)
    a.axhspan(2.58,3.42,color=SHADE,zorder=0)
    for i,row in enumerate(rows):
        low,high=(float(row[k]) for k in ('minimum_saving_PHP','maximum_saving_PHP'))
        flat=float(row['flat_hourly_net_PHP'])
        c=RUST if i==3 else INK
        a.hlines(i,low,high,color=c,lw=1.25 if i==3 else .9)
        a.plot([low,high],[i,i],'o',ms=4.4,color=c,mfc=c,mew=.95,zorder=3)
        a.plot(flat,i,'d',color=c,ms=4.3,zorder=4)
    a.get_yticklabels()[3].set_color(RUST);a.get_yticklabels()[3].set_weight('bold')
    if not portrait:
        r=rows[3]
        a.annotate('APR {} to {}'.format(amount(r['minimum_saving_PHP']),amount(r['maximum_saving_PHP'])),
                   (float(r['maximum_saving_PHP']),3),xytext=(-2,-14),textcoords='offset points',
                   color=RUST,fontsize=8.1,ha='right',fontfamily=NUM)
    return a

def april_values():
    from .tariff import load_tariffs
    from .model import Curve
    c=Curve(load_tariffs()['2025-04'],subsidy_kwh=450)
    l,g,s=Q(450),Q('326.472992'),Q(50)
    def sav(x):
        return c.bill(l)-c.bill(l-x)+c.v*(g-x)
    m,b=c.line(Q(401))
    lim=c.bill(l)-(m*400+b)+c.v*(g-s)
    return sav,lim,sav(s)

def cliff_chart(f,box):
    a=axes(f,box)
    sav,before,after=april_values()
    a.set_xlim(35,65);a.set_ylim(2735,3270)
    a.set_xticks([35,40,45,50,55,60,65]);a.set_yticks([2800,2900,3000,3100,3200])
    a.yaxis.set_major_formatter(FuncFormatter(scale));a.yaxis.grid(lw=.55,color=GRID)
    for lab in (*a.get_xticklabels(),*a.get_yticklabels()):lab.set_fontfamily(NUM)
    xs=[Q(35)+Q(i,2) for i in range(30)]
    a.plot([*map(float,xs),50],[*[float(sav(x)) for x in xs],float(before)],color=INK,lw=1.5)
    xs=[Q(50)+Q(i,2) for i in range(31)]
    a.plot(list(map(float,xs)),[float(sav(x)) for x in xs],color=INK,lw=1.5)
    a.plot(50,float(before),'o',color=INK,mfc=PAPER,ms=6,mew=1.1,zorder=5)
    a.plot(50,float(after),'o',color=INK,ms=5,zorder=5)
    a.axhline(3000,color=RUST,lw=1,ls=(0,(4,3)))
    a.axvline(50,color=HAIR,lw=.7,ls=(0,(2,3)),zorder=0)
    a.annotate('3,000  /  unattainable savings',(36,3000),xytext=(0,7),textcoords='offset points',fontfamily=NUM,fontsize=8.5,color=RUST)
    a.annotate(f'{float(before):,.2f}  limit',(50,float(before)),xytext=(9,-1),textcoords='offset points',fontsize=8.4,fontfamily=NUM)
    a.annotate(f'{float(after):,.2f}  attained',(50,float(after)),xytext=(-9,7),textcoords='offset points',fontsize=8.4,ha='right',fontfamily=NUM)
    a.set_xlabel('Solar electricity used onsite in April (kWh)',fontsize=9.2,labelpad=8)
    return a

def bank_chart(f,box,z):
    records=z['annual']['carryover_stress_4kw_80_650']['minimum']['ledger_exact_PHP']
    cash=[float(Q(r['cash_due'])) for r in records];credit=[float(Q(r['closing'])) for r in records]
    a=axes(f,box)
    a.set_xlim(-.65,11.65);a.set_ylim(-4300,5050);a.set_xticks(range(12),month_abbr[1:])
    a.set_yticks([-4000,-2000,0,2000,4000]);a.yaxis.set_major_formatter(FuncFormatter(lambda x,i:f'{abs(x):,.0f}'))
    for lab in a.get_yticklabels():lab.set_fontfamily(NUM)
    a.yaxis.grid(color=GRID,lw=.55)
    a.bar(range(12),cash,width=.52,color=INK,zorder=2)
    a.bar(range(12),[-v for v in credit],width=.52,color=BANK,edgecolor=INK,lw=.45,hatch='//',zorder=2)
    a.axhline(0,color=HAIR,lw=.7)
    a.text(.01,.96,'Cash paid',fontsize=8.7,va='top',transform=a.transAxes)
    a.text(.01,.03,'Unused credit carried',fontsize=8.7,va='bottom',transform=a.transAxes)
    return a

def plate(title,sub):
    f=plt.figure(figsize=(11.5,7.5))
    tx(f,.08,.95,title,size=31,font=SERIF)
    tx(f,.08,.848,sub,size=10,color=MUTED)
    rule(f,.08,.788,.92)
    return f
def plate_note(f,line):
    rule(f,.08,.127,.92)
    tx(f,.08,.103,line,size=8.2,color=MUTED)
    tx(f,.08,.057,IDENTITY,size=8.0,color=MUTED)
def save(f,out,n,pdf=None):
    if pdf is not None:pdf.savefig(f)
    for s in ('png','svg'):
        f.savefig(Path(out)/(n+'.'+s),dpi=220,metadata={'Creator':'Benta ba ang Solar? Research dossier','Date':'2026-12-09'})
    plt.close(f)
def draw(out,rows,z,pdf=None):
    style()
    f=plate('A monthly bill identifies a range','Manila, 2025  ·  450 kWh/month  ·  2 kWp array  ·  4 kW load cap  ·  Continuous model')
    range_chart(f,[.105,.258,.815,.454],rows)
    tx(f,.08,.177,'Circles mark attainable extrema; diamonds assume flat load and hourly netting. All standalone months start with zero credit.',size=9.2)
    plate_note(f,SOURCE)
    save(f,out,'figure-01-savings-envelope',pdf)
    f=plate('The discontinuity at 400 kWh','April 2025  ·  Every imported kWh moves to the lower distribution tariff at the boundary.')
    cliff_chart(f,[.116,.269,.804,.427])
    tx(f,.08,.747,'Modeled cash bill reduction (PHP)',size=9.2,weight='bold')
    tx(f,.08,.166,'Hollow marker: one-sided limit. Solid marker: attained. The interval between them is not attainable in this case.',size=9.2)
    plate_note(f,SOURCE)
    save(f,out,'figure-02-tariff-cliff',pdf)
    f=plate('A bill credit is not cash','Stress scenario  ·  80 and 650 kWh alternating  ·  4 kWp array  ·  Least-saving feasible path')
    bank_chart(f,[.105,.233,.814,.477],z)
    tx(f,.08,.749,'Cash and credit (PHP, separate positive magnitudes)',size=9.2,weight='bold')
    tx(f,.08,.167,'Credit magnitudes are mirrored below zero for comparison. Credit is neither cash paid nor a cash-out receipt.',size=9.2)
    plate_note(f,SOURCE)
    save(f,out,'figure-03-credit-bank',pdf)
