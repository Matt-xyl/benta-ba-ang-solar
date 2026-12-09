"""Private historical audit of numeric facts. Does not import the audited model or publish data.
Usage: python fetch.py /path/to/repo; python independent.py /path/to/repo
Requests, pypdf (independent PDF library), numpy; Python 3.11+. Do not distribute raw PDFs.
"""
from pathlib import Path
import calendar,csv,datetime,hashlib,io,json,re,sys,subprocess
from fractions import Fraction as F
from collections import defaultdict,Counter
from decimal import Decimal
import pypdf
p=Path(sys.argv[1]).resolve(); here=Path(__file__).resolve().parent; cache=here/'private-cache'; data=p/'data'; art=p/'artifacts'
J=lambda path:json.loads(path.read_text(encoding='utf8'))
C=lambda path:list(csv.DictReader(path.open(encoding='utf8',newline='')))
passes=Counter();tot=Counter();fails=defaultdict(list)
def check(tag,x,example=''):
 tot[tag]+=1; passes[tag]+=int(bool(x))
 if not x and len(fails[tag])<5:fails[tag].append(str(example))
def ck(tag,a,b,idx=''):check(tag,a==b,(idx,str(a),str(b)))
result={}; additional={}
def dump():
 result['checks']=[dict(check=k,passed=int(passes[k]),total=int(v),status='pass' if passes[k]==v else 'exception',detail=fails[k]) for k,v in tot.items()]
 (here/'source-audit.json').write_text(json.dumps(result|additional,indent=2,ensure_ascii=False),encoding='utf8')
 print('\n'.join(f'{k}: {passes[k]}/{v} {fails[k][:2]}' for k,v in tot.items()),flush=True)
def nums(line):
 return [F(t.replace('(','-').replace(')','').replace(',','')) for t in re.findall(r'\(?-?\d[\d,]*\.\d+\)?',line)]
def pdftext(n):
 path=cache/(n+'.pdf');t=here/(n+'.txt')
 if not t.exists(): t.write_text(pypdf.PdfReader(path).pages[0].extract_text(extraction_mode='layout'),encoding='utf8')
 return t.read_text(encoding='utf8')
def Qfmt(x):
 n=F(x);return ('-' if n<0 else '')+f'{rnd(abs(n))//100}.{rnd(abs(n))%100:02d}'
def rnd(x):
 n=F(x)*100
 if n<0:return -rnd(-x)
 return (2*n.numerator+n.denominator)//(2*n.denominator)
fetch=J(here/'fetch.json')
for n,_,ok,h in fetch:check('Meralco PDF file hashes' if n.endswith('.pdf') else ('NASA raw response hash' if n.startswith('nasa') else 'DOE raw response hashes'),ok,n)
obs=J(data/'observation_sources.json')['datasets']
for a in obs:ck('Normalized input file hashes',hashlib.sha256((data/a['file']).read_bytes()).hexdigest(),a['file_sha256'],a['file'])
nasa=json.loads((cache/(obs[0]['file']+'.raw')).read_text(),parse_float=Decimal)
key='ALLSKY_SFC_SW_DWN'
for a,b in [(nasa['parameters'][key]['units'],'Wh/m^2'),(nasa['header']['time_standard'],'UTC'),(nasa['header']['sources'],['SYN1DEG']),(nasa['geometry']['coordinates'][:2],[Decimal('120.98'),Decimal('14.60')])]:ck('NASA series metadata',a,b)
local=C(data/obs[0]['file']); src=nasa['properties']['parameter'][key]
tz=datetime.timezone(datetime.timedelta(hours=8)); first=datetime.datetime(2025,1,1,tzinfo=tz)
ghi=defaultdict(list)
for i in range(8760):
 dt=first+datetime.timedelta(hours=i);s=dt.isoformat(timespec='minutes');v=F(src[dt.astimezone(datetime.timezone.utc).strftime('%Y%m%d%H')])
 check('NASA local hour and irradiance pairs',local[i]['manila_hour']==s and F(local[i]['ghi_Wh_m2'])==v and v>=0,s);ghi[s[:7]].append(v)
ck('NASA local row count',len(local),8760)
doe={}
for a in obs[1:]:
 name=a['file']; rs=list(csv.reader((cache/(name+'.raw')).open(encoding='utf-8-sig',newline='')))
 # The nearest preceding DU header belongs to this region/table.
 ix=next(i for i,r in enumerate(rs) if r[0].strip().upper()=='MERALCO'); hdr=next(r for r in reversed(rs[:ix]) if any(x=='Jan-18' for x in r))
 m={};found=0
 for i,h in enumerate(hdr):
  if re.fullmatch(r'[A-Za-z]{3}-\d{2}',h):
   date=datetime.datetime.strptime(h,'%b-%y').strftime('%Y-%m');cell=rs[ix][i].strip();m[date]=None if cell in ('','NDA','-') else F(cell)
 for r in C(data/name):
  k=r['month'];found+=1;v=m[k];check(name+' date/value/missingness',r['status']==('missing' if v is None else 'observed') and (r['PHP_per_kWh']=='' if v is None else F(r['PHP_per_kWh'])==v),k)
 ck('DOE series lengths',len(m),found,name);doe[name]=m
tar=J(data/'tariffs_2025.json')['months'];target=J(data/'tariffs_benchmarks_2025.json')['months']; T={}; bench={}; source_loss={}
for m,orig in sorted(tar.items()):
 text=pdftext(m+'-rates'); bil=pdftext(m+'-bill'); gen=pdftext(m+'-gen')
 # Read independent PDF library layout, mapping actual printed columns and aggregates.
 fields=(['generation','power_act_reduction','transmission','system_loss','band','supply_energy','supply_fixed','meter_energy','meter_fixed'] if m.endswith('01') else ['generation','transmission','system_loss','band','supply_energy','supply_fixed','meter_energy','meter_fixed','adjustment','reset'])+['lifeline_subsidy','senior_subsidy','property_tax','ux1','ux2','ux3','ux4','fit_all']
 bands=[];vals={}
 for i,name in enumerate(['101 TO 200 KWH','201 TO 300 KWH','301 TO 400 KWH','OVER 400 KWH']):
  line=next(x.strip() for x in text.splitlines() if x.strip().startswith(name)); ns=nums(line);assert len(ns)==len(fields),(m,name,line)
  row=dict(zip(fields,ns));bands.append(row.pop('band'))
  if i==0:vals=row
  else:ck('Band-constant tariff columns',row,vals,(m,name))
 vals['universal']=sum(vals.pop('ux'+str(j)) for j in range(1,5))
 for k in ('power_act_reduction','adjustment','reset'):vals.setdefault(k,F(0))
 vs={}
 for name,label in [('generation','Generation'),('transmission','Transmission'),('system_loss','System Loss'),('other','Other Charges')]:
  mt=re.search(r'(?im)^\s*'+label+r'\s+(\d+\.\d+)\s*%',text);vs[name]=F(mt[1])/100
 line=next(x for x in gen.splitlines() if re.search(r'^\s*TOTAL\s+100',x,re.I)); exp=nums(line)[-1]
 # Explicit printed footnote, not month-derived LFT assumption.
 foot=next(x for x in bil.splitlines() if re.search(r'^\s*\*(?:Bills include|Local Franchise Tax).*?(?:local franchise tax|assumed at)',x,re.I))
 lft=F(0) if 'zero' in foot.lower() else F(re.search(r'([\d.]+)%',foot)[1])/100
 for k,x in vals.items():ck('Normalized Meralco tariff cells',x,F(orig['rates'][k]),(m,k))
 for x,y in zip(bands,orig['distribution']):ck('Normalized Meralco tariff cells',x,F(y),m)
 for k,x in vs.items():ck('Normalized Meralco tariff cells',x,F(orig['vat'][k]),(m,k))
 ck('Normalized Meralco tariff cells',exp,F(orig['export_rate']),m);ck('Normalized Meralco tariff cells',lft,F(orig['benchmark_lft']),m)
 T[m]=dict(r=vals,b=bands,v=vs,e=exp,f=lft)
 sub=bil.lower().split('for non-lifeline customers',1)[1]; keep={}
 for ln in sub.splitlines():
  z=re.match(r'^\s*(\d[\d,]*)\s+(.*)',ln)
  if z:
   k=int(z[1].replace(',',''))
   if str(k) not in target[m]:continue
   # All reported nominal total and system-loss lines are taken from PHP, not the per-unit table.
   v=nums(z[2]);keep[k]=v[-1];source_loss[(m,k)]=v[3 if m.endswith('01') else 2]
   if k==5000:break
 assert len(keep)==15,(m,len(keep));bench[m]=keep
 for k,v in keep.items():ck('Ordinary-bill table cells',v,F(target[m][str(k)]),(m,k))
dump()
def bill(m,I,L=None,*,f=F(1,200),posted=False,lossadj=F(0),side=None):
 I=F(I);L=I if L is None else F(L);t=T[m];r=t['r'];vs=t['v']
 b=sum((side if side is not None else I)>z for z in [200,300,400])
 wires=(r['supply_fixed']+r['meter_fixed']+I*(r['meter_energy']+r['supply_energy']+r['reset']+r['adjustment']+t['b'][b]))
 soc=(r['lifeline_subsidy']+r['senior_subsidy'])*L
 price=[r['generation'],r['transmission'],r['system_loss']+lossadj]; supply=[x*I for x in price]
 taxes=sum(supply)+soc+wires+I*(r['power_act_reduction']+r['property_tax'])
 var=[vs[k]*x for k,x in zip(['generation','transmission','system_loss'],supply)]+[vs['other']*wires,vs['other']*soc]
 LFT=f*taxes;ET=sum(c*max(0,I-k) for c,k in [(F(1,10),650),(F(1,10),1000),(F(15,100),1500)])
 qua=lambda n:F(rnd(n),100)
 vat=sum(map(qua,var)) if posted and m>='2025-05' else sum(var)
 lft=qua(LFT) if posted and m>='2025-05' else LFT
 raw=taxes+I*(r['universal']+r['fit_all'])+ET+vat+lft
 return qua(raw) if posted else raw
invoices={};residual={}
for m,table in bench.items():
 out=[];maxloss=0;maxinv=0
 for k,gold in table.items():
  b=bill(m,k,f=T[m]['f'],posted=True);d=b-gold;out.append([k,str(d)])
  ck('Nominal ordinary bills all months',b,gold,(m,k)); ck('Nominal ordinary bills '+('Jan-Jun' if m<'2025-07' else 'Jul-Dec'),b,gold,(m,k))
  delta=F(5,100000) if m in ['2025-07','2025-09'] else F(0)
  check('Source precision sensitivity envelopes',bill(m,k,f=T[m]['f'],posted=True,lossadj=-delta)<=gold<=bill(m,k,f=T[m]['f'],posted=True,lossadj=delta),(m,k))
  maxloss=max(maxloss,abs(source_loss[(m,k)]-F(rnd(T[m]['r']['system_loss']*k),100))); maxinv=max(maxinv,abs(d))
 invoices[m]=dict(exact=sum(F(d)==0 for k,d in out),n=len(out),max_abs_invoice_residual_php=Qfmt(maxinv),max_abs_system_loss_residual_php=Qfmt(maxloss));residual[m]=out
result['invoice_months']=invoices
def pv(m,size=2):return [min(F(size),x*size*F(4,5)/1000) for x in ghi[m]]
def exp_range(m,size,L,kind):
 hh=pv(m,size);G=sum(hh);N=len(hh);C=F(4);P=F(size)
 if kind=='unknown':
  # Amounts of demand which can be hidden outside PV pulses; where C>=P, once this space is full each extra unit costs P/C overlap.
  lo=max(0,(F(L)-sum(C*(1-g/P) for g in hh))*min(C,P)/C)
  hi=min(L,sum(min(C,g) for g in hh))
 else:
  load=F(L,N);lo=sum(min(P,C)*max(0,load/C+g/P-1) for g in hh)
  hi=sum(min(g,load) for g in hh)
  if kind=='hourly-flat':lo=hi
 return F(lo),F(hi),G
def support(m,size,L,kind='unknown',lossadj=F(0)):
 lo,hi,G=exp_range(m,size,L,kind);L=F(L);v=T[m]['e']
 def net(s,side=None):return bill(m,L-s,L,lossadj=lossadj,side=side)-(G-s)*v
 knots=sorted(set([lo,hi]+[L-k for k in [200,300,400,650,1000,1500] if lo<L-k<hi]))
 values=[(net(s),s,True) for s in knots]; chunks=[(x,x,True) for x,s,_ in values]
 for a,b in zip(knots,knots[1:]):
  side=L-(a+b)/2;aa=net(a,side);bb=net(b,side)
  values +=[(aa,a,False),(bb,b,False)];chunks.append((min(aa,bb),max(aa,bb),False))
 return min(values,key=lambda z:(z[0],not z[2])),max(values,key=lambda z:(z[0],z[2])),chunks
monthly={r['month']:r for r in C(art/'monthly_results.csv')};A=J(art/'research_results.json')
for m in T:
 orig=monthly[m];bb=bill(m,450);g=sum(pv(m)); eLo,eHi,_=support(m,2,450);flo,fhi,_=support(m,2,450,'flat');h,_,_=support(m,2,450,'hourly-flat')
 expct={'month':m,'baseline_PHP':bb,'G_kWh':g,'minimum_saving_PHP':bb-max(0,eHi[0]),'maximum_saving_PHP':bb-max(0,eLo[0]),'naive_avg_rate_PHP':bb*g/450,'flat_fine_min_PHP':bb-max(0,fhi[0]),'flat_fine_max_PHP':bb-max(0,flo[0]),'flat_hourly_net_PHP':bb-max(0,h[0]),'doe_residential_PHP_kWh':doe['doe_meralco_residential.csv'][m],'doe_generation_PHP_kWh':doe['doe_meralco_generation.csv'][m],'export_assumption_PHP_kWh':T[m]['e']}
 assert set(expct)==set(orig)
 for k,x in expct.items():
  if k.endswith('_PHP'):ck('Monthly export fields',Qfmt(x),orig[k],(m,k))
  elif k=='month':ck('Monthly export fields',x,orig[k],(m,k))
  else:ck('Monthly export fields',x,F(orig[k]),(m,k))
# Continuous bounds are checked at ALL affine one-sided endpoints for each scenario; each endpoint has an admissible witness for these cases.
def ledger(m,bank,b,c):
 u=min(bank+c,b); return dict(month=m,opening=bank,gross_import=b,eligible=b,ineligible=0,export_credit=c,used=u,cash_due=b-u,closing=bank+c-u)
def lcmp(tag,r,target):
 assert set(target)==set(r)
 for k,v in r.items():ck(tag,v,target[k] if k=='month' else F(target[k]),(r['month'],k))
def annual(modes,size,gold=None,delta=F(0)):
 out={}
 for direction in ['minimum','maximum']:
  B=F(0);cash=F(0);closing=F(0);alone=F(0);ss=[]
  for (m,L) in zip(T,modes):
   adj=delta if m in ['2025-07','2025-09'] else F(0);low,high,_=support(m,size,L,lossadj=adj);ext=high if direction=='minimum' else low
   val,s,att=ext;assert att
   bb=bill(m,L,lossadj=adj);B+=bb;g=sum(pv(m,size));r=ledger(m,closing,bill(m,L-s,L,lossadj=adj),(g-s)*T[m]['e']);cash+=r['cash_due'];closing=r['closing'];ss.append(s);alone+=bb-max(0,val)
   if gold:lcmp('Continuous chronological ledger fields',r,gold[direction]['ledger_exact_PHP'][len(ss)-1])
  if gold:
   j=gold[direction];pairs=[(Qfmt(B),gold['baseline_PHP']),(Qfmt(alone),gold['incorrect_sum_separately_settled_'+('min' if direction=='minimum' else 'max')+'_PHP']),(Qfmt(B-cash),j['saving_bound_PHP']),(B-cash,F(j['saving_exact_PHP'])),(Qfmt(cash),j['cash_PHP']),(True,j['attained']),(ss,list(map(F,j['self_use_kWh']))),(Qfmt(closing),j['closing_credit_PHP'])]
   for x,y in pairs:ck('Annual aggregate fields',x,y,(size,direction))
  out[direction+'_PHP']=Qfmt(B-cash)
 return out
annual([450]*12,2,A['annual']['base_2kw_450kWh']);annual([80,650]*6,4,A['annual']['carryover_stress_4kw_80_650'])
for k,d in [('rounded_rate_lower',F(-5,100000)),('rounded_rate_upper',F(5,100000))]:ck('Annual system-loss sensitivities',annual([450]*12,2,delta=d),A['base_2kw_system_loss_rate_sensitivity'][k])
m='2025-04';a,b,sets=support(m,2,450);base=bill(m,450);G=sum(pv(m));e=T[m]['e'];flat=support(m,2,450,'hourly-flat')[0][0];flatSav=base-max(0,flat)
def has(target):v=base-target;return v>=0 and any((x<=v<=y if cl else x<v<y) for x,y,cl in sets)
ap={'quote_3000_has_witness':has(3000),'quote_5500_has_witness':has(5500),'flat_hourly_quote_has_witness':has(flatSav),'flat_hourly_quote_exact_PHP':str(flatSav),'naive_can_falsely_reject_feasible_max':base*G/450<base-max(0,a[0])}
for k,v in ap.items():ck('April membership checks',v,A['april_checks'][k],k)
near=base-(bill(m,400,450,side=401)-(G-50)*e);at=base-(bill(m,400,450)-(G-50)*e)
result['april']={'generation_kWh':str(Decimal(G.numerator)/Decimal(G.denominator)),'gross_bill_php':Qfmt(base),'min_php':Qfmt(base-b[0]),'max_php':Qfmt(base-a[0]),'left_limit_php':Qfmt(near),'left_limit_exact':str(near),'at_boundary_php':Qfmt(at),'at_boundary_exact':str(at),'cliff_jump_php':Qfmt(at-near),'3000_attainable':has(3000),'flat_hourly_saving_php':Qfmt(flatSav),'flat_subhourly_saving_php':[Qfmt(base-x[0]) for x in support(m,2,450,'flat')[1::-1]]}
for k,v in [('months',len(T)),('nasa_hours',sum(map(len,ghi.values()))),('DOE_series_length',[len(v) for v in doe.values()])]:ck('Research result metadata counts',v,A[k],k)
wit=C(art/'monthly_witnesses.csv');group=defaultdict(list)
for row in wit:group[row['month'],row['bound']].append(row)
for (m,kind),rows in group.items():
 hh=pv(m); lowTot=highTot=Σ=S=F(0);lo,hi,G=exp_range(m,2,450,'unknown')
 for i,r in enumerate(rows):
  a,b,t,g=map(F,[r['anti_load_kWh'],r['aligned_load_kWh'],r['share_of_hour_aligned'],r['pv_kWh']])
  check('Hourly witness rows: all 8 fields',i==int(r['local_hour_index_0']) and g==hh[i] and r['resolution']=='fine' and 0<=a<=4 and 0<=b<=4 and 0<=t<=1 and kind in ('least_savings','most_savings') and m in T,(m,kind,i))
  lowTot+=a;highTot+=b;S+=(1-t)*2*max(0,a/4+g/2-1)+t*min(g,b);Σ+=(1-t)*a+t*b
 x,y,_=support(m,2,450)
 check('Whole witness: physical feasibility and exact optimum',len(rows)==len(hh) and lowTot==highTot==Σ==450 and lo<=S<=hi and bill(m,450-S,450)-(G-S)*T[m]['e']==(y if kind=='least_savings' else x)[0],(m,kind))
dump()
# Exhaustive vectorized integer reprice of every discrete state (no pruning). PHP pre-tax scale 10^-7; VAT/LFT amounts 10^-11.
import numpy as np
def mesh(m,L,G,lo,hi):
 t=T[m];r={k:int(x*10000) for k,x in t['r'].items()};v={k:int(x*10000) for k,x in t['v'].items()}
 assert all(T[m]['r'][k]*10000==n for k,n in r.items());s=np.arange(-(-lo.numerator*1000//lo.denominator),hi.numerator*1000//hi.denominator+1,dtype='int64');I=L*1000-s
 band=np.array([int(n*10000) for n in t['b']],dtype='int64')[np.searchsorted([200000,300000,400000],I,side='left')]
 dr=r['supply_energy']+r['meter_energy']+r['reset']+r['adjustment']
 W=I*(band+dr)+(r['supply_fixed']+r['meter_fixed'])*1000; S=L*1000*(r['lifeline_subsidy']+r['senior_subsidy'])
 taxed=W+S+I*(r['generation']+r['transmission']+r['system_loss']+r['property_tax']+r['power_act_reduction'])
 oldtax=taxed*50; vat=[I*r[k]*v[k] for k in ['generation','transmission','system_loss']]+[W*v['other'],S*v['other']]
 # Integer, round half away from zero for the possibly negative signed subsidy VAT.
 unit=10**9
 def qt(x):return np.sign(x)*((np.abs(x)+unit//2)//unit)
 indirect=(qt(oldtax)+sum(qt(x) for x in vat))*unit if m>='2025-05' else oldtax+sum(vat)
 et=(np.maximum(0,I-650000)*10000000+np.maximum(0,I-1000000)*10000000+np.maximum(0,I-1500000)*15000000)
 billv=qt((taxed+I*(r['universal']+r['fit_all']))*10000+indirect+et)
 # G often has a smaller denominator than 1000; use LCM integer scale.
 import math
 den=math.lcm(G.denominator,1000);ec=int(t['e']*10000);enum=(G.numerator*(den//G.denominator)-s*(den//1000))*ec
 eden=den*100;ecents=(2*enum+eden)//(2*eden)
 net=billv-ecents
 return s,billv,ecents,net
for name,fname in [('case','metered_april.json'),('ledger_stress','metered_ledger_stress.json')]:
 cfg=J(p/'examples'/(name+'.json')); ref=J(art/fname); seq=[];size=int(cfg['kwp']);states=0
 ck('Discrete export scenario label',ref['scenario'],cfg['name'])
 for ix,xx in enumerate(cfg['months']):
  m=xx['period'];L=int(xx['load_kwh']);lo,hi,G=exp_range(m,size,L,'unknown');s,bs,es,net=mesh(m,L,G,lo,hi);states+=len(net)
  r=ref['hours_and_bounds'][m]
  pairs=[(len(ghi[m]),r['ghi_hours']),(G,F(r['potential_pv_kWh'])),([lo,hi],list(map(F,r['self_use_interval_kWh']))),(m in ['2025-07','2025-09'],r['source_precision_flag']),(len(s),ref['optimization_certificate']['admissible_monthly_lattice_counts'][ix])]
  for x,y in pairs:ck('Discrete input metadata and state counts',x,y,m)
  if '04'==m[-2:] and name=='case':
   found=np.any(bs[0]-np.maximum(0,net)==300000);ck('Discrete exact 3000-peso membership',bool(found),False)
  a={}
  for name2,vv in [('minimum_savings',int(max(net))),('maximum_savings',int(min(net)))]:
   rr=ref[name2];sv=F(rr['witness_self_use_kWh'][ix]);k=int(sv*1000)-int(s[0]);check('Posted optimum witness vs full enumeration',sv*1000==int(s[k]) and int(net[k])==vv,(m,name2))
   a[name2]=(F(int(bs[k]),100),F(int(es[k]),100))
  base=F(int(bs[0]),100);eq=bill(m,L,posted=True);ck('Vector posted baseline vs exact Fraction',base,eq,m)
  seq.append((m,base,a))
 for side in ['minimum_savings','maximum_savings']:
  base=bank=cash=F(0);rr=ref[side]
  for i,(m,b,a) in enumerate(seq):
   base+=b;r=ledger(m,bank,*a[side]);bank=r['closing'];cash+=r['cash_due']
   lcmp('Discrete exact chronological ledger fields',r,rr['chronological_ledger_PHP'][i])
  for x,y in [(base-cash,F(rr['saving_exact_PHP'])),(Qfmt(base-cash),rr['saving_PHP']),(cash,F(rr['cash_bound_exact_PHP'])),(Qfmt(cash),rr['witness_cash_PHP']),(True,rr['attained'])]:ck('Discrete aggregate fields',x,y,(fname,side))
 additional.setdefault('exhaustive_grid_states',{})[fname]=states
result['verdict']='Conditional historical research computation: complete for specified cases. Universal centavo billing: no. Public distribution: on hold pending source-rights review, release packaging, and owner approval.'
result['limitations']=['2025 public utility examples only. No individual bill nor actual PV system was validated.','22 ordinary invoices miss nominal centavo totals; source rounding sensitivity is an assumption, not recovered unpublished rates.','NASA hourly GHI is a gridded irradiance estimate, not rooftop AC generation; no subhourly measured shapes.','Sharp sets are conditional on stated PV/load caps, absence of batteries, eligible charges, continuing account, municipal tax, timing and accounting conventions.','NASA transport hash differs; two fresh requests differed only in timings; original raw body is unavailable for byte-by-byte attribution.','This audit verifies quantitative values, not elapsed execution metadata, software authorship, open-source license clearance, real household bills, or market value.']
dump()