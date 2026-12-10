"""Try an exact peso-saving claim against the continuous April 2025 example."""
import argparse
from fractions import Fraction as F
from .inputs import pv_months, verify_inputs
from .ledger import cents
from .model import Curve
from .study import build_month
from .tariff import load_tariffs


def april():
    verify_inputs()
    period = "2025-04"
    curve = Curve(load_tariffs()[period], municipal_rate="0.005", subsidy_kwh=450)
    return build_month(period, curve, pv_months()[period], 450, 2, "fine")[0]


def classify(m, target):
    """Return an attainable self-use in kWh, or None. Do not round the target."""
    target = F(target)
    s = m.quote(target)
    if s is not None and m.curve.bill(m.total) - m.settle_at(s, 0).cash_due != target:
        raise ArithmeticError("membership result has no matching settlement witness")
    return s


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pesos", nargs="?", default="3000",
                   help="exact decimal or fraction in pesos, without thousands separators")
    arg = p.parse_args()
    try:
        target = F(arg.pesos)
    except (ValueError, ZeroDivisionError):
        p.error("enter an exact peso amount such as 3000 or 5999/2")
    m = april()
    print("April 2025 | 450 kWh load | 2 kWp PV | no battery or opening credit")
    print("Self-use (kWh)    Imports (kWh)    Cash saving (PHP; display rounded)")
    for use in (F("49.999"), F(50), F("50.001")):
        gain = m.curve.bill(m.total) - m.settle_at(use, 0).cash_due
        print(f"{float(use):>14.3f}   {float(m.total-use):>14.3f}   {cents(gain):>13}")
    s = classify(m, target)
    if s is None:
        print(f"Exact claim {target} PHP: not attainable in this continuous model.")
    else:
        print(f"Exact claim {target} PHP: attainable; self-use = {s} kWh.")
    print("The three rows illustrate the jump. All affine segments and their endpoints determine membership.")


if __name__ == "__main__":
    main()
