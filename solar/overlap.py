"""Sharp one-hour / within-hour solar overlap sets. Arithmetic is rational kWh."""
from fractions import Fraction as Q
from dataclasses import dataclass
def alloc(caps, amount):
    out=[]
    for cap in caps:
        v=min(cap,amount);out.append(v);amount-=v
    if amount:raise ValueError('infeasible energy budget')
    return tuple(out)
def xfill(base, caps, amount):
    head=alloc(base,min(amount,sum(base)));more=alloc([c-x for c,x in zip(caps,head)],amount-sum(head))
    return tuple(x+y for x,y in zip(head,more))
def overlap(l,g,c,p,mode):
    if mode=='hourly':return min(l,g)
    if mode=='fine-min':return min(c,p)*max(Q(0),l/c+g/p-1)
    raise ValueError(mode)
@dataclass(frozen=True)
class Exposure:
    g:tuple
    total:Q
    c:Q
    p:Q
    mode:str
    low_load:tuple
    high_load:tuple
    lo:Q
    hi:Q
    def witness(self,s):
        """Compact constructive certificate. Fine-mode endpoints are time-shared *within* each hour.
        At each hour low: load leads at cap, PV trails at cap (anti-aligned).
        High: both constant at that hour's mean. Hourly mode gives one actual load vector."""
        s=Q(s)
        if not self.lo<=s<=self.hi:raise ValueError('self-use not feasible')
        if self.mode=='fine':
            a=(s-self.lo)/(self.hi-self.lo) if self.hi!=self.lo else Q(0)
            return {'kind':'within-hour time sharing','high_weight':a,
                    'low_hourly_load':self.low_load,'high_hourly_load':self.high_load}
        if s==self.lo:return {'kind':'constant within hours','hourly_load':self.low_load}
        if s==self.hi:return {'kind':'constant within hours','hourly_load':self.high_load}
        # Piecewise-linear interpolation; changes of slope are load=g crossings.
        d=[y-x for x,y in zip(self.low_load,self.high_load)]
        knots=sorted({Q(0),Q(1)}|{(g-x)/v for g,x,v in zip(self.g,self.low_load,d) if v and 0<(g-x)/v<1})
        def value(a):return sum(min(x+a*v,g) for x,v,g in zip(self.low_load,d,self.g))
        a=Q(0);va=self.lo
        for b in knots[1:]:
            vb=value(b)
            if va<=s<=vb and vb!=va:
                t=a+(s-va)*(b-a)/(vb-va)
                return {'kind':'constant within hours','hourly_load':tuple(x+t*v for x,v in zip(self.low_load,d))}
            a,va=b,vb
        raise AssertionError('interval witness not located')
def exposure(hours,total,*,load_cap='4',pv_cap='2',mode='fine',measured=None):
    g=tuple(map(Q,hours));c,p,total=Q(load_cap),Q(pv_cap),Q(total)
    if mode not in ('hourly','fine') or not g or c<=0 or p<=0 or not 0<=total<=len(g)*c or any(x<0 or x>p for x in g):raise ValueError('infeasible load, generation, caps, or mode')
    caps=(c,)*len(g)
    if measured is not None:
        l=tuple(map(Q,measured))
        if len(l)!=len(g) or sum(l)!=total or any(x<0 or x>c for x in l):raise ValueError('measured hours inconsistent')
        low=high=l
    else:
        high=xfill([min(c,v) for v in g],caps,total)
        if mode=='fine':low=xfill([c*(1-v/p) for v in g],caps,total)
        else:
            order=sorted(range(len(g)),key=lambda i:g[i]);low=[Q(0)]*len(g)
            for i,v in zip(order,alloc(caps,total)):low[i]=v
            low=tuple(low)
    lo=sum(overlap(x,v,c,p,'fine-min' if mode=='fine' else 'hourly') for x,v in zip(low,g))
    hi=sum(min(x,v) for x,v in zip(high,g))
    return Exposure(g,total,c,p,mode,tuple(low),tuple(high),lo,hi)
