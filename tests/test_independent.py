"""Independent falsification tests: exact witnesses, ledgers and tariff discontinuities.

Toy tariffs here are deliberate adversarial oracles. The named April fixture at
the bottom separately checks a real-data, explicitly conditional research case.
"""
import itertools
import unittest
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction as F

from solar.inputs import pv_months
from solar.ledger import prefix_cash, settle, cents
from solar.metered import MeshMonth
from solar.model import Curve, Month, horizon
from solar.overlap import exposure
from solar.tariff import load_tariffs


class Table:
    def __init__(self, raw, v=1, breaks=()):
        self.raw_bill, self.export_rate, self.breakpoints = raw, v, breaks


def play(months, self_use, opening=0):
    """Independent per-bill, pay-now/use-credit recursion, no solver calls."""
    cash, credit = F(0), F(opening)
    for m, s in zip(months, self_use, strict=True):
        import_charge = m.curve.bill(m.total-s)
        available = credit + (m.gen-s)*m.curve.v
        eligible = import_charge - m.fixed
        used = min(eligible, available)
        cash += import_charge - used
        credit = available - used
    return cash, credit


def ordinance_oracle(schedule, import_kwh, gross_kwh, municipal):
    """Literal decimal transcription, not Tariff.bill/Curve/MeshMonth."""
    d = lambda x: Decimal(F(x).numerator)/Decimal(F(x).denominator)
    q, gross, local = map(d,(import_kwh,gross_kwh,municipal))
    r = schedule.rates
    g = q*r['generation']
    tr = q*r['transmission']
    sl = q*r['system_loss']
    band = sum(q>k for k in (200,300,400))
    dsm = q*(schedule.distribution[band]+r['supply_energy']+r['meter_energy']+
             r['adjustment']+r['reset'])+r['supply_fixed']+r['meter_fixed']
    subsidy = gross*(r['lifeline_subsidy']+r['senior_subsidy'])
    rpt = q*r['property_tax']
    reduction = q*r['power_act_reduction']
    lft = local*(g+tr+sl+dsm+subsidy+rpt+reduction)
    VAT = [g*schedule.vat['generation'],tr*schedule.vat['transmission'],
           sl*schedule.vat['system_loss'],dsm*schedule.vat['other'],subsidy*schedule.vat['other']]
    energy_tax = sum(max(0,min(q,upper)-lower)*Decimal(mult)
                     for lower,upper,mult in ((650,1000,'.10'),(1000,1500,'.20'),(1500,q,'.35')))
    if schedule.month >= '2025-05':
        VAT = [half_up(v) for v in VAT]
        lft = half_up(lft)
    return half_up(g+tr+sl+dsm+subsidy+rpt+reduction+lft+sum(VAT)+
                   q*(r['universal']+r['fit_all'])+energy_tax)


def half_up(v):
    return v.quantize(Decimal('.01'),rounding=ROUND_HALF_UP)


def posting_oracle(month, s, local='0.005'):
    export = month.gen-F(s)
    earned = half_up(Decimal(export.numerator)/Decimal(export.denominator)*month.curve.t.export_rate)
    return ordinance_oracle(month.curve.t,month.total-s,month.total,local), earned


class IndependentProofs(unittest.TestCase):
    def test_tariff_jump_has_unattained_supremum_and_gap(self):
        # Cash for 0<=s<4 is 20+s, but at s=4 it is just 9.
        t=Curve(Table(lambda q: 5+q if q<=4 else 20+q,2,(4,)))
        m=Month('2025-01',t,8,4,0,4)
        lo,hi=(horizon([m],high_cash=v) for v in (False,True))
        self.assertEqual((lo['cash_bound'],lo['attained']), (9,True))
        self.assertEqual((hi['cash_bound'],hi['attained']), (24,False))
        for d in (F(1,10),F(1,100),F(1,10000)):
            self.assertEqual(play([m],[4-d])[0],24-d)
        for required_cash in (10,19,24):
            self.assertIsNone(m.quote(t.bill(8)-required_cash))
        for required_cash in (9,20,23,F(239,10)):
            s=m.quote(t.bill(8)-required_cash)
            self.assertIsNotNone(s)
            self.assertEqual(play([m],[s])[0],required_cash)

    def test_unattained_infimum_can_become_attained_bank_plateau(self):
        # Debit for 0<=s<4 is 24-s ->20+, but s=4 costs 24.
        t=Curve(Table(lambda q: 20+q if q<=4 else 8+3*q,2,(4,)))
        m=Month('2025-01',t,8,4,0,4)
        for bank,expected_cash,attained in [(0,20,False),(20,0,False),(21,0,True),(24,0,True)]:
            h=horizon([m],bank,high_cash=False)
            self.assertEqual((h['cash_bound'],h['attained']),(expected_cash,attained))
            self.assertEqual(h['feasible_cash'],play([m],h['self_use'],bank)[0])
            witness=m.quote(t.bill(8)-expected_cash,bank)
            self.assertEqual(witness is not None,attained)
            if attained:
                self.assertEqual(play([m],[witness],bank)[0], expected_cash)

    def test_horizon_vs_exhaustive_and_later_credits_not_retroactive(self):
        t=Curve(Table(lambda q: 1+2*q,3))
        m=[Month('2025-01',t,2,8,0,2,1),Month('2025-02',t,10,4,0,4,1),Month('2025-03',t,3,6,0,3,1)]
        options=[tuple(F(i,2) for i in range(int(2*a.hi)+1)) for a in m]
        for initial in (0,3,15):
            vals=[play(m,ss,initial)[0] for ss in itertools.product(*options)]
            for high,expected in [(False,min(vals)),(True,max(vals))]:
                h=horizon(m,initial,high_cash=high)
                self.assertTrue(h['attained'])
                self.assertEqual(h['cash_bound'],expected)
                self.assertEqual(play(m,h['self_use'],initial)[0],expected)
        self.assertNotEqual(horizon(m,high_cash=True)['cash_bound'],
                    sum(horizon([month],high_cash=True)['cash_bound'] for month in m))
        self.assertEqual(prefix_cash([7,-10],[1,1]),9)
        self.assertEqual(prefix_cash([-10,7],[1,1]),2)

    def test_prefix_identity_625_paths_including_rounding_and_floors(self):
        for changes in itertools.product((-4,-1,0,2,5),repeat=4):
            credit=F(1,2);cash=0
            for net in changes:
                cash+=2+max(0,net-credit)
                credit=max(0,credit-net)
            self.assertEqual(prefix_cash(changes,[2]*4,F(1,2)),cash)
        self.assertEqual(cents(F(-5,1000)),'-0.01')
        self.assertEqual(cents(F(5,1000)),'0.01')

    def test_hourly_extrema_with_independent_exhaustion(self):
        # Half-unit grid includes all vertices (same cap, one fractional
        # coordinate); enumeration doesn't rely on the greedy sorting logic.
        unit=[F(v,2) for v in range(5)]
        for g in itertools.product([F(0),F(1,2),F(2)],repeat=3):
            paths=list(itertools.product(unit,repeat=3))
            for total in (F(1,2),F(2),F(7,2),F(5)):
                allowed=[x for x in paths if sum(x)==total]
                obs=[sum(min(x,y) for x,y in zip(l,g)) for l in allowed]
                e=exposure(g,total,load_cap=2,pv_cap=2,mode='hourly')
                self.assertEqual((e.lo,e.hi),(min(obs),max(obs)))
                for s in [e.lo,e.hi,(e.lo+2*e.hi)/3]:
                    w=e.witness(s)['hourly_load']
                    self.assertEqual(sum(w),total)
                    self.assertTrue(all(0<=v<=2 for v in w))
                    self.assertEqual(sum(min(l,p) for l,p in zip(w,g)),s)

    def test_mismatch_physical_fine_grid(self):
        g,l=(F(1),),(F(1),)
        a=exposure(g,1,load_cap=2,pv_cap=2,mode='hourly',measured=l)
        b=exposure(g,1,load_cap=2,pv_cap=2,mode='fine',measured=l)
        self.assertEqual((a.lo,a.hi,b.lo,b.hi),(1,1,0,1))
        # Two half-hour adversarial profiles with *identical* totals.
        def subhour(x,y):return sum(min(i,j) for i,j in zip(x,y))*F(1,2)
        self.assertEqual(subhour([2,0],[0,2]),b.lo)
        self.assertEqual(subhour([2,0],[2,0]),b.hi)
        self.assertEqual(b.witness(F(1,3))['high_weight'],F(1,3))
        # Unequal caps: brute force 4 quarter-hours of 0/cap inputs.
        x=exposure([F(3,2)],3,load_cap=4,pv_cap=2,mode='fine',measured=[3])
        perms=lambda caps:set(itertools.permutations(caps))
        ls=perms([4,4,4,0]);gs=perms([2,2,2,0])
        mins=min(sum(min(v,w) for v,w in zip(l,g))*F(1,4) for l in ls for g in gs)
        self.assertEqual(x.lo,mins);self.assertEqual(x.hi,F(3,2))

    def test_input_and_bank_rejections(self):
        for args in [([1],5,dict(load_cap=4)),([1],1,dict(measured=[0])),([3],1,dict(pv_cap=2)),([1],1,dict(measured=[2]))]:
            with self.assertRaises(ValueError): exposure(args[0],args[1],**args[2])
        t=Curve(Table(lambda q:q+1));a=Month('2025-01',t,2,2,0,2);c=Month('2025-03',t,2,2,0,2)
        with self.assertRaises(ValueError): horizon([a,c],high_cash=False)
        with self.assertRaises(ValueError): a.quote(0,opening=-1)
        with self.assertRaises(ValueError): settle('2025-01',0,1,0,1,ineligible=2)

    def test_twelve_month_curve_adapter_at_and_around_every_band(self):
        ts=load_tariffs()
        self.assertEqual(len(ts),12)
        ds=map(Decimal,('0','199.999','200','200.001','300','399.999','400','400.001','650','650.125','1000','1211.875','1500','1500.5'))
        points=list(ds)
        for t in ts.values():
            c=Curve(t)
            for d in points:
                self.assertEqual(c.bill(F(d)),F(t.raw_bill(d)),(t.month,d))

    def test_pruned_finite_grid_vs_exhaustive_centavo_oracle(self):
        schedules=load_tariffs()
        # Two source rounding regimes, including July (published-rate estimate);
        # deliberately test exact 400 kWh crossings and both local-tax cases.
        for key,local in [('2025-01','0'),('2025-04','.005'),('2025-05','.005'),('2025-07','.005')]:
            for step,first,last in [(F(1,4),0,1200),(F(1,1000),49800,50200)]:
                with self.subTest(month=key,step=step):
                    bill=schedules[key];curve=Curve(bill,municipal_rate=local,subsidy_kwh=450)
                    m=Month(key,curve,450,325,step*first,step*last,1)
                    mesh=MeshMonth(m,step)
                    obs={}
                    for idx in range(first,last+1):
                        s=idx*step
                        b,e=posting_oracle(m,s,local)
                        self.assertEqual(b,bill.bill(Decimal(450)-Decimal(s.numerator)/Decimal(s.denominator),
                                                     municipal_rate=local,subsidy_kwh=450))
                        obs[s]=F(b-e)-m.fixed
                        self.assertLessEqual(abs(obs[s]-m.net(s)),F('.04'))
                    self.assertEqual(mesh.n,len(obs))
                    for high,expected in [(False,min(obs.values())),(True,max(obs.values()))]:
                        point=mesh.extremum(high)
                        self.assertEqual(point.value,expected)
                        self.assertEqual(obs[point.s],expected)
                        self.assertTrue(point.attained)
                    with self.assertRaises(ValueError): mesh.pair(step*first+step/2)

    def test_posted_two_month_solver_against_nested_exhaustion(self):
        schedules=load_tariffs()
        months=[]
        for key,total,g,lo,hi in [('2025-04',80,400,5,F('7.5')),('2025-05',402,100,0,4)]:
            m=Month(key,Curve(schedules[key],subsidy_kwh=total),total,g,lo,hi,1)
            months.append(MeshMonth(m,'0.25'))
        sets=[tuple(m.m.lo+i*m.step for i in range(m.n)) for m in months]
        self.assertEqual(tuple(map(len,sets)),(11,17))
        for opening in (Decimal(0),Decimal(40)):
            def ledger(ss):
                bank,cash=opening,Decimal(0)
                for m,s in zip(months,ss,strict=True):
                    bill,earned=posting_oracle(m.m,s)
                    used=min(bill-1,bank+earned)
                    cash+=bill-used
                    bank+=earned-used
                return cash,bank
            rows=[ledger(ss)[0] for ss in itertools.product(*sets)]
            self.assertEqual(len(rows),187)
            for high,expected in [(False,min(rows)),(True,max(rows))]:
                h=horizon(months,F(opening),high_cash=high)
                w,closing=ledger(h['self_use'])
                self.assertEqual(h['cash_bound'],F(expected))
                self.assertEqual(F(w),h['cash_bound'])
                self.assertEqual(F(closing),h['ledger'][-1].closing)
                self.assertTrue(h['attained'])
                self.assertGreater(h['ledger'][0].closing,0)
                self.assertEqual(h['ledger'][1].closing,0)
            self.assertLess(horizon(months,F(opening),high_cash=True)['cash_bound'],
                            sum(horizon([m],high_cash=True)['cash_bound'] for m in months))

    def test_april_measured_inputs_and_prior_verified_results(self):
        k='2025-04';tariff=load_tariffs()[k]
        t=Curve(tariff,subsidy_kwh=450);ordinary=Curve(tariff);g=pv_months()[k]
        self.assertEqual(len(g),720)
        self.assertEqual(sum(g),F('326.472992'))
        ex=exposure(g,450,mode='fine'); a=Month(k,t,450,sum(g),ex.lo,ex.hi)
        self.assertEqual(cents(t.bill(450)),'6389.53')
        for high,expect in [(True,'2541.72'),(False,'4772.58')]:
            h=horizon([a],high_cash=high)
            self.assertTrue(h['attained'])
            self.assertEqual(cents(t.bill(450)-play([a],h['self_use'])[0]),expect)
        self.assertIsNone(a.quote(3000))  # inside outer interval, within tariff gap
        self.assertIsNone(a.quote(5500))
        v=exposure(g,450,mode='hourly',measured=[F(5,8)]*720)
        s=v.lo;self.assertEqual(s,v.hi)
        target=t.bill(450)-play([a],[s])[0]
        self.assertEqual(cents(target),'3972.25')
        self.assertIsNotNone(a.quote(target))
        # Older proof's B(imports, own-use) and source bills for ordinary
        # customers agree at 450 kWh, but are not interchangeable for solar.
        # Gross-basis extra subsidy is (lifeline + senior) on S, including
        # 0.5% local franchise tax and 12% other-charge VAT in this scenario.
        rate=F('0.0009')*(1+F('0.005')+F('0.12'))
        ordinary_m=Month(k,ordinary,450,sum(g),ex.lo,ex.hi)
        for used,expected_raw in [(sum(g),F('4772.57916503952224')),(s,F('3972.25335651544616'))]:
            old_saving=ordinary.bill(450)-play([ordinary_m],[used])[0]
            gross_saving=t.bill(450)-play([a],[used])[0]
            self.assertEqual(old_saving-gross_saving,rate*used)
            self.assertEqual(gross_saving,expected_raw)
        self.assertEqual(cents(ordinary.bill(450)-play([ordinary_m],[sum(g)])[0]),'4772.91')

if __name__ == '__main__':
    unittest.main()
