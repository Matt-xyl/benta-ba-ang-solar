"""CLI-level integration, including offline reproducibility and certificate replay."""
import csv,json,os,subprocess,sys
from pathlib import Path
from fractions import Fraction as Q
import pytest
from solar.inputs import ROOT,pv_months
from solar.case import solve
from solar.ledger import cents
from solar.overlap import overlap
from solar.tariff import load_tariffs
from solar.model import Curve

def test_cli_blank_output_and_certificates(tmp_path):
    r=subprocess.run([sys.executable,'-m','solar','--no-plots','--out',str(tmp_path)],cwd=ROOT,text=True,capture_output=True,check=True)
    assert '8,760' in r.stdout
    assert not list(tmp_path.glob('*.png'))
    for n in ['monthly_results.csv','monthly_witnesses.csv','research_results.json']:
        assert (ROOT/'artifacts'/n).read_text(encoding='utf8')==(tmp_path/n).read_text(encoding='utf8')
    with (tmp_path/'monthly_results.csv').open() as f:summary={r['month']:r for r in csv.DictReader(f)}
    grouped={};pv=pv_months()
    with (tmp_path/'monthly_witnesses.csv').open() as f:
        for r in csv.DictReader(f):
            k=r['month'];side=r['bound'];g=Q(r['pv_kWh']);i=int(r['local_hour_index_0']);a=Q(r['anti_load_kWh']);b=Q(r['aligned_load_kWh']);w=Q(r['share_of_hour_aligned'])
            result=grouped.setdefault((k,side),[0,Q(0),Q(0)])
            assert i==result[0] and pv[k][i]==g and 0<=w<=1 and 0<=a<=4 and 0<=b<=4
            result[0]+=1;result[1]+=(1-w)*a+w*b
            result[2]+=(1-w)*overlap(a,g,Q(4),Q(2),'fine-min')+w*min(b,g)
    ts=load_tariffs()
    for (k,side),(n,load,s) in grouped.items():
        assert n==len(pv[k]) and load==450
        t=Curve(ts[k],subsidy_kwh=450);b=t.bill(load);gross=t.bill(load-s)
        cash=max(Q(0),gross-t.v*(sum(pv[k])-s))
        col='minimum_saving_PHP' if side=='least_savings' else 'maximum_saving_PHP'
        assert cents(b-cash)==summary[k][col]
    assert len(grouped)==24

def test_case_records_jumps_missing_months_and_strict_gate():
    a=json.loads((ROOT/'examples'/'case.json').read_text());original=solve(a)
    assert original['minimum_savings']['saving_PHP']=='2541.72'
    assert original['maximum_savings']['saving_PHP']=='4772.57'
    assert original['optimization_certificate']['actual_distinct_states_evaluated']==[150]
    assert original['optimization_certificate']['admissible_monthly_lattice_counts']==[326473]
    a['months'][0]['period']='2025-07'
    with pytest.raises(ValueError,match='precision'):solve(a)
    a['months'][0]['period']='2025-04';a['months'].append({'period':'2025-06','load_kwh':'450'})
    with pytest.raises(ValueError,match='consecutive'):solve(a)
    a['typo_default_is_not_ok']=True
    with pytest.raises(ValueError,match='unexpected'):solve(a)

def test_posted_kwh_assertion_is_a_model_choice():
    a=json.loads((ROOT/'examples'/'case.json').read_text());a.pop('grid_kwh');a['months'][0]['hourly_load']='flat'
    assert solve(a)['minimum_savings']['saving_PHP']=='2541.72'
    a['mode']='hourly';h=solve(a)
    assert h['minimum_savings']['saving_exact_PHP']==h['maximum_savings']['saving_exact_PHP']
    assert h['maximum_savings']['saving_PHP']=='3972.25'
