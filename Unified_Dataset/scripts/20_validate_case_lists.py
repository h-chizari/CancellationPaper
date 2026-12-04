"""Synthetic checks for validation-only list generation."""
import importlib
import tempfile
from pathlib import Path
import numpy as np
import pandas as pd
m=importlib.import_module('20_generate_case_lists')

def main():
    pool=pd.DataFrame({'LOG_ID':[str(i) for i in range(600)],'MRN':[str(i//2) for i in range(600)],'P50':np.tile([60.,90.,130.,180.],150)})
    pool['P90']=pool.P50+40
    rows,s=m.generate(pool,n_lists=10)
    def check(name,ok):
        if not ok: raise AssertionError(name)
        print(name,'PASS')
    check('list_counts',s.scenario.value_counts().to_dict()=={'ordinary':10,'overloaded':10})
    check('case_counts',rows.groupby('list_id').size().eq(12).all())
    check('unique_cases',rows.LOG_ID.is_unique)
    check('unique_patients',rows.merge(pool[['LOG_ID','MRN']],on='LOG_ID').MRN.is_unique)
    check('order',all(g.case_order.tolist()==list(range(1,13)) for _,g in rows.groupby('list_id')))
    check('load_recalculation',np.allclose(rows.groupby('list_id').P50.sum().reindex(s.list_id).to_numpy()+180,s.baseline_workload))
    check('ordinary_range',s.loc[s.scenario.eq('ordinary'),'load_ratio'].between(.8,1).all())
    check('overloaded_range',s.loc[s.scenario.eq('overloaded'),'load_ratio'].between(1,1.2,inclusive='right').all())
    check('reproducibility',rows.equals(m.generate(pool.sample(frac=1,random_state=9),n_lists=10)[0]))
    def reject(name,fn):
        try: fn()
        except ValueError: check(name,True)
        else: check(name,False)
    reject('impossible_range',lambda:m.generate(pool.assign(P50=20,P90=30),n_lists=1,max_attempts=10))
    reject('crossing',lambda:m.generate(pool.assign(P90=1),n_lists=1))
    with tempfile.TemporaryDirectory() as d:
        d=Path(d); data=d/'data.csv'; pred=d/'pred.csv'
        pd.DataFrame({'LOG_ID':['a','b','c'],'MRN':['1','2','3'],'SPLIT':['validation','validation','test']}).to_csv(data,index=False)
        p=pd.DataFrame({'LOG_ID':['a','b'],'P50':[100,120],'P90':[150,180]})
        p.to_csv(pred,index=False)
        check('validation_only',len(m.load_pool(data,pred))==2)
        pd.concat([p,pd.DataFrame({'LOG_ID':['c'],'P50':[100],'P90':[150]})]).to_csv(pred,index=False)
        reject('reject_test_id',lambda:m.load_pool(data,pred))
        p.iloc[:1].to_csv(pred,index=False)
        reject('reject_missing_id',lambda:m.load_pool(data,pred))
    print('14/14 checks passed')

if __name__=='__main__': main()
