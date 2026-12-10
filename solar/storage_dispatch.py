"""Finite-state PV-only storage dispatch; exact witnesses, no grid charging or battery export."""
from dataclasses import dataclass
from fractions import Fraction as F
from .ledger import cents
from .model import Curve
from .tariff import load_tariffs


def number(x):
    if isinstance(x, (bool,float)):
        raise ValueError("use integers or exact decimal/fraction strings")
    return F(x)


@dataclass(frozen=True)
class Battery:
    capacity_kwh: F
    quantum_kwh: F
    charge_kw_ac: F
    discharge_kw_ac: F
    eta_c: F
    eta_d: F

    def __post_init__(self):
        for key in vars(self):
            object.__setattr__(self,key,number(getattr(self,key)))
        if min(self.capacity_kwh,self.charge_kw_ac,self.discharge_kw_ac)<0 or self.quantum_kwh<=0:
            raise ValueError("invalid size, power or SOC quantum")
        if not (0<self.eta_c<=1 and 0<self.eta_d<=1): raise ValueError("efficiency must be in (0,1]")
        cap=self.capacity_kwh/self.quantum_kwh
        if cap.denominator!=1 or cap>64: raise ValueError("capacity must be an integer 0..64 internal quanta")


@dataclass(frozen=True)
class Slot:
    hours: F
    load_kwh: F
    pv_kwh: F
    def __post_init__(self):
        for key in vars(self):
            object.__setattr__(self,key,number(getattr(self,key)))
        if self.hours<=0 or min(self.load_kwh,self.pv_kwh)<0: raise ValueError("invalid slot energy or duration")


@dataclass(frozen=True)
class Row:
    slot: int
    charge_ac: F
    discharge_ac: F
    soc: F
    imports: F
    exports: F


def replay(slots,battery,moves):
    """Reconstruct and check all energy/power constraints; no simultaneous opposing flows."""
    b=battery
    if len(slots)!=len(moves): raise ValueError("one decision per slot")
    soc=F(0);rows=[]
    for i,(s,n) in enumerate(zip(slots,moves)):
        if type(n) is not int: raise ValueError("actions are signed integer internal quanta")
        change=n*b.quantum_kwh
        charge=max(change,0)/b.eta_c; discharge=max(-change,0)*b.eta_d
        surplus=max(s.pv_kwh-s.load_kwh,0); deficit=max(s.load_kwh-s.pv_kwh,0)
        soc+=change
        if (not 0<=soc<=b.capacity_kwh or charge>min(surplus,b.charge_kw_ac*s.hours)
                or discharge>min(deficit,b.discharge_kw_ac*s.hours)):
            raise ValueError("infeasible energy, capacity, or power")
        rows.append(Row(i,charge,discharge,soc,deficit-discharge,surplus-charge))
    if soc: raise ValueError("terminal SOC must return to zero")
    return tuple(rows)


def optimize(slots,battery,*,tariff,background_load=0):
    """Minimize one modeled month's cash due among allowed discrete dispatches."""
    slots=tuple(slots);b=battery;other=number(background_load)
    if not (1<=len(slots)<=32) or other<0: raise ValueError("1..32 slots and nonnegative background load")
    total_load=other+sum(s.load_kwh for s in slots)
    # Counterfactual gross-consumption subsidy basis excludes battery losses.
    curve=Curve(tariff,municipal_rate=".005",subsidy_kwh=total_load)
    base_import=other+sum(max(s.load_kwh-s.pv_kwh,0) for s in slots)
    base_export=sum(max(s.pv_kwh-s.load_kwh,0) for s in slots)
    cap=int(b.capacity_kwh/b.quantum_kwh);reachable={(0,0)};history=[];expansions=0
    for s in slots:
        surplus=max(s.pv_kwh-s.load_kwh,0);deficit=max(s.load_kwh-s.pv_kwh,0)
        max_in=int(min(surplus,b.charge_kw_ac*s.hours)*b.eta_c/b.quantum_kwh)
        max_out=int(min(deficit,b.discharge_kw_ac*s.hours)/(b.eta_d*b.quantum_kwh))
        parent={}
        for soc,through in sorted(reachable):
            for n in range(-min(soc,max_out),min(cap-soc,max_in)+1):
                expansions+=1
                if expansions>2_000_000: raise ValueError("dispatch exploration limit exceeded; use fewer states")
                state=(soc+n,through+max(n,0))
                if state not in parent: parent[state]=(soc,through,n)
        history.append(parent);reachable=parent.keys()
    # Returned terminal SOC = opening SOC = 0, so accumulated internal charge
    # equals accumulated internal discharge. No fee or degradation per cycle.
    def bill(state):
        internal=state[1]*b.quantum_kwh
        imported=base_import-internal*b.eta_d;exported=base_export-internal/b.eta_c
        return max(F(0),curve.bill(imported)-curve.v*exported)
    end=min((state for state in reachable if state[0]==0),key=lambda state:(bill(state),state[1]))
    net=bill(end);trail=[];state=end
    for parent in reversed(history):
        old_soc,old_through,n=parent[state];trail.append(n);state=(old_soc,old_through)
    moves=tuple(reversed(trail));rows=replay(slots,b,moves)
    imported=other+sum(r.imports for r in rows);exported=sum(r.exports for r in rows)
    if max(F(0),curve.bill(imported)-curve.v*exported)!=net: raise ArithmeticError("witness bill disagrees")
    return dict(moves=moves,rows=rows,imports=imported,exports=exported,cash=net,
                pv_only_cash=bill((0,0)),pv_only_imports=base_import,pv_only_exports=base_export,
                states_at_terminal=sum(soc==0 for soc,_ in reachable),transitions=expansions)


def example():
    slots=[Slot(1,1,3),Slot(1,1,2),Slot(1,2,0),Slot(1,2,0)]
    bat=Battery(2,"1/4",2,2,"4/5","9/10")
    return slots,bat,load_tariffs()["2025-04"],F("397.75")


def main():
    slots,b,t,other=example();r=optimize(slots,b,tariff=t,background_load=other)
    print("Hypothetical load/PV trace under April 2025 tariff. All energy columns in kWh.")
    print("Slot  load     PV    charge AC  discharge AC    end SOC    import   export")
    for step,s in zip(r["rows"],slots):
        print(f"{step.slot+1:>4}{float(s.load_kwh):>6.2f}{float(s.pv_kwh):>7.2f}"
              f"{float(step.charge_ac):>13.3f}{float(step.discharge_ac):>14.3f}"
              f"{float(step.soc):>11.3f}{float(step.imports):>10.3f}{float(step.exports):>9.3f}")
    print(f"Other monthly grid load: {float(other):.2f} kWh. No storage: "
          f"{float(r['pv_only_imports']):.2f} kWh imported; PHP {cents(r['pv_only_cash'])} cash.")
    print(f"With storage: {float(r['imports']):.2f} kWh imported; PHP {cents(r['cash'])} cash.")
    print(f"Difference: PHP {cents(r['pv_only_cash']-r['cash'])} before equipment and degradation costs.")
    print(f"{r['states_at_terminal']} terminal throughput states; {r['transitions']} transitions.")
if __name__=="__main__": main()
