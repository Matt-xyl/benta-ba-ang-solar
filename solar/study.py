"""Offline reproducible flagship experiment; no web calls, no private bills required."""
import argparse, csv, json, sys
from fractions import Fraction as Q
from pathlib import Path
from .inputs import ROOT,DATA,verify_inputs,pv_months,doe_series
from .ledger import cents
from .overlap import exposure
from .model import Curve,Month,horizon
def q(v):return str(v)
def build_month(k,t,g,load,kw,mode='fine',flat=False):
    ex=exposure(g,load,load_cap=4,pv_cap=kw,mode=mode,measured=[Q(load)/len(g)]*len(g) if flat else None)
    return Month(k,t,Q(load),sum(g),ex.lo,ex.hi),ex
def endpoints(ms,opening=0):
    a=horizon(ms,opening,high_cash=True);b=horizon(ms,opening,high_cash=False)
    return a,b
def saving(h):return h['baseline']-h['cash_bound']
def rowdict(row):
    return {k:(v if k=='month' else str(v)) for k,v in vars(row).items()}
def dossier(m,ex,high,low,filename):
    for name,h in [('least_savings',high),('most_savings',low)]:
        w=ex.witness(h['self_use'][0])
        if 'hourly_load' in w:
            aa=bb=w['hourly_load'];p=Q(0)
        else:aa,bb,p=w['low_hourly_load'],w['high_hourly_load'],w['high_weight']
        if sum(aa)!=m.total or sum(bb)!=m.total:raise AssertionError
        for i,(g,a,b) in enumerate(zip(ex.g,aa,bb)):
            filename.writerow((m.label,name,i,q(g),q(a),q(b),q(p),ex.mode))
def run(out,data=DATA):
    from .tariff import load_tariffs
    manifest=verify_inputs(data);ts=load_tariffs();pv=pv_months(data=data);dres=doe_series('residential',data);dgen=doe_series('generation',data)
    keys=sorted(set(pv)&set(ts))
    if len(keys)!=12:raise ValueError('expected 12 matched 2025 months; refusing partial horizon')
    curves={k:Curve(ts[k],subsidy_kwh=450) for k in keys};out=Path(out);out.mkdir(parents=True,exist_ok=True)
    months=[];rows=[];april=None; exs=[]
    with (out/'monthly_witnesses.csv').open('w',encoding='utf8',newline='') as wf:
        wr=csv.writer(wf);wr.writerow(('month','bound','local_hour_index_0','pv_kWh','anti_load_kWh','aligned_load_kWh','share_of_hour_aligned','resolution'))
        for k in keys:
            m,ex=build_month(k,curves[k],pv[k],450,2)
            a,b=endpoints([m])
            if not(a['attained'] and b['attained']):raise AssertionError('this scenario must have endpoint witnesses')
            dossier(m,ex,a,b,wr)
            flatm,flat=build_month(k,curves[k],pv[k],450,2,flat=True)
            aa,bb=endpoints([flatm])
            hm,hh=build_month(k,curves[k],pv[k],450,2,'hourly',True)
            hr=horizon([hm],high_cash=True)
            bill=m.curve.bill(m.total);naive=bill/m.total*m.gen
            rows.append(dict(month=k,G_kWh=str(m.gen),baseline_PHP=cents(bill),minimum_saving_PHP=cents(saving(a)),maximum_saving_PHP=cents(saving(b)),
                        naive_avg_rate_PHP=cents(naive),flat_fine_min_PHP=cents(saving(aa)),flat_fine_max_PHP=cents(saving(bb)),
                        flat_hourly_net_PHP=cents(saving(hr)),doi_residential_PHP_kWh=str(float(dres[k])) if dres[k] is not None else '',
                        doe_generation_PHP_kWh=str(float(dgen[k])) if dgen[k] is not None else '',export_assumption_PHP_kWh=str(float(m.curve.v))))
            if k=='2025-04':april=(m,ex,flatm,hm,hr)
            months.append(m);exs.append(ex)
    for r in rows:r['doe_residential_PHP_kWh']=r.pop('doi_residential_PHP_kWh')
    with (out/'monthly_results.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    annual={}; pv4=pv_months(kw=4,data=data)
    # A low/high alternating illustrative demand scenario chosen to exercise the
    # bank. These are model inputs, not meter readings.
    alt=[build_month(k,Curve(ts[k],subsidy_kwh=80 if i%2==0 else 650),pv4[k],80 if i%2==0 else 650,4)[0] for i,k in enumerate(keys)]
    for label,ms in [('base_2kw_450kWh',months),('carryover_stress_4kw_80_650',alt)]:
        high,low=endpoints(ms)
        def summary(h):
            return {'saving_bound_PHP':cents(saving(h)),'saving_exact_PHP':q(saving(h)),'cash_PHP':cents(h['cash_bound']),
                'attained':h['attained'],'self_use_kWh':[q(s) for s in h['self_use']],
                'closing_credit_PHP':cents(h['ledger'][-1].closing),'ledger_exact_PHP':[rowdict(r) for r in h['ledger']]}
        standalone=[endpoints([m]) for m in ms]
        annual[label]={'baseline_PHP':cents(high['baseline']),'minimum':summary(high),'maximum':summary(low),
          'incorrect_sum_separately_settled_min_PHP':cents(sum(saving(a) for a,b in standalone)),
          'incorrect_sum_separately_settled_max_PHP':cents(sum(saving(b) for a,b in standalone))}
    # Worst public system-loss rate precision at July/September only.
    # For any fixed path, each savings = min of baseline-minus-prefix costs.
    # Each of those terms is nondecreasing in every monthly loss rate since
    # baseline import >= PV import, and its slope times the tax multiplier
    # is nonnegative. Thus all-lower/all-upper rates enclose savings.
    from dataclasses import replace
    from decimal import Decimal
    from .tariff import UNRESOLVED
    sensitivity={}
    for d,label in [(Decimal('-.00005'),'rounded_rate_lower'),(Decimal('.00005'),'rounded_rate_upper')]:
        cases=[]
        for m in months:
            t=ts[m.label]
            if m.label in UNRESOLVED:t=replace(t,rates={**t.rates,'system_loss':t.rates['system_loss']+d})
            cases.append(Month(m.label,Curve(t,subsidy_kwh=m.total),m.total,m.gen,m.lo,m.hi,m.fixed))
        a,b=endpoints(cases);sensitivity[label]=dict(minimum_PHP=cents(saving(a)),maximum_PHP=cents(saving(b)))
    m,ex,flat,hm,hr=april
    findings={ 'model':'conditional ordinary non-lifeline import tariff; QE social subsidies on gross consumption, municipal 0.5%, one continuing commissioned account, eligible whole covered import bill, no battery/curtailment, zero opening credit',
               'rounding':'exact rational until presentation; private per-line/meter rounding not claimed',
               'months':len(keys),'nasa_hours':sum(map(len,pv.values())),'DOE_series_length':[len(dres),len(dgen)],
               'april_checks':{'quote_3000_has_witness':m.quote(Q(3000)) is not None,'quote_5500_has_witness':m.quote(Q(5500)) is not None,
                               'flat_hourly_quote_exact_PHP':q(saving(hr)),'flat_hourly_quote_has_witness':m.quote(saving(hr)) is not None,
                               'naive_can_falsely_reject_feasible_max':(m.curve.bill(m.total)/m.total*m.gen)<saving(endpoints([m])[1])},
               'annual':annual,'base_2kw_system_loss_rate_sensitivity':sensitivity}
    (out/'research_results.json').write_text(json.dumps(findings,indent=2)+'\n',encoding='utf8')
    return rows,findings
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--out',type=Path,default=ROOT/'artifacts');a.add_argument('--no-plots',action='store_true')
    args=a.parse_args();rows,z=run(args.out)
    if not args.no_plots:
        from .visuals import draw
        draw(args.out,rows,z)
    print(f"{z['months']} tariff months; {z['nasa_hours']:,} Manila solar hours; outputs: {args.out}")
    for name,v in z['annual'].items():
        print(f"{name}: PHP {v['minimum']['saving_bound_PHP']} to {v['maximum']['saving_bound_PHP']} in modeled cash-bill savings; not payback.")
if __name__=='__main__':main()
