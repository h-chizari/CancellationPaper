"""Validation-only paired scheduling analysis; no automatic lambda selection."""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
import pandas as pd

METRICS = ['total_actual_overtime','total_start_delay','mean_actual_start','actual_makespan']
BUDGET = ['total_p50','total_buffer','total_planned_duration','total_planned_workload']
KEY = ['scenario','list_id','risk_lambda']
POLICIES = ['fixed','case_specific']

def require(ok, msg):
    if not ok: raise ValueError(msg)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def load(folder):
    manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
    path=folder/'experiment_summary.csv'
    require(sha(path)==manifest['outputs'][path.name], 'Summary hash mismatch')
    df=pd.read_csv(path)
    require(manifest['split']=='validation' and set(df.split)=={'validation'}, 'Validation only')
    require(set(df.model)=={manifest['model']}, 'Model mismatch')
    require(len(df)==manifest['n_runs'] and not df.duplicated(KEY+['policy']).any(), 'Missing or duplicate runs')
    require(set(df.policy)==set(POLICIES) and set(df.scenario)=={'ordinary','overloaded'}, 'Unexpected policy or scenario')
    require(df.groupby('list_id').scenario.nunique().eq(1).all(), 'List scenario mismatch')
    require(set(df.solver_status)=={'optimal'} and np.isfinite(df.mip_gap).all() and df.mip_gap.between(0,1e-8).all(), 'Nonoptimal solver result')
    require(np.isfinite(df[METRICS+BUDGET].to_numpy()).all() and (df[METRICS+BUDGET]>=0).all().all(), 'Invalid metric')
    expected=sorted(manifest['lambdas'])
    require(0 in expected and len(expected)==len(set(expected)) and all(0<=x<=1 for x in expected), 'Invalid lambda grid')
    for _,g in df.groupby(['scenario','list_id']):
        require(sorted(g.risk_lambda.unique())==expected and len(g)==2*len(expected), 'Incomplete grid')
        require(g.n_cases.eq(manifest['n_cases']).all(), 'Case count mismatch')
        require(np.allclose(g.total_p50,g.total_p50.iloc[0],rtol=0,atol=1e-7), 'P50 changed across lambda')
    wide=df.pivot(index=KEY,columns='policy',values=METRICS+BUDGET)
    require(not wide.isna().any().any(), 'Incomplete pair')
    for col in BUDGET:
        require(np.allclose(wide[col]['fixed'],wide[col]['case_specific'],rtol=0,atol=1e-7), 'Budget mismatch: '+col)
    for col in METRICS:
        z=wide.loc[wide.index.get_level_values('risk_lambda')==0,col]
        require(np.allclose(z.fixed,z.case_specific,rtol=0,atol=1e-7), 'Lambda zero mismatch')
    return df,wide,manifest

def pareto(a):
    return [not np.any(np.all(a<=x,axis=1)&np.any(a<x,axis=1)) for x in a]

def policy_differences(wide):
    """Return Fixed Buffer minus Case-specific Buffer for each paired metric."""
    return pd.DataFrame({m: wide[m]['fixed'] - wide[m]['case_specific'] for m in METRICS})


def bootstrap_means(values, draws):
    """Compute mean replicates using caller-supplied paired row indices."""
    return values[draws].mean(axis=1)


def percentile_ci95(replicates):
    return np.quantile(replicates, [.025, .975])


def evaluate(df,wide,seed=42,n_boot=10000):
    require(n_boot>=1000,'Use at least 1000 bootstrap draws')
    means=df.groupby(['scenario','risk_lambda','policy'])[METRICS].agg(['mean','std','count'])
    means.columns=['_'.join(x) for x in means.columns]
    means=means.reset_index()
    diffs=policy_differences(wide).reset_index()
    rows=[]; rng=np.random.default_rng(seed)
    for scenario,g in diffs.groupby('scenario'):
        ids=sorted(g.list_id.unique()); n=len(ids)
        require(n>=2,'At least two lists per scenario required')
        draws=rng.integers(0,n,size=(n_boot,n))
        for lam,h in g.groupby('risk_lambda'):
            h=h.set_index('list_id').loc[ids]
            for m in METRICS:
                x=h[m].to_numpy(); lo,hi=percentile_ci95(bootstrap_means(x,draws))
                rows.append(dict(scenario=scenario,risk_lambda=lam,metric=m,n_pairs=n,mean_difference=x.mean(),median_difference=np.median(x),ci95_low=lo,ci95_high=hi,specific_wins=int((x>1e-8).sum()),ties=int((abs(x)<=1e-8).sum()),fixed_wins=int((x< -1e-8).sum())))
    paired=pd.DataFrame(rows)
    # Equal weighting of policies within each scenario; equal weighting of scenarios overall.
    cols=METRICS[:3]
    common=df.groupby(['scenario','risk_lambda','policy'])[cols].mean().groupby(['scenario','risk_lambda']).mean().reset_index()
    overall=common.groupby('risk_lambda')[cols].mean().reset_index().assign(scenario='equal_scenario_average')
    common=pd.concat([common,overall],ignore_index=True)
    common['pareto_optimal']=False
    for _,g in common.groupby('scenario'):
        common.loc[g.index,'pareto_optimal']=pareto(g[cols].to_numpy())
    return means,diffs,paired,common

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,required=True); p.add_argument('--output',type=Path,required=True)
    p.add_argument('--seed',type=int,default=42); p.add_argument('--bootstrap',type=int,default=10000)
    a=p.parse_args(); require(not a.output.exists(),'Output exists; choose new directory')
    df,w,m=load(a.input); tables=evaluate(df,w,a.seed,a.bootstrap)
    a.output.mkdir(parents=True)
    for table,name in zip(tables,['policy_summary.csv','paired_list_differences.csv','paired_statistics.csv','common_lambda_pareto.csv']):
        table.to_csv(a.output/name,index=False)
    (a.output/'manifest.json').write_text(json.dumps(dict(source_summary_sha256=sha(a.input/'experiment_summary.csv'),source_manifest_sha256=sha(a.input/'manifest.json'),seed=a.seed,bootstrap=a.bootstrap,ci='pointwise paired percentile bootstrap; exploratory',difference='fixed minus case_specific',pareto_metrics=METRICS[:3],selection='none',numpy_version=np.__version__,pandas_version=pd.__version__),indent=2),encoding='utf-8')
    print(f'{len(df)} runs; {len(tables[1])} matched pairs; validation only')
    print(tables[3].loc[tables[3].pareto_optimal].to_string(index=False))
    print('No lambda selected. Review trade-offs and prespecify selection rule.')

if __name__=='__main__': main()
