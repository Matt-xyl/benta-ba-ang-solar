"""Chronological conditional single-account credit ledger. All internal units exact PHP."""
from dataclasses import dataclass
from fractions import Fraction as Q
def cents(x):
    """Display only: round half away from zero, avoiding binary floats."""
    x=Q(x);a=abs(x)*100;n=(2*a.numerator+a.denominator)//(2*a.denominator)
    return ('-' if x<0 and n else '')+f'{n//100}.{n%100:02d}'
@dataclass(frozen=True)
class Row:
    month:str
    opening:Q
    gross_import:Q
    eligible:Q
    ineligible:Q
    export_credit:Q
    used:Q
    cash_due:Q
    closing:Q
def settle(month,opening,import_bill,exported_kwh,credit_rate,*,ineligible=0):
    opening,b,e,v,f=map(Q,(opening,import_bill,exported_kwh,credit_rate,ineligible))
    if min(opening,b,e,v,f)<0 or f>b:raise ValueError('invalid bill, opening balance or settlement input')
    credit=e*v;used=min(opening+credit,b-f)
    return Row(month,opening,b,b-f,f,credit,used,b-used,opening+credit-used)
def prefix_cash(net,ineligible,opening=0):
    """Sum of ineligible floors plus largest positive cumulative eligible net debit less opening bank."""
    n=tuple(map(Q,net));f=tuple(map(Q,ineligible));opening=Q(opening)
    if len(n)!=len(f) or opening<0 or any(v<0 for v in f):raise ValueError('invalid horizon')
    balances=[Q(0)];v=-opening
    for u in n:v+=u;balances.append(v)
    return sum(f)+max(balances)
