"""Exact endpoint and jump-aware certificates for piecewise-affine ordinary bills.

This adapter samples two exact integer arguments *per documented affine band*;
structural tests independently compare its rational reconstruct with the tariff API.
Membership calculations do not fill discontinuity gaps by interpolation.
"""
from dataclasses import dataclass
from fractions import Fraction as Q
from decimal import Decimal
from .ledger import settle,prefix_cash
@dataclass(frozen=True)
class Point:
    value:Q
    s:Q
    attained:bool
    inside:Q
@dataclass(frozen=True)
class Piece:
    a:Q
    b:Q
    va:Q
    vb:Q
    closed:bool
    def extremum(self,high):
        if self.va==self.vb:return Point(self.va,(self.a+self.b)/2,True,(self.a+self.b)/2)
        if (self.va>self.vb)==high:return Point(self.va,self.a,self.closed,(self.a+self.b)/2)
        return Point(self.vb,self.b,self.closed,(self.a+self.b)/2)
    def locate(self,v):
        if self.va==self.vb:return (self.a+self.b)/2 if v==self.va else None
        if min(self.va,self.vb)<v<max(self.va,self.vb) or self.closed and min(self.va,self.vb)<=v<=max(self.va,self.vb):
            return self.a+(v-self.va)*(self.b-self.a)/(self.vb-self.va)
        return None
class Curve:
    def __init__(self,tariff,*,municipal_rate=None,subsidy_kwh=None):
        self.t=tariff;self.v=Q(tariff.export_rate);self.breaks=list(map(Q,tariff.breakpoints))
        bounds=[Q(0)]+self.breaks
        if bounds!=sorted(set(bounds)):raise ValueError('invalid band edges')
        # Segments are wide and integral for the supported residential rates.
        self.municipal_rate=municipal_rate
        self.subsidy_kwh=None if subsidy_kwh is None else Q(subsidy_kwh)
        args={} if municipal_rate is None else {'municipal_rate':municipal_rate}
        surcharge=Q(0)
        if subsidy_kwh is not None:
            # ERC QE social subsidies use IMPORT + SELF-CONSUMPTION, not import only.
            local=Q('0.005' if municipal_rate is None else municipal_rate)
            surcharge=Q(tariff.rates['lifeline_subsidy']+tariff.rates['senior_subsidy'])*(1+Q(tariff.vat['other'])+local)
        # Extend branch lines algebraically for sampling; actual Month never requests
        # imports > measured gross consumption. No invalid meter readings are posted.
        raw=lambda x:Q(tariff.raw_bill(Decimal(x),**args))+(self.subsidy_kwh-x)*surcharge if self.subsidy_kwh is not None else Q(tariff.raw_bill(Decimal(x),**args))
        self.edges={x:raw(int(x)) for x in bounds}
        self.lines=[]
        for i,left in enumerate(bounds):
            right=bounds[i+1] if i+1<len(bounds) else None
            if left.denominator!=1 or right is not None and right-left<=2:raise ValueError('unsupported non-integral or narrow tariff band')
            a=int(left)+1;b=a+1
            slope=raw(b)-raw(a);inter=raw(a)-slope*a
            self.lines.append((left,right,slope,inter))
    def line(self,q):
        for a,b,m,c in self.lines:
            if q>a and (b is None or q<b):return m,c
        raise ValueError(f'not an interior q: {q}')
    def bill(self,q):
        q=Q(q)
        if q<0:raise ValueError('negative import')
        if q in self.edges:return self.edges[q]
        m,b=self.line(q);return m*q+b
@dataclass
class Month:
    label:str
    curve:Curve
    total:Q
    gen:Q
    lo:Q
    hi:Q
    fixed:Q=Q(0)
    def __post_init__(self):
        self.total,self.gen,self.lo,self.hi,self.fixed=map(Q,(self.total,self.gen,self.lo,self.hi,self.fixed))
        if not 0<=self.lo<=self.hi<=min(self.total,self.gen):raise ValueError('invalid energy range')
        if self.fixed<0:raise ValueError('invalid noncreditable floor')
        pcs=self.components(net=False)
        if min(p.extremum(False).value for p in pcs)<self.fixed:raise ValueError('ineligible exceeds smallest import bill')
    def net(self,s):
        return self.curve.bill(self.total-s)-self.fixed-self.curve.v*(self.gen-s)
    def components(self,net=True):
        top=self.total;val=lambda s,b:b-self.fixed-self.curve.v*(self.gen-s) if net else b
        knots=sorted({self.lo,self.hi}|{top-b for b in self.curve.edges if self.lo<top-b<self.hi})
        pieces=[]
        for x in knots:
            f=val(x,self.curve.bill(top-x));pieces.append(Piece(x,x,f,f,True))
        for x,y in zip(knots,knots[1:]):
            slope,inter=self.curve.line(top-(x+y)/2)
            a=val(x,slope*(top-x)+inter);b=val(y,slope*(top-y)+inter)
            pieces.append(Piece(x,y,a,b,False))
        return pieces
    def extremum(self,high):
        ends=[p.extremum(high) for p in self.components()]
        v=(max if high else min)(p.value for p in ends)
        return next((p for p in ends if p.value==v and p.attained),next(p for p in ends if p.value==v))
    def settle_at(self,s,bank):
        s=Q(s)
        if not self.lo<=s<=self.hi:raise ValueError('unattainable self-use')
        return settle(self.label,bank,self.curve.bill(self.total-s),self.gen-s,self.curve.v,ineligible=self.fixed)
    def quote(self,target,opening=0):
        """Single month's point-membership, exact (no tolerance). True only with a witness."""
        opening=Q(opening)
        if opening<0:raise ValueError('negative opening bank')
        target=Q(target);baseline=self.curve.bill(self.total);cash=baseline-target
        if cash<self.fixed:return None
        if cash==self.fixed:
            ep=self.extremum(False)
            if ep.value>opening or ep.value==opening and not ep.attained:return None
            if ep.attained:return ep.s
            # Approximate inward, staying on the requested cash plateau.
            mid=self.net(ep.inside);lam=min(Q(1),(Q(opening)-ep.value)/(2*(mid-ep.value)))
            return ep.s+lam*(ep.inside-ep.s)
        required=cash-self.fixed+Q(opening)
        for pc in self.components():
            s=pc.locate(required)
            if s is not None:return s
        return None
def horizon(months,opening=0,*,high_cash):
    """Sharp continuous extrema of total cash under independent per-month exposure sets.
    All credits chronological. Never pretends a one-sided supremum is attained."""
    months=tuple(months);opening=Q(opening)
    labels=[m.label for m in months]
    if not months or labels!=sorted(set(labels)) or opening<0:raise ValueError('horizon must have unique ordered labels and a nonnegative opening balance')
    from datetime import date
    dates=[date.fromisoformat(k+'-01') for k in labels]
    if any((b.year-a.year)*12+b.month-a.month!=1 for a,b in zip(dates,dates[1:])):raise ValueError('billing periods must be consecutive')
    es=[m.extremum(high_cash) for m in months];net=[e.value for e in es];floors=[m.fixed for m in months]
    bound=prefix_cash(net,floors,opening)
    prefix=[Q(0)];v=-opening
    for n in net:v+=n;prefix.append(v)
    top=max(prefix);tight=[i for i,v in enumerate(prefix) if v==top]
    clean=lambda k:all(e.attained for e in es[:k])
    attained=any(map(clean,tight)) if high_cash else all(map(clean,tight))
    # Pick one interior path; below any gap to a nonbinding prefix, this realizes
    # an attainable flattened bank/cash boundary even when component extrema are open.
    move=sum(abs(m.net(e.inside)-e.value) for m,e in zip(months,es) if not e.attained)
    gaps=[top-v for v in prefix if v<top]
    lam=min(Q(1),min(gaps)/(2*move)) if gaps and move else Q(1)
    ss=[e.s if e.attained else e.s+lam*(e.inside-e.s) for e in es]
    rows=[];bank=opening
    for m,s in zip(months,ss):
        r=m.settle_at(s,bank);rows.append(r);bank=r.closing
    feasible_cash=sum(r.cash_due for r in rows)
    if attained!=(bound==feasible_cash):raise AssertionError('witness attainment mismatch')
    return dict(cash_bound=bound,attained=attained,feasible_cash=feasible_cash,self_use=ss,ledger=rows,
                net_extrema=es,baseline=sum(m.posted_baseline() if hasattr(m,'posted_baseline') else m.curve.bill(m.total) for m in months),
                prefix_cash=prefix)
