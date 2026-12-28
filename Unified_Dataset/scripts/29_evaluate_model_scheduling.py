"""Phase 29.3. Sealed artificial panels or real-input readiness only."""
import argparse
import hashlib
import importlib
import itertools
import json
import math
import os
import platform
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import scipy

S = importlib.import_module("29_prediction_to_scheduling")
T = importlib.import_module("24_evaluate_sensitivity")
V = S.continuity
require, sha, read, write, table = S.require, S.sha, S.read, S.write, S.table
ROOT, BASE = S.ROOT, S.H / "phase29_statistics"
WORK = S.BASE / "git_continuity_01"
EXEC = S.BASE / "git_execution_01"
RECEIPT = EXEC / "repository_version_receipt.json"
VALIDATOR = "29_validate_model_scheduling_statistics"
PRODUCER = "29_evaluate_model_scheduling"
CODE = tuple(S.S / (name+".py") for name in (PRODUCER, VALIDATOR))
REPORTS = ("Phase_29_2_closure_record", "Phase_29_3_statistical_design_audit",
           "Phase_29_3_development_report", "Phase_29_3_statistical_output_contract",
           "Phase_29_3_independent_validation_report", "Phase_29_3_acceptance_report")
DEVELOPMENT = [S.rel(f) for f in CODE] + ["Unified_Dataset/reports/phase29_statistics/"+n+".md" for n in REPORTS]
LAYERS = tuple(itertools.product(S.phase.COHORTS, T.SCENARIOS))
POOLED = ("pooled", "pooled")
CELLS = tuple(itertools.product(S.MODELS, S.POLICIES))
K = (*S.K, "configuration")
METRICS = tuple(T.METRICS)
PAIRS = ((1, 0), (2, 0), (2, 1))
PRIORITY = ("M21_FIXED", "M21_SPECIFIC", "DELTA_P2", "I21")
N, SEED, BATCH, ATOL = T.N_BOOT, T.SEED, 256, 1e-8
DENIED = dict(formal_clearance=False, real_execution_authorised=False,
              formal_statistics_authorised=False, test_execution_authorised=False)
CONFIG = dict(seed=42, resamples=10000, generator="PCG64", confidence=.95, quantile="linear",
              ci_method="two-sided pointwise percentile", unit="minutes", resampling_unit="case_list",
              pooled_weights=[.25]*4, shared_indices=True, order="stratum then list_id string ascending",
              tolerance=ATOL, exploratory=True, adjustment="none", batch=BATCH)
RESOURCES = dict(**S.SETTINGS, risk_lambda=.4, configuration="baseline")
METRIC_REGISTRY = [dict(metric=m, metric_role="primary" if j == 0 else "secondary",
                       unit="minutes", definition=d) for j,(m,d) in enumerate(zip(METRICS, (
    "sum(max(actual_finish-480,0))", "sum(actual_start-planned_start)",
    "mean(actual_start)", "max(actual_finish)")))]
EXPECTED = dict(lists=200, experiments=1200, cases=9600, rooms=3600, pairs=600,
                contrasts=12, metrics=4, levels=5, list_differences=9600, summary=120,
                estimates=240, endpoints=480, priority=4, bootstrap_estimates=2400000)
SLICES = {"model":"prediction_model_effects.csv", "policy":"buffer_strategy_effects.csv",
          "interaction":"model_buffer_interactions.csv"}


def definitions():
    rows = []
    def append(name, kind, a, b, p, direction):
        rows.append(dict(contrast_id=name, contrast_type=kind, model_a=f"P{a}",
                         model_b="" if b is None else f"P{b}", policy=p,
                         difference_direction=direction, priority_pooled_overtime=name in PRIORITY))
    for a,b in PAIRS:
        for p,suffix in zip(S.POLICIES, ("FIXED","SPECIFIC")):
            append(f"M{a}{b}_{suffix}", "model", a,b,p,f"P{a} - P{b} under {p}")
    for m in range(3):
        append(f"DELTA_P{m}", "policy", m,None,"",f"P{m} fixed - case_specific")
    for a,b in PAIRS:
        append(f"I{a}{b}", "interaction", a,b,"",f"DELTA_P{a} - DELTA_P{b}")
    return rows


REGISTRY = definitions()


def check_config(config):
    require(config == CONFIG and (N, SEED) == (10000,42) and np.__version__ == "2.2.6",
            "unapproved statistical configuration or NumPy version")
    require(METRICS == S.Y and len(REGISTRY)==12 and len(set(PRIORITY))==4, "registry")


def gate(mode):
    if mode not in ("SYNTHETIC", "PREFLIGHT"):
        raise PermissionError("Phase 29.3 does not authorise smoke or formal statistics")


def reserve(path):
    dest = path.absolute()
    require(dest.parent==BASE and dest.resolve()==dest and not dest.is_symlink()
            and not dest.exists() and not dest.name.startswith("."), "new controlled output required")
    require(not S.git("ls-files","--",S.rel(dest)) and
            S.git("check-ignore","-v",S.rel(dest/"paired_list_contrasts.csv")).startswith("Unified_Dataset/.gitignore:")
            and "/outputs/**" in S.git("check-ignore","-v",S.rel(dest/"manifest.json")), "output protection")
    dest.mkdir(parents=True, exist_ok=False)
    return dest


def numeric(z, k):
    x = float(z[k])
    require(math.isfinite(x) and x>=0, "invalid minutes or resource")
    return x


def truth(x):
    return str(x)=="True"


def close(x,y):
    return math.isclose(x,y,abs_tol=S.TOL["budget_atol"],rel_tol=S.TOL["budget_rtol"])


def source_check(z, kind, archive_evidence=None):
    """Record contract only. No receipt can enable a formal analysis in this release."""
    source = z["schedule_source"]
    require(source==z["execution_provenance"] and z["run_status"]=="success"
            and not z.get("failure_stage") and not z.get("failure_reason"), "failed schedule")
    if kind == "fixture":
        require(source=="artificial_summary" and z["solver_status"]=="not_applicable"
                and z["replay_status"]=="artificial" and str(z["milp_called"])==str(z["replay_called"])=="False",
                "artificial source")
        return
    if kind == "integration":
        require(source=="synthetic_test" and truth(z["replay_called"]), "synthetic replay")
    else:
        require(kind=="contract" and source in ("milp_solve","archived_baseline")
                and z["replay_status"]=="success" and all(z.get(k) for k in
                ("prediction_source","prediction_manifest","frozen_source","source_run_id","source_manifest_sha256")),
                "provenance")
        if source=="archived_baseline":
            require(z["model"]=="P1" and z["solver_status"]=="not_run" and
                    all(z[k] in (None,"") for k in ("solver_status_code","mip_gap","dual_bound","solve_seconds"))
                    and str(z["milp_called"])==str(z["replay_called"])=="False"
                    and z["archived_solver_status"]=="optimal" and numeric(z,"archived_mip_gap")<=S.SOLVER["max_gap"]
                    and z["source_run_key"] and archive_evidence is not None
                    and archive_evidence.get(z["source_run_key"])==z, "archive not certified")
            return
        require(truth(z["replay_called"]), "replay")
    require(truth(z["milp_called"]) and str(z["solver_status_code"])=="0" and z["solver_status"]=="optimal"
            and numeric(z,"mip_gap")<=S.SOLVER["max_gap"] and numeric(z,"solve_seconds")>=0
            and math.isclose(numeric(z,"objective"),float(z["dual_bound"]),abs_tol=S.TOL["objective_atol"],
                             rel_tol=S.TOL["objective_rtol"]),
            "solver certificate")


def panel(rows, kind, *, archive_evidence=None):
    """Validate all six cells before pairing. Preserve literal list identifiers."""
    cells, seen = {}, set()
    for row in rows:
        l = tuple(row[k] for k in S.L)
        cell = row["model"], row["policy"]
        require(l[:2] in LAYERS and isinstance(l[2],str) and l[2] and l[2].strip()==l[2], "list key")
        require(cell in CELLS, "cell")
        for key, value in RESOURCES.items():
            require((row[key] if isinstance(value,str) else numeric(row,key))==value,"configuration")
        key = (*cell, *l, float(row["risk_lambda"]), row["configuration"])
        require(key not in seen, "duplicate experiment")
        seen.add(key)
        require(row["split"]==("validation" if kind=="contract" else "synthetic")
                and truth(row["pair_complete"]) and numeric(row,"n_cases")==8,"partition or pair")
        require(row.get("unit","minutes")=="minutes", "unit")
        source_check(row,kind,archive_evidence)
        for m in METRICS:
            numeric(row,m)
        p,w,b,d,t = (numeric(row,k) for k in ("total_p50","total_width","total_buffer",
                                             "total_planned_duration","total_planned_workload"))
        ref,ratio = numeric(row,"reference_load_ratio"), numeric(row,"model_load_ratio")
        band=S.classify_model_scenario(ratio)
        require(p>0 and close(b,.4*w) and close(d,p+b) and close(t,d+100), "budget arithmetic")
        require(S.classify_model_scenario(ref)==l[1] and close(ratio,(p+100)/1440)
                and row["model_adjusted_scenario"]==band and row["scenario_migration"]==S.migration(l[1],band)
                and (cell[0]!="P1" or close(ref,ratio)), "load provenance")
        cells.setdefault(l,{})[cell]=row
    sizes=Counter(k[:2] for k in cells)
    require(set(sizes)==set(LAYERS),"empty stratum")
    if kind=="contract":
        require(all(n==50 for n in sizes.values()),"formal stratum size")
        archived=[x["source_run_key"] for group in cells.values() for x in group.values()
                  if x["schedule_source"]=="archived_baseline"]
        require(not archived or (len(archived)==len(set(archived))==400
                                 and set(archived)==archive_evidence.keys()),"partial archive")
    groups, budgets = [], []
    for layer in LAYERS:
        ids=sorted(k for k in cells if k[:2]==layer)
        y=np.empty((len(ids),6,4),dtype=np.float64)
        for i,l in enumerate(ids):
            group=cells[l]
            require(group.keys()==set(CELLS),"incomplete panel")
            p1=group["P1","fixed"]
            for j,cell in enumerate(CELLS):
                z=group[cell]
                y[i,j]=[numeric(z,m) for m in METRICS]
                require(float(z["reference_load_ratio"])==float(p1["reference_load_ratio"]),"reference changed")
            for model in S.MODELS:
                left,right=(group[model,p] for p in S.POLICIES)
                values={}
                for k in ("total_p50","total_width","total_buffer","total_planned_duration",
                          "total_planned_workload","model_load_ratio"):
                    values[k]=numeric(left,k)
                    require(close(values[k],numeric(right,k)),"budget mismatch")
                    values[k+"_minus_p1"]=values[k]-numeric(p1,k)
                require(left["model_adjusted_scenario"]==right["model_adjusted_scenario"],"load pair")
                budgets.append(dict(zip(S.L,l),model=model,**values,matched=True,
                                    reference_load_ratio=left["reference_load_ratio"],
                                    model_adjusted_scenario=left["model_adjusted_scenario"],
                                    scenario_migration=left["scenario_migration"]))
        groups.append((ids,y))
    return groups,budgets


def artificial(sizes=(50,50,50,50)):
    """Deterministic summary fixtures. They have no solver or replay certificate."""
    rows=[]
    for h,((cohort,scenario),size) in enumerate(zip(LAYERS,sizes)):
        for i in range(size):
            base=1152+320*(h%2)+2*(i%27)+h
            for j,(model,policy) in enumerate(CELLS):
                m,p=divmod(j,2)
                total=base+(m-1)*172
                width=240+18*m+2*(i%11)
                band=S.classify_model_scenario((total+100)/1440)
                y=[max(0.,(h%2)*88+((i*13+9*j+5*k)%37)-10+(k+1)*h
                       + (m-1)*(k-2) + p*(m-1)*(i%5)+(.125*k)) for k in range(4)]
                y[1]+=25
                y[2]+=120
                y[3]+=440
                rows.append(dict(model=model,policy=policy,cohort=cohort,reference_scenario=scenario,
                    list_id=f"artificial-{i:04d}",split="synthetic",n_cases=8,pair_complete=True,
                    unit="minutes",run_status="success",solver_status="not_applicable",replay_status="artificial",
                    milp_called=False,replay_called=False,schedule_source="artificial_summary",
                    execution_provenance="artificial_summary",total_p50=total,total_width=width,total_buffer=.4*width,
                    total_planned_duration=total+.4*width,total_planned_workload=total+.4*width+100,
                    reference_load_ratio=(base+100)/1440,model_load_ratio=(total+100)/1440,
                    model_adjusted_scenario=band,scenario_migration=S.migration(scenario,band),
                    **RESOURCES,**dict(zip(METRICS,y))))
    return rows


def fixture_source(folder):
    folder.mkdir()
    table(folder/"experiment_summary.csv",artificial())
    write(folder/"manifest.json",dict(mode="synthetic",phase="29.3",run_id="artificial_full",
        status="PASS",source="artificial_summary",output_sha256={
            "experiment_summary.csv":sha(folder/"experiment_summary.csv")},**DENIED))
    return folder/"manifest.json"


def load_source(path, pin):
    """Only the deterministic generator and validated 29.2 built-in fixtures are admissible."""
    require(path and pin and path.is_file() and not path.is_symlink() and sha(path)==pin,"input manifest hash")
    meta=read(path)
    require(meta["mode"]=="synthetic" and meta["status"]=="PASS" and meta["run_id"]==(
            "integration" if meta["phase"]=="29.2" else "artificial_full")
            and meta["real_execution_authorised"] is False,"input mode")
    d=path.parent
    require({x.name for x in d.iterdir()}==set(meta["output_sha256"])|{path.name}, "source file set")
    for name,value in meta["output_sha256"].items():
        require(Path(name).name==name and not (d/name).is_symlink() and sha(d/name)==value,"source hash")
    schedule=importlib.import_module(S.API)
    rows=list(schedule.records(d/"experiment_summary.csv"))
    if meta["phase"]=="29.2":
        require(path.name=="synthetic_execution_manifest.json" and meta["configuration"]==dict(
            **S.SETTINGS,solver=S.SOLVER,tolerances=S.TOL,risk_lambda=.4,
            prediction_scope="P2 exploratory retrospective",cache_enabled=False)
            and meta["code_sha256"]=={S.rel(f):sha(f) for f in (Path(S.__file__),Path(schedule.__file__),Path(V.__file__))}
            and meta["observed_counts"]["experiment_records"]==24, "integration release")
        schedule.audit_synthetic_manifest(d)
        kind="integration"
    else:
        require(meta["phase"]=="29.3" and meta["source"]=="artificial_summary"
                and meta["run_id"]=="artificial_full" and meta["output_sha256"].keys()=={"experiment_summary.csv"},
                "fixture release")
        key=lambda z:tuple(z[f] for f in S.K)
        expected=[{k:str(v) for k,v in z.items()} for z in artificial()]
        require(sorted(rows,key=key)==sorted(expected,key=key),"unregistered fixture")
        kind="fixture"
    return rows,kind,meta


def differences(y):
    # Last two axes are the ordered six model-policy cells and four metrics.
    delta=y[...,::2,:]-y[...,1::2,:]
    left=np.stack([y[...,2*a+p,:] for a,b in PAIRS for p in (0,1)]
                  +list(np.moveaxis(y[...,::2,:],-2,0))+[delta[...,a,:] for a,b in PAIRS],axis=-2)
    right=np.stack([y[...,2*b+p,:] for a,b in PAIRS for p in (0,1)]
                   +list(np.moveaxis(y[...,1::2,:],-2,0))+[delta[...,b,:] for a,b in PAIRS],axis=-2)
    return left, right, left-right


def classify(lo, hi):
    require(math.isfinite(lo) and math.isfinite(hi) and lo<=hi,"invalid CI")
    return "POSITIVE_INTERVAL" if lo>0 else "NEGATIVE_INTERVAL" if hi<0 else "INCLUDES_ZERO"


def fingerprint(a):
    return hashlib.sha256(np.ascontiguousarray(a,dtype="<i8" if a.dtype.kind=="i" else "<f8").tobytes()).hexdigest()


def identities(data,level,stage):
    out=[]
    for name, i,j,k,sign in (("M20_FIXED",2,4,0,1),("M20_SPECIFIC",3,5,1,1),
                            ("I10",9,0,1,-1),("I20",10,2,3,-1),("I21",11,4,5,-1),("I20_sum",10,11,9,1)):
        err=np.abs(data[...,i,:]-(data[...,j,:]+sign*data[...,k,:]))
        require(np.isfinite(err).all() and err.max()<=ATOL,"identity")
        out.extend(dict(level=level,stage=stage,identity=name,metric=m,
                        comparisons=err[...,j2].size,max_error=float(err[...,j2].max()),status="PASS")
                   for j2,m in enumerate(METRICS))
    return out


def paired_means(values,draws,batch):
    require(type(batch) is int and batch>0, "batch")
    return np.concatenate([T.evaluation.bootstrap_means(values,draws[i:i+batch])
                           for i in range(0,len(draws),batch)])


def bootstrap(groups, batch=BATCH):
    check_config(CONFIG)
    rng=np.random.Generator(np.random.PCG64(SEED))
    samples,means,lookup,checks=[],[],[],[]
    for pos,(ids,y) in enumerate(groups):
        n=len(ids)
        require(n>0, "empty stratum")
        data=differences(y)[2]
        index=rng.integers(0,n,size=(N,n),dtype=np.int64)
        name="/".join(LAYERS[pos])
        lookup.append(dict(stratum=name,n_lists=n,n_draws=N,n_valid=N,n_invalid=0,rng="PCG64",
            seed=SEED,draw_order=pos+1,index_sha256=fingerprint(index),quantile_method="linear",
            canonical_order=CONFIG["order"],numpy_version=np.__version__,
            list_order_sha256=hashlib.sha256(json.dumps(ids,ensure_ascii=False).encode()).hexdigest()))
        checks.extend(identities(data,name,"list"))
        means.append(data.mean(axis=0))
        samples.append(paired_means(data,index,batch))
    means.append(np.mean(means,axis=0))
    samples.append(np.mean(samples,axis=0))
    require(np.isfinite(samples).all() and np.isfinite(means).all(),"invalid bootstrap estimates")
    for layer,point,sample in zip((*LAYERS,POOLED),means,samples):
        for stage,values in (("point",point),("bootstrap",sample)):
            checks.extend(identities(values,"/".join(layer),stage))
    return np.stack(means),np.stack(samples),lookup,checks


def estimate_tables(groups, source, pin):
    points,draws,indices,checks=bootstrap(groups)
    lo,hi=np.quantile(draws,[.025,.975],axis=1,method="linear")
    detail,stats,summary,diagnostics=[],[],[],[]
    for h,(ids,y) in enumerate(groups):
        lhs,rhs,d=differences(y)
        for i,key in enumerate(ids):
            for j,c in enumerate(REGISTRY):
                for k,metric in enumerate(METRICS):
                    detail.append(dict(zip(S.L,key),**c,metric=metric,lhs=lhs[i,j,k],rhs=rhs[i,j,k],
                        contrast_value=d[i,j,k],difference=d[i,j,k],configuration_id="baseline",
                        source_run_id=source,unit="minutes"))
    for h,(cohort,scenario) in enumerate((*LAYERS,POOLED)):
        y=groups[h][1] if h<4 else np.concatenate([v for _,v in groups])
        mean=y.mean(axis=0) if h<4 else np.mean([v.mean(axis=0) for _,v in groups],axis=0)
        layer=dict(cohort=cohort,reference_scenario=scenario,n_lists=len(y),
                   analysis_level="stratum" if h<4 else "pooled")
        for j,(model,policy) in enumerate(CELLS):
            for k,m in enumerate(METRICS):
                values=y[:,j,k]
                summary.append(dict(**layer,model=model,policy=policy,metric=m,unit="minutes",
                    mean=mean[j,k],median=np.median(values),standard_deviation=values.std(ddof=1)
                    if len(values)>1 else "",minimum=values.min(),maximum=values.max()))
        for j,c in enumerate(REGISTRY):
            for k,m in enumerate(METRICS):
                priority=h==4 and k==0 and c["contrast_id"] in PRIORITY
                x=draws[h,:,j,k]
                lower,upper=lo[h,j,k],hi[h,j,k]
                record=dict(**layer,**c,metric=m,metric_role=METRIC_REGISTRY[k]["metric_role"],
                    estimate=points[h,j,k],mean_difference=points[h,j,k],bootstrap_standard_error=x.std(ddof=1),
                    ci_lower=lower,ci_upper=upper,ci95_low=lower,ci95_high=upper,ci_level=.95,
                    ci_method=CONFIG["ci_method"],ci_classification=classify(lower,upper),
                    n_resamples=N,bootstrap_draws=N,valid_resamples=N,invalid_resamples=0,seed=SEED,
                    priority_result=priority,exploratory=True,unit="minutes",configuration_id="baseline",
                    analysis_role="priority" if priority else "exploratory",source_manifest_sha256=pin)
                stats.append(record)
                diagnostics.append(dict(**layer,contrast_id=c["contrast_id"],metric=m,
                    distribution_sha256=fingerprint(x),minimum=x.min(),maximum=x.max(),
                    bootstrap_standard_error=record["bootstrap_standard_error"],requested_resamples=N,
                    valid_resamples=N,invalid_resamples=0,seed=SEED,bit_generator="PCG64",
                    numpy_version=np.__version__,ci_method=CONFIG["ci_method"],
                    index_sha256=indices[h]["index_sha256"] if h<4 else
                    "|".join(item["index_sha256"] for item in indices)))
    outputs={"experiment_panel_summary.csv":summary,"paired_list_contrasts.csv":detail,
             "paired_statistics.csv":stats,"priority_results.csv":[x for x in stats if x["priority_result"]],
             "bootstrap_diagnostics.csv":indices,"bootstrap_estimate_diagnostics.csv":diagnostics,
             "mathematical_identity_checks.csv":checks}
    for kind,file in SLICES.items():
        outputs[file]=[x for x in stats if x["contrast_type"]==kind]
    return outputs,draws


def registry(path):
    check_config(CONFIG)
    table(path/"metric_registry.csv",METRIC_REGISTRY)
    table(path/"contrast_registry.csv",REGISTRY)
    write(path/"statistical_configuration.json",CONFIG)
    write(path/"statistical_schema.json",dict(experiment_key=K,list_key=S.L,
          detail_keys=["case_id","room_id"],configuration_id="configuration",lambda_field="risk_lambda",
          summary_key=["cohort","reference_scenario","model","policy","metric"],
          statistics_key=["cohort","reference_scenario","contrast_id","metric"],
          planned_formal_counts=EXPECTED,statistical_roles=METRIC_REGISTRY,priority=PRIORITY,
          levels=(*LAYERS,POOLED),mode="synthetic statistics or readiness only",
          planned_sources=["milp_solve","archived_baseline"],approved_formal_sources=[],
          index_dtype="little-endian int64 C order",distribution_axes=["level","iteration","contrast","metric"]))


def synthetic(path, source, pin, counts):
    gate("SYNTHETIC")
    if source is None:
        require(pin is None,"unexpected pin")
        source=fixture_source(path/"fixture")
        pin=sha(source)
    rows,kind,manifest=load_source(source,pin)
    groups,budgets=panel(rows,kind)
    require([len(layer) for layer,_ in groups]==([1]*4 if kind=="integration" else [50]*4),"fixture size")
    source_id=manifest["run_id"]
    counts.update(experiments=len(rows),lists=len(rows)//6,policy_pairs=len(budgets))
    start=time.perf_counter()
    tables,draws=estimate_tables(groups,source_id,pin)
    counts.update(bootstrap_estimates=draws.size,generated_indices=N*len(rows)//6,
                  bootstrap_stratum_blocks=4,estimates=len(tables["paired_statistics.csv"]),
                  endpoints=480,list_differences=len(tables["paired_list_contrasts.csv"]),
                  priority=len(tables["priority_results.csv"]),panel_summary=len(tables["experiment_panel_summary.csv"]))
    counts["estimation_seconds"]=time.perf_counter()-start
    tables["model_budget_diagnostics.csv"]=budgets
    tables["workload_migration_summary.csv"]=S.migration_summary(budgets)
    for name,values in tables.items():
        table(path/name,values)
    for new,original in (("model_policy_summary.csv","experiment_panel_summary.csv"),
                         ("paired_list_differences.csv","paired_list_contrasts.csv")):
        (path/new).write_bytes((path/original).read_bytes())
    with (path/"bootstrap_estimates.npy").open("xb") as f:
        np.save(f,draws,allow_pickle=False)
    write(path/"bootstrap_index_manifest.json",dict(order=LAYERS,indices=tables["bootstrap_diagnostics.csv"],
          total_indices=counts["generated_indices"],unit="list",independent_strata=True))
    write(path/"bootstrap_distribution_manifest.json",dict(dtype="float64",shape=draws.shape,
          distribution_sha256=fingerprint(draws),batch=BATCH,per_estimate="bootstrap_estimate_diagnostics.csv"))
    if kind=="integration":
        write(path/"synthetic_integration_manifest.json",dict(input=S.rel(source),sha256=pin,
              source_counts=manifest["observed_counts"],calls_in_statistics=0,
              scheduling_oracle="29.2 verify_artifacts",source_run_id=source_id))
    ref=dict(path=S.rel(source),sha256=pin,kind=kind,run_id=source_id)
    check=importlib.import_module(VALIDATOR).independent(path,ref)
    counts["independent_seconds"]=check["seconds"]
    write(path/"independent_validation.json",check)
    write(path/"statistics_integrity.json",dict(**check,run_id=path.name,panel_checks=counts,
          identity_checks=check["identities"],max_abs_error=max(z["maximum"] for z in check["errors"].values()),
          endpoint_count=check["errors"]["endpoints"]["count"],tolerances=dict(absolute_minutes=ATOL),failures=[]))
    return ref,check


# Pins refer to preserved documents, never to a substitute approved Git head.
EXECUTION_PIN="a216499ac85bdad21a83b14a3248e91fa678dcd8ba29ae3e2897f63ea1da6ae7"
BOUNDARIES=dict.fromkeys(("real_model_fits","real_milp","real_replay","formal_reuse","formal_statistics",
                         "real_bootstrap","test_predictions","test_evaluations","test_schedules",
                         "git_commits","git_pushes"),0)


def workspace(file, pin):
    """Verify the existing receipt with an additive, content-bound local development inventory."""
    import subprocess
    dev=V.sealed(file,pin)
    before=V.sealed(file.parent/"before.json",dev["before_sha256"])
    local=dev["new_files"]
    require(dev["scope"]=="29.3 local development only" and dev["git_authorised"] is False
            and dev["formal_execution"] is False and before["git_operations_authorised"] is False
            and DEVELOPMENT==before["authorised_new_paths"]
            and set(DEVELOPMENT[:3])<=local.keys()<=set(DEVELOPMENT)
            and all(V.fingerprint(ROOT,k)==v for k,v in local.items()),"workspace approval scope")
    xm=V.sealed(EXEC/"manifest.json",EXECUTION_PIN)
    state=V.sealed(WORK/"repository_state.json",V.STATE_SHA)
    spec=V.sealed(WORK/"repository_version_continuity.json",xm["continuity_sha256"])
    receipt=V.sealed(RECEIPT,xm["receipt_sha256"])
    frozen={k:v["sha256"] for k,v in state["snapshot"].items() if k not in V.G_CODE}
    original={k:v["sha256"] for k,v in state["excluded_local_only"].items()}
    require(before["untouched_local"]==state["excluded_local_only"]
            and all(V.fingerprint(ROOT,k)==v for k,v in original.items()),"unrelated files")
    result=V.verify_version(V.Repository(ROOT),spec["historical_baseline_head"],spec,
                            xm["continuity_sha256"],frozen,{**original,**local},receipt)
    require(result["status"]==before["original_scope"]["status"]==xm["version_status"]=="PASS_VERIFIED_DESCENDANT"
            and result["verified_head"]==xm["git_head"]==before["baseline_head"]
            and all(sha(ROOT/k)==v for k,v in xm["output_sha256"].items()),"execution receipt")
    change=S.sealed_record(S.BASE/"remediation_01/authorised_configuration_change.json",S.CHANGE_SHA)
    require(spec["parent_approval_sha256"]==S.CHANGE_SHA and sha(ROOT/S.CONFIG_PATH)==change["approved_current_sha256"]
            and S.git("branch","--show-current")==change["verified_branch"],"configuration change binding")
    names=set(S.git("ls-files","-z","--",":(icase)Unified_Dataset/outputs/predictions/*private*").rstrip("\0").split("\0"))
    require(names==change["registered_private_files"].keys() and len(names)==11,"prediction tracking")
    for k,item in change["registered_private_files"].items():
        blob=subprocess.check_output(["git","--no-optional-locks","-C",str(ROOT),"show",":"+k])
        require(hashlib.sha256(blob).hexdigest()==item["index_blob_sha256"]
                and V.fingerprint(ROOT,k)==item["sha256"],"prediction byte integrity")
    for k,item in before["protected_assets"].items():
        require((ROOT/k).stat().st_size==item["size"] and V.fingerprint(ROOT,k)==item["sha256"],
                "protected asset changed: "+k)
    return dict(**result,development=local,registration_sha256=pin,protected=len(before["protected_assets"]),
                registered_predictions=len(names),configuration=change["change_id"],unauthorised_changes=0,
                receipt_sha256=xm["receipt_sha256"],git_authorised=False)


def preflight(path, file, pin, counts):
    gate("PREFLIGHT")
    result=workspace(file,pin)
    xm=V.sealed(EXEC/"manifest.json",EXECUTION_PIN)
    prior=S.BASE/("post_commit_"+result["verified_head"])
    previous=V.sealed(prior/"manifest.json",xm["post_commit_preflight_sha256"])
    meta,facts=S.inspect_inputs(S.PRED)
    change=S.sealed_record(S.BASE/"remediation_01/authorised_configuration_change.json",S.CHANGE_SHA)
    tracked={k:sha(ROOT/k) for k in change["registered_private_files"]}
    approved=S.protection_status(facts["differences"],tracked,facts["ignored_private_files"],change)
    S.verify_changed_release(meta)
    diagnostic=path/"inputs"
    diagnostic.mkdir()
    observed=S.inventory_inputs(S.PRED,diagnostic)
    keys=read(file.parent/"before.json")["same_diagnostics"]
    require(previous["status"]=="PASS" and len(set(keys))==8
            and all(sha(diagnostic/k)==sha(prior/k)==previous["output_sha256"][k] for k in keys),
            "post-commit diagnostics changed")
    archive=read(diagnostic/"historical_reuse_eligibility.json")
    matrix=observed["matrix"]
    require([observed[k] for k in ("panel_rows","validation_cases","validation_patients",
            "distinct_list_cases","distinct_list_patients","projection_rows","matched_pairs")]
            ==[26145,8715,5711,1600,1600,4800,600] and matrix["rows"]==1200 and matrix["unique_lists"]==200
            and archive["passed"]==400 and archive["failed"]==archive["formal_reuse"]==0
            and archive["status"]==observed["archive"]=="ELIGIBLE_PENDING_SYSTEM_ACCEPTANCE"
            and archive["formal_execution_allowed"] is False,"unexpected readiness counts")
    require(workspace(file,pin)==result,"workspace drift")
    write(path/"repository_workspace_verification.json",result)
    write(path/"statistical_design_verification.json",dict(planned=EXPECTED,shared_indices=True,
          immutable_strata=LAYERS,priority=PRIORITY,metrics=METRIC_REGISTRY,contrasts=REGISTRY,
          solver=S.SOLVER,configuration=RESOURCES,independent_validator=VALIDATOR,
          complete_pair_required=True,execution_permissions=DENIED))
    counts.update(formal_experiments=0,formal_historical_reuse=0,formal_estimates=0,formal_ci_endpoints=0,
                  historical_candidates=400)
    check=dict(status="PASS",readiness="READY_PENDING_FORMAL_SCHEDULING_OUTPUT",planned=EXPECTED,
               observed=counts,inputs=observed,prior_diagnostics=keys,verified_inputs=facts,
               authorised_configuration=approved,workspace=result,**DENIED)
    write(path/"formal_preflight.json",check)
    return dict(path=S.rel(S.PRED/"manifest.json"),sha256=sha(S.PRED/"manifest.json"),
                workspace=S.rel(file),workspace_sha256=pin,execution_manifest_sha256=EXECUTION_PIN),check


def hashes(path):
    return {f.relative_to(path).as_posix():sha(f) for f in sorted(path.rglob("*"))
            if f.is_file() and f!=path/"manifest.json"}


def environment():
    return dict(python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__,scipy=scipy.__version__,
                cpu=platform.processor(),logical_cpus=os.cpu_count(),
                peak_memory="NOT_MEASURED: no portable child-inclusive peak sampler")


def release(path,mode,start,counts,ref,result,failures):
    gate(mode)
    if ref:
        require(sha(ROOT/ref["path"])==ref["sha256"],"source changed during validation")
    digests=hashes(path)
    versions=environment()
    parents={ref["path"]:ref["sha256"]} if ref else {}
    if mode=="PREFLIGHT" and ref:
        parents.update({ref["workspace"]:ref["workspace_sha256"],S.rel(EXEC/"manifest.json"):EXECUTION_PIN})
    row_counts={k:sum(1 for _ in S.csvrows(path/k)) for k in digests if k.endswith(".csv")}
    checks=dict(independent=result.get("status"),complete=not failures,formal_statistics=False)
    write(path/"manifest.json",dict(schema_version=1,phase="29.3",run_id=path.name,execution_mode=mode,mode=mode,
          status="FAIL" if failures else "PASS",created_at=datetime.now(timezone.utc).isoformat(),
          git_head=S.git("rev-parse","HEAD"),repository_version_receipt=dict(path=S.rel(RECEIPT),
          sha256=sha(RECEIPT) if RECEIPT.is_file() else None),code_sha256={S.rel(f):sha(f) for f in CODE},
          input_manifest=ref,input_sha256=parents,parent_manifests=parents,output_sha256=digests,
          rows=row_counts,configuration=CONFIG,checks=checks,packages=versions,
          code_lf_sha256={S.rel(f):hashlib.sha256(f.read_bytes().replace(b"\r\n",b"\n")).hexdigest() for f in CODE},
          package_versions=versions,statistical_configuration=CONFIG,contrast_definitions=REGISTRY,
          metric_definitions=METRIC_REGISTRY,canonical_stratum_order=LAYERS,resampling_configuration=CONFIG,
          observed_counts=counts,execution_counters=BOUNDARIES,approval_ref="Peter Phase 29.3 development only",
          validation_results=result,failures=failures,seconds=time.perf_counter()-start,cli=sys.argv,**DENIED))


def main():
    parser=argparse.ArgumentParser(allow_abbrev=False)
    mode=parser.add_mutually_exclusive_group(required=True)
    for flag in ("run-synthetic","preflight-only","formal","execute"):
        mode.add_argument("--"+flag,action="store_true")
    parser.add_argument("--output",required=True,type=Path)
    parser.add_argument("--input",type=Path)
    parser.add_argument("--input-manifest-sha256")
    parser.add_argument("--workspace",type=Path)
    parser.add_argument("--workspace-sha256")
    args=parser.parse_args()
    run="SYNTHETIC" if args.run_synthetic else "PREFLIGHT" if args.preflight_only else "FORMAL_VALIDATION"
    gate(run)
    path=reserve(args.output)
    start=time.perf_counter()
    counts={}
    try:
        registry(path)
        if args.run_synthetic:
            require(not args.workspace and not args.workspace_sha256,"synthetic mode arguments")
            source=args.input.absolute() if args.input else None
            ref,check=synthetic(path,source,args.input_manifest_sha256,counts)
        else:
            require(not args.input and not args.input_manifest_sha256 and args.workspace and args.workspace_sha256,
                    "preflight scope and registration")
            ref,check=preflight(path,args.workspace.absolute(),args.workspace_sha256,counts)
        release(path,run,start,counts,ref,check,[])
    except Exception as error:
        release(path,run,start,counts,{}, {},[str(error)])
        raise
    print(run, "PASS", counts)


if __name__=="__main__":
    main()
