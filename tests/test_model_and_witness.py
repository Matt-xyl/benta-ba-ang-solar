"""Hand-computable controls, adverse cases and solver-vs-exhaustive property tests."""
from fractions import Fraction as Q
from itertools import product
from decimal import Decimal
import random
import pytest
from solar.model import Curve,Month,horizon
from solar.ledger import settle,prefix_cash,cents
from solar.overlap import exposure,overlap
from solar.inputs import pv_months,ghi_hours,verify_inputs,doe_series
class Rate:
    breakpoints=(Decimal(10),)
    export_rate=Decimal(3)
    def raw_bill(self,k):
        return Decimal(2)+k*(Decimal(8) if k<=10 else Decimal(9))
def verify(ex,s):
    w=ex.witness(s)
    if w['kind']=='constant within hours':
        l=w['hourly_load'];assert sum(l)==ex.total
        assert sum(min(x,g) for x,g in zip(l,ex.g))==s
    else:
        a,b,lam=w['low_hourly_load'],w['high_hourly_load'],w['high_weight']
        assert sum(a)==sum(b)==ex.total
        assert all(0<=x<=ex.c for x in a+b)
        lo=sum(overlap(l,g,ex.c,ex.p,'fine-min') for l,g in zip(a,ex.g))
        hi=sum(min(l,g) for l,g in zip(b,ex.g));assert (1-lam)*lo+lam*hi==s
def test_raw_source_date_grids_and_nulls():
    assert len(verify_inputs()['datasets'])==3
    x=ghi_hours();assert len(x)==8760 and x[0][0].isoformat()=='2025-01-01T00:00:00+08:00'
    assert len(doe_series('residential'))==len(doe_series('generation'))==108
    assert doe_series('generation')['2018-01'] is None
    assert doe_series('residential')['2018-01']==Q('9.04')
def test_real_april_energy():
    p=pv_months();assert len(p['2025-04'])==720 and sum(p['2025-04'])==Q('326.472992')
def test_clipped_small_inverter():
    assert max(max(r) for r in pv_months(ac_cap='.1').values())<=Q('.1')
@pytest.mark.parametrize('v,out',[(Q(1,200),'0.01'),(Q(-1,200),'-0.01'),(Q('-0.00001'),'0.00'),(Q('4.444'),'4.44')])
def test_currency(v,out):assert cents(v)==out
def test_cap_and_error_controls():
    for k in [dict(hours=[-1],total=1),dict(hours=[1],total=5),dict(hours=[3],total=1),dict(hours=[1],total=1,measured=[0])]:
        with pytest.raises(ValueError):exposure(**k)
def test_measured_half_hour_counterexample():
    ex=exposure([1],1,load_cap=2,pv_cap=2,mode='fine',measured=[1])
    assert (ex.lo,ex.hi)==(0,1)
    assert exposure([1],1,load_cap=2,pv_cap=2,mode='hourly',measured=[1]).lo==1
    for s in [0,Q(1,4),Q(3,4),1]:verify(ex,s)
def test_extrema_exhaustive():
    # All two-hour integer PV/load shapes with total capacity three in each hour.
    for g1,g2,tot in product(range(4),range(4),range(7)):
        if tot>6:continue
        valid=[(i,tot-i) for i in range(4) if 0<=tot-i<=3]
        for mode in ('hourly','fine'):
            ex=exposure([g1,g2],tot,load_cap=3,pv_cap=3,mode=mode)
            lo=min(sum(overlap(l,g,Q(3),Q(3),'fine-min' if mode=='fine' else 'hourly') for l,g in zip(lp,[g1,g2])) for lp in valid)
            hi=max(sum(min(l,g) for l,g in zip(lp,[g1,g2])) for lp in valid)
            assert (ex.lo,ex.hi)==(lo,hi)
            for s in (ex.lo,(lo+hi)/2,ex.hi): verify(ex,s)
def test_no_pv_placebo():
    m=Month('2025-04',Curve(Rate()),15,0,0,0)
    h=horizon([m],high_cash=False)
    assert h['cash_bound']==h['baseline'] and h['ledger'][0].closing==0
def test_cash_bank_and_irreversibility():
    a=settle('2025-01',0,20,10,5,ineligible=2);b=settle('2025-02',a.closing,120,0,5,ineligible=2)
    assert a.cash_due==2 and a.closing==32 and b.cash_due==88
    assert prefix_cash([-32,118],[2,2])==90
    assert prefix_cash([118,-32],[2,2])==122
    assert a.opening+a.export_credit==a.used+a.closing
    with pytest.raises(ValueError):settle('2025-01',0,1,1,0,ineligible=2)
def test_gap_and_optimality():
    c=Curve(Rate());m=Month('2025-01',c,15,10,0,10)
    for s in [0,Q(1,3),5,Q(51,10),10]:
        target=c.bill(15)-m.settle_at(s,0).cash_due
        assert m.quote(target) is not None
    assert m.quote(Q(60)) is None # jump from lim 60 to 70 at s=5
    assert m.quote(Q(65)) is None
    assert m.quote(Q(70))==5
def test_random_ledger_prefix():
    r=random.Random(2907)
    for _ in range(250):
        start=Q(r.randrange(20));bank=start;tot=0;ns=[];fs=[]
        for i in range(6):
            price=r.randrange(2,14);b=r.randrange(10,100);f=r.randrange(0,b);e=r.randrange(14)
            row=settle('case',bank,b,e,price,ineligible=f)
            assert row.cash_due+row.used==row.gross_import and row.opening+row.export_credit==row.used+row.closing
            bank=row.closing;tot+=row.cash_due;ns.append(b-f-price*e);fs.append(f)
        assert prefix_cash(ns,fs,start)==tot
def test_monthly_endpoint_exhaustive():
    c=Curve(Rate());m=Month('2025-01',c,15,10,0,10);n=Month('2025-02',c,9,7,0,7)
    paths=[]
    for s,t in product(range(11),range(8)):
        row=m.settle_at(s,5);row2=n.settle_at(t,row.closing)
        paths.append(row.cash_due+row2.cash_due)
    assert min(paths)==horizon([m,n],5,high_cash=False)['cash_bound']
    assert max(paths)==horizon([m,n],5,high_cash=True)['cash_bound']
    with pytest.raises(ValueError):horizon([n,m],high_cash=False)
class ReverseRate(Rate):
    # Discontinuity produces nonattained endpoints; false closed interval would
    # declare an impossible claim feasible. This is an intentionally adversarial tariff.
    export_rate=Decimal(5)
    def raw_bill(self,k):return Decimal(200)+(k*10 if k<=10 else k*2)
def test_open_endpoint_and_cash_plateau():
    m=Month('2025-01',Curve(ReverseRate()),15,10,0,10)
    minnet=m.extremum(False);assert minnet.attained
    # net decreases with s in lower-q branch, increases in higher-q branch;
    # force an open min by mirroring the local slopes.
    class T(Rate):
        export_rate=Decimal(1)
        def raw_bill(self,x):return Decimal(200)+(10*x if x<=10 else 2*x)
    n=Month('2025-01',Curve(T()),15,10,0,10);e=n.extremum(False)
    assert not e.attained and e.s==5
    h=horizon([n],high_cash=False);assert not h['attained'] and h['feasible_cash']>h['cash_bound']
    assert n.quote(n.curve.bill(15)-h['cash_bound']) is None
    h2=horizon([n],opening=300,high_cash=False)
    assert h2['attained'] and h2['cash_bound']==h2['feasible_cash']==0
def test_no_flattened_gap():
    from solar.tariff import load_tariffs
    c=Curve(load_tariffs()['2025-04'],subsidy_kwh=450);m=Month('2025-04',c,450,Q('326.472992'),0,Q('326.472992'))
    assert m.quote(3000) is None and m.quote(5500) is None
    high=horizon([m],high_cash=True);low=horizon([m],high_cash=False)
    assert cents(high['baseline'])=='6389.53'
    assert (cents(high['baseline']-high['cash_bound']),cents(low['baseline']-low['cash_bound']))==('2541.72','4772.58')
