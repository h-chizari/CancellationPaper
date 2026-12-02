"""Aggregate-only audit; does not train or approve any predictor. Python/pandas >=2."""
import argparse, json
from pathlib import Path
import pandas as pd

def audit(raw, processed, out):
    a=pd.read_csv(raw/'epic_patient_information.csv',dtype=str,low_memory=False)
    e=pd.read_csv(raw/'epic_patient_procedure_events.csv',dtype=str,low_memory=False)
    m=pd.read_csv(processed,dtype={'LOG_ID':str,'MRN':str})
    a=a.apply(lambda s:s.str.strip().replace('',pd.NA)).drop_duplicates()
    a=a.dropna(subset=['LOG_ID','MRN']); a=a.loc[~a.LOG_ID.duplicated(keep=False)].copy()
    j=m.merge(a,on=['LOG_ID','MRN'],how='left',validate='one_to_one',indicator=True,suffixes=('','_raw'))
    assert j._merge.eq('both').all()
    def text(s): return s.astype('string').str.replace('\u00a0',' ',regex=False).str.replace('Ã‚Â','',regex=False).str.replace(r'\s+',' ',regex=True).str.strip().replace('',pd.NA)
    def same(x,y): return (x.eq(y).fillna(False)|(x.isna()&y.isna())).sum()
    checks={f:int(same(j[f].astype('string'),text(j[f+'_raw']))) for f in ['PRIMARY_PROCEDURE_NM','PRIMARY_ANES_TYPE_NM','PATIENT_CLASS_GROUP','ASA_RATING','SEX']}
    age=pd.to_numeric(j.BIRTH_DATE,errors='coerce'); h=j.HEIGHT.str.extract(r'''^\s*(\d{1,2})\s*'\s*(\d+(?:\.\d+)?|\.\d+)\s*"?\s*$''').apply(pd.to_numeric,errors='coerce'); inches=h[0]*12+h[1]; ht=(inches*2.54).where(h[1].ge(0)&h[1].lt(12)&inches.between(48,84)); w=pd.to_numeric(j.WEIGHT,errors='coerce')/35.27396195; w=w.where(w.between(30,250)); bmi=w/(ht/100)**2; bmi=bmi.where(bmi.between(12,70))
    for f,v in [('AGE_YEARS',age),('HEIGHT_CM',ht),('WEIGHT_KG',w),('BMI',bmi)]: checks[f]=int(((j[f]-v).abs().lt(1e-6)|(j[f].isna()&v.isna())).sum())
    for f,v in [('HEIGHT_MISSING',ht),('WEIGHT_MISSING',w),('BMI_MISSING',bmi)]: checks[f]=int(j[f].eq(v.isna().astype(int)).sum())
    ev=e.merge(j[['LOG_ID','MRN','IN_OR_DTTM','OUT_OR_DTTM']],on=['LOG_ID','MRN'],how='inner',validate='many_to_one'); t=pd.to_datetime(ev.EVENT_TIME,errors='coerce',format='mixed'); start=pd.to_datetime(ev.IN_OR_DTTM,errors='coerce',format='mixed'); end=pd.to_datetime(ev.OUT_OR_DTTM,errors='coerce',format='mixed'); ev=ev.assign(before_or=t.lt(start),during_or=t.ge(start)&t.le(end),after_or=t.gt(end),unclassifiable=t.isna()|start.isna()|end.isna()); summary=ev.groupby('EVENT_DISPLAY_NAME').agg(event_rows=('LOG_ID','size'),cases=('LOG_ID','nunique'),before_or=('before_or','sum'),during_or=('during_or','sum'),after_or=('after_or','sum'),unclassifiable=('unclassifiable','sum')).reset_index()
    out.mkdir(parents=True,exist_ok=True); summary.to_csv(out/'event_timing_summary.csv',index=False)
    result=dict(master_cases=len(m),raw_matches=len(j),field_value_matches=checks,event_rows=len(e),event_types=e.EVENT_DISPLAY_NAME.nunique(),event_exact_duplicates=int(e.duplicated().sum()),master_cases_with_events=ev.LOG_ID.nunique(),linked_event_rows=len(ev),before_or=int(ev.before_or.sum()),during_or=int(ev.during_or.sum()),after_or=int(ev.after_or.sum()),unclassifiable=int(ev.unclassifiable.sum()),booking_timestamp_present=False,sex_inconsistent_patients=int(m.groupby('MRN').SEX.nunique().gt(1).sum()),day_of_surgery_anaesthesia_choice=int(m.PRIMARY_ANES_TYPE_NM.eq('Choice Per Patient on Day of Surgery').sum()))
    (out/'audit_summary.json').write_text(json.dumps(result,indent=2)); print(json.dumps(result,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--raw',type=Path,required=True); p.add_argument('--data',type=Path,required=True); p.add_argument('--output',type=Path,required=True); a=p.parse_args(); audit(a.raw,a.data,a.output)
