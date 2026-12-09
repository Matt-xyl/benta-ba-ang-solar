"""Invoice reconciliation uses official *typical bill* totals, not the rate file under test."""
from decimal import Decimal as D
from pathlib import Path
import json
import unittest
from solar.tariff import load_tariffs, UNRESOLVED, UnresolvedInvoicePrecision

ROOT=Path(__file__).resolve().parents[1]
class TariffAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t=load_tariffs()
        cls.e=json.loads((ROOT/'data/tariffs_benchmarks_2025.json').read_text(encoding='utf-8'))['months']

    def errors(self, month):
        t=self.t[month]
        return [t.bill(k,municipal_rate=t.benchmark_lft)-D(v) for k,v in self.e[month].items()]

    def test_freeze_set(self):
        v=[e for m in sorted(self.t)[:6] for e in self.errors(m)]
        self.assertEqual(len(v),90)
        self.assertTrue(all(e==0 for e in v))

    def test_blind_holdout_no_fitted_offsets(self):
        errors={m:self.errors(m) for m in sorted(self.t)[6:]}
        v=sum(errors.values(),[])
        self.assertEqual((len(v),sum(e==0 for e in v),max(map(abs,v))),(90,68,D('.10')))
        self.assertEqual({m for m,err in errors.items() if any(err)},UNRESOLVED)
        for m in sorted(set(self.t)-UNRESOLVED):
            self.assertEqual(self.errors(m),[D(0)]*15,m)

    def test_price_precision_envelopes(self):
        for m,t in self.t.items():
            for k,bill in self.e[m].items():
                lo,hi=t.bill_interval(k,municipal_rate=t.benchmark_lft)
                with self.subTest(month=m,kwh=k):
                    self.assertLessEqual(lo,D(bill))
                    self.assertGreaterEqual(hi,D(bill))

    def test_strict_gate(self):
        for m,t in self.t.items():
            if m in UNRESOLVED:
                with self.assertRaises(UnresolvedInvoicePrecision): t.bill(450,strict=True)
            else:
                self.assertEqual(t.bill(450,strict=True),t.bill(450))

    def test_april_export_and_baseline(self):
        a=self.t['2025-04']
        self.assertEqual(a.export_rate,D('7.7854'))
        self.assertEqual(a.rates['generation'],D('7.7795'))
        self.assertEqual(a.raw_bill(450),D('6389.53243650'))
        self.assertEqual(a.bill(450),D('6389.53'))

    def test_all_units_jump(self):
        a=self.t['2025-04']
        for k in (200,300,400):
            bump=a.raw_bill(D(k)+D('.00000001'))-a.raw_bill(k)
            band=a.breakpoints.index(D(k))
            d=k*(a.distribution[band+1]-a.distribution[band])*(1+a.vat['other']+D('.005'))
            self.assertGreater(bump,d)
            self.assertLess(bump-d,D('.000001'))
        self.assertEqual(400*(a.distribution[3]-a.distribution[2])*D('1.125'),D('229.68000'))

    def test_marginal_tax_and_zero(self):
        a=self.t['2025-04']
        for k,exp in [(0,0),(650,0),(700,5),(1000,35),(1500,135),(2000,310)]:
            self.assertEqual(a.energy_tax(k),D(exp))
        self.assertEqual(a.bill(0),D('24.05'))  # conditional fixed-charge extension
        self.assertEqual(a.bill(2001,municipal_rate='0'),a.bill(2001,municipal_rate=0))

    def test_netmeter_subsidy_basis(self):
        for a in self.t.values():
            x=D(200);y=D(450); sr=a.rates['lifeline_subsidy']+a.rates['senior_subsidy']
            self.assertEqual(a.raw_bill(x,subsidy_kwh=y)-a.raw_bill(x),(y-x)*sr*(1+a.vat['other']+D('.005')))
            self.assertEqual(a.bill(x),a.bill(x,subsidy_kwh=x))
            with self.assertRaises(ValueError): a.bill(200,subsidy_kwh=199)

    def test_inputs(self):
        a=self.t['2025-04']
        for x in [-2,'NaN','Infinity',True]:
            with self.assertRaises(ValueError): a.bill(x)
        with self.assertRaises(ValueError): a.bill(200,municipal_rate='-.01')
        with self.assertRaises(ValueError): a.bill(200,municipal_rate='0.02')
        self.assertEqual(len(self.t),12)
        src=json.loads((ROOT/'data/tariffs_sources_2025.json').read_text(encoding='utf-8'))
        self.assertEqual(len(set(d for _,_,_,d in src)),36)
        self.assertTrue(all(url.startswith('https://www.meralco.com.ph/') for _,_,url,_ in src))

