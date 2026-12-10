from fractions import Fraction as F
from solar.april_claim import april, classify


def test_exact_membership_and_replay():
    m = april()
    assert classify(m, F(3000)) is None
    for use in (F("49.999"), F(50), F("50.001"), m.lo, m.hi):
        value = m.curve.bill(m.total) - m.settle_at(use, 0).cash_due
        witness = classify(m, value)
        assert m.lo <= witness <= m.hi
        assert m.curve.bill(m.total) - m.settle_at(witness, 0).cash_due == value
