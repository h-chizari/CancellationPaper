"""Exploratory common-lambda ranking on validation data; never freezes a protocol."""
import argparse
import importlib.util
import json
from pathlib import Path
import numpy as np
import pandas as pd

spec = importlib.util.spec_from_file_location('evaluation22', Path(__file__).with_name('22_evaluate_schedules.py'))
ev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ev)
METRICS = ev.METRICS[:3]

def rank(df, weights, method, n_cases, n_rooms, capacity):
    # Equal policy weights, equal scenario weights, equal list weights within scenario.
    common = (df.groupby(['scenario','risk_lambda','policy'])[METRICS].mean()
              .groupby(['scenario','risk_lambda']).mean()
              .groupby('risk_lambda').mean().reset_index())
    x = common[METRICS].to_numpy()
    lo, hi = x.min(axis=0), x.max(axis=0)
    w = np.asarray(weights, dtype=float)
    ev.require(w.shape == (3,) and np.isfinite(w).all() and (w>=0).all() and w.sum()>0, 'Invalid weights')
    w /= w.sum()
    if method == 'ideal':
        z = np.divide(x-lo, hi-lo, out=np.zeros_like(x), where=hi>lo)
        score = np.sqrt((z*z*w).sum(axis=1))
    elif method == 'capacity_sum':
        z = x / np.array([n_rooms*capacity, n_cases*capacity, capacity])
        score = z @ w
    else:
        raise ValueError('Unknown method')
    for i,m in enumerate(METRICS):
        common['normalized_'+m] = z[:,i]
    common['pareto_optimal'] = ev.pareto(x)
    common['score'] = score
    # Prefer a nondominated candidate, then the smallest lambda for numerical ties.
    eligible = common.loc[common.pareto_optimal]
    best = eligible.score.min()
    selected = eligible.loc[np.isclose(eligible.score,best,rtol=0,atol=1e-12),'risk_lambda'].min()
    common['selected'] = common.risk_lambda.eq(selected)
    return common, dict(minimum=lo.tolist(),maximum=hi.tolist(),weights=w.tolist())

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--weights',type=float,nargs=3,default=[1,1,1],metavar=('OT','DELAY','START'))
    a=p.parse_args()
    ev.require(not a.output.exists(),'Output exists; choose a new directory')
    df,_,m=ev.load(a.input)
    # Configuration keys are defined by the experiment runner manifest.
    n,k,t=int(m['n_cases']),int(m['rooms']),float(m['capacity'])
    ev.require(n>0 and k>0 and np.isfinite(t) and t>0,'Invalid capacity configuration')
    primary, scaling=rank(df,a.weights,'ideal',n,k,t)
    sensitivity=[]
    for label,w in [('equal',[1,1,1]),('overtime_priority',[2,1,1]),('delay_priority',[1,2,1]),('start_priority',[1,1,2]),('user_weights',a.weights)]:
        for method in ['ideal','capacity_sum']:
            r,_=rank(df,w,method,n,k,t)
            row=r.loc[r.selected].iloc[0]
            sensitivity.append(dict(profile=label,method=method,weight_ot=w[0],weight_delay=w[1],weight_start=w[2],risk_lambda=row.risk_lambda,score=row.score,**{v:row[v] for v in METRICS}))
    a.output.mkdir(parents=True)
    primary.to_csv(a.output/'lambda_ranking.csv',index=False)
    pd.DataFrame(sensitivity).to_csv(a.output/'weight_sensitivity.csv',index=False)
    (a.output/'manifest.json').write_text(json.dumps(dict(status='exploratory_not_frozen',split='validation',model=m['model'],source_summary_sha256=ev.sha(a.input/'experiment_summary.csv'),source_manifest_sha256=ev.sha(a.input/'manifest.json'),metrics=METRICS,method='weighted Euclidean distance to min-max ideal; all grid points define scaling',scaling=scaling,tie_rule='nondominated then smallest lambda within 1e-12',n_cases=n,n_rooms=k,capacity=t),indent=2),encoding='utf-8')
    print(primary[['risk_lambda']+METRICS+['pareto_optimal','score','selected']].to_string(index=False))
    print(pd.DataFrame(sensitivity)[['profile','method','risk_lambda']].to_string(index=False))
    print('Exploratory candidate only; no protocol frozen.')

if __name__=='__main__': main()
