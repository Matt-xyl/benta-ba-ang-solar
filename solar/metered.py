"""Certified finite-grid search for the *declared* invoice and peso-credit conventions.
No claim about undocumented meter resolution or client-specific invoice precision."""
from fractions import Fraction as Q
from decimal import Decimal as D, localcontext
from math import floor,ceil
from .model import Point
from .ledger import cents,settle

def finite_decimal(x):
    x=Q(x);d=x.denominator
    while d%2==0:d//=2
    while d%5==0:d//=5
    if d!=1:raise ValueError('metered currencies and energies must have terminating decimals')
    with localcontext() as c:
        c.prec=max(45,len(str(abs(x.numerator)))+len(str(x.denominator))+3)
        return D(x.numerator)/D(x.denominator)
def posted(v):return Q(cents(v))
class MeshMonth:
    """Admissible self-use s in nonnegative h*Z, within physical bounds; closed finite search.
    Round the modeled public-schedule bill and earned monthly export credit separately."""
    def __init__(self,month,step='0.001'):
        self.m=month;self.label,self.fixed,self.total,self.curve=month.label,month.fixed,month.total,month.curve
        self.step=Q(step)
        if self.step<=0 or posted(self.fixed)!=self.fixed:raise ValueError('require positive step and cent-valued ineligible floor')
        self.tariff=self.curve.t
        self.args={}
        if self.curve.municipal_rate is not None:self.args['municipal_rate']=self.curve.municipal_rate
        if self.curve.subsidy_kwh is not None:self.args['subsidy_kwh']=finite_decimal(self.curve.subsidy_kwh)
        self._cache={};self._sol={}
        self.n= floor(month.hi/self.step)-ceil(month.lo/self.step)+1
        if self.n<=0:raise ValueError('no admissible meter-grid self-use; use continuous mode or a finer grid')
    def posted_baseline(self):
        return Q(self.tariff.bill(finite_decimal(self.total),**self.args))
    def pair(self,s):
        s=Q(s)
        if (s/self.step).denominator!=1 or not self.m.lo<=s<=self.m.hi:raise ValueError('self-use off meter grid')
        if s not in self._cache:
            b=Q(self.tariff.bill(finite_decimal(self.total-s),**self.args))
            earned=posted((self.m.gen-s)*self.curve.v)
            self._cache[s]=(b,earned)
        return self._cache[s]
    def net(self,s):
        b,e=self.pair(s);return b-self.fixed-e
    def settle_at(self,s,bank):
        b,e=self.pair(s);return settle(self.label,bank,b,1,e,ineligible=self.fixed)
    def extremum(self,high):
        if high in self._sol:return self._sol[high]
        step=self.step;candidates=set()
        for pc in self.m.components():
            if pc.closed:
                if (pc.a/step).denominator==1:candidates.add(pc.a)
                continue
            i,j=floor(pc.a/step)+1,ceil(pc.b/step)-1
            if i>j:continue
            slope=(pc.vb-pc.va)/(pc.b-pc.a)
            # |posted net - affine net| <= .040 PHP (5 VAT lines, LFT,
            # final bill, export credit). Use a deliberately larger .050.
            # An interior index more than .100 raw PHP worse than this
            # segment's best grid endpoint cannot be its posted optimum.
            if slope:
                d=floor(Q('0.100')/(abs(slope)*step))
                if (slope>0)==high:i=max(i,j-d)
                else:j=min(j,i+d)
            candidates.update(z*step for z in range(i,j+1))
        if not candidates:raise AssertionError('feasible grid but no candidates')
        s=(max if high else min)(sorted(candidates),key=self.net)
        self._sol[high]=Point(self.net(s),s,True,s)
        return self._sol[high]
