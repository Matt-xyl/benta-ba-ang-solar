"""Historical Meralco *ordinary/non-lifeline* residential research tariff.

Inputs and exact internal amounts are Decimal. Monetary amounts round only at the
public bill() boundary in Jan-Apr. From May the source tables round VAT by class
and local franchise tax separately (see docs/TARIFFS.md). Rate bands are ALL-UNITS for distribution, MARGINAL for
residential energy tax. This is not a certified customer billing service.
"""
from dataclasses import dataclass, replace
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path
import json

CENT = D("0.01")
ZERO = D(0)
UNRESOLVED = frozenset({"2025-07","2025-09"})

class UnresolvedInvoicePrecision(ValueError):
    """Published system-loss precision does not reproduce the example invoices."""
DATA = Path(__file__).resolve().parents[1] / "data" / "tariffs_2025.json"

def _number(x):
    if isinstance(x, bool):
        raise ValueError("Boolean is not a quantity")
    n = x if isinstance(x, D) else D(str(x))
    if not n.is_finite():
        raise ValueError("finite number required")
    return n

def _q(x):
    return x.quantize(CENT, rounding=ROUND_HALF_UP)

@dataclass(frozen=True)
class Tariff:
    month: str
    rates: dict
    distribution: tuple
    vat: dict
    export_rate: D
    benchmark_lft: D
    breakpoints = tuple(map(D, (200, 300, 400, 650, 1000, 1500)))

    @staticmethod
    def energy_tax(kwh):
        k = _number(kwh)
        return (max(ZERO, min(k-D(650),D(350)))*D(".10")
              + max(ZERO, min(k-D(1000),D(500)))*D(".20")
              + max(ZERO, k-D(1500))*D(".35"))

    def breakdown(self, kwh, *, municipal_rate="0.005", subsidy_kwh=None):
        """Unrounded, non-overlapping amounts. Their sum is raw_bill."""
        k, f = _number(kwh), _number(municipal_rate)
        if k < ZERO or not ZERO <= f <= D(".01"):
            raise ValueError("require kWh >= 0 and explicit supported LFT in [0, .01]")
        basis = k if subsidy_kwh is None else _number(subsidy_kwh)
        if basis < k:
            raise ValueError("QE subsidy basis (imports + own-use) cannot be below imports")
        r = self.rates
        band = sum(k > b for b in self.breakpoints[:3])
        g = k*r["generation"]
        tr = k*r["transmission"]
        sl = k*r["system_loss"]
        # Power Act Reduction (January) is VAT-exempt; the nonzero entry
        # occurs only in a period whose printed benchmark uses zero LFT.
        par = k*r["power_act_reduction"]
        wires = (k*(self.distribution[band]+r["supply_energy"]+r["meter_energy"]+
                    r["adjustment"]+r["reset"])
                 +basis*(r["lifeline_subsidy"]+r["senior_subsidy"])
                 +r["supply_fixed"]+r["meter_fixed"])
        rpt = k*r["property_tax"]
        lft = (g+tr+sl+wires+rpt+par)*f
        vat = (g*self.vat["generation"]+tr*self.vat["transmission"]+
               sl*self.vat["system_loss"]+wires*self.vat["other"])
        return {"generation":g,"transmission":tr,"system_loss":sl,
                "wires_adjustments_and_social_subsidies":wires,"power_act_reduction":par,
                "real_property_tax":rpt,"local_franchise_tax":lft,"vat":vat,
                "universal_charges":k*r["universal"],"fit_all":k*r["fit_all"],
                "energy_tax":self.energy_tax(k)}

    def raw_bill(self, kwh, *, municipal_rate="0.005", subsidy_kwh=None):
        """Exact finite-decimal amount before final rounding."""
        return sum(self.breakdown(kwh, municipal_rate=municipal_rate, subsidy_kwh=subsidy_kwh).values(), ZERO)

    def bill(self, kwh, *, municipal_rate="0.005", subsidy_kwh=None, strict=False):
        """Research point estimate. strict=True refuses months with unresolved precision."""
        if strict and self.month in UNRESOLVED:
            raise UnresolvedInvoicePrecision(self.month + ": rounded published system-loss rate; use bill_interval for sensitivity")
        if self.month < "2025-05":
            return _q(self.raw_bill(kwh, municipal_rate=municipal_rate, subsidy_kwh=subsidy_kwh))
        k = _number(kwh)
        parts = self.breakdown(k, municipal_rate=municipal_rate, subsidy_kwh=subsidy_kwh)
        subsidies = (k if subsidy_kwh is None else _number(subsidy_kwh))*(self.rates["lifeline_subsidy"]+self.rates["senior_subsidy"])
        dsm = parts["wires_adjustments_and_social_subsidies"] - subsidies
        vats = [_q(parts[x]*self.vat[x]) for x in ("generation","transmission","system_loss")]
        vats.extend([_q(dsm*self.vat["other"]), _q(subsidies*self.vat["other"])])
        parts["vat"] = sum(vats, ZERO)
        parts["local_franchise_tax"] = _q(parts["local_franchise_tax"])
        return _q(sum(parts.values(), ZERO))

    def bill_interval(self, kwh, *, municipal_rate="0.005", subsidy_kwh=None):
        """Published-rate uncertainty, assuming only the flagged system-loss rate was rounded.

        Conservative closed endpoints: if 4-place publication rounded to nearest,
        the unknown rate lies in [published - .00005, published + .00005].
        Gross bill is non-decreasing in the system-loss rate, including VAT/LFT.
        Not an interval for unknown household fees, policies, or any forecast.
        """
        delta = D(".00005") if self.month in UNRESOLVED else ZERO
        return tuple(
            replace(self, rates={**self.rates,"system_loss":self.rates["system_loss"]+d})
            .bill(kwh, municipal_rate=municipal_rate, subsidy_kwh=subsidy_kwh)
            for d in (-delta,delta)
        )

def load_tariffs():
    rows = json.loads(DATA.read_text(encoding="utf-8"))["months"]
    return {m:Tariff(m, {k:D(v) for k,v in t["rates"].items()},
                     tuple(map(D,t["distribution"])),{k:D(v) for k,v in t["vat"].items()},
                     D(t["export_rate"]),D(t["benchmark_lft"])) for m,t in rows.items()}

