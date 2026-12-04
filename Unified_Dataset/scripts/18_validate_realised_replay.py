"""Synthetic regression tests; no held-out data used."""
import argparse, csv, importlib, copy
from pathlib import Path
from math import isclose
opt=importlib.import_module('17_scheduling_optimizer')
replay=importlib.import_module('18_realised_replay').replay_schedule

def run(output):
    results=[]
    def plan(ds,k=1): return opt.optimize_schedule([opt.Case(str(i),d) for i,d in enumerate(ds)],n_rooms=k)
    def check(name,ds,ys,starts,finish,delay,ot,k=1):
        p=plan(ds,k); original=copy.deepcopy(p)
        r=replay(p,dict(zip(map(str,range(len(ys))),ys)))
        got={c['case_id']:c['actual_start'] for c in r['cases']}
        assert all(isclose(got[str(i)],s) for i,s in enumerate(starts))
        assert all(isclose(a,b) for a,b in zip(sorted(x['actual_finish'] for x in r['rooms']),sorted(finish)))
        assert isclose(r['total_start_delay'],delay) and isclose(r['total_actual_overtime'],ot)
        assert p==original
        results.append(dict(test=name,status='PASS',actual_starts=';'.join(map(str,starts)),actual_finishes=';'.join(map(str,sorted(finish))),total_delay=delay,overtime=ot))
    check('on_time',[120,100,140],[120,100,140],[0,140,260],[400],0,0)
    check('delay_propagation',[120,100,140],[160,80,160],[0,180,280],[440],60,0)
    check('no_early_start',[120,100],[60,100],[0,140],[240],0,0)
    check('delay_recovery',[120,100,140],[160,40,140],[0,180,260],[400],40,0)
    check('overtime',[400,60],[450,80],[0,470],[550],50,70)
    check('exact_capacity',[460],[480],[0],[480],0,0)
    check('empty_rooms',[120],[150],[0],[0,0,150],0,0,3)
    check('parallel_rooms',[120,120],[200,100],[0,0],[100,200],0,0,2)
    p=plan([120,100])
    def reject(name,fn):
        try: fn()
        except ValueError: results.append(dict(test=name,status='PASS'))
        else: raise AssertionError(name+' not rejected')
    reject('missing_id',lambda:replay(p,{'0':120}))
    reject('extra_id',lambda:replay(p,{'0':120,'1':100,'2':1}))
    reject('nan_duration',lambda:replay(p,{'0':float('nan'),'1':100}))
    reject('zero_duration',lambda:replay(p,{'0':0,'1':100}))
    reject('turnover_mismatch',lambda:replay(p,{'0':120,'1':100},turnover=10))
    reject('capacity_mismatch',lambda:replay(p,{'0':120,'1':100},capacity=500))
    bad=copy.deepcopy(p); bad['schedule'][1]['planned_start']=0
    reject('overlap',lambda:replay(bad,{'0':120,'1':100}))
    output.mkdir(parents=True,exist_ok=True)
    with (output/'realised_replay_validation.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=['test','status','actual_starts','actual_finishes','total_delay','overtime']); w.writeheader(); w.writerows(results)
    for r in results: print(r)
    print(f'{len(results)}/{len(results)} checks passed')

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); run(p.parse_args().output)
