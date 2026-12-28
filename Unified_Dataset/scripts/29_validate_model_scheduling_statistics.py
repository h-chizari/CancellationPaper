"""Independent count-weighted oracle and adversarial tests for Phase 29.3."""
import argparse
import csv
import hashlib
import importlib
import itertools
import json
import math
import random
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

E=importlib.import_module("29_evaluate_model_scheduling")
check, read, sha, write, table = E.require, E.read, E.sha, E.write, E.table
STRATA=(("P1_expanded","ordinary"),("P1_expanded","overloaded"),
        ("P1_independent","ordinary"),("P1_independent","overloaded"))
LEVELS=STRATA+(("pooled","pooled"),)
OUTCOMES=("total_actual_overtime","total_start_delay","mean_actual_start","actual_makespan")
IDS=("M10_FIXED","M10_SPECIFIC","M20_FIXED","M20_SPECIFIC","M21_FIXED","M21_SPECIFIC",
     "DELTA_P0","DELTA_P1","DELTA_P2","I10","I20","I21")
PRIORITIES={4,5,8,11}
CELLS=list(itertools.product(("P0","P1","P2"),("fixed","case_specific")))
TOL=1e-8
DRAWS=10000


def records(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        check(len(set(reader.fieldnames))==len(reader.fieldnames),"duplicate header")
        result=list(reader)
    check(not any(None in x or None in x.values() for x in result),"CSV width")
    return result


def keyed(rows,columns):
    result={tuple(x[k] for k in columns):x for x in rows}
    check(len(result)==len(rows),"duplicate audit key")
    return result


def digest(a):
    return hashlib.sha256(a.tobytes(order="C")).hexdigest()


def linear(x, probability):
    ranked=np.sort(x,axis=1)
    pos=(x.shape[1]-1)*probability
    i=math.floor(pos)
    return ranked[:,i]+(ranked[:,math.ceil(pos)]-ranked[:,i])*(pos-i)


def oracle(cells):
    f0,s0,f1,s1,f2,s2=np.moveaxis(cells,-2,0)
    pairs=((f1,f0),(s1,s0),(f2,f0),(s2,s0),(f2,f1),(s2,s1),
           (f0,s0),(f1,s1),(f2,s2),(f1-s1,f0-s0),(f2-s2,f0-s0),(f2-s2,f1-s1))
    return tuple(np.stack([x[i] for x in pairs],axis=-2) for i in (0,1))+(
        np.stack([lhs-rhs for lhs,rhs in pairs],axis=-2),)


def weighted(values,indices):
    n=len(values)
    offsets=np.arange(len(indices),dtype=np.int64)[:,None]*n
    freq=np.bincount((indices+offsets).ravel(),minlength=len(indices)*n).reshape(-1,n)
    check(np.all(freq.sum(axis=1)==n),"cluster counts")
    return ((freq@values.reshape(n,-1))/n).reshape(len(indices),*values.shape[1:])


def reconstruct(rows):
    by=keyed(rows,["cohort","reference_scenario","list_id","model","policy"])
    keys=sorted(set(k[:3] for k in by))
    check(len(by)==6*len(keys) and set(k[:2] for k in keys)==set(STRATA),"six cells")
    rng=np.random.Generator(np.random.PCG64(42))
    strata,lookups,means,bootstrap=[],[],[],[]
    for layer in STRATA:
        lists=[k for k in keys if k[:2]==layer]
        n=len(lists)
        values=np.array([[[float(by[k+cell][m]) for m in OUTCOMES] for cell in CELLS]
                         for k in lists],dtype=np.float64)
        check(np.isfinite(values).all() and (values>=0).all(),"invalid raw outcome")
        strata.append((lists,values))
        means.append(np.array([[math.fsum(col)/n for col in values[:,c].T] for c in range(6)]))
        indices=rng.integers(n,size=(DRAWS,n),dtype=np.int64)
        lookups.append(digest(indices))
        # Reconstruct six raw cell means first, then form each difference.
        bootstrap.append(oracle(weighted(values,indices))[2])
    means.append(sum(means)*.25)
    bootstrap.append(sum(bootstrap)*.25)
    return strata,lookups,means,oracle(np.array(means))[2],np.array(bootstrap)


def errors(actual,expected,axes=()):
    check(actual.shape==expected.shape and np.isfinite(actual).all() and np.isfinite(expected).all(),"finite shapes")
    err=np.abs(actual-expected)
    where=tuple(map(int,np.unravel_index(err.argmax(),err.shape)))
    info=dict(count=int(err.size),maximum=float(err.max()),mean=float(err.mean()),
              outside=int(np.count_nonzero(err>TOL)),location=dict(zip(axes,where)))
    if "level" in axes:
        info.update(stratum="/".join(LEVELS[info["location"]["level"]]),
                    contrast=IDS[where[-2]],metric=OUTCOMES[where[-1]])
    check(info["outside"]==0,"absolute tolerance exceeded "+str(info))
    return info


def metadata(j):
    name=IDS[j]
    if j<6:
        a,b="P"+name[1],"P"+name[2]
        p=("fixed","case_specific")[j%2]
        return ("model",a,b,p,f"{a} - {b} under {p}")
    if j<9:
        a="P"+str(j-6)
        return ("policy",a,"","",a+" fixed - case_specific")
    a,b="P"+name[1],"P"+name[2]
    return ("interaction",a,b,"",f"DELTA_{a} - DELTA_{b}")


def verify_label(x,j):
    check(tuple(x[k] for k in ("contrast_type","model_a","model_b","policy","difference_direction"))
          ==metadata(j) and x["priority_pooled_overtime"]==str(j in PRIORITIES),"contrast direction")


def identities(x):
    m,n,p,q,r,s,d,e,f,a,b,c=np.moveaxis(x,-2,0)
    return {"M20_FIXED":p-r-m,"M20_SPECIFIC":q-s-n,"I10":a-m+n,
            "I20":b-p+q,"I21":c-r+s,"I20_sum":b-c-a}


def audit_identity(path,stages):
    rows=keyed(records(path/"mathematical_identity_checks.csv"),("level","stage","identity","metric"))
    check(len(rows)==336,"identity audit size")
    maximum=0.
    count=0
    for h,stage,data in stages:
        for name,residual in identities(data).items():
            for k,m in enumerate(OUTCOMES):
                row=rows["/".join(LEVELS[h]),stage,name,m]
                val=float(np.abs(residual[...,k]).max())
                reported=float(row["max_error"])
                n=residual[...,k].size
                check(int(row["comparisons"])==n and row["status"]=="PASS" and 0<=reported<=TOL
                      and val<=TOL and abs(val-reported)<=TOL,"interaction or transitivity")
                count+=n
                maximum=max(maximum,val,reported)
    return dict(comparisons=count,maximum=maximum)


def check_interval(x):
    lo,hi=float(x["ci_lower"]),float(x["ci_upper"])
    category="INCLUDES_ZERO" if lo<=0<=hi else ("NEGATIVE_INTERVAL" if hi<0 else "POSITIVE_INTERVAL")
    check(lo<=hi and category==x["ci_classification"] and float(x["ci95_low"])==lo
          and float(x["ci95_high"])==hi,"interval label")
    return lo,hi


def check_tables(results,priority,diagnostics,nlists,index_sha,ref):
    cols=("cohort","reference_scenario","contrast_id","metric")
    rows=keyed(results,cols)
    diags=keyed(diagnostics,cols)
    check(len(rows)==len(diags)==240,"estimate count")
    points=np.empty((3,5,12,4))
    sd=np.empty((5,12,4))
    wanted=[]
    for h,layer in enumerate(LEVELS):
        for j,name in enumerate(IDS):
            for k,m in enumerate(OUTCOMES):
                key=layer+(name,m)
                x,z=rows[key],diags[key]
                verify_label(x,j)
                for item in (x,z):
                    check(item["seed"]=="42" and item["invalid_resamples"]=="0"
                          and item["valid_resamples"]=="10000" and int(item["n_lists"])==nlists[h]
                          and item["analysis_level"]==("pooled" if h==4 else "stratum")
                          and item["ci_method"]=="two-sided pointwise percentile","bootstrap metadata")
                check(z["index_sha256"]==(index_sha[h] if h<4 else "|".join(index_sha))
                      and z["bit_generator"]=="PCG64" and z["requested_resamples"]=="10000"
                      and z["numpy_version"]==np.__version__,"index or diagnostics")
                p=h==4 and k==0 and j in PRIORITIES
                check(x["priority_result"]==str(p) and x["analysis_role"]==("priority" if p else "exploratory")
                      and x["metric_role"]==("secondary" if k else "primary")
                      and x["exploratory"]=="True" and x["unit"]=="minutes"
                      and x["bootstrap_draws"]==x["n_resamples"]=="10000" and float(x["ci_level"])==.95
                      and x["configuration_id"]=="baseline" and x["source_manifest_sha256"]==ref["sha256"]
                      and x["estimate"]==x["mean_difference"],"estimate fields")
                if p:
                    wanted.append(x)
                points[:,h,j,k]=[float(x["estimate"]),*check_interval(x)]
                sd[h,j,k]=float(x["bootstrap_standard_error"])
    check(wanted==priority and len(wanted)==4,"priority subset changed")
    return points[0],sd,points[1:],diags


def independent(path,ref):
    start=time.perf_counter()
    raw,kind,source=E.load_source(E.ROOT/ref["path"],ref["sha256"])
    check(ref["run_id"]==source["run_id"] and kind==ref["kind"],"source run")
    config=read(path/"statistical_configuration.json")
    check(config["pooled_weights"]==[.25]*4 and config["shared_indices"] is True
          and config["resamples"]==10000 and config["generator"]=="PCG64" and config["seed"]==42
          and config["quantile"]=="linear" and config["tolerance"]==TOL,"statistical parameters")
    strata,index_sha,means,points_expected,dist_expected=reconstruct(raw)
    nlists=[len(x) for x,y in strata]
    nlists.append(sum(nlists))
    check(nlists==([1]*4+[4] if kind=="integration" else [50]*4+[200]),"level sizes")
    get=lambda name:records(path/(name+".csv"))
    check([r["metric"] for r in get("metric_registry")]==list(OUTCOMES),"metric registry")
    check([r["contrast_id"] for r in get("contrast_registry")]==list(IDS),"contrast registry")
    for j,x in enumerate(get("contrast_registry")):
        verify_label(x,j)
    summary=keyed(get("experiment_panel_summary"),("cohort","reference_scenario","model","policy","metric"))
    detail=keyed(get("paired_list_contrasts"),("cohort","reference_scenario","list_id","contrast_id","metric"))
    check(len(summary)==120 and len(detail)==nlists[-1]*48,"summary sizes")
    raw_detail,reported,stages=[],[],[]
    lookup=get("bootstrap_diagnostics")
    im=read(path/"bootstrap_index_manifest.json")
    check(im["order"]==list(map(list,STRATA)) and im["total_indices"]==nlists[-1]*10000
          and len(lookup)==len(im["indices"])==4,"resampling inventory")
    for h,layer in enumerate(LEVELS):
        if h<4:
            keys,y=strata[h]
            ix=lookup[h]
            check(ix=={k:str(v) for k,v in im["indices"][h].items()}
                  and ix["stratum"]=="/".join(layer) and int(ix["n_lists"])==len(keys)
                  and ix["n_valid"]==ix["n_draws"]=="10000" and ix["n_invalid"]=="0"
                  and ix["seed"]=="42" and ix["rng"]=="PCG64" and ix["index_sha256"]==index_sha[h]
                  and ix["list_order_sha256"]==hashlib.sha256(json.dumps(keys).encode()).hexdigest()
                  and int(ix["draw_order"])==h+1,"independent indices")
            lhs,rhs,contrast=oracle(y)
            stages.append((h,"list",contrast))
            raw_detail.append(contrast)
            block=np.empty_like(contrast)
            for i,key in enumerate(keys):
                for j,name in enumerate(IDS):
                    for k,m in enumerate(OUTCOMES):
                        x=detail[key+(name,m)]
                        verify_label(x,j)
                        check(x["unit"]=="minutes" and x["source_run_id"]==ref["run_id"]
                              and x["configuration_id"]=="baseline" and x["difference"]==x["contrast_value"]
                              and float(x["lhs"])==lhs[i,j,k] and float(x["rhs"])==rhs[i,j,k],"list direction")
                        block[i,j,k]=float(x["contrast_value"])
            reported.append(block)
        else:
            y=np.vstack([v for _,v in strata])
        for j,cell in enumerate(CELLS):
            for k,m in enumerate(OUTCOMES):
                x=summary[layer+cell+(m,)]
                v=y[:,j,k]
                check(int(x["n_lists"])==nlists[h] and x["unit"]=="minutes"
                      and x["analysis_level"]==("stratum" if h<4 else "pooled"),"summary key")
                for field,val in zip(("mean","median","minimum","maximum"),
                                     (means[h][j,k],np.median(v),min(v),max(v))):
                    check(abs(float(x[field])-val)<=TOL,"summary statistic")
                if len(v)>1:
                    check(abs(float(x["standard_deviation"])-np.std(v,ddof=1))<=TOL,"summary SD")
                else:
                    check(not x["standard_deviation"],"singleton SD")
    results=get("paired_statistics")
    points,sd,ci,diags=check_tables(results,get("priority_results"),get("bootstrap_estimate_diagnostics"),
                                   nlists,index_sha,ref)
    for nature,name in E.SLICES.items():
        check(records(path/name)==[x for x in results if x["contrast_type"]==nature],"effect subset")
    for a,b in (("paired_list_contrasts","paired_list_differences"),("experiment_panel_summary","model_policy_summary")):
        check(get(a)==get(b),"legacy alias")
    dist=np.load(path/"bootstrap_estimates.npy",allow_pickle=False)
    dm=read(path/"bootstrap_distribution_manifest.json")
    check(dist.dtype==np.float64 and list(dist.shape)==dm["shape"]==[5,10000,12,4]
          and dm["distribution_sha256"]==digest(dist),"distribution binding")
    for h,layer in enumerate(LEVELS):
        stages.extend(((h,"point",points[h]),(h,"bootstrap",dist[h])))
        for j,name in enumerate(IDS):
            for k,m in enumerate(OUTCOMES):
                z=diags[layer+(name,m)]
                actual=dist[h,:,j,k]
                check(digest(actual)==z["distribution_sha256"] and actual.min()==float(z["minimum"])
                      and actual.max()==float(z["maximum"]) and float(z["bootstrap_standard_error"])==sd[h,j,k],
                      "distribution diagnostics")
    axes=("level","contrast","metric")
    error=dict(lists=errors(np.vstack(reported),np.vstack(raw_detail),("list_position","contrast","metric")),
               points=errors(points,points_expected,axes),
               bootstrap=errors(dist,dist_expected,("level","iteration","contrast","metric")),
               standard_errors=errors(sd,np.std(dist_expected,axis=1,ddof=1),axes),
               endpoints=errors(ci,np.stack([linear(dist_expected,p) for p in (.025,.975)]),("bound",*axes)))
    i,j,k=error["lists"]["location"].values()
    layer=next(h for h in range(4) if i<sum(nlists[:h+1]))
    error["lists"].update(stratum="/".join(LEVELS[layer]),contrast=IDS[j],metric=OUTCOMES[k])
    reverse=errors(-ci[::-1],np.stack([linear(-dist_expected,p) for p in (.025,.975)]),("bound",*axes))
    return dict(status="PASS",units="minutes",atol=TOL,method="raw cell multiplicities, explicit contrasts, sorted interpolation",
                errors=error,reverse_endpoints=reverse,identities=audit_identity(path,stages),index_sha256=index_sha,
                independent_indices=10000*nlists[-1],priority=4,seconds=time.perf_counter()-start)


def output_integrity(path,digests):
    check(E.hashes(path)==digests,"output digest or file set changed")


def verify(path):
    manifest=read(path/"manifest.json")
    output_integrity(path,manifest["output_sha256"])
    check(manifest["execution_mode"]=="SYNTHETIC" and manifest["phase"]=="29.3" and manifest["status"]=="PASS"
          and all(manifest[k] is False for k in E.DENIED) and not manifest["failures"]
          and manifest["run_id"]==path.name and manifest["code_sha256"]=={E.S.rel(k):sha(k) for k in E.CODE}
          and manifest["statistical_configuration"]==manifest["resampling_configuration"]==E.CONFIG
          and manifest["contrast_definitions"]==E.REGISTRY and manifest["metric_definitions"]==E.METRIC_REGISTRY
          and manifest["canonical_stratum_order"]==list(map(list,STRATA))
          and manifest["input_sha256"]==manifest["parent_manifests"]=={
              manifest["input_manifest"]["path"]:manifest["input_manifest"]["sha256"]}
          and manifest["mode"]==manifest["execution_mode"] and manifest["packages"]==manifest["package_versions"]
          and manifest["configuration"]==E.CONFIG and manifest["checks"]["complete"]
          and manifest["rows"]=={f:len(records(path/f)) for f in manifest["output_sha256"] if f.endswith(".csv")}
          and manifest["execution_counters"]==E.BOUNDARIES,
          "manifest integrity")
    prior=manifest["validation_results"]
    integ=read(path/"statistics_integrity.json")
    check(prior==read(path/"independent_validation.json") and all(integ[k]==v for k,v in prior.items())
          and integ["endpoint_count"]==480 and integ["panel_checks"]==manifest["observed_counts"]
          and integ["run_id"]==path.name and not integ["failures"],"validation binding")
    result=independent(path,manifest["input_manifest"])
    n=result["independent_indices"]//10000
    for key,value in dict(lists=n,experiments=n*6,policy_pairs=n*3,generated_indices=n*10000,
                          estimates=240,endpoints=480,priority=4,bootstrap_estimates=2400000,
                          list_differences=n*48,panel_summary=120).items():
        check(manifest["observed_counts"][key]==value,"manifest counts")
    check(all(v==prior[k] for k,v in result.items() if k!="seconds"),"changed verification")
    print(json.dumps(result))


def contract_rows(mixed):
    """Artificial schema fixtures only. No approval or publishable run is constructed."""
    rows=E.artificial()
    evidence={}
    for i,x in enumerate(rows):
        x.update(split="validation",prediction_source="fixture",prediction_manifest="fixture",
                 frozen_source="fixture",source_run_id="fixture",source_manifest_sha256="a"*64,
                 schedule_source="milp_solve",execution_provenance="milp_solve",milp_called=True,
                 replay_called=True,replay_status="success",solver_status="optimal",
                 solver_status_code=0,mip_gap=0.,objective=1.,dual_bound=1.,solve_seconds=.01)
        if mixed and x["model"]=="P1":
            x.update(schedule_source="archived_baseline",execution_provenance="archived_baseline",
                     solver_status="not_run",milp_called=False,replay_called=False,
                     solver_status_code="",mip_gap="",dual_bound="",solve_seconds="",
                     archived_solver_status="optimal",archived_mip_gap=0.,source_run_key=f"fixture-{i}")
            evidence[x["source_run_key"]]=x.copy()
    return rows,evidence


def tests(folder):
    start=time.perf_counter()
    results=[]
    counts=dict(production_bootstrap_panels=0,production_random_indices=0,
                independent_panels=0,independent_random_indices=0)
    def test(group,description,fn,negative=False):
        t=time.perf_counter()
        observed="ACCEPT"
        evidence=""
        try:
            value=fn()
            if value is not None and not bool(value):
                observed="WRONG_VALUE"
        except (ValueError,KeyError,PermissionError,FileExistsError) as exc:
            observed="REJECT"
            evidence=type(exc).__name__+" "+str(exc)
        except Exception as exc:
            observed="UNEXPECTED"
            evidence=repr(exc)
        expected="REJECT" if negative else "ACCEPT"
        num=sum(x["group"]==group for x in results)+1
        results.append(dict(test_id=f"{group}-{num:02}",group=group,description=description,
                            expected=expected,actual=observed,status="PASS" if observed==expected else "FAIL",
                            seconds=time.perf_counter()-t,diagnostic=evidence or "asserted fixture invariant"))

    def reject(group,description,fn):
        test(group,description,fn,True)

    def groups(rows):
        return E.panel(rows,"fixture")[0]

    def update(rows,field,val):
        row=rows[0].copy()
        if val is None:
            del row[field]
        else:
            row[field]=val
        return [row]+rows[1:]

    def sampled(data,batch=256):
        counts["production_bootstrap_panels"]+=1
        counts["production_random_indices"]+=sum(len(g[0]) for g in data)*DRAWS
        return E.bootstrap(data,batch)

    base=E.artificial((2,3,4,5))
    test("A","complete six cells per literal composite list",lambda:len(groups(base))==4)
    reject("A","duplicate experiment",lambda:groups(base+[base[0]]))
    reject("A","one missing cell",lambda:groups(base[1:]))
    reject("A","empty stratum",lambda:groups(base[12:]))
    reject("A","no P2",lambda:groups([z for z in base if z["model"]!="P2"]))
    reject("A","no specific policy",lambda:groups(base[::2]))
    for k,v in (("model","P3"),("policy","unknown"),("risk_lambda",.2),("configuration","changed"),
                ("capacity",420),("split","test"),("list_id",1),("unit","hours"),("n_cases",7),
                ("total_actual_overtime",None),("total_start_delay",np.nan),("actual_makespan",np.inf),
                ("mean_actual_start",-1),("solver_status","failed"),("replay_status","failed"),
                ("run_status","failure"),("pair_complete",False),("schedule_source","archived_baseline"),
                ("total_buffer",99),("total_planned_duration",90),("total_planned_workload",450),
                ("reference_scenario","changed"),("reference_load_ratio",.5),("model_adjusted_scenario","other")):
        reject("A",f"invalid {k} {v}",lambda:groups(update(base,k,v)))
    changed=[dict(x) for x in base]
    for k,v in (("total_buffer",1.),("total_width",2.5),("total_planned_duration",1.),("total_planned_workload",1.)):
        changed[0][k]+=v
    reject("A","individually valid but unmatched budgets",lambda:groups(changed))
    new,_=contract_rows(False)
    mixed,cert=contract_rows(True)
    test("A","all-new schema only",lambda:len(E.panel(new,"contract")[1])==600)
    test("A","complete mixed schema with independent fixture reference",lambda:
         len(E.panel(mixed,"contract",archive_evidence=cert)[1])==600)
    reject("A","no historical reference",lambda:E.panel(mixed,"contract"))
    reject("A","partial reuse",lambda:E.panel(mixed[:2]+[new[2]]+mixed[3:],"contract",archive_evidence=cert))
    reject("A","wrong archive key",lambda:E.panel(mixed,"contract",archive_evidence={"other":{}}))
    reject("A","unequal formal strata",lambda:E.panel(new[6:],"contract"))
    for k,v in (("source_manifest_sha256",""),("prediction_source",""),("frozen_source",""),
                ("prediction_manifest",""),("source_run_id",""),("solver_status","limit"),
                ("mip_gap",.1),("replay_status","failed"),("split","test")):
        reject("A","contract rejection "+k,lambda:E.panel(update(new,k,v),"contract"))
    reject("A","unsupported mode",lambda:E.gate("AUDIT_ONLY"))
    reject("A","synthetic summary admitted to formal contract",lambda:E.panel(base,"contract"))
    for desc,x,want in (
        ("identical",[2]*6,[0]*12),
        ("P1 lower, P2 higher, both policy signs",[9,7,4,6,12,8],[-5,-1,3,1,8,2,2,-2,4,-4,2,6]),
        ("constant model policy effect",[4,3,5,4,8,7],[1,1,4,4,3,3,1,1,1,0,0,0]),
        ("negative I21",[3,4,8,5,4,6],[5,1,1,2,-4,1,-1,3,-2,4,-1,-5])):
        test("B",desc,lambda:np.array_equal(E.differences(np.tile(x,(4,1)).T)[2][:,0],want))
    for desc,x in (("four outcomes with opposite directions",np.arange(24.).reshape(6,4)[:,[0,1,2,3]]*
                    [1,-1,2,-2]+50),("one ULP",np.array([[np.nextafter(1.,2.)]]+[[1.]]*5)),
                   ("large finite",np.arange(24.).reshape(6,4)*1e11)):
        test("B",desc,lambda:np.array_equal(E.differences(x)[2],oracle(x)[2]))
    test("B","tiny nonzero delta retained",lambda:E.differences(np.array([[1e-14]]+[[0.]]*5))[2][6,0]>0)
    test("C","balanced sample",lambda:all(len(i)==50 for i,_ in groups(E.artificial())))
    ids=[x.copy() for x in base]
    for x in ids:
        x["list_id"]=("02","2","10","001","0")[int(x["list_id"][-1])]
    test("C","duplicate literal names across cohorts",lambda:sum(len(x) for x,_ in groups(ids))==14)
    test("C","lexical order and leading zeroes",lambda:[k[2] for k in groups(ids)[1][0]]==["02","10","2"])
    test("C","migration retained in reference strata",lambda:
         any(x["reference_scenario"]!=x["model_adjusted_scenario"] for x in base)
         and sum(len(i) for i,_ in groups(base))==14)
    varied=groups(base)
    for h,(_,y) in enumerate(varied):
        y[:,0,0]=100
        y[:,2,0]=100+[12,-20,-8,4][h]
    pts,draw,lookup,audit=sampled(varied)
    test("C","contrary signs pooled equal strata",lambda:pts[4,0,0]==-3 and
         pts[4,0,0]!=np.average(pts[:4,0,0],weights=[2,3,4,5]))
    test("C","equal-weight pooled replicates",lambda:np.all(draw[4,:,0,0]==-3))
    shuffled=list(reversed(base))
    random.Random(42).shuffle(shuffled)
    reference=sampled(groups(base))
    for name,rows,batch in (("repeat",base,256),("permuted rows",shuffled,256),
                            ("reversed strata",base[::-1],256),("batch invariance",base,93)):
        def compare():
            trial=sampled(groups(rows),batch)
            return all(np.array_equal(trial[i],reference[i]) for i in (0,1)) and trial[2]==reference[2]
        test("D",name,compare)
    test("D","nondegenerate distribution",lambda:np.ptp(reference[1][4,:,0,0])>0)
    test("D","constant effects",lambda:np.quantile(draw[0,:,0,0],[.025,.975]).tolist()==[12,12])
    tiny=groups(E.artificial((1,1,1,1)))
    for _,y in tiny:
        y[:]=1.
    zeros=sampled(tiny)
    test("D","singleton zero CI",lambda:np.all(zeros[1]==0))
    test("D","four independent streams",lambda:len(set(x["index_sha256"] for x in
         sampled(groups(E.artificial((3,3,3,3))))[2]))==4)
    counts.update(independent_panels=1,independent_random_indices=140000)
    _,idx,_,direct,dist=reconstruct(base)
    test("D","PCG64 order and shared index digests",lambda:idx==[x["index_sha256"] for x in reference[2]])
    test("D","independent multiplicities for every draw",lambda:np.max(abs(dist-reference[1]))<=TOL)
    test("D","unequal pooled points",lambda:np.max(abs(direct-reference[0]))<=TOL)
    seq=np.array(list(itertools.product(range(2),repeat=2)))
    values=np.array([2.,8.])[:,None,None]
    test("D","exact enumeration [2,5,5,8]",lambda:
         E.paired_means(values,seq,3).ravel().tolist()==weighted(values,seq).ravel().tolist()==[2,5,5,8])
    test("D","linear interpolation",lambda:abs(linear(np.array([[2.,5.,5.,8.]]),.025)[0]-2.225)<1e-13)
    for lo,hi,c in [(-1,0,"INCLUDES_ZERO"),(0,2,"INCLUDES_ZERO"),(0,0,"INCLUDES_ZERO"),
                    (1e-17,1.,"POSITIVE_INTERVAL"),(-1.,-1e-17,"NEGATIVE_INTERVAL")]:
        test("D",f"CI label {lo} to {hi}",lambda:E.classify(lo,hi)==c)
    for k,v in (("resamples",9999),("seed",7),("pooled_weights",[.1,.2,.3,.4]),("quantile","nearest")):
        reject("D","unapproved "+k,lambda:E.check_config({**E.CONFIG,k:v}))
    reject("D","nonfinite endpoint",lambda:E.classify(0.,np.inf))
    reject("D","invalid batch",lambda:E.paired_means(values,seq,0))
    for stage,n in (("list",96),("point",120),("bootstrap",120)):
        test("E",stage+" identities",lambda:sum(x["stage"]==stage and x["max_error"]<=TOL for x in audit)==n)
    test("E","pooled I20 sum",lambda:np.max(abs(dist[4,:,10]-dist[4,:,11]-dist[4,:,9]))<=TOL)
    test("E","I21 difference of effects",lambda:np.max(abs(dist[:,:,11]-dist[:,:,4]+dist[:,:,5]))<=TOL)
    test("E","interval subtraction disagrees",lambda:np.max(abs(
         linear(dist,.025)[:,11]-linear(dist,.025)[:,4]+linear(dist,.975)[:,5]))>.1)
    for mode in ("SMOKE","FORMAL_VALIDATION","TEST","EXECUTE"):
        reject("F","scope "+mode,lambda:E.gate(mode))
    reject("F","existing run",lambda:E.reserve(folder))
    reject("F","missing approval",lambda:E.workspace(None,None))
    reject("F","altered scope hash",lambda:E.workspace(folder/"statistical_configuration.json","0"*64))
    source=E.fixture_source(folder/"source")
    pin=sha(source)
    test("F","genuine synthetic manifest",lambda:len(E.load_source(source,pin)[0])==1200)
    reject("F","wrong input hash",lambda:E.load_source(source,"1"*64))
    for mode in ("formal","smoke"):
        d=folder/mode
        d.mkdir()
        write(d/"manifest.json",{**read(source),"mode":mode})
        reject("F",mode+" in synthetic route",lambda:E.load_source(d/"manifest.json",sha(d/"manifest.json")))
    path=folder/"corrupt"
    path.mkdir()
    write(path/"manifest.json",read(source))
    table(path/"experiment_summary.csv",base)
    reject("F","altered input payload",lambda:E.load_source(path/"manifest.json",pin))
    block=folder/"verification_fixture"
    block.mkdir()
    E.registry(block)
    counts["production_bootstrap_panels"]+=1
    counts["production_random_indices"]+=2000000
    tables,samples=E.estimate_tables(groups(E.artificial()),"artificial_full",pin)
    for name,values in tables.items():
        table(block/name,values)
    for a,b in (("paired_list_differences","paired_list_contrasts"),("model_policy_summary","experiment_panel_summary")):
        table(block/(a+".csv"),tables[b+".csv"])
    np.save(block/"bootstrap_estimates.npy",samples,allow_pickle=False)
    write(block/"bootstrap_index_manifest.json",dict(order=STRATA,indices=tables["bootstrap_diagnostics.csv"],
                                                     total_indices=2000000))
    write(block/"bootstrap_distribution_manifest.json",dict(shape=samples.shape,distribution_sha256=digest(samples)))
    ref=dict(path=E.S.rel(source),sha256=pin,kind="fixture",run_id="artificial_full")
    paired,prio,diag=[records(block/(f+".csv")) for f in
                       ("paired_statistics","priority_results","bootstrap_estimate_diagnostics")]
    args=([50]*4+[200],[x["index_sha256"] for x in tables["bootstrap_diagnostics.csv"]],ref)
    test("F","counts and priority subset",lambda:len(paired)==240 and len(prio)==4 and len(diag)==240)
    test("F","6/3/3 effects",lambda:Counter(x["contrast_type"] for x in paired)==
         dict(model=120,policy=60,interaction=60))
    test("F","primary role",lambda:sum(x["metric_role"]=="primary" for x in paired)==60)
    test("F","source binding",lambda:all(x["source_manifest_sha256"]==pin for x in paired))
    counts["independent_panels"]+=1
    counts["independent_random_indices"]+=2000000
    def validate_fixture():
        evidence=independent(block,ref)
        write(block/"independent_validation.json",evidence)
        return evidence["status"]=="PASS"
    test("G","independent full reconstruction",validate_fixture)
    for field,value in (("seed","77"),("priority_result","True"),("difference_direction","reversed"),
                        ("cohort","other"),("metric_role","primaryX"),("valid_resamples","9999")):
        reject("G","tampered "+field,lambda:check_tables(update(paired,field,value),prio,diag,*args))
    reject("G","priority subset tampering",lambda:check_tables(paired,prio[:-1],diag,*args))
    reject("G","tampered diagnostic",lambda:check_tables(paired,prio,update(diag,"index_sha256","x"),*args))
    for field,alias,pos in (("estimate","mean_difference",0),("ci_lower","ci95_low",1),("ci_upper","ci95_high",2)):
        def corrupt():
            trial=[x.copy() for x in paired]
            z=trial[0]
            z[field]=z[alias]=str(float(z[field])+(.0001 if pos!=1 else -.0001))
            before=check_tables(paired,prio,diag,*args)
            after=check_tables(trial,prio,diag,*args)
            def values(result):
                return result[0] if pos==0 else result[2][pos-1]
            errors(values(after),values(before))
        reject("G","altered "+field,corrupt)
    reject("G","changed pooled weights",lambda:E.check_config(dict(E.CONFIG,pooled_weights=[.3,.4,.2,.1])))
    test("G","reverse endpoints retain opposite sign",lambda:np.max(abs(
         linear(-dist,.025)+linear(dist,.975)))<=TOL)
    digests={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in block.iterdir()}
    test("F","sealed payload bytes",lambda:output_integrity(block,digests))
    digests["paired_statistics.csv"]="0"*64
    reject("G","wrong output digest",lambda:output_integrity(block,digests))
    table(folder/"unit_test_results.csv",results)
    table(folder/"negative_test_results.csv",[x for x in results if x["expected"]=="REJECT"])
    failures=[x["test_id"] for x in results if x["status"]!="PASS"]
    counts.update(total=len(results),negative=sum(x["expected"]=="REJECT" for x in results),failed=len(failures))
    E.release(folder,"SYNTHETIC",start,counts,ref,dict(suite="A-G",failed_ids=failures),failures)
    print(counts,failures)
    check(not failures,"test failures")


def main():
    parser=argparse.ArgumentParser(allow_abbrev=False)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--run-unit-tests",action="store_true")
    mode.add_argument("--verify",action="store_true")
    parser.add_argument("--output",type=Path)
    parser.add_argument("--input",type=Path)
    args=parser.parse_args()
    if args.verify:
        check(args.input and not args.output,"verification requires one run")
        verify(args.input.absolute())
    else:
        check(args.output and not args.input,"unit tests require an unused directory")
        folder=E.reserve(args.output)
        E.registry(folder)
        tests(folder)


if __name__=="__main__":
    main()
