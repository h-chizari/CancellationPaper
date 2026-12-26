"""Independent case-level checks and synthetic controls for Phase 29.1."""
import argparse
import csv
import hashlib
import importlib
import json
import math
from pathlib import Path
import statistics
import tempfile
import time
from collections import Counter

import numpy as np
import pandas as pd

P = importlib.import_module("29_prepare_model_predictions")
ID, PAT, PROC, Y = P.ID, P.PAT, P.PROC, P.Y


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def records(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        check(bool(reader.fieldnames) and len(set(reader.fieldnames))==len(reader.fieldnames),"csv header")
        for row in reader:
            check(None not in row and None not in row.values(), "malformed row")
            yield row


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validation_source():
    val, known, patients = {}, set(), {}
    for row in records(P.MASTER):
        split, who = row["SPLIT"], row[PAT]
        check(patients.setdefault(who,split)==split,"patient split")
        if split=="train":
            known.add(row[PROC])
        elif split=="validation":
            key = row[ID]
            check(key and key==key.strip() and key not in val, "source key")
            val[key] = (who, float(row[Y]), row[PROC])
    check(len(val)==8715 and len({v[0] for v in val.values()})==5711 and len(known)==1596,
          "validation population")
    return val,known


def parse_values(row,derived):
    lo,hi = float(row["P50"]),float(row["P90"])
    check(0 < lo <= hi < math.inf,"order")
    if derived:
        check(not row.get("P90_RAW") and row.get("CROSSING","False")=="False" and
              row.get("crossing_source","derived_full_zero")=="derived_full_zero", "P1 evidence")
        raw = None
    else:
        raw = float(row["P90_RAW"])
        check(0<raw<math.inf and row["CROSSING"]==str(raw<lo) and hi==max(lo,raw)
              and row.get("crossing_source","case_level_raw")=="case_level_raw", "raw quantile")
    return lo,hi,raw


def sources(val,known):
    result = {"P0":{}, "P1":{}, "phase26_P1":{}}
    for row in records(P.P0_FILE):
        if row["unit_id"] not in ("P0__master__master","P1__master__master"):
            continue
        name = "P0" if row["unit_id"].startswith("P0") else "phase26_P1"
        k = row[ID]
        check(k in val and k not in result[name],"archived keys")
        unseen = val[k][2] not in known
        check(row["UNSEEN"]==str(unseen) and (name!="P0" or row["FALLBACK"]==str(unseen)),
              "support flag")
        result[name][k] = parse_values(row,name!="P0")
    for row in records(P.P1_FILE):
        k = row[ID]
        check(k not in result["P1"],"duplicate historical P1")
        result["P1"][k] = parse_values(row, True)
    check(all(x.keys()==val.keys() for x in result.values()),"archive population")
    return result


def calculate(values,val,known,model):
    check(values.keys()==val.keys(),"missing validation rows")
    absolute, loss, widths = [],[],[]
    cross=over=unseen=0
    for key,(_,duration,proc) in val.items():
        lo,hi,raw = values[key]
        absolute.append(abs(duration-lo))
        residual = duration-hi
        loss.append(.9*residual if residual>0 else -.1*residual)
        widths.append(hi-lo)
        over += int(duration>hi)
        unseen += int(proc not in known)
        cross += int(raw is not None and raw<lo)
    n=len(val)
    rates = (over/n,(n-over)/n)
    check(abs(sum(rates)-1)<1e-15, "coverage complement")
    return dict(n=n,p50_mae=math.fsum(absolute)/n,p90_pinball=math.fsum(loss)/n,
                p90_exceedance=rates[0],p90_coverage=rates[1],mean_width_minutes=math.fsum(widths)/n,
                median_width_minutes=statistics.median(widths),raw_crossing_n=cross,
                raw_crossing_rate=cross/n,adjusted_crossing_n=0,unseen_n=unseen,
                fallback_n=unseen if model=="P0" else None,calibration_gap_pp=abs(rates[0]*100-10),
                raw_available=all(x[2] is not None for x in values.values()))


def compare_metrics(actual,archived):
    result = {}
    for k,v in actual.items():
        if k=="raw_available" or v is None:
            continue
        ref=float(archived[k])
        error=abs(ref-v)
        check(error<=1e-12, "metric discrepancy "+k)
        result[k]=dict(archived=ref,recomputed=v,absolute_error=error,
                       relative_error=error/abs(ref) if ref else None,
                       precision="unrounded",status="PASS")
    return result


def casewise(ref,candidate):
    check(ref.keys()==candidate.keys() and len(ref)==8715,"comparison keys")
    out={}
    for j,k in enumerate(["P50","P90"]):
        err=[abs(ref[i][j]-candidate[i][j]) for i in ref]
        out[k]=dict(exact=err.count(0), non_exact=len(err)-err.count(0),
                    max_absolute=max(err), mean_absolute=statistics.mean(err),
                    max_relative=max(x/ref[i][j] for x,i in zip(err,ref)),
                    outside=sum(x>1e-10+1e-12*abs(ref[i][j]) for x,i in zip(err,ref)))
        check(not out[k]["outside"],"P1 tolerance")
    check(all(v[2] is None or v[2]>=v[0] for v in candidate.values()),"crossing discrepancy")
    return out


def audit_archives():
    val,known=validation_source()
    archive=sources(val,known)
    historical = {z["model"]:z for z in records(P.ARCH/"evaluation_metrics.csv")
                  if z["train_panel"]==z["validation_panel"]=="master"}
    report={}
    errors=[]
    for model in ["P0","P1"]:
        actual=calculate(archive[model],val,known,model)
        compare=compare_metrics(actual,historical[model])
        original=next(records((P.P1_DIR if model=="P1" else P.PRED/"historical")/"selected_metrics.csv"))
        if model=="P1":
            check(original["crossing_n"]=="0" and digest(P.P1_FILE)==P.P1_SHA and
                  historical[model]["raw_crossing_source"]=="derived_from_verified_full_validation_zero",
                  "raw evidence")
        raw_check=compare_metrics({k:v for k,v in actual.items() if k in original},original)
        errors.extend(v["absolute_error"] for v in [*compare.values(),*raw_check.values()])
        report[model]=dict(metrics=actual,phase26=compare,historical=raw_check)
    report.update(archive_equivalence=casewise(archive["P1"],archive["phase26_P1"]),
                  maximum_error=max(errors),metric_tolerance=1e-12)
    return report


def verify_qian(metrics):
    report=P.JOINT/"reports/Phase_28_prediction_robustness_manuscript_conclusions.md"
    comparison={}
    for model in ("P1","P2"):
        line=next(x for x in report.read_text(encoding="utf-8-sig").splitlines()
                  if x.startswith("| LGBM: Master / Master | "+model+" |"))
        vals=line.split("|")[3:8]
        earlier=P.JOINT/"reports/P2_prediction_manuscript_conclusions.md"
        e1=next(x for x in earlier.read_text(encoding="utf-8-sig").splitlines()
                if x.startswith("| E1 | "+model+" |"))
        check([x.strip() for x in e1.split("|")[3:7]] ==
              [x.strip() for x in vals[:3]+vals[4:]],"Qian report sources disagree")
        for k,scale,num in zip(("p50_mae","p90_pinball","p90_exceedance","p90_coverage","mean_width_minutes"),
                               (1,1,100,100,1),vals,strict=True):
            v=metrics[model][k]*scale
            check(f"{v:.3f}"==num.strip(),"Qian precision mismatch "+model+" "+k)
            ref=float(num)
            comparison[model+"_"+k]=dict(archived=ref,recomputed=v,precision=3,
                absolute_error=abs(v-ref),relative_error=abs(v-ref)/ref,status="PASS")
    return comparison


def verify_projection(path,full,val):
    target={}
    used=set()
    for cohort in P.COHORTS:
        folder=P.LISTS/cohort
        manifest=json.loads((folder/"manifest.json").read_bytes())
        src=folder/"case_lists_PRIVATE.csv"
        check(manifest["prediction_sha256"]==P.P1_SHA and digest(src)==manifest["case_lists_sha256"],
              "list binding")
        for z in records(src):
            key=(cohort,z["scenario"],z["list_id"],z["case_order"])
            person=val[z[ID]][0]
            check(key not in target and person not in used,"duplicate source")
            used.add(person)
            target[key]=z
    seen=set()
    for row in records(path):
        key=tuple(row[x] for x in [*P.KEY,"case_order"])
        model=row["MODEL"]
        check(key in target and (key,model) not in seen and model in full,"projection key")
        z=target[key]
        check(row[ID]==z[ID] and all(row[k]==full[model][row[ID]][k] for k in P.FIELDS),
              "projection alignment")
        check(float(z["P50"])==float(row["reference_p50"]) and
              float(z["P90"])==float(row["reference_p90"]), "reference projection")
        seen.add((key,model))
    check(len(used)==1600 and len(seen)==4800 and
          Counter(x[:-1] for x in target)==Counter({x[:-1]:8 for x in target}),"projection count")
    return len(seen)


def verify_tables(stage):
    val,known=validation_source()
    original=sources(val,known)
    full={m:{} for m in ("P0","P1","P2")}
    for row in records(stage/P.PANEL):
        key,model=row[ID],row["MODEL"]
        check(key in val and model in full and key not in full[model],"formal key")
        full[model][key]=row
    official=list(records(stage/"prediction_metrics.csv"))
    check(len(official)==3 and {z["model"] for z in official}==set(full),"models")
    metrics={}
    comparisons={}
    for model,group in full.items():
        raw={i:parse_values(row,model=="P1") for i,row in group.items()}
        if model!="P2":
            check(raw==original[model],"exact historical input")
        metrics[model]=calculate(raw,val,known,model)
        comparisons[model]=compare_metrics(metrics[model],next(z for z in official if z["model"]==model))
        meta=json.loads((stage/(model+"_model_manifest.json")).read_bytes())
        check(meta["model"]==model and meta["rows"]==8715 and meta["feature_order"]==P.FEATURES[model]
              and meta["panel_sha256"]==digest(stage/P.PANEL)
              and meta["projection_sha256"]==digest(stage/P.PROJECTION)
              and meta["training_file_sha256"]==digest(P.MASTER),"model metadata")
    candidate={}
    for row in records(stage/P.CONTROL):
        check(row[ID] not in candidate and row["MODEL"]=="P1","matched control")
        candidate[row[ID]]=parse_values(row,False)
    eq=casewise(original["P1"],candidate)
    phase26_eq=casewise(original["phase26_P1"],candidate)
    matched_metrics={"P1":calculate(candidate,val,known,"P1"),"P2":metrics["P2"]}
    matched_rows=list(records(stage/"matched_metrics.csv"))
    check(len(matched_rows)==2 and {x["model"] for x in matched_rows}==set(matched_metrics),
          "matched metrics rows")
    matched_errors={r["model"]:compare_metrics(matched_metrics[r["model"]],r) for r in matched_rows}
    evidence=json.loads((stage/"p1_casewise_equivalence.json").read_bytes())
    for name,expected in (("matched_comparison",eq),("matched_vs_phase26",phase26_eq)):
        obs=evidence[name]
        check(obs["equivalent"] and obs["compared_rows"]==len(val) and
              obs["missing_keys"]==obs["extra_keys"]==obs["crossing_disagreement_count"]==0,
              "paired control evidence")
        for q in expected:
            for key,value in expected[q].items():
                check(math.isclose(obs[q][key],value,rel_tol=1e-12,abs_tol=0),"control statistic")
    if (stage/"matched_p2_PRIVATE.csv").exists():
        candidate2=list(records(stage/"matched_p2_PRIVATE.csv"))
        check(len(candidate2)==len(val) and {z[ID]:z for z in candidate2}==full["P2"],"P2 candidate changed")
    projected=verify_projection(stage/P.PROJECTION,full,val)
    return dict(status="PASS",unique_validation_cases=len(val),projection_count=projected,
                validation_predictions=sum(map(len,full.values())),comparisons=comparisons,
                maximum_error=max(v["absolute_error"] for d in comparisons.values() for v in d.values()),
                matched_control=eq,matched_vs_phase26=phase26_eq,matched_metrics=matched_errors,
                qian=verify_qian(matched_metrics),official_qian=verify_qian(metrics))


def verify_real(path):
    meta=json.loads((path/"manifest.json").read_bytes())
    check(meta["mode"]=="formal" and meta["status"]=="PASS" and meta["phase"]=="29.1"
          and set(P.FORMAL_FILES)<=set(meta["output_sha256"]) and not (path/"failure.json").exists(),
          "not a released formal run")
    check(meta["actual_fit_count"]==meta["successful_fit_count"]==P.FITS[meta["selected_prediction_route"]]
          and not meta["failed_fit_count"] and meta["checks"]["matched_protocol"]
          and meta["historical_reuse_status"]=="ELIGIBLE_PENDING_SCHEDULING_ACCEPTANCE"
          and meta["input_sha256"]==P.snapshot(), "run evidence")
    for name,expected in meta["output_sha256"].items():
        check(digest(path/name)==expected,"file fingerprint")
    if meta["selected_prediction_route"]=="matched-rebuild":
        auth=json.loads((path/"decision_approval_record.json").read_bytes())
        check(auth["run_id"]==meta["run_id"] and auth["git_head"]==meta["git_head"] and
              auth["code_sha256"]==meta["code_sha256"] and not auth["qian_archive_reuse"]
              and auth["max_fits"]==4,"route binding")
        for model in ("P1","P2"):
            enc=json.loads((path/f"{model}_encoding.json").read_bytes())
            check([e["quantile"] for e in enc]==[.5,.9] and all(e["names_verified"] and
                  e["pipeline_booster_max_abs_minutes"]<=1e-10 for e in enc),"encoding checks")
            for e in enc:
                event=json.loads((path/f"{model}_{e['quantile']}_end.json").read_bytes())
                check(event["status"]=="success" and event["features"]==e["feature_order"]
                      and event["encoded_feature_count"]==e["encoded_feature_count"] and
                      event["parameters"]["alpha"]==e["quantile"] and
                      event["train_n"]==40442 and event["validation_n"]==8715,"fit event")
            check(enc[0]["train"]==enc[1]["train"] and enc[0]["validation"]==enc[1]["validation"],
                  "quantile matrix disagreement")
    result=verify_tables(path)
    check(result==json.loads((path/"prediction_integrity.json").read_bytes()),"independent report")
    return result


def synthetic_rebuild(root, log):
    # Generated solely from integer sequences, with disjoint training/validation keys.
    def fixture(n, split):
        k=np.arange(n)
        return pd.DataFrame({ID:[split+str(i) for i in k],PAT:[split+"p"+str(i) for i in k],
            PROC:["type"+str(i%5) for i in k],"AGE_YEARS":20+(k%55),
            "SEX":np.where(k%2,"A","B"),Y:30.+(k%7)*9+(k%5)*13,"SPLIT":split})
    train=fixture(160,"train")
    valid=fixture(16,"validation")
    valid.loc[0,PROC]="unseen"
    fitted={model:P._quantile_pair(train,valid,model,4,log,root) for model in ("P1","P2")}
    p0=pd.DataFrame({ID:valid[ID],"P50":75.,"P90":120.,"P90_RAW":120.,"CROSSING":False})
    fitted["P0"]=P.standardise_prediction_panel(valid,p0,"P0","synthetic")
    original=fitted["P1"]
    lists=pd.DataFrame({"cohort":["A"]*8+["B"]*8,"reference_scenario":"ordinary","list_id":"sim",
                        "case_order":list(range(1,9))*2,ID:valid[ID],"reference_p50":original.P50,
                        "reference_p90":original.P90})
    panel=P.complete_panel(valid,fitted)
    proj=P.project_predictions_to_case_lists(valid,fitted,lists)
    P.dump(root/P.PANEL,panel)
    P.dump(root/P.PROJECTION,proj)
    values={(r["MODEL"],r[ID]):parse_values(r,False) for r in records(root/P.PANEL)}
    check(len(values)==48 and len(proj)==48 and all(values[r["MODEL"],r[ID]]==parse_values(r,False)
          for r in records(root/P.PROJECTION)), "synthetic projection")
    source={row[ID]:(row[PAT],row[Y],row[PROC]) for row in valid.to_dict("records")}
    for m,df in fitted.items():
        stats=calculate({i:values[m,i] for i in source},source,set(train[PROC]),m)
        compare_metrics(stats,P.scores(train,valid,df))
    return len(log)==4 and all(z["status"]=="success" for z in log)


def run_unit_tests(target):
    stage=P.reserve(target.absolute())
    results=[]
    synthetic_log=[]
    def test(n, description, fn, reject=None):
        start=time.perf_counter()
        try:
            value=fn()
            ok=bool(value) and not reject
            diagnostic="predicate verified" if ok else "predicate failed or expected rejection missing"
        except ValueError as exc:
            ok=bool(reject and str(exc)==reject)
            diagnostic=str(exc)
        except Exception as exc:
            ok=False
            diagnostic=type(exc).__name__
        results.append(dict(test_id=f"UT29.1-{n:02}",description=description,
                       expected=reject or "accept",actual=diagnostic,status="PASS" if ok else "FAIL",
                       runtime_seconds=time.perf_counter()-start,evidence="synthetic fixture / "+fn.__name__))

    val=pd.DataFrame({ID:[f"{i:03}" for i in range(15)]+["NA"],PAT:[f"sim{i}" for i in range(16)],
                      PROC:["A","B"]*8,Y:[25.,45.]*8,"SPLIT":"validation"})
    raw=pd.DataFrame({ID:val[ID],"P50":[20.,30.]*8,"P90":[25.,35.]*8,
                      "P90_RAW":[25.,35.]*8,"CROSSING":False})
    def norm(df=raw,model="P2"):
        return P.standardise_prediction_panel(val,df,model,"synthetic")
    models={m:norm(model=m) for m in P.FEATURES}
    fixed=pd.DataFrame({ID:val[ID],"cohort":["A"]*8+["B"]*8,"reference_scenario":"ordinary",
                        "list_id":"same","case_order":list(range(1,9))*2,
                        "reference_p50":raw.P50,"reference_p90":raw.P90})
    def project(rows=fixed):
        return P.project_predictions_to_case_lists(val,models,rows)
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)
        fixture=root/"manifest.json"
        outputs=[]
        for n in range(8):
            file=root/f"unit{n}"
            file.write_text("fixture")
            outputs.append(dict(path=file.name,sha256=digest(file),bytes=file.stat().st_size))
        P.write(fixture,dict(generated_deliverables=outputs,phase="29.0",audit_status="CONDITIONAL_READINESS",
                             execution_counts=dict(training=0)))
        test(1,"valid design",lambda:P.validate_design_manifest(fixture,digest(fixture),root))
        test(2,"bad manifest hash",lambda:P.validate_design_manifest(fixture,"bad",root),"design fingerprint")
        cfg=dict(train_n=40,validation_n=16,features=[PROC,"AGE_YEARS","SEX"],version="4.6.0")
        test(3,"missing configuration",lambda:P.validate_model_source(None,cfg),"source configuration missing")
        def altered(**change):
            return P.validate_model_source({**cfg,**change},cfg)
        test(4,"wrong training panel",lambda:altered(train_n=39),"source mismatch train_n")
        test(5,"wrong validation panel",lambda:altered(validation_n=15),"source mismatch validation_n")
        test(6,"no real fit authority",lambda:P.fit_matched_quantile_models(
            None,None,"P2",None,"matched-rebuild","sim",[],root),"missing execution authority")
        test(7,"feature order",lambda:altered(features=cfg["features"][::-1]),"source mismatch features")
        test(8,"package mismatch",lambda:altered(version="other"),"source mismatch version")
        test(9,"complete panel",lambda:len(P.complete_panel(val,models))==48)
        test(10,"duplicate",lambda:norm(pd.concat([raw,raw.iloc[:1]])),"duplicate key")
        msg="Prediction case set differs from validation panel"
        test(11,"missing",lambda:norm(raw.iloc[1:]),msg)
        test(12,"extra",lambda:norm(pd.concat([raw,raw.iloc[:1].assign(LOG_ID="extra")])),msg)
        test(13,"test partition",lambda:norm(raw.assign(SPLIT="test")),"non-validation")
        test(14,"empty key",lambda:norm(raw.assign(LOG_ID="")),"invalid identifier")
        test(15,"whitespace collision",lambda:norm(raw.assign(LOG_ID=[" 001"]+list(raw.LOG_ID[1:]))),
             "invalid identifier")
        P.dump(root/"text.csv",raw)
        test(16,"leading zeros and NA literal",lambda:P.frame(root/"text.csv")[ID].equals(raw[ID]))
        test(17,"shuffle",lambda:norm(raw.iloc[::-1]).equals(norm()))
        test(18,"patient conflict",lambda:norm(raw.assign(MRN="X")),"Prediction patient key conflict")
        test(19,"outcome conflict",lambda:norm(raw.assign(OR_DURATION_MIN=6)),"outcome conflict")
        test(20,"valid quantiles",lambda:len(norm())==16)
        for n,value in [(21,np.nan),(22,np.inf),(23,0),(41,-np.inf),(42,-1)]:
            test(n,"invalid quantile "+str(value),lambda:norm(raw.assign(P50=value)),"nonpositive or nonfinite")
        test(24,"inverted quantiles",lambda:norm(raw.assign(P90=10)),"quantile order")
        cross=raw.assign(P90_RAW=12,P90=raw.P50,CROSSING=True)
        test(25,"raw crossing correction",lambda:norm(cross).CROSSING.all())
        test(26,"inconsistent crossing",lambda:norm(cross.assign(CROSSING=False)),"raw correction")
        def derived(count):
            stats=dict(n=16,p50_mae=1,p90_pinball=1,p90_exceedance=0,p90_coverage=1,unseen_n=0)
            P.ROB.archive_zero_check(dict(stats,model="P1",crossing_n=count,crossing_rate=count/16,
                                          raw_p90_pinball=1,raw_p90_exceedance=0),stats)
            z=P.standardise_prediction_panel(val,raw[[ID,*P.Q]],"P1","synthetic",zero_evidence=True)
            return z.P90_RAW.isna().all() and not z.CROSSING.any()
        test(27,"verified zero",lambda:derived(0))
        test(28,"no zero evidence",lambda:derived(1),
             "Archived raw crossing cannot be derived from a nonzero full-validation count")
        # A supplied table exercises the legacy fallback without fitting any real or synthetic regressor.
        def fallback():
            table=pd.DataFrame({"TRAIN_N":[8],"P50":[12.],"P90":[21.]},index=["A"])
            rows=P.ROB.P0.predict(val,table,np.array([25.,35.]),1)
            return rows.FALLBACK.sum()==8 and rows.loc[rows.FALLBACK,"P90"].eq(35.).all()
        test(29,"global fallback",fallback)
        def unknown():
            prep=P.LGB.build_preprocessor([PROC]).fit(val[[PROC]])
            return prep.transform(pd.DataFrame({PROC:["unseen"]})).sum()==0
        test(30,"unknown procedure",unknown)
        def enriched():
            data=val.assign(SEX=["a","b"]*8,AGE_YEARS=[10.,30.]*8)
            data.loc[0,["SEX","AGE_YEARS"]]=np.nan
            prep=P.LGB.build_preprocessor(P.FEATURES["P2"]).fit(data)
            out=prep.transform(data)
            check(prep.transformers_[0][2]==[PROC,"SEX"] and prep.transformers_[1][2]==["AGE_YEARS"],
                  "transformer sequence")
            return out.shape==(16,6) and np.isfinite(out.toarray()).all() and (
                prep.named_transformers_["numeric"]["imputer"].statistics_[0]==30)
        test(31,"age median, sex missing and block order",enriched)
        def compare(candidate):
            result=P.compare_p1_casewise_equivalence(raw,candidate)
            check(result["equivalent"],"casewise discrepancy")
            return result["P50"]
        test(32,"exact control",lambda:compare(raw)["exact"]==16)
        test(33,"within tolerance",lambda:compare(raw.assign(P50=raw.P50+5e-11))["non_exact"]==16)
        test(34,"outside tolerance",lambda:compare(raw.assign(P50=raw.P50+5e-9)),"casewise discrepancy")
        def equal_summary():
            other=raw.assign(P50=np.roll(raw.P50.values,1),P90=np.roll(raw.P90.values,1),
                             P90_RAW=np.roll(raw.P90_RAW.values,1))
            constant=val.assign(OR_DURATION_MIN=28.)
            check(P.ROB.official_scores(constant,raw)==P.ROB.official_scores(constant,other),
                  "synthetic means differ")
            return compare(other)
        test(35,"identical aggregate scores, swapped predictions",equal_summary,"casewise discrepancy")
        test(36,"list number reused across cohorts",lambda:len(project())==48 and project().groupby(P.KEY).ngroups==2)
        test(37,"order",lambda:project(fixed.assign(case_order=1)),"case order")
        test(38,"tampered list source",lambda:project(fixed.assign(reference_p90=99)),"reference predictions")
        test(39,"refuse occupied output",lambda:P.reserve(stage),"output exists or unsafe")
        for n,mode,status in [(40,"smoke","PASS"),(43,"synthetic","PASS"),(44,"formal","FAILED")]:
            run=root/f"fake{n}"
            run.mkdir()
            P.write(run/"manifest.json",dict(mode=mode,status=status,phase="29.1",output_sha256={}))
            test(n,"reject "+mode+"/"+status,lambda:verify_real(run),"not a released formal run")
        test(45,"missing list case",lambda:project(fixed.iloc[1:]),"case order")
        test(46,"raw absent no evidence",lambda:norm(raw[[ID,*P.Q]]),"raw missing")
        test(47,"equality counts as coverage",lambda:P.ROB.official_scores(val,raw)["p90_exceedance"]==.5)
        test(48,"no accidental archive route",lambda:P.resolve_prediction_route(set())=="matched-rebuild")
        test(49,"nonfinite raw",lambda:norm(raw.assign(P90_RAW=np.inf)),"raw missing")
        test(50,"no partial model panel",lambda:P.complete_panel(val,{"P1":models["P1"]}),"model set")
        test(51,"four synthetic LightGBM fits and independent round trip",
             lambda:synthetic_rebuild(root,synthetic_log))
        def invalid_scope(route, **override):
            # Invalid test records only. No training entry is called.
            stub=dict(path=str(fixture),sha256=digest(fixture))
            params=dict(phase="29.1",route=route,run_id="fixture",max_fits=P.FITS[route],
                peter_approval="APPROVED",hassan_academic_approval="CONFIRMED",
                scope="retrospective_master_validation",design_sha256=P.DESIGN_SHA,
                code_sha256=P.code(),packages=P.packages(),git_head=P.git("rev-parse","HEAD"),
                python=P.platform.python_version(),equivalence_tolerances=P.TOL,
                test_evaluation_authorised=False,scheduling_execution_authorised=False,
                protocol_final_freeze_completed=False,peter_evidence=stub,hassan_evidence=stub,
                reviewed_sources="APPROVED_FOR_THIS_ROUTE",qian_source_confirmation="NOT_USING_QIAN_PREDICTIONS")
            P.check_route_approval({**params,**override},route,"fixture")
        test(52,"A needs external matched source evidence",lambda:invalid_scope("archive"),
             "missing authority evidence")
        test(53,"B needs matched control evidence",lambda:invalid_scope("p2-rebuild"),
             "missing authority evidence")
        test(54,"C refuses fifth fit",lambda:invalid_scope("matched-rebuild",max_fits=5),
             "source mismatch max_fits")
        test(55,"C cannot reuse Qian archive",lambda:invalid_scope("matched-rebuild",qian_archive_reuse=True),
             "source mismatch qian_archive_reuse")
        test(56,"C scope excludes test evaluation",lambda:invalid_scope("matched-rebuild",test_evaluation_authorised=True),
             "source mismatch test_evaluation_authorised")
        test(57,"C cannot change tolerance",lambda:invalid_scope("matched-rebuild",equivalence_tolerances={}),
             "source mismatch equivalence_tolerances")
        test(58,"C requires academic scope",lambda:invalid_scope("matched-rebuild",hassan_evidence={}),
             "missing authority evidence")
        P.write(stage/"synthetic_fit_log.json",dict(mode="synthetic",fits=synthetic_log,
            predictions={x.name:json.loads(x.read_bytes()) for x in root.glob("*_prediction.json")}))
    results.sort(key=lambda z:z["test_id"])
    failures=[z["test_id"] for z in results if z["status"]!="PASS"]
    P.dump(stage/"unit_test_results.csv",results)
    P.run_manifest(stage,target.name,"synthetic","FAILED" if failures else "PASS",{},None,[],
                   checks=dict(passed=len(results)-len(failures),failed=len(failures),synthetic_preprocessors=2),
                   failures=failures,synthetic_fit_count=len(synthetic_log))
    P.publish_prediction_artifacts(stage,target.absolute())
    print(len(results),"synthetic checks, failures:",failures)
    if failures:
        raise SystemExit(1)


def main():
    cli=argparse.ArgumentParser()
    action=cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--run-unit-tests",action="store_true")
    action.add_argument("--verify-real",action="store_true")
    cli.add_argument("--input",type=Path)
    cli.add_argument("--output",type=Path)
    args=cli.parse_args()
    if args.run_unit_tests and args.output and not args.input:
        run_unit_tests(args.output)
    elif args.verify_real and args.input and not args.output:
        print(verify_real(args.input)["status"])
    else:
        cli.error("use --output for synthetic checks or --input for formal validation")


if __name__=="__main__":
    main()
