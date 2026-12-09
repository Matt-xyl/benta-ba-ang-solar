"""Run a declared scenario without changing the historical snapshot: python -m solar.case INPUT.json."""
import argparse,json
from fractions import Fraction as Q
from pathlib import Path
from .inputs import verify_inputs,pv_months
from .overlap import exposure
from .model import Curve,Month,horizon
from .ledger import cents
from .metered import MeshMonth,posted
from .study import rowdict
from .tariff import load_tariffs,UNRESOLVED

def checkkeys(obj,allowed,required=()):
    if not isinstance(obj,dict) or set(obj)-set(allowed) or set(required)-set(obj):
        raise ValueError('unexpected or missing scenario fields; see examples/case.json')
def solve(cfg):
    checkkeys(cfg,'name kwp pr ac_kw load_cap_kw mode months opening_credit_php municipal_rate grid_kwh strict_tariff'.split(),['months'])
    verify_inputs();rates=load_tariffs();kw=cfg.get('kwp','2');ac=cfg.get('ac_kw',kw);cap=cfg.get('load_cap_kw','4')
    pr=cfg.get('pr','0.8');mode=cfg.get('mode','fine');base=Q(str(cfg.get('opening_credit_php','0')))
    muni=str(cfg.get('municipal_rate','0.005'));step=cfg.get('grid_kwh')
    if not isinstance(cfg.get('strict_tariff',False),bool):raise ValueError('strict_tariff must be true or false')
    if step is not None and base!=posted(base):raise ValueError('posted opening bank must be in whole centavos')
    gen=pv_months(str(kw),str(pr),ac_cap=str(ac));ms=[];info={}
    for spec in cfg['months']:
        checkkeys(spec,'period load_kwh ineligible_php hourly_load'.split(),['period','load_kwh'])
        k=spec['period'];total=Q(str(spec['load_kwh']));g=gen[k];l=spec.get('hourly_load')
        if l=='flat':l=[total/len(g)]*len(g)
        elif l is not None:
            if not isinstance(l,list):raise ValueError('hourly_load must be null, flat or exact list')
            l=[Q(str(v)) for v in l]
        if cfg.get('strict_tariff') and k in UNRESOLVED:raise ValueError(f'{k}: published-rate precision unresolved; use a different window or explicit sensitivity scenario')
        ex=exposure(g,total,pv_cap=str(ac),load_cap=str(cap),mode=mode,measured=l)
        c=Curve(rates[k],municipal_rate=muni,subsidy_kwh=total)
        m=Month(k,c,total,sum(g),ex.lo,ex.hi,Q(str(spec.get('ineligible_php','0'))))
        ms.append(m if step is None else MeshMonth(m,str(step)));info[k]={'ghi_hours':len(g),'self_use_interval_kWh':[str(ex.lo),str(ex.hi)],'potential_pv_kWh':str(sum(g)),'source_precision_flag':k in UNRESOLVED}
    out={'scenario':cfg.get('name','untitled'),'model':'continuous unrounded sharp bounds' if step is None else 'exact finite self-use lattice, posted bill/credit rounded independently',
         'scope':'QE social subsidies on gross consumption. Ineligible floor as supplied; no obligation/payout for unused credits at horizon end. No private invoice calibrated.',
         'hours_and_bounds':info,'grid_kWh':step}
    for name,high in [('minimum_savings',True),('maximum_savings',False)]:
        r=horizon(ms,base,high_cash=high)
        out[name]={'saving_exact_PHP':str(r['baseline']-r['cash_bound']),'saving_PHP':cents(r['baseline']-r['cash_bound']),'attained':r['attained'],
                   'cash_bound_exact_PHP':str(r['cash_bound']),'witness_cash_PHP':cents(r['feasible_cash']),'witness_self_use_kWh':list(map(str,r['self_use'])),
                   'chronological_ledger_PHP':[rowdict(row) for row in r['ledger']]}
    if step is not None:
        out['optimization_certificate']={'admissible_monthly_lattice_counts':[m.n for m in ms],'actual_distinct_states_evaluated':[len(m._cache) for m in ms],
                                         'pruning':'per-affine-band; posted net error <= PHP 0.04; inspect all states within PHP 0.10 of each band endpoint raw optimum'}
    return out
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('case',type=Path);a.add_argument('--out',type=Path);args=a.parse_args()
    try:z=solve(json.loads(args.case.read_text(encoding='utf-8-sig'),parse_float=str))
    except (KeyError,ValueError,ArithmeticError,TypeError) as e:a.error(str(e))
    s=json.dumps(z,indent=2,ensure_ascii=False)+'\n'
    if args.out:args.out.write_text(s,encoding='utf8')
    else:print(s)
if __name__=='__main__':main()
