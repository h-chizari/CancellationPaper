"""Freeze synthetic OR lists using validation P50 only; never read realised durations."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load_pool(data, predictions):
    cohort = pd.read_csv(data, usecols=['LOG_ID','MRN','SPLIT'], dtype=str)
    require(cohort[['LOG_ID','MRN','SPLIT']].notna().all().all(), 'Missing cohort identifiers')
    require(cohort.LOG_ID.is_unique, 'Duplicate cohort ID')
    require(cohort.groupby('MRN').SPLIT.nunique().max() == 1, 'Patient split overlap')
    val = cohort.loc[cohort.SPLIT.eq('validation'), ['LOG_ID','MRN']]
    pred = pd.read_csv(predictions, dtype={'LOG_ID':str})
    require({'LOG_ID','P50','P90'} <= set(pred), 'Missing prediction columns')
    require(pred.LOG_ID.notna().all() and pred.LOG_ID.is_unique, 'Invalid prediction IDs')
    require(set(pred.LOG_ID) == set(val.LOG_ID), 'Predictions must match entire validation split exactly')
    pred = pred[['LOG_ID','P50','P90']].copy()
    for c in ['P50','P90']:
        pred[c] = pd.to_numeric(pred[c], errors='raise')
    require(np.isfinite(pred[['P50','P90']]).all().all() and (pred.P50 > 0).all() and (pred.P90 >= pred.P50).all(), 'Invalid quantiles')
    return val.merge(pred, on='LOG_ID', validate='one_to_one').sort_values('LOG_ID').reset_index(drop=True)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def historical_patients(pool, folder, prediction_hash, model):
    """Resolve frozen historical case IDs to patient IDs, fail closed."""
    folder = Path(folder)
    m = json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
    path = folder/'case_lists_PRIVATE.csv'
    require(m['split']=='validation' and m['model']==model, 'Historical split/model mismatch')
    require(m['prediction_sha256']==prediction_hash, 'Historical prediction hash mismatch')
    require(sha(path)==m['case_lists_sha256'], 'Historical list hash mismatch')
    rows = pd.read_csv(path, dtype={'LOG_ID':str})
    require(rows.LOG_ID.notna().all() and rows.LOG_ID.is_unique, 'Invalid historical IDs')
    require(len(rows)==2*m['n_lists']*m['n_cases'], 'Historical case count mismatch')
    joined = rows.merge(pool, on='LOG_ID', how='left', suffixes=('','_ref'), validate='one_to_one')
    require(joined.MRN.notna().all() and joined.MRN.is_unique, 'Historical IDs invalid or patient reused')
    for q in ['P50','P90']:
        require(np.allclose(joined[q],joined[q+'_ref'],rtol=1e-12,atol=1e-8), 'Historical quantile mismatch')
    return set(joined.MRN), m


def generate(pool, n_lists=10, n_cases=12, rooms=3, capacity=480, turnover=20, seed=42, max_attempts=100000):
    require(n_lists>0 and n_cases>=rooms>0 and capacity>0 and turnover>=0 and max_attempts>0, 'Invalid configuration')
    require(np.isfinite([capacity,turnover]).all(), 'Nonfinite configuration')
    require(pool.LOG_ID.is_unique and pool[['LOG_ID','MRN']].notna().all().all(), 'Invalid IDs')
    require(np.isfinite(pool[['P50','P90']]).all().all() and (pool.P50>0).all() and (pool.P90>=pool.P50).all(), 'Invalid quantiles')
    pool = pool.sort_values('LOG_ID').reset_index(drop=True)
    rng = np.random.default_rng(seed)
    remaining = np.arange(len(pool))
    p50 = pool.P50.to_numpy(float)
    patients = pool.MRN.to_numpy()
    rows, summaries = [], []
    # Alternate scenario order to reduce systematic depletion of one stratum.
    for k in range(n_lists):
        for scenario in (('ordinary','overloaded') if k%2==0 else ('overloaded','ordinary')):
            require(len(remaining)>=n_cases, 'Insufficient remaining cases')
            for attempt in range(1,max_attempts+1):
                idx = rng.choice(remaining,n_cases,replace=False)
                total = float(p50[idx].sum())
                rho = (total+turnover*(n_cases-rooms))/(rooms*capacity)
                valid = .8<=rho<=1 if scenario=='ordinary' else 1<rho<=1.2
                if valid and len(set(patients[idx]))==n_cases:
                    break
            else:
                raise ValueError(f'Cannot generate {scenario} list {k+1} within {max_attempts} attempts; no outputs written. Reassess design on validation only.')
            lid=f'{scenario}_{k+1:03d}'
            for order,i in enumerate(idx,1):
                r=pool.iloc[i]
                rows.append(dict(list_id=lid,scenario=scenario,case_order=order,LOG_ID=r.LOG_ID,P50=r.P50,P90=r.P90))
            summaries.append(dict(list_id=lid,scenario=scenario,n_cases=n_cases,total_p50=total,baseline_workload=total+turnover*(n_cases-rooms),load_ratio=rho,attempts=attempt))
            remaining=remaining[~np.isin(patients[remaining],patients[idx])]
    return pd.DataFrame(rows),pd.DataFrame(summaries)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['data','predictions','output']:
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--model',required=True)
    p.add_argument('--n-lists',type=int,default=10)
    p.add_argument('--n-cases',type=int,default=12)
    p.add_argument('--rooms',type=int,default=3)
    p.add_argument('--capacity',type=float,default=480)
    p.add_argument('--turnover',type=float,default=20)
    p.add_argument('--seed',type=int,default=42)
    p.add_argument('--max-attempts',type=int,default=100000)
    p.add_argument('--exclude-case-lists',type=Path,nargs='+',default=[],help='Frozen historical case-list directories')
    a=p.parse_args()
    require(not a.output.exists(),'Output directory already exists; use a new directory to preserve frozen lists')
    pool=load_pool(a.data,a.predictions)
    config={k:getattr(a,k) for k in ['n_lists','n_cases','rooms','capacity','turnover','seed','max_attempts']}
    prediction_hash=sha(a.predictions)
    excluded=set(); sources=[]
    for folder in a.exclude_case_lists:
        patients,m=historical_patients(pool,folder,prediction_hash,a.model)
        excluded.update(patients)
        sources.append(dict(case_lists_sha256=m['case_lists_sha256'],manifest_sha256=sha(folder/'manifest.json'),n_patients=len(patients)))
    eligible=pool.loc[~pool.MRN.isin(excluded)].copy()
    require(eligible.MRN.nunique()>=2*a.n_lists*a.n_cases,'Insufficient eligible unique patients')
    rows,summary=generate(eligible,**config)
    selected=set(rows.merge(pool[['LOG_ID','MRN']],on='LOG_ID',validate='one_to_one').MRN)
    require(len(selected)==len(rows) and not selected.intersection(excluded),'Historical patient overlap')
    a.output.mkdir(parents=True,exist_ok=False)
    rows.to_csv(a.output/'case_lists_PRIVATE.csv',index=False)
    summary.to_csv(a.output/'case_list_summary.csv',index=False)
    manifest=dict(**config,model=a.model,split='validation',pool_n=len(pool),ordinary='[0.8,1.0]',overloaded='(1.0,1.2]',sampling='rejection sampling, no patient reuse, alternating scenarios',numpy_version=np.__version__,prediction_sha256=hashlib.sha256(a.predictions.read_bytes()).hexdigest(),case_lists_sha256=hashlib.sha256((a.output/'case_lists_PRIVATE.csv').read_bytes()).hexdigest())
    manifest.update(exclusion_sources=sources,excluded_patients=len(excluded),eligible_cases=len(eligible),eligible_patients=int(eligible.MRN.nunique()),selected_patients=len(selected),historical_patient_overlap=0,cohort_sha256=sha(a.data))
    (a.output/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print(summary.groupby('scenario').agg(lists=('list_id','size'),min_load=('load_ratio','min'),max_load=('load_ratio','max'),max_attempts=('attempts','max')).to_string())
    print(f'Excluded {len(excluded)} historical patients; eligible {eligible.MRN.nunique()} patients; overlap 0')
    print(f'{len(summary)} lists; {len(rows)} cases; validation only')

if __name__=='__main__':
    main()
