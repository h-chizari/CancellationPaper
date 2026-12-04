"""Synthetic unit and integration checks; no real patient records."""
import argparse, csv, importlib, math
from pathlib import Path
b=importlib.import_module('19_buffer_policies')
o=importlib.import_module('17_scheduling_optimizer')
r=importlib.import_module('18_realised_replay')
P=b.Prediction
base=[P('A',100,120),P('B',150,210),P('C',80,100),P('D',120,220)]
results=[]
def close(a,c):
    assert math.isclose(a,c,rel_tol=1e-9,abs_tol=1e-8),(a,c)
def check(name,fn):
    fn(); results.append(dict(test=name,status='PASS')); print(results[-1])
def example():
    x=b.build_buffer_policies(base)
    assert [v['buffer'] for v in x['fixed']]==[25]*4
    assert [v['buffer'] for v in x['case_specific']]==[10,30,10,50]
    close(x['total_buffer'],100); close(x['total_planned_duration'],550)
def budget(pred,lam):
    x=b.build_buffer_policies(pred,lam)
    for name in ('fixed','case_specific'):
        assert [v['case_id'] for v in x[name]]==[p.case_id for p in pred]
        assert [v['p50'] for v in x[name]]==[p.p50 for p in pred]
        close(sum(v['buffer'] for v in x[name]),x['total_buffer'])
        close(sum(v['planned_duration'] for v in x[name]),x['total_planned_duration'])
    return x
def identical(pred,lam):
    x=budget(pred,lam); assert x['fixed']==x['case_specific']
def integration():
    x=budget(base,.5); plans=[]
    for name in ('fixed','case_specific'):
        plan=o.optimize_schedule([o.Case(v['case_id'],v['planned_duration']) for v in x[name]],n_rooms=2)
        close(sum(v['finish'] for v in plan['rooms']),590)
        assert sum(v['n_cases']>0 for v in plan['rooms'])==2
        assert plan['status']=='optimal'
        replay=r.replay_schedule(plan,{'A':130,'B':180,'C':70,'D':170})
        assert len(replay['cases'])==4
        assert all(v['start_delay']>=0 for v in replay['cases'])
        plans.append(plan)
    close(sum(v['finish'] for v in plans[0]['rooms']),sum(v['finish'] for v in plans[1]['rooms']))
def reject(pred,lam=.5):
    try: b.build_buffer_policies(pred,lam)
    except ValueError: return
    raise AssertionError('Expected ValueError')
def main():
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); a=p.parse_args()
    check('matched_example',example)
    check('lambda_zero',lambda: identical(base,0))
    check('lambda_one',lambda: close(budget(base,1)['total_buffer'],200))
    check('equal_uncertainty',lambda: identical([P('A',100,120),P('B',200,220)],.5))
    check('single_case',lambda: identical([P('A',100,200)],.5))
    check('zero_uncertainty',lambda: identical([P('A',100,100),P('B',200,200)],.5))
    check('uncapped_duration',lambda: close(budget([P('A',400,600)],.5)['fixed'][0]['planned_duration'],500))
    check('fractional_budget',lambda: budget([P('A',100.1,123.4),P('B',80.2,99.8),P('C',20,25)],.37))
    check('milp_replay_integration',integration)
    for name,pred,lam in [('empty',[],.5),('duplicate',[base[0],base[0]],.5),('crossing',[P('A',100,90)],.5),('nan',[P('A',100,float('nan'))],.5),('zero',[P('A',0,100)],.5),('lambda_negative',base,-.1),('lambda_above_one',base,1.1),('lambda_nan',base,float('nan'))]:
        check('reject_'+name,lambda: reject(pred,lam))
    a.output.mkdir(parents=True,exist_ok=True)
    with (a.output/'buffer_policy_validation.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['test','status']); w.writeheader(); w.writerows(results)
    print(f'{len(results)}/{len(results)} checks passed')
if __name__=='__main__': main()
