"""Synthetic unit/integration tests for 17_scheduling_optimizer.py."""
import argparse, csv, importlib, itertools, math
from pathlib import Path
opt=importlib.import_module('17_scheduling_optimizer')

def close(a,b):
    if not math.isclose(a,b,abs_tol=1e-6,rel_tol=1e-9): raise AssertionError((a,b))

def brute(d,k,t=20,cap=480,balance_weight=0.1):
    best=math.inf
    for a in itertools.product(range(k),repeat=len(d)):
        if len(set(a))!=min(len(d),k): continue
        f=[sum(d[i] for i,r in enumerate(a) if r==j)+t*max(a.count(j)-1,0) for j in range(k)]
        v = (sum(max(z-cap,0)+.25*max(cap-z,0) for z in f)
             + .5 * max(f) + balance_weight * (max(f) - min(f)))
        best=min(best,v)
    return best

def run(output):
    output.mkdir(parents=True,exist_ok=True)
    results=[]
    tests=[('single_case',[120],1,[120]),('empty_rooms',[120],3,[0,0,120]),('three_cases_one_room',[120,90,150],1,[400]),('exact_capacity',[220,240],1,[480]),('overtime',[260,240],1,[520]),('balanced_two_rooms',[100,100,100,100],2,[220,220]),('uncapped_duration',[400],1,[400]),('mixed_load',[100,180,240,90,300],3,None),('overloaded',[300,280,260,240,220,200],3,None)]
    for name,d,k,expected in tests:
        r=opt.optimize_schedule([opt.Case(str(i),v) for i,v in enumerate(d)],n_rooms=k)
        f=sorted(z['finish'] for z in r['rooms'])
        if expected is not None:
            for a,b in zip(f,expected): close(a,b)
        close(r['objective'],brute(d,k))
        close(r['total_overtime'],sum(max(v-480,0) for v in f))
        close(r['total_unused_capacity'],sum(max(480-v,0) for v in f))
        if len(r['schedule'])!=len(d) or len({s['case_id'] for s in r['schedule']})!=len(d): raise AssertionError('assignment')
        for room in r['rooms']:
            s=[s for s in r['schedule'] if s['room_id']==room['room_id']]
            for j,v in enumerate(s):
                close(v['planned_start'],0 if j==0 else s[j-1]['planned_end']+20)
                close(v['planned_end'],v['planned_start']+v['planned_duration'])
            close(room['finish'],s[-1]['planned_end'] if s else 0)
        results.append(dict(test=name,status='PASS',room_finishes=';'.join(f'{v:g}' for v in f),overtime=r['total_overtime'],unused_capacity=r['total_unused_capacity'],objective=r['objective'],mip_gap=r['mip_gap']))
    for name,cases in [('reject_duplicate_id',[opt.Case('a',1),opt.Case('a',2)]),('reject_zero_duration',[opt.Case('a',0)]),('reject_nan',[opt.Case('a',float('nan'))])]:
        try: opt.optimize_schedule(cases)
        except ValueError: results.append(dict(test=name,status='PASS'))
        else: raise AssertionError(name)
    durations = [100, 180, 240, 90, 300]
    cases = [opt.Case(str(i), duration) for i, duration in enumerate(durations)]
    for weight in (0., .1, .25, .5, .37, 1e-12):
        plan = opt.optimize_schedule(cases, balance_weight=weight)
        finishes = [room['finish'] for room in plan['rooms']]
        close(plan['objective'], brute(durations, 3, balance_weight=weight))
        close(plan['load_gap'], max(finishes) - min(finishes))
        results.append(dict(test=f'balance_weight_{weight:g}', status='PASS'))
    default = opt.optimize_schedule(cases, 3, 480., 20., 60.)
    assert default == opt.optimize_schedule(cases, balance_weight=.1)
    results.append(dict(test='balance_weight_default_legacy_call', status='PASS'))
    for name, weight in [('negative', -.1), ('nan', math.nan), ('positive_infinity', math.inf),
                         ('negative_infinity', -math.inf), ('nonnumeric', 'invalid'), ('none', None)]:
        try:
            opt.optimize_schedule(cases, balance_weight=weight)
        except ValueError as exc:
            assert 'balance_weight' in str(exc)
        else:
            raise AssertionError(f'Accepted invalid balance_weight: {name}')
        results.append(dict(test=f'reject_balance_weight_{name}', status='PASS'))
    with (output/'room_finish_validation.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=['test','status','room_finishes','overtime','unused_capacity','objective','mip_gap']);w.writeheader();w.writerows(results)
    for r in results: print(r)
    print(f'{len(results)}/{len(results)} checks passed')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args().output)
