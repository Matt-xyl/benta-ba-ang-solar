from dataclasses import replace
from decimal import Decimal as D
from fractions import Fraction as F
from itertools import product
import random

import pytest
from solar.storage_dispatch import Battery,Slot,example,optimize,replay


def brute(slots,b,t,other):
    """Enumerate signed moves, not compressed states; bill through the Decimal tariff."""
    q=b.quantum_kwh;cap=int(b.capacity_kwh/q)
    def dec(f): return D(f.numerator)/D(f.denominator)
    load=other+sum(x.load_kwh for x in slots)
    best=None
    for moves in product(range(-cap,cap+1),repeat=len(slots)):
        if sum(moves): continue
        soc=F(0);imp=other;exp=F(0)
        for s,n in zip(slots,moves):
            soc+=n*q
            if not 0<=soc<=b.capacity_kwh: break
            need=s.load_kwh-s.pv_kwh
            if n>0:
                charge=n*q/b.eta_c
                if charge> -need or charge>b.charge_kw_ac*s.hours: break
                need+=charge
            elif n<0:
                discharge=-n*q*b.eta_d
                if discharge>need or discharge>b.discharge_kw_ac*s.hours: break
                need-=discharge
            imp+=max(need,0);exp+=max(-need,0)
        else:
            gross=F(t.raw_bill(dec(imp),subsidy_kwh=dec(load)))
            cash=max(F(0),gross-exp*F(t.export_rate))
            best=cash if best is None else min(best,cash)
    return best


def independently_check_witness(r,ss,b,other):
    prev=F(0);li=other;ex=F(0);loss=F(0)
    for s,row in zip(ss,r["rows"]):
        assert min(row.soc,row.charge_ac,row.discharge_ac,row.imports,row.exports)>=0
        assert row.soc<=b.capacity_kwh and row.charge_ac*row.discharge_ac==0
        assert row.charge_ac<=b.charge_kw_ac*s.hours and row.discharge_ac<=b.discharge_kw_ac*s.hours
        assert row.charge_ac<=max(0,s.pv_kwh-s.load_kwh)
        assert row.discharge_ac<=max(0,s.load_kwh-s.pv_kwh)
        assert row.soc==prev+b.eta_c*row.charge_ac-row.discharge_ac/b.eta_d
        assert s.pv_kwh+row.imports+row.discharge_ac==s.load_kwh+row.exports+row.charge_ac
        li+=row.imports;ex+=row.exports;prev=row.soc;loss+=row.charge_ac-row.discharge_ac
    assert prev==0 and loss>=0 and (li,ex)==(r["imports"],r["exports"])


def test_april_witness_crosses_cliff_and_zero_capacity_reduces_to_pv_only():
    ss,b,t,k=example()
    r=optimize(ss,b,tariff=t,background_load=k)
    independently_check_witness(r,ss,b,k)
    assert (r["pv_only_imports"],r["imports"])==(F("401.75"),F("399.95"))
    z=optimize(ss,replace(b,capacity_kwh=0),tariff=t,background_load=k)
    assert z["cash"]==r["pv_only_cash"] and z["moves"]==(0,0,0,0)
    assert r["pv_only_cash"]-r["cash"]>235


def test_bruteforce_varied_chronology_power_efficiency_and_ownership():
    _,_,t,_=example();rng=random.Random(149)
    for _ in range(90):
        b=Battery(rng.choice([0,1,2]),1,rng.randrange(4),rng.randrange(4),
                  rng.choice([1,F(1,2)]),rng.choice([1,F(1,2)]))
        ss=[Slot(rng.choice([F(1,2),1,2]),rng.randrange(4),rng.randrange(4)) for _ in range(4)]
        other=F(rng.choice([0,196,197,398,400]))
        r=optimize(ss,b,tariff=t,background_load=other)
        independently_check_witness(r,ss,b,other)
        assert r["cash"]==brute(ss,b,t,other)


def test_earlier_deficit_not_served_by_future_pv_and_high_export_price():
    _,_,t,_=example();b=Battery(1,1,1,1,1,1)
    a=Slot(1,1,0);z=Slot(1,0,1)
    assert optimize([a,z],b,tariff=t,background_load=250)["moves"]==(0,0)
    assert optimize([z,a],b,tariff=t,background_load=250)["moves"]==(1,-1)
    assert optimize([z,a],b,tariff=replace(t,export_rate=D(100)),background_load=250)["moves"]==(0,0)


def test_guards_and_terminal_boundary():
    ss,b,t,k=example()
    for actions in [(1,0,0,0),(0,0,-1,0),(9,0,0,-9)]:
        with pytest.raises(ValueError): replay(ss,b,actions)
    with pytest.raises(ValueError): Battery(2,".3",1,1,1,1)
    with pytest.raises(ValueError): Battery(2,".25",1,1,0,1)
    with pytest.raises(ValueError): optimize([],b,tariff=t)
    with pytest.raises(ValueError): optimize(ss,b,tariff=t,background_load=-1)
    with pytest.raises(ValueError): Slot(".5",-1,0)
