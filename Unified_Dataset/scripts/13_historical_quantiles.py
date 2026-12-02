"""Retrospective P0 baseline; no booking-time availability claim.
Run from local private workspace. Only train outcomes fit quantiles.
Select threshold on validation; test evaluation is explicit opt-in.
"""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd

PROC='PRIMARY_PROCEDURE_NM'; Y='OR_DURATION_MIN'

def load(path):
    d=pd.read_csv(path,dtype={'LOG_ID':str,'MRN':str})
    assert d[['LOG_ID','MRN',PROC,Y,'SPLIT']].notna().all().all()
    assert d.LOG_ID.is_unique and d.groupby('MRN').SPLIT.nunique().eq(1).all()
    assert set(d.SPLIT)=={'train','validation','test'}
    assert np.isfinite(d[Y]).all() and d[Y].between(10,1440,inclusive='neither').all()
    return d

def fit(train):
    g=train.groupby(PROC)[Y]
    tab=g.quantile([.5,.9]).unstack().rename(columns={.5:'P50',.9:'P90'})
    tab['TRAIN_N']=g.size()
    return tab, train[Y].quantile([.5,.9]).to_numpy()

def predict(cases, tab, global_q, m):
    p=cases[['LOG_ID',PROC]].join(tab,on=PROC)
    p['TRAIN_N']=p.TRAIN_N.fillna(0).astype(int)
    p['FALLBACK']=p.TRAIN_N<m
    p.loc[p.FALLBACK,['P50','P90']]=global_q
    assert p[['P50','P90']].notna().all().all() and (p.P90>=p.P50).all()
    return p

def metrics(cases,p):
    assert cases.LOG_ID.equals(p.LOG_ID)
    y=cases[Y].to_numpy(); e=y-p.P90.to_numpy()
    return dict(n=len(y),p50_mae=np.abs(y-p.P50.to_numpy()).mean(),p90_pinball=np.maximum(.9*e,-.1*e).mean(),p90_exceedance=(e>0).mean(),fallback_n=int(p.FALLBACK.sum()),unseen_n=int((p.TRAIN_N==0).sum()))

def main():
    a=argparse.ArgumentParser(); a.add_argument('--data',type=Path,required=True); a.add_argument('--output',type=Path,required=True); a.add_argument('--evaluate-test',action='store_true'); a.add_argument('--export-predictions',action='store_true',help='Private patient-level output; test export requires --evaluate-test'); a.add_argument('--threshold',type=int,choices=[1,5,10,20],help='Reuse locked master threshold for sensitivity cohorts'); args=a.parse_args()
    d=load(args.data); train=d[d.SPLIT=='train']; val=d[d.SPLIT=='validation']; tab,global_q=fit(train)
    rows=[dict(threshold=m,**metrics(val,predict(val,tab,global_q,m))) for m in [1,5,10,20]]
    v=pd.DataFrame(rows); best=int(v.sort_values(['p90_pinball','p50_mae','threshold']).iloc[0].threshold) if args.threshold is None else args.threshold
    args.output.mkdir(parents=True,exist_ok=True); v.to_csv(args.output/'validation_thresholds.csv',index=False)
    result=[dict(split='validation',threshold=best,**metrics(val,predict(val,tab,global_q,best)))]
    if args.evaluate_test:
        test=d[d.SPLIT=='test']; p=predict(test,tab,global_q,best); result.append(dict(split='test',threshold=best,**metrics(test,p)))
        if args.export_predictions: p[['LOG_ID','P50','P90','TRAIN_N','FALLBACK']].to_csv(args.output/'test_predictions_PRIVATE.csv',index=False)
    pd.DataFrame(result).to_csv(args.output/'selected_metrics.csv',index=False)
    print('Train global P50/P90:',global_q,'Selected threshold:',best); print(v.to_string(index=False)); print(pd.DataFrame(result).to_string(index=False))
if __name__=='__main__': main()
