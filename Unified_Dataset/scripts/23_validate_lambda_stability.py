"""Compare disjoint validation cohorts without retuning the reference candidate."""
import argparse, importlib, json, tempfile
from pathlib import Path
import numpy as np
import pandas as pd

loader=importlib.import_module('20_generate_case_lists')
opt=importlib.import_module('23_lambda_optimization')
ev=opt.ev
require=ev.require
sha=ev.sha


def verify(folder, lists, pool, data, predictions):
    df,wide,m=ev.load(folder)
    patients,lm=loader.historical_patients(pool,lists,sha(predictions),m['model'])
    require(m['cohort_sha256']==sha(data) and m['prediction_sha256']==sha(predictions),'Input hash mismatch')
    require(m['case_list_manifest_sha256']==sha(lists/'manifest.json') and m['case_lists_sha256']==lm['case_lists_sha256'],'List provenance mismatch')
    for key in ['rooms','capacity','turnover','n_cases']:
        require(m[key]==lm[key],'List configuration mismatch: '+key)
    for name,h in m['outputs'].items():
        require(sha(folder/name)==h,'Output hash mismatch: '+name)
    rows=pd.read_csv(lists/'case_lists_PRIVATE.csv',dtype={'LOG_ID':str,'list_id':str})
    require(set(zip(rows.scenario,rows.list_id))==set(zip(df.scenario,df.list_id)),'Run/list mismatch')
    require(rows.groupby('list_id').size().eq(m['n_cases']).all(),'List size mismatch')
    require(rows.groupby('scenario').list_id.nunique().to_dict()=={'ordinary':lm['n_lists'],'overloaded':lm['n_lists']},'Scenario counts mismatch')
    details=pd.read_csv(folder/'case_results_PRIVATE.csv',dtype={'case_id':str,'list_id':str})
    keys=ev.KEY+['policy']
    require(len(details)==len(df)*m['n_cases'] and not details.duplicated(keys+['case_id']).any(),'Case detail count/duplicate mismatch')
    require(set(map(tuple,details[keys].drop_duplicates().to_numpy()))==set(map(tuple,df[keys].to_numpy())),'Case detail run mismatch')
    expected=rows.groupby('list_id').LOG_ID.apply(set).to_dict()
    for key,g in details.groupby(keys):
        require(set(g.case_id)==expected[key[1]],'Case detail IDs mismatch')
    return df,wide,m,patients,lm


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['data','predictions','reference','independent','reference-lists','independent-lists','output']:
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--candidate',type=float,default=.4)
    p.add_argument('--weights',type=float,nargs=3,default=[1,1,1])
    p.add_argument('--bootstrap',type=int,default=10000)
    p.add_argument('--seed',type=int,default=42)
    a=p.parse_args()
    require(not a.output.exists(),'Output exists')
    pool=loader.load_pool(a.data,a.predictions)
    ref,rw,rm,rp,rl=verify(a.reference,a.reference_lists,pool,a.data,a.predictions)
    ind,iw,im,ip,il=verify(a.independent,a.independent_lists,pool,a.data,a.predictions)
    require(not rp.intersection(ip),'Patient overlap between cohorts')
    require(any(x['case_lists_sha256']==rl['case_lists_sha256'] and x['manifest_sha256']==sha(a.reference_lists/'manifest.json') for x in il.get('exclusion_sources',[])),'Independent manifest lacks reference exclusion provenance')
    for k in ['model','split','rooms','capacity','turnover','n_cases','time_limit','prediction_sha256','cohort_sha256','runner_sha256','numpy_version','scipy_version','pandas_version']:
        require(rm[k]==im[k],'Experiment configuration mismatch: '+k)
    require(sorted(rm['lambdas'])==sorted(im['lambdas']),'Lambda grid mismatch')
    require(a.candidate in rm['lambdas'],'Candidate missing from grid')
    for k in ['17_scheduling_optimizer','18_realised_replay','19_buffer_policies']:
        require(rm['module_sha256'][k]==im['module_sha256'][k],'Core module mismatch: '+k)
    require(rl['n_lists']==il['n_lists'],'Different sample sizes')
    n,k,t=rm['n_cases'],rm['rooms'],rm['capacity']
    ranks=[]; comparisons=[]; stats=[]; scenarios=[]; diagnostics=[]
    for label,df,wide in [('reference',ref,rw),('independent',ind,iw)]:
        _,_,paired,common=ev.evaluate(df,wide,seed=a.seed,n_boot=a.bootstrap)
        stats.append(paired.loc[paired.risk_lambda.eq(a.candidate)].assign(cohort=label))
        scenarios.append(common.assign(cohort=label))
        diagnostics.append(dict(cohort=label,runs=len(df),max_mip_gap=float(df.mip_gap.max()),reused_plans=int(df.reused_plan.sum())))
        for profile,w in [('equal',[1,1,1]),('overtime_priority',[2,1,1]),('delay_priority',[1,2,1]),('start_priority',[1,1,2]),('user_weights',a.weights)]:
            for method in ['ideal','capacity_sum']:
                r,_=opt.rank(df,w,method,n,k,t)
                best=r.loc[r.selected].iloc[0]; c=r.loc[r.risk_lambda.eq(a.candidate)].iloc[0]
                comparisons.append(dict(cohort=label,profile=profile,method=method,selected_lambda=best.risk_lambda,candidate_lambda=a.candidate,candidate_score=c.score,best_score=best.score,score_regret=c.score-best.score,candidate_rank=1+int((r.score<c.score-1e-12).sum()),candidate_pareto=bool(c.pareto_optimal),candidate_selected=bool(c.selected)))
                if profile=='user_weights': ranks.append(r.assign(cohort=label,method=method))
    comp=pd.DataFrame(comparisons)
    require(comp.loc[(comp.cohort=='reference')&(comp.profile=='user_weights')&(comp.method=='ideal'),'candidate_selected'].iloc[0],'Candidate does not reproduce reference selection')
    # Scores are normalized separately within each cohort; regret is within-cohort only.
    paired=pd.concat(stats,ignore_index=True)
    paired['ci_excludes_zero']=(paired.ci95_low>0)|(paired.ci95_high<0)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=a.output.parent) as tmp:
        stage=Path(tmp)/'results'; stage.mkdir()
        for name,frame in [('lambda_rankings.csv',pd.concat(ranks,ignore_index=True)),('stability_summary.csv',comp),('candidate_paired_statistics.csv',paired),('scenario_tradeoffs.csv',pd.concat(scenarios,ignore_index=True)),('solver_diagnostics.csv',pd.DataFrame(diagnostics))]:
            frame.to_csv(stage/name,index=False)
        manifest=dict(status='exploratory_validation_only',model=rm['model'],candidate=a.candidate,weights=a.weights,bootstrap=a.bootstrap,seed=a.seed,reference_patients=len(rp),independent_patients=len(ip),patient_overlap=0,reference_manifest_sha256=sha(a.reference/'manifest.json'),independent_manifest_sha256=sha(a.independent/'manifest.json'),reference_lists_sha256=rl['case_lists_sha256'],independent_lists_sha256=il['case_lists_sha256'],scaling='separate cohort min-max; regret within cohort only',selection='reference candidate unchanged; independent optimum diagnostic only',outputs={f.name:sha(f) for f in stage.iterdir()})
        (stage/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
        require(not a.output.exists(),'Output exists'); stage.rename(a.output)
    print(f'Reference patients: {len(rp)}; independent patients: {len(ip)}; overlap: 0')
    print(comp[['cohort','profile','method','selected_lambda','candidate_rank','score_regret','candidate_selected']].to_string(index=False))
    print(paired[['cohort','scenario','metric','n_pairs','mean_difference','ci95_low','ci95_high']].to_string(index=False))
    print('Validation only; reference candidate unchanged; no protocol frozen.')

if __name__=='__main__': main()
