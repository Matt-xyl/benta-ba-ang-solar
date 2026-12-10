"""Map discontinuities in the twelve historical import schedules and exact saving sets."""
import argparse
import csv
from dataclasses import dataclass
from fractions import Fraction as F
from pathlib import Path

from .inputs import pv_months, verify_inputs
from .ledger import cents
from .model import Curve
from .study import build_month
from .tariff import load_tariffs, UNRESOLVED


@dataclass(frozen=True)
class Interval:
    low: F
    high: F
    lower_closed: bool
    upper_closed: bool

    def contains(self, x):
        return ((x > self.low or x == self.low and self.lower_closed)
                and (x < self.high or x == self.high and self.upper_closed))


def unite(pieces):
    """Union of finite exact intervals, keeping a missing singleton when both sides exclude it."""
    answer = []
    for q in sorted(pieces, key=lambda v: (v.low, not v.lower_closed, v.high)):
        if not answer:
            answer.append(q)
            continue
        old = answer[-1]
        if q.low > old.high or (q.low == old.high and not (q.lower_closed or old.upper_closed)):
            answer.append(q)
            continue
        upper = q.upper_closed if q.high > old.high else old.upper_closed
        if q.high == old.high:
            upper = old.upper_closed or q.upper_closed
        answer[-1] = Interval(old.low, max(old.high, q.high), old.lower_closed, upper)
    return answer


def saving_set(month):
    """Map the exact affine net-debit components through the zero-opening-credit settlement."""
    top = month.curve.bill(month.total) - month.fixed
    intervals = []
    for p in month.components():
        low, high = sorted((p.va, p.vb))
        a = top - max(high, 0)
        b = top - max(low, 0)
        # A constant image is attained at an interior point, including a cash floor.
        constant = a == b
        intervals.append(Interval(a, b, p.closed or constant,
                                  p.closed or constant or low < 0))
    return unite(intervals)


def breaks(tariff, municipal_rate="0.005"):
    """At import q, distinguish the attained left value from the right-hand affine limit."""
    c = Curve(tariff, municipal_rate=municipal_rate)
    for i, q in enumerate(c.breaks):
        _, _, ml, bl = c.lines[i]
        _, _, mr, br = c.lines[i+1]
        left, at, right = ml*q+bl, c.bill(q), mr*q+br
        if left != at:
            raise ValueError("unsupported breakpoint ownership")
        yield (q, at, right, right-at, mr-ml)


def run(folder):
    verify_inputs()
    folder.mkdir(parents=True,exist_ok=True)
    pv = pv_months()
    cuts, sets = [], []
    by_month = {}
    for period, tariff in sorted(load_tariffs().items()):
        c = Curve(tariff, municipal_rate="0.005", subsidy_kwh=450)
        m = build_month(period, c, pv[period], 450, 2, "fine")[0]
        components = saving_set(m)
        by_month[period] = components
        for q, at, right, jump, slope in breaks(tariff):
            cuts.append((period, q, at, right, jump, slope,
                         "jump" if jump else "slope-change" if slope else "continuous",
                         period in UNRESOLVED))
        for s in components:
            sets.append((period,s.low,s.high,s.lower_closed,s.upper_closed))
    for name, header, rows in [
        ("tariff-breakpoints.csv",
         ("month","threshold_kwh","bill_at_threshold_php","right_limit_php","exact_jump_php",
          "slope_change_php_per_kwh","classification","invoice_precision_flag"),cuts),
        ("attainable-savings.csv",
         ("month","low_php_exact","high_php_exact","low_included","high_included"),sets),
    ]:
        with (folder / name).open("w",encoding="utf-8",newline="") as f:
            w=csv.writer(f,lineterminator="\n");w.writerow(header);w.writerows(rows)
    n=sum(bool(row[4]) for row in cuts)
    print(f"{n} genuine jumps across {len(cuts)} tested month/threshold pairs.")
    april=by_month["2025-04"]
    print("April saving components; rounded labels only (CSV is exact):")
    for s in april:
        print(("[" if s.lower_closed else "(")+cents(s.low)+", "+cents(s.high)+("]" if s.upper_closed else ")"))
    print("Exact PHP 3,000:","attainable" if any(s.contains(F(3000)) for s in april) else "not attainable")


def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--out",type=Path,default=Path("atlas"))
    run(a.parse_args().out)
if __name__=="__main__": main()
