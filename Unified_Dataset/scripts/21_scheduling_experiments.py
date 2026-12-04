"""Validation-only paired scheduling experiments on frozen case lists.
Run from scripts/ with modules 17, 18, 19 and 20 alongside this file.
No sampling, test evaluation or lambda selection. Times in minutes.
"""
import argparse
import hashlib
import importlib
import json
import math
from pathlib import Path
import time
import tempfile
import numpy as np
import pandas as pd
import scipy

opt = importlib.import_module('17_scheduling_optimizer')
replay = importlib.import_module('18_realised_replay')
buff = importlib.import_module('19_buffer_policies')
loader = importlib.import_module('20_generate_case_lists')

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def close(a,b):
    return math.isclose(float(a),float(b),rel_tol=1e-9,abs_tol=1e-6)

def load_inputs(data, predictions, folder):
    folder=Path(folder)
    m=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
    require(m['split']=='validation','Only validation lists permitted')
    require(sha(predictions)==m['prediction_sha256'],'Prediction hash mismatch')
    path=folder/'case_lists_PRIVATE.csv'
    require(sha(path)==m['case_lists_sha256'],'Frozen list hash mismatch')
    pool=loader.load_pool(data,predictions)
    require(len(pool)==m['pool_n'],'Pool size mismatch')
    lists=pd.read_csv(path,dtype={'LOG_ID':str,'list_id':str,'scenario':str})
    require(lists.LOG_ID.is_unique and lists.LOG_ID.notna().all(),'Duplicate/missing case IDs')
    require(lists.list_id.notna().all(),'Missing list ID')
    require(len(lists)==2*m['n_lists']*m['n_cases'],'Case count mismatch')
    joined=lists.merge(pool,on='LOG_ID',how='left',suffixes=('','_ref'),validate='one_to_one')
    require(joined.MRN.notna().all() and joined.MRN.is_unique,'Nonvalidation case or reused patient')
    for q in ['P50','P90']:
        require(np.allclose(joined[q],joined[q+'_ref'],rtol=1e-12,atol=1e-8),'Prediction mismatch: '+q)
    require(m['n_cases']>=m['rooms']>0 and m['capacity']>0 and m['turnover']>=0,'Invalid room configuration')
    counts={'ordinary':0,'overloaded':0}
    for lid,g in lists.groupby('list_id',sort=True):
        require(len(g)==m['n_cases'] and sorted(g.case_order)==list(range(1,m['n_cases']+1)),'Invalid case order/count')
        require(g.scenario.nunique()==1,'Mixed scenario')
        s=g.scenario.iloc[0]
        rho=(g.P50.sum()+m['turnover']*(m['n_cases']-m['rooms']))/(m['rooms']*m['capacity'])
        require((s=='ordinary' and .8<=rho<=1) or (s=='overloaded' and 1<rho<=1.2),'Invalid scenario workload')
        counts[s]+=1
    require(all(v==m['n_lists'] for v in counts.values()),'Scenario counts mismatch')
    # Outcomes are accessed only for selected validation IDs, never passed to planning.
    selected=set(lists.LOG_ID); parts=[]
    for chunk in pd.read_csv(data,usecols=['LOG_ID','SPLIT','OR_DURATION_MIN'],dtype={'LOG_ID':str},chunksize=10000):
        parts.append(chunk.loc[chunk.LOG_ID.isin(selected)&chunk.SPLIT.eq('validation'),['LOG_ID','OR_DURATION_MIN']])
    outcomes=pd.concat(parts,ignore_index=True)
    require(outcomes.LOG_ID.is_unique and set(outcomes.LOG_ID)==selected,'Outcome ID mismatch')
    require(np.isfinite(outcomes.OR_DURATION_MIN).all() and (outcomes.OR_DURATION_MIN>0).all(),'Invalid realised durations')
    return m,lists,dict(zip(outcomes.LOG_ID,outcomes.OR_DURATION_MIN))

def run(m,lists,outcomes,lambdas,time_limit=60,progress=True):
    require(lambdas and len(set(lambdas))==len(lambdas) and all(math.isfinite(v) and 0<=v<=1 for v in lambdas),'Invalid lambda grid')
    require(math.isfinite(time_limit) and time_limit>0,'Invalid time limit')
    summaries=[]; cases=[]; rooms=[]
    k,T,tau=m['rooms'],m['capacity'],m['turnover']
    expected=lists.list_id.nunique()*len(lambdas)*2
    for lid,g in lists.groupby('list_id',sort=True):
        g=g.sort_values('case_order')
        pred=[buff.Prediction(r.LOG_ID,r.P50,r.P90) for r in g.itertuples()]
        actual={p.case_id:outcomes[p.case_id] for p in pred}
        baseline=(sum(p.p50 for p in pred)+tau*(len(pred)-k))/(k*T)
        for lam in lambdas:
            policies=buff.build_buffer_policies(pred,lam)
            pair=[]; cache={}
            for policy in ['fixed','case_specific']:
                rows=policies[policy]; durations=tuple(r['planned_duration'] for r in rows)
                key=dict(model=m['model'],split='validation',list_id=lid,scenario=g.scenario.iloc[0],risk_lambda=lam,policy=policy)
                start=time.perf_counter(); reused=durations in cache
                if not reused:
                    cache[durations]=opt.optimize_schedule([opt.Case(r['case_id'],r['planned_duration']) for r in rows],n_rooms=k,capacity=T,turnover=tau,time_limit=time_limit)
                plan=cache[durations]; solve_seconds=time.perf_counter()-start
                result=replay.replay_schedule(plan,actual,capacity=T,turnover=tau)
                byid={r['case_id']:r for r in rows}
                require(set(byid)=={r['case_id'] for r in result['cases']},'Replay IDs mismatch')
                load=sum(r['finish'] for r in plan['rooms'])
                require(close(load,policies['total_planned_duration']+tau*(len(pred)-k)),'Room workload mismatch')
                s=dict(**key,n_cases=len(pred),baseline_load_ratio=baseline,total_p50=policies['total_p50'],total_buffer=policies['total_buffer'],total_planned_duration=policies['total_planned_duration'],total_planned_workload=load,planned_overtime=plan['total_overtime'],planned_unused_capacity=plan['total_unused_capacity'],planned_makespan=plan['makespan'],objective=plan['objective'],solver_status=plan['status'],mip_gap=plan['mip_gap'],dual_bound=plan['dual_bound'],solve_seconds=solve_seconds,reused_plan=reused,**{a:result[a] for a in ['total_start_delay','mean_actual_start','total_actual_overtime','actual_makespan','total_actual_unused_capacity']})
                s['mean_start_delay']=s['total_start_delay']/len(pred)
                s['mean_planned_start']=sum(r['planned_start'] for r in result['cases'])/len(pred)
                pair.append(s)
                for r in result['cases']:
                    p=byid[r['case_id']]
                    cases.append(dict(**key,**r,p50=p['p50'],p90=p['p90'],buffer=p['buffer']))
                for r in result['rooms']:
                    pr=next(x for x in plan['rooms'] if x['room_id']==r['room_id'])
                    rooms.append(dict(**key,**r,planned_overtime=pr['overtime'],planned_unused_capacity=pr['unused_capacity']))
            for field in ['total_p50','total_buffer','total_planned_duration','total_planned_workload']:
                require(close(pair[0][field],pair[1][field]),'Unmatched pair: '+field)
            if lam==0:
                for field in ['total_start_delay','mean_actual_start','total_actual_overtime','actual_makespan']:
                    require(close(pair[0][field],pair[1][field]),'Lambda-zero mismatch')
            summaries.extend(pair)
            if progress: print(f'{len(summaries)}/{expected} | {lid} | lambda={lam:g}',flush=True)
    s,c,r=map(pd.DataFrame,(summaries,cases,rooms))
    keys=['list_id','risk_lambda','policy']
    require(len(s)==expected and not s.duplicated(keys).any(),'Incomplete/duplicate runs')
    require(len(c)==expected*m['n_cases'] and len(r)==expected*k,'Detail count mismatch')
    return s,c,r

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['data','predictions','case-lists','output']:
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--lambdas',type=float,nargs='+',default=[.5])
    p.add_argument('--time-limit',type=float,default=60)
    a=p.parse_args()
    require(not a.output.exists(),'Output already exists; use a new directory')
    m,lists,outcomes=load_inputs(a.data,a.predictions,a.case_lists)
    s,c,r=run(m,lists,outcomes,a.lambdas,a.time_limit)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=a.output.parent) as tmp:
        stage=Path(tmp)/'results'; stage.mkdir()
        for df,name in [(s,'experiment_summary.csv'),(c,'case_results_PRIVATE.csv'),(r,'room_results.csv')]:
            df.to_csv(stage/name,index=False)
        manifest=dict(split='validation',model=m['model'],case_list_manifest_sha256=sha(a.case_lists/'manifest.json'),case_lists_sha256=m['case_lists_sha256'],prediction_sha256=m['prediction_sha256'],cohort_sha256=sha(a.data),lambdas=a.lambdas,time_limit=a.time_limit,n_runs=len(s),rooms=m['rooms'],capacity=m['capacity'],turnover=m['turnover'],n_cases=m['n_cases'],numpy_version=np.__version__,scipy_version=scipy.__version__,pandas_version=pd.__version__,module_sha256={x.__name__:sha(x.__file__) for x in [opt,replay,buff,loader]},runner_sha256=sha(__file__),outputs={f.name:sha(f) for f in stage.iterdir()})
        (stage/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
        require(not a.output.exists(),'Output already exists')
        stage.rename(a.output)
    print(s.groupby(['scenario','risk_lambda','policy'])[['total_actual_overtime','total_start_delay','mean_actual_start']].mean().round(3).to_string())
    print(f'{len(s)}/{len(s)} runs complete; {len(c)} case rows; {len(r)} room rows; validation only')

if __name__=='__main__': main()
