from decimal import Decimal as D
from fractions import Fraction as F
from solar.april_claim import april
from solar.cliff_atlas import Interval, breaks, saving_set, unite
from solar.model import Curve, Month
from solar.tariff import load_tariffs


def test_all_72_raw_thresholds_against_component_formula_and_direct_decimal():
    for t in load_tariffs().values():
        eps=D(".00001")
        for i,(q,at,right,jump,slope) in enumerate(breaks(t)):
            k=D(q.numerator)/D(q.denominator)
            raw=lambda x:t.raw_bill(x,municipal_rate=".005")
            assert at==F(raw(k))
            assert at==F(2*raw(k-eps)-raw(k-2*eps))
            # No rounding here: extrapolate same-side readings only, then compare.
            assert right==F(2*raw(k+eps)-raw(k+2*eps))
            expected=(F(k)*F(t.distribution[i+1]-t.distribution[i])
                      *(1+F(t.vat["other"])+F(".005"))) if i<3 else 0
            assert jump==expected
            assert bool(jump)==(i<3)
            if i>=3: assert slope==[F(".10"),F(".10"),F(".15")][i-3]


def test_april_atlas_and_ownership_and_nonconvexity():
    m=april()
    s=saving_set(m)
    assert len(s)>1 and not any(i.contains(3000) for i in s)
    values={F(3000),F(3200)}
    for v in s:
        values.update((v.low,v.high,(v.low+v.high)/2,v.low-F(1,10**8),v.high+F(1,10**8)))
    for x,y in zip(s,s[1:]): values.add((x.high+y.low)/2)
    for value in values:
        assert any(i.contains(value) for i in s)==(m.quote(value) is not None)
    exact=m.curve.bill(m.total)-m.settle_at(F(50),0).cash_due
    assert any(i.low==exact and i.lower_closed for i in s)


def test_union_preserves_exact_hole_and_handles_bridge_point():
    a=Interval(F(1),F(2),True,False);b=Interval(F(2),F(3),False,False)
    assert len(unite([a,b]))==2
    assert unite([a,b,Interval(F(2),F(2),True,True)])==[Interval(F(1),F(3),True,False)]


def test_cash_floor_plateau_is_closed_even_with_open_tariff_segments():
    t=load_tariffs()["2025-04"]
    m=Month("2025-04",Curve(t,subsidy_kwh=100),F(100),F(10000),F(0),F(100))
    intervals=saving_set(m)
    fixed=m.curve.bill(m.total)
    assert intervals==[Interval(fixed,fixed,True,True)]
