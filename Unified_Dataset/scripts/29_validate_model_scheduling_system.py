"""29.4 joint acceptance. Local evidence only, no general experiment runner."""
import argparse
import csv
import hashlib
import importlib
import json
import math
import os
import platform
import subprocess
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

E=importlib.import_module("29_evaluate_model_scheduling")
S=E.S
V=E.V
A=importlib.import_module(S.API)
D=importlib.import_module(E.VALIDATOR)
ROOT=S.ROOT
SELF=Path(__file__).resolve()
BASE=S.H/"phase29_system"
REPORTS=ROOT/"Unified_Dataset/reports/phase29_system"
CLOSURE=REPORTS/"Phase_29_3_closure_record.md"
SYNC=BASE/"github_sync_01"
AUDIT=BASE/"final_audit_01"
PREVIOUS=E.BASE/"final_audit_01"
OLD_CHECK=E.BASE/"preflight_02"
CURRENT=SYNC/"repository_version_receipt.json"
PREVIOUS_PIN="1f6aa5e53b65bc0dc1ba9819b4ce42242bc0a3a973ef6e4465cfd0a656feb347"
INVENTORY_PIN="d48259102fc2eb69d16d4895a343cc78014a4e344000d269e937dab1642bf29d"
APPROVAL_PIN="59f9be554fdf1df5af036a4aca790aebeacccae7c8eac7ffe42dd2a91569cdf5"
LOCKS=dict(formal_validation_authorised=False,real_model_fitting_authorised=False,**E.DENIED)
check,sha,read,write,table,rel=S.require,S.sha,S.read,S.write,S.table,S.rel
PACKAGES=E.environment()
MARK="SMOKE_SYSTEM_VALIDATION_ONLY"


def now():
    return datetime.now(timezone.utc).isoformat()


def output(path):
    path=path.absolute()
    check(path.parent==BASE and path==path.resolve() and not path.name.startswith(".")
          and not path.exists() and not S.git("ls-files","--",rel(path))
          and all("/outputs/**" in S.git("check-ignore","-v",rel(path/f))
                  for f in ("manifest.json","case_results_PRIVATE.csv","bootstrap_estimates.npy")),
          "new protected directory required")
    path.mkdir(exist_ok=False)
    return path


def version_gate(development,pin,precommit=False):
    """Keep prior receipts immutable. Register only the new local module and closure."""
    dev=V.sealed(development,pin)
    before=V.sealed(AUDIT/"protected_before.json",INVENTORY_PIN)
    old=V.sealed(PREVIOUS/"manifest.json",PREVIOUS_PIN)
    approval=V.sealed(SYNC/"peter_commit_approval.json",APPROVAL_PIN)
    parent=V.sealed(E.EXEC/"manifest.json",E.EXECUTION_PIN)
    prior=V.sealed(E.RECEIPT,parent["receipt_sha256"])
    repo=V.Repository(ROOT)
    state=V.sealed(E.WORK/"repository_state.json",V.STATE_SHA)
    registration=V.sealed(E.WORK/"repository_version_continuity.json",parent["continuity_sha256"])
    change=S.sealed_record(S.BASE/"remediation_01/authorised_configuration_change.json",S.CHANGE_SHA)
    check(S.git("branch","--show-current")==change["verified_branch"]=="main"
          and registration["parent_approval_sha256"]==S.CHANGE_SHA
          and sha(ROOT/S.CONFIG_PATH)==change["approved_current_sha256"]
          and prior["verified_head"]==old["git_head"]==approval["base"]==parent["git_head"]
          and before["approved_head"]==old["git_head"] and approval["approval_status"]=="APPROVED"
          and sha(SYNC/"github_submission_inventory.csv")==approval["inventory_sha256"],"parent chain")
    for src,expected in before["asset_sha256"].items():
        check(V.fingerprint(ROOT,src)==expected,"protected asset changed: "+src)
    approved={x["path"]:x["sha256"] for x in approval["scope"]}
    check(len(approved)==len(approval["scope"])==8 and approved=={
          name:old["output_sha256"][name] for name in E.DEVELOPMENT},"reviewed paths")
    local=dev["local"]
    check(dev["scope"]=="29.4 local only" and dev["approval_sha256"]==APPROVAL_PIN
          and local.keys()=={rel(CLOSURE),rel(SELF)} and dev["precommit"] is precommit
          and all(V.fingerprint(ROOT,k)==val for k,val in local.items()),"development inventory")
    excluded={k:t["sha256"] for k,t in state["excluded_local_only"].items()}
    check(all(V.fingerprint(ROOT,k)==val for k,val in excluded.items()),"unrelated local bytes")
    frozen={k:x["sha256"] for k,x in state["snapshot"].items() if k not in V.G_CODE}
    if precommit:
        local={**local,**approved}
        receipt=prior
        check(dev["receipt_sha256"]==parent["receipt_sha256"],"precommit receipt")
    else:
        receipt=V.sealed(CURRENT,dev["receipt_sha256"])
        check(receipt["approval_ref_sha256"]==APPROVAL_PIN and receipt["previous_receipt_sha256"]==parent["receipt_sha256"]
              and repo.text("show","-s","--format=%P","HEAD")==prior["verified_head"]
              and repo.text("show","-s","--format=%B","HEAD")==approval["commit_message"],"submission chain")
        reviewed=receipt["reviewed_range"]["commits"]
        head=receipt["verified_head"]
        check({k:v for k,v in reviewed.items() if k!=head}==prior["reviewed_range"]["commits"]
              and set(reviewed[head])=={prior["verified_head"]},"ancestor edges")
        edge=reviewed[head][prior["verified_head"]]
        check(len(edge)==8 and {i["path"]:i["after_sha256"] for i in edge}==approved
              and all(i["change"]=="A" and i["mode"]=="100644" for i in edge),"eight approved additions")
    result=V.verify_version(repo,registration["historical_baseline_head"],registration,
                            parent["continuity_sha256"],frozen,{**excluded,**local},receipt)
    check(result["status"]=="PASS_VERIFIED_DESCENDANT" and dev["head"]==result["verified_head"],"version gate")
    names=set(repo.text("ls-files","-z","--",":(icase)Unified_Dataset/outputs/predictions/*private*").rstrip("\0").split("\0"))
    registered=change["registered_private_files"]
    check(len(names)==11 and names==registered.keys() and all(
          sha(ROOT/k)==registered[k]["sha256"] and V.digest(repo.git("show",":"+k))==registered[k]["index_blob_sha256"]
          for k in names),"registered predictions")
    return dict(**result,authorised_local=local,receipt_sha256=dev["receipt_sha256"],
                previous_receipt_sha256=parent["receipt_sha256"],registered_private=11,
                protected=len(before["asset_sha256"]),unauthorised_changes=0,development_sha256=pin)


def read_only(dest,args):
    version=version_gate(args.development,args.development_sha256,args.precommit)
    if args.component=="version":
        return version
    check(not args.precommit,"post-commit only")
    E.check_config(E.CONFIG)
    meta,facts=S.inspect_inputs(S.PRED)
    change=S.sealed_record(S.BASE/"remediation_01/authorised_configuration_change.json",S.CHANGE_SHA)
    scope=S.protection_status(facts["differences"],{k:sha(ROOT/k) for k in change["registered_private_files"]},
                              facts["ignored_private_files"],change)
    check(scope=="PASS_AUTHORISED_CHANGE" and S.verify_changed_release(meta)["status"]=="PASS","release")
    data=S.inventory_inputs(S.PRED,dest)
    prior=read(OLD_CHECK/"formal_preflight.json")
    check(data==prior["inputs"] and data["archive"]=="ELIGIBLE_PENDING_SYSTEM_ACCEPTANCE"
          and len(prior["prior_diagnostics"])==8 and all(
          sha(dest/k)==sha(OLD_CHECK/"inputs"/k) for k in prior["prior_diagnostics"]),"input or diagnosis drift")
    history=read(dest/"historical_reuse_eligibility.json")
    check(history["passed"]==400 and history["failed"]==history["formal_reuse"]==0
          and history["formal_execution_allowed"] is False,"history")
    if args.component=="statistics":
        E.registry(dest)
        check(all(sha(dest/name)==sha(OLD_CHECK/name) for name in ("contrast_registry.csv",
              "metric_registry.csv","statistical_configuration.json","statistical_schema.json"))
              and prior["planned"]==E.EXPECTED and E.EXPECTED["estimates"]==240,"statistical design")
    check(version_gate(args.development,args.development_sha256)==version,"drift during preflight")
    return dict(version=version,source_status=scope,inputs=data,planned=E.EXPECTED,observed=prior["observed"],
                readiness=prior["readiness"],prior_diagnostics=prior["prior_diagnostics"],**LOCKS)


def entry():
    parser=argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--preflight-only",action="store_true",required=True)
    parser.add_argument("--component",choices=["version","scheduling","statistics"],required=True)
    parser.add_argument("--development",type=Path,required=True)
    parser.add_argument("--development-sha256",required=True)
    parser.add_argument("--precommit",action="store_true")
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    dest=output(args.output)
    t=time.perf_counter()
    try:
        result=read_only(dest,args)
        write(dest/"preflight.json",dict(status="PASS",checks=result,**LOCKS))
    except Exception as e:
        write(dest/"failure.json",dict(status="FAIL",error=str(e),seconds=time.perf_counter()-t))
        raise
    write(dest/"manifest.json",dict(status="PASS",mode="PREFLIGHT",component=args.component,phase="29.4",
          git_head=S.git("rev-parse","HEAD"),time=now(),cli=sys.argv,source_sha256=sha(SELF),
          workspace_sha256=args.development_sha256,output_sha256=E.hashes(dest),
          approved_preflight_adapter_only=True,seconds=time.perf_counter()-t,**LOCKS))
    print(args.component,"PASS")


EXTENSION_PIN="6becfab96ef8b24a683e8cff25784e245b654852584a9380090a56de3bfc9e97"

# The legacy CLI modes and validators retain their exact scopes. This module
# owns all real-input selection, release checks and smoke-specific orchestration.
import copy
import itertools
import warnings

ARCHIVE=S.H/"sensitivity/experiment"
MATRIX=S.DESIGN/"Phase_29_experiment_matrix.csv"
RUNS=("smoke_execution_01","smoke_statistics_01","independent_validation_01")
SYSTEM="29.4"
LABEL="SYNTHETIC_SYSTEM_ONLY"
SELECT="smoke_case_list_selection.csv"
MATRIX_FILE="smoke_experiment_matrix.csv"
PROJECT="smoke_prediction_projection.csv"
HISTORY="historical_reuse_gate.json"
OPERATIONS=["32 new P0/P2 schedules and replays","16 P1 archive mappings","paired smoke statistics","independent verification"]
RULE="first two raw string list_id in each original stratum"
LIMITS=dict(lists=8,subjects=64,projection=192,records=48,max_new_solves=32,max_new_replays=32,
            archive=16,statistics=240,estimates=2400000)
PROTOCOL=dict(**E.RESOURCES,solver=S.SOLVER,tolerances=S.TOL,statistics=E.CONFIG,plan_reuse=False)
MODELS=S.MODELS
POLICIES=S.POLICIES


def payload_hash(value):
    return V.digest(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode())


def file_bindings():
    paths=[SELF,*E.CODE,Path(S.__file__),Path(A.__file__),Path(V.__file__),
           Path(S.opt.__file__),Path(S.buffers.__file__),Path(S.replay.__file__),
           Path(E.T.__file__),Path(E.T.evaluation.__file__),Path(S.archive.__file__)]
    return {rel(p):sha(p) for p in paths}


def inputs():
    paths=[S.MASTER,S.ORIGINAL,MATRIX,S.PRED/"manifest.json",S.PRED/S.PANEL,S.PRED/S.PROJECTION,
           ARCHIVE/"manifest.json",S.H/"extended_sensitivity/manifest.json",
           *[folder/k for folder in S.LISTS for k in ("manifest.json","case_lists_PRIVATE.csv","case_list_summary.csv")]]
    return {rel(f):sha(f) for f in paths}


def seal(dest,mode,kind,t,counts,parents,extra=None):
    E.check_config(E.CONFIG)
    check(mode in ("SYNTHETIC","SMOKE","PREFLIGHT"),"mode")
    mark=MARK if mode=="SMOKE" else (LABEL if mode=="SYNTHETIC" else "READ_ONLY")
    outputs=E.hashes(dest)
    write(dest/"manifest.json",dict(schema_version=1,phase=SYSTEM,run_id=dest.name,status="PASS",
          mode=mode,execution_mode=mode,usage=mark,kind=kind,created_at=now(),git_head=S.git("rev-parse","HEAD"),
          cli=sys.argv,code_sha256=file_bindings(),packages=PACKAGES,configuration=PROTOCOL,
          parent_manifests=parents,input_sha256=parents,output_sha256=outputs,
          rows={k:sum(1 for _ in S.csvrows(dest/k)) for k in outputs if k.endswith(".csv")},
          checks=extra or {},observed_counts=counts,failures=[],seconds=time.perf_counter()-t,**LOCKS))
    return sha(dest/"manifest.json")


def verify_seal(dest,pin,mode,kind):
    m=V.sealed(dest/"manifest.json",pin)
    check(m["mode"]==m["execution_mode"]==mode and m["kind"]==kind and m["status"]=="PASS"
          and not m["failures"] and m["code_sha256"]==file_bindings() and m["configuration"]==PROTOCOL
          and m["run_id"]==dest.name and m["git_head"]==S.git("rev-parse","HEAD")
          and all(m[k] is False for k in LOCKS) and m["output_sha256"]==E.hashes(dest)
          and all(sha(ROOT/p)==v for p,v in m["input_sha256"].items()),"sealed run changed")
    return m


def current_protection(args):
    version=version_gate(args.development,args.development_sha256)
    extension=V.sealed(AUDIT/"protection_extension.json",EXTENSION_PIN)
    check(all(V.fingerprint(ROOT,k)==value for k,value in extension["asset_sha256"].items()),"execution evidence")
    remote=read(SYNC/"remote_final_verification.json")
    check(remote["status"]=="PASS" and remote["git_head"]==version["verified_head"]
          and len(remote["additions"])==8 and remote["original"]+8==remote["blobs"],"GitHub evidence")
    for name in ("scheduling","statistics"):
        m=read(BASE/("preflight_"+name+"_01")/"manifest.json")
        check(m["status"]=="PASS" and m["git_head"]==version["verified_head"] and
              all(m[k] is False for k in LOCKS),"missing post commit preflight")
    return version


def listkey(z):
    return tuple(z[k] for k in S.L)


def key(z):
    check(str(z["risk_lambda"])=="0.4","mixed lambda")
    return (z["model"],*listkey(z),z["policy"])


def selected(lists,per_layer):
    check(Counter(l[:2] for l in lists)==dict.fromkeys(E.LAYERS,per_layer),"original strata")
    return [l for layer in E.LAYERS for l in sorted(k for k in lists if k[:2]==layer)[:2]]


def verify_size(keys,matrix):
    check(len(keys)==len(set(keys))==8 and Counter(k[:2] for k in keys)==dict.fromkeys(E.LAYERS,2),"selection")
    wanted={(m,*l,p) for l,m,p in itertools.product(keys,MODELS,POLICIES)}
    check(len(matrix)==48 and {key(z) for z in matrix}==wanted and
          len({z["experiment_id"] for z in matrix})==48,"experiment keys")
    for z in matrix:
        check(z["expected_execution_source"]==("archived_baseline" if z["model"]=="P1" else "milp_solve")
              and z["execution_status"]=="PLANNED" and int(z["n_cases"])==8
              and all((float(z[k]) if not isinstance(v,str) else z[k])==v for k,v in S.SETTINGS.items()),
              "experiment settings")
    return wanted


def fixtures():
    """Two wholly artificial lists per stratum, with repeated list IDs across cohorts."""
    lists,mapped,legacy,subjects,matrix={},{},{},{},[]
    for name in A.FIXTURES:
        source,model_rows,original,actual=A.fixture(name)
        for i in range(2):
            l=(*listkey(source[0])[:2],source[0]["list_id"]+"-"+str(i))
            lists[l]=[]
            for row in source:
                old=row["LOG_ID"]
                cid=old+"-"+str(i)
                ref=dict(row,LOG_ID=cid,list_id=l[-1])
                lists[l].append(ref)
                legacy[cid]=original[old]
                subjects[cid]=("synthetic-"+cid,actual[old]+i*9,"synthetic")
                for m in MODELS:
                    mapped[m,cid]=dict(model_rows[m,old],**ref)
            for m,p in E.CELLS:
                matrix.append(dict(zip(S.L,l),model=m,policy=p,n_cases=8,risk_lambda=.4,
                    experiment_id=str(len(matrix)),execution_status="PLANNED",**S.SETTINGS,
                    expected_execution_source="archived_baseline" if m=="P1" else "milp_solve"))
    return lists,mapped,legacy,subjects,matrix


def prepare_context(synthetic):
    if synthetic:
        lists,mapped,legacy,subjects,matrix=fixtures()
        summary={l:dict(load_ratio=S.calculate_model_load_ratio([x["reference_p50"] for x in group]))
                 for l,group in lists.items()}
        full=mapped
        frozen={cid:data[:2] for cid,data in subjects.items()}
    else:
        subjects=S.validation_source()
        data,*_=S.archive.load_archive(S.H/"sensitivity",S.MASTER,S.ORIGINAL,S.LISTS)
        references,lists,legacy,frozen,summary=S.load_frozen_case_lists(data,subjects)
        full,mapped=S.load_prediction_integration(S.PRED,references,subjects,frozen)
        matrix=S.load_experiment_matrix(lists)
    keys=selected(lists,2 if synthetic else 50)
    subset={l:lists[l] for l in keys}
    batch=[x for x in matrix if listkey(x) in subset]
    budgets,detail,pairs=S.describe_inputs(subset,mapped,legacy,summary)
    projection=[mapped[m,z["LOG_ID"]] for l in keys for z in subset[l] for m in MODELS]
    ctx=dict(synthetic=synthetic,keys=keys,lists=subset,matrix=batch,projection=projection,full=full,
        legacy=legacy,subjects=subjects,frozen=frozen,budgets=budgets,pairs=pairs,
        history={} if synthetic else A.grouped_archive(ARCHIVE))
    inspect_panel(ctx)
    return ctx


def inspect_panel(ctx):
    keys=ctx["keys"]
    expected=verify_size(keys,ctx["matrix"])
    check(set(keys)==set(ctx["lists"]) and len(ctx["budgets"])==len(ctx["pairs"])==24,"list scope")
    mapped=S.index(ctx["projection"],("MODEL","LOG_ID"),"duplicate model key")
    subjects=ctx["subjects"]
    patients=set()
    ids=set()
    for l in keys:
        group=ctx["lists"][l]
        check([int(x["case_order"]) for x in group]==list(range(1,9)),"case order")
        for ref in group:
            cid=ref["LOG_ID"]
            patient,y,split=subjects[cid]
            check(split==("synthetic" if ctx["synthetic"] else "validation")
                  and listkey(ref)==l and ctx["frozen"][cid]==(patient,y)
                  and patient not in patients and cid not in ids and 0<y<math.inf,"patient/partition")
            ids.add(cid)
            patients.add(patient)
            for m in MODELS:
                x=mapped[m,cid]
                check(x["PREDICTION_SOURCE"]==S.SOURCES[m] and
                      all(x[k]==v for k,v in ctx["full"][m,cid].items())
                      and all(x[k]==v for k,v in ref.items()),"projection linkage")
                S.quantiles(x)
    check(len(ids)==len(patients)==64 and len(mapped)==192,"projection scope")
    for b in ctx["budgets"]:
        m,l=b["model"],listkey(b)
        pair=ctx["pairs"][m,l]
        for p in POLICIES:
            cells=pair[p]
            check(len(cells)==8 and [x["case_id"] for x in cells]==[x["LOG_ID"] for x in ctx["lists"][l]],"order")
            for x in cells:
                cid=x["case_id"]
                q=ctx["legacy"][cid] if m=="P1" else S.quantiles(mapped[m,cid])
                check((x["p50"],x["p90"])==q,"budget vector")
            for k in ("p50","buffer","planned_duration"):
                check(E.close(math.fsum(x[k] for x in cells),b["total_"+k]),"unmatched budget")
            check(E.close(b["total_planned_workload"],b["total_planned_duration"]+100)
                  and E.close(b["total_buffer"],.4*b["total_width"]),"workload")
    return expected


def select_rows(ctx):
    digests=dict.fromkeys(S.phase.COHORTS,"artificial") if ctx["synthetic"] else {
        c:sha(d/"manifest.json") for c,d in zip(S.phase.COHORTS,S.LISTS)}
    return [dict(zip(S.L,l),canonical_rank=i%2+1,selection_reason=RULE,source_manifest_sha256=digests[l[0]])
            for i,l in enumerate(ctx["keys"])]


def verify_history(rows,keys):
    check(len(rows)==400 and len({(*listkey(x),x["policy"]) for x in rows})==400,"candidate population")
    for z in rows:
        check(z["status"]=="PASS" and str(z["exact_input"])==str(z["phase25_mapping"])=="True"
              and z["ordered_input_sha256"]==z["archived_input_sha256"] and int(z["n_cases"])==8
              and int(z["n_rooms"])==3 and 0<=float(z["mip_gap"])<=S.SOLVER["max_gap"]
              and 0<=float(z["objective_error"])<=S.TOL["arithmetic_atol"],"historical evidence")
    allowed=[(*listkey(z),z["policy"]) for z in rows if listkey(z) in keys]
    check(len(allowed)==16 and set(allowed)=={(*l,p) for l in keys for p in POLICIES},"archive selection")
    return sorted(allowed)


def counts():
    return dict(solver_attempts=0,solver_successes=0,solver_failures=0,replays=0,verification_replays=0,
                archive_mappings=0,identical_plan_reuse=0,completed=0,bootstrap_runs=0,
                bootstrap_estimates=0,independent_estimates=0,statistical_estimates=0)


def marker(ctx):
    return LABEL if ctx["synthetic"] else MARK


def cell_info(ctx,z):
    m,l,p=z["model"],listkey(z),z["policy"]
    b=next(x for x in ctx["budgets"] if listkey(x)==l and x["model"]==m)
    return b,ctx["pairs"][m,l][p],ctx["lists"][l]


def source_meta(ctx,z):
    historical=z["model"]=="P1"
    source="archived_baseline" if historical else "milp_solve"
    l=listkey(z)
    source_id="/".join(key(z))
    return dict(zip(S.L,l),model=z["model"],risk_lambda=.4,policy=z["policy"],schedule_source=source,
        execution_provenance=source,usage=marker(ctx),source_run_key=source_id if historical else "",
        prediction_source=S.SOURCES[z["model"]] if not ctx["synthetic"] else "artificial",
        prediction_manifest=S.PINS["manifest.json"] if not ctx["synthetic"] else "synthetic",
        frozen_source=ctx["frozen_hash"][l[0]],source_run_id=ctx["run_id"] if not historical else
        ("artificial_archive" if ctx["synthetic"] else "phase24_baseline"),
        source_manifest_sha256=ctx["origin"] if not historical else ctx["archive_hash"])


def journal(dest,event,**data):
    with (dest/"execution_log.jsonl").open("a",encoding="utf-8") as f:
        f.write(json.dumps(dict(time=now(),event=event,**data),ensure_ascii=False,allow_nan=False)+"\n")
        f.flush()
        os.fsync(f.fileno())


def fresh(ctx,z,dest,c):
    """Call the frozen 17/18 interfaces, retain all solver warnings and attempts."""
    m=z["model"]
    check(ctx["synthetic"] or (ctx.get("ticket") is _TICKET and ctx["gate"]==MARK and m in ("P0","P2")
          and dest==BASE/RUNS[0] and c["solver_attempts"]<32 and key(z) in ctx["allowed"]),"new solve scope")
    check((ctx["synthetic"] and all(ctx["subjects"][x["LOG_ID"]][2]=="synthetic" for x in ctx["lists"][listkey(z)]))
          or (not ctx["synthetic"] and ctx.get("ticket") is _TICKET),"patient release")
    b,records,group=cell_info(ctx,z)
    cases=[S.opt.Case(x["case_id"],x["planned_duration"]) for x in records]
    actual={x["case_id"]:ctx["subjects"][x["case_id"]][1] for x in records}
    diag=dict(source_meta(ctx,z),run_status="success",solver_status_code=0,milp_called=True,replay_called=True,
              archived_solver_status="",archived_mip_gap="",archived_dual_bound="",archived_solve_seconds="",
              failure_stage="",failure_reason="",replay_status="success")
    start=time.perf_counter()
    journal(dest,"solver_start",key=key(z))
    c["solver_attempts"]+=1
    try:
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter("always")
            plan=S.opt.optimize_schedule(cases,n_rooms=3,capacity=480.,turnover=20.,balance_weight=.1,
                                         time_limit=S.SOLVER["time_limit"])
        S.valid_solver(plan)
        diag.update(solver_status=plan["status"],solve_seconds=time.perf_counter()-start,mip_gap=plan["mip_gap"],
                    dual_bound=plan["dual_bound"],warnings=" | ".join(str(w.message) for w in seen))
    except Exception as exc:
        c["solver_failures"]+=1
        journal(dest,"solver_failure",error=type(exc).__name__,status=str(getattr(exc,"status_code","")),
                gap=str(getattr(exc,"mip_gap","")),bound=str(getattr(exc,"dual_bound","")),
                warning=[str(x.message) for x in seen])
        raise
    c["solver_successes"]+=1
    journal(dest,"solver_success_replay_start",diagnostic=diag)
    c["replays"]+=1
    replay=S.replay.replay_schedule(plan,actual,capacity=480.,turnover=20.)
    main,details,rooms=S.assemble_schedule_results(diag,b,records,group,plan,replay)
    main.update(split="synthetic" if ctx["synthetic"] else "validation",experiment_id=z["experiment_id"])
    return main,details,rooms,diag


CASE_FIELDS=("case_id","room_id","sequence","planned_start","planned_duration","planned_end","actual_start",
             "actual_duration","actual_end","start_delay","p50","p90","buffer")
ROOM_FIELDS=("room_id","n_cases","planned_finish","actual_finish","actual_overtime","actual_unused_capacity",
             "planned_overtime","planned_unused_capacity")
SUMMARY_FIELDS=("planned_overtime","planned_unused_capacity","planned_makespan","planned_load_gap","objective",
                "mean_planned_start","mean_start_delay",*S.Y,"total_actual_unused_capacity")


def reuse(ctx,z):
    k=(*listkey(z),z["policy"])
    check(z["model"]=="P1" and k in ctx["reuse_keys"] and ctx["gate"]==marker(ctx)
          and (ctx["synthetic"] or ctx.get("ticket") is _TICKET),"historical gate")
    if ctx["synthetic"]:
        old,cases,rooms,cert=ctx["history"][k]
    else:
        (old,),cases,rooms,(cert,)=[d[k] for d in ctx["history"]]
        check(old["split"]=="validation" and old["schedule_source"]=="milp" and old["model"]=="P1"
              and old["configuration"]=="baseline" and float(old["risk_lambda"])==.4
              and float(old["turnover"])==20 and float(old["balance_weight"])==.1,"archive settings")
    check(cert["solver_status"]=="optimal" and int(cert["solver_status_code"])==0 and
          0<=float(cert["mip_gap"])<=S.SOLVER["max_gap"] and cert["run_status"]=="success","archive status")
    b,records,group=cell_info(ctx,z)
    diag=dict(source_meta(ctx,z),run_status="success",solver_status="not_run",solver_status_code="",
              solve_seconds="",mip_gap="",dual_bound="",archived_solver_status=cert["solver_status"],
              archived_mip_gap=cert["mip_gap"],archived_dual_bound=cert["dual_bound"],
              archived_solve_seconds=cert["solve_seconds"],milp_called=False,replay_called=False,warnings="",
              failure_stage="",failure_reason="",replay_status="success")
    main=dict(diag,**b,**S.SETTINGS,configuration="baseline",n_cases=8,pair_complete=True,
              split="synthetic" if ctx["synthetic"] else "validation",experiment_id=z["experiment_id"],
              **{f:old[f] for f in SUMMARY_FIELDS})
    ref={x["LOG_ID"]:x for x in group}
    order={x["case_id"]:x for x in records}
    header={k:diag[k] for k in S.K}
    out=[]
    for x in cases:
        cid=x["case_id"]
        for field in ("p50","p90","buffer","planned_duration"):
            A.exact(x[field],order[cid][field])
        out.append(dict(header,**{f:x[f] for f in CASE_FIELDS},case_order=ref[cid]["case_order"],
                        reference_p50=ref[cid]["reference_p50"],reference_p90=ref[cid]["reference_p90"]))
    return main,out,[dict(header,**{f:x[f] for f in ROOM_FIELDS}) for x in rooms],diag


def as_text(z):
    return {k:str(v) for k,v in z.items()}


def validate_cell(ctx,z,data):
    """Room recurrences, ledger, and independent objective. No solver or replay calls."""
    main,cases,rooms,diag=data
    check(len(cases)==8 and len(rooms)==3 and all(key(x)==key(z) for x in [main,diag,*cases,*rooms]),
          "detail scope")
    check(all(str(main[k])==str(v) for k,v in diag.items())
          and all(str(diag[k])==str(v) for k,v in source_meta(ctx,z).items())
          and all(str(main[k])==str(v) for k,v in E.RESOURCES.items())
          and main["split"]==("synthetic" if ctx["synthetic"] else "validation")
          and main["experiment_id"]==z["experiment_id"] and int(main["n_cases"])==8
          and str(main["pair_complete"])=="True","metadata alignment")
    reference=None
    if z["model"]=="P1":
        expected=reuse(ctx,z)
        for x,y in zip(data,expected):
            check(([as_text(v) for v in x] if isinstance(x,list) else as_text(x))==
                  ([as_text(v) for v in y] if isinstance(y,list) else as_text(y)),"historical mapping changed")
        reference={main["source_run_key"]:main}
        bound=float(diag["archived_dual_bound"])
    else:
        bound=float(diag["dual_bound"])
    E.source_check(main,"contract",reference)
    _,_,group=cell_info(ctx,z)
    order={x["LOG_ID"]:x for x in group}
    check({x["case_id"] for x in cases}==set(order) and {int(x["room_id"]) for x in rooms}=={1,2,3}
          and {int(x["room_id"]) for x in cases}=={1,2,3},"unique assignment and used rooms")
    quantiles={cid:ctx["legacy"][cid] if z["model"]=="P1" else S.quantiles(ctx["full"][z["model"],cid])
               for cid in order}
    total=math.fsum(.4*(hi-lo) for lo,hi in quantiles.values())
    plans,actuals,planned_starts,starts,delays=[],[],[],[],[]
    error=defaultdict(float)
    def compare(row,category,**values):
        for field,value in values.items():
            err=A.minutes(row[field],value)
            error[category]=max(error[category],err)
    for room in rooms:
        seq=sorted([x for x in cases if int(x["room_id"])==int(room["room_id"])],key=lambda x:int(x["sequence"]))
        check(int(room["n_cases"])==len(seq)>0,"room count")
        prior=0
        end=finished=0.
        for i,x in enumerate(seq,1):
            cid=x["case_id"]
            original=order[cid]
            position=int(original["case_order"])
            check(int(x["sequence"])==i and int(x["case_order"])==position>prior,"sequence")
            prior=position
            lo,hi=quantiles[cid]
            buffer=total/8 if z["policy"]=="fixed" else .4*(hi-lo)
            for k,v in dict(p50=lo,p90=hi,buffer=buffer,planned_duration=lo+buffer,
                            reference_p50=float(original["reference_p50"]),
                            reference_p90=float(original["reference_p90"])).items():
                A.exact(x[k],v)
            y=ctx["subjects"][cid][1]
            A.exact(x["actual_duration"],y)
            tau=0 if i==1 else 20
            start=end+tau
            realised=max(start,finished+tau)
            end=start+(lo+buffer)
            finished=realised+y
            check(float(x["actual_start"])>=float(x["planned_start"]) and float(x["start_delay"])>=0,
                  "no early start")
            compare(x,"schedule",planned_start=start,planned_end=end)
            compare(x,"replay",actual_start=realised,actual_end=finished,start_delay=realised-start)
            planned_starts.append(start)
            delays.append(realised-start)
            starts.append(realised)
        compare(room,"schedule",planned_finish=end,planned_overtime=max(end-480,0),
                planned_unused_capacity=max(480-end,0))
        compare(room,"replay",actual_finish=finished,actual_overtime=max(finished-480,0),
                actual_unused_capacity=max(480-finished,0))
        plans.append(end)
        actuals.append(finished)
    p50=math.fsum(a for a,b in quantiles.values())
    width=math.fsum(b-a for a,b in quantiles.values())
    ratio=(p50+100)/1440
    compare(main,"budget",total_p50=p50,total_buffer=total,total_planned_duration=p50+total,
            total_planned_workload=p50+total+100,total_width=width,mean_width=width/8,model_load_ratio=ratio,
            planned_load_ratio=(p50+total+100)/1440,
            reference_load_ratio=(math.fsum(float(x["reference_p50"]) for x in group)+100)/1440)
    check(main["model_adjusted_scenario"]==S.classify_model_scenario(float(main["model_load_ratio"]))
          and main["scenario_migration"]==S.migration(z["reference_scenario"],main["model_adjusted_scenario"]),
          "migration")
    overtime=sum(max(t-480,0) for t in plans)
    unused=sum(max(480-t,0) for t in plans)
    span=max(plans)
    imbalance=span-min(plans)
    objective=overtime+.25*unused+.5*span+.1*imbalance
    compare(main,"schedule",planned_overtime=overtime,planned_unused_capacity=unused,
            planned_makespan=span,planned_load_gap=imbalance,mean_planned_start=math.fsum(planned_starts)/8)
    compare(main,"objective",objective=objective)
    error["dual"]=abs(bound-objective)
    check(error["dual"]<=S.TOL["objective_atol"]+S.TOL["objective_rtol"]*abs(objective),"dual bound")
    compare(main,"replay",total_actual_overtime=sum(max(t-480,0) for t in actuals),
            total_actual_unused_capacity=sum(max(480-t,0) for t in actuals),total_start_delay=math.fsum(delays),
            mean_start_delay=math.fsum(delays)/8,mean_actual_start=math.fsum(starts)/8,
            actual_makespan=max(actuals))
    return dict(error)


def process_cells(ctx,dest,c):
    inspect_panel(ctx)
    tables={k:[] for k in S.FILES}
    if ctx["synthetic"]:
        for z in ctx["matrix"]:
            if z["model"]=="P1":
                ctx["history"][(*listkey(z),z["policy"])]=fresh(ctx,z,dest,c)
    for z in ctx["matrix"]:
        if z["model"]=="P1":
            data=reuse(ctx,z)
            c["archive_mappings"]+=1
        else:
            data=fresh(ctx,z,dest,c)
        main,cases,rooms,diag=data
        journal(dest,"cell",key=key(z),record=data)
        validate_cell(ctx,z,data)
        tables[S.FILES[0]].append(main)
        tables[S.FILES[1]].extend(cases)
        tables[S.FILES[2]].extend(rooms)
        tables[S.FILES[3]].append(diag)
        c["completed"]+=1
    for filename,data in tables.items():
        table(dest/filename,data)
    table(dest/"model_budget_pairs.csv",ctx["budgets"])
    table(dest/"scenario_migration.csv",S.migration_summary(ctx["budgets"]))


def validate_schedules(ctx,dest,c):
    expected=inspect_panel(ctx)
    rows,case,room,diagnostics=[D.records(dest/file) for file in S.FILES]
    check(list(map(len,[rows,case,room,diagnostics]))==[48,384,144,48],"schedule counts")
    def keyed(data):
        ix={key(x):x for x in data}
        check(len(ix)==len(data) and ix.keys()==expected,"incomplete panel")
        return ix
    bykey=keyed(rows)
    cert=keyed(diagnostics)
    errors=[]
    for z in ctx["matrix"]:
        k=key(z)
        err=validate_cell(ctx,z,(bykey[k],[x for x in case if key(x)==k],
                                 [x for x in room if key(x)==k],cert[k]))
        errors.append(err)
    for m,l in itertools.product(MODELS,ctx["keys"]):
        a,b=(bykey[(m,*l,p)] for p in POLICIES)
        for field in ("total_p50","total_buffer","total_width","total_planned_duration","total_planned_workload"):
            check(E.close(float(a[field]),float(b[field])),"policy match")
    check(D.records(dest/"model_budget_pairs.csv")==[as_text(y) for y in ctx["budgets"]]
          and D.records(dest/"scenario_migration.csv")==[as_text(y) for y in S.migration_summary(ctx["budgets"])],
          "workload diagnostics")
    n=48 if ctx["synthetic"] else 32
    check(c["completed"]==48 and c["archive_mappings"]==16 and
          c["solver_attempts"]==c["solver_successes"]==c["replays"]==n and c["solver_failures"]==0,
          "attempt accounting")
    return dict(maxima={k:max(x[k] for x in errors) for k in errors[0]},
                rows=48,cases=384,rooms=144,budgets=24,diagnostics=48,
                new_solves=32,historical=16,new_optimal=sum(x["solver_status"]=="optimal" for x in rows),
                max_new_gap=max(float(x["mip_gap"]) for x in rows if x["mip_gap"]),
                max_archived_gap=max(float(x["archived_mip_gap"]) for x in rows if x["archived_mip_gap"]),
                solve_seconds=sum(float(x["solve_seconds"]) for x in rows if x["solve_seconds"]),
                no_early_start=True,all_used_rooms=True,source="re-read on disk")


def paired_data(ctx,rows):
    ix={key(x):x for x in rows}
    check(len(rows)==len(ix)==48 and set(ix)==ctx["allowed"] and
          all(x["usage"]==marker(ctx) and x["run_status"]=="success" and
              x["configuration"]=="baseline" for x in rows),"sealed six-cell panel")
    grouped=[]
    for layer in E.LAYERS:
        ids=sorted(k for k in ctx["keys"] if k[:2]==layer)
        check(len(ids)==2,"two lists per smoke layer")
        y=np.array([[[E.numeric(ix[(m,*l,p)],j) for j in E.METRICS] for m,p in E.CELLS]
                    for l in ids],dtype=np.float64)
        grouped.append((ids,y))
    return grouped


def statistics(ctx,schedules,folder,pin,c):
    mode="SYNTHETIC" if ctx["synthetic"] else "SMOKE"
    verify_seal(schedules,pin,mode,"scheduling")
    check(ctx["gate"]==marker(ctx) and c["bootstrap_runs"]==0 and
          (ctx["synthetic"] or (ctx.get("ticket") is _TICKET and folder==BASE/RUNS[1])),"statistical release")
    original=D.records(schedules/S.FILES[0])
    groups=paired_data(ctx,original)
    c["bootstrap_runs"]+=1
    result,array=E.estimate_tables(groups,schedules.name,pin)
    check(array.shape==(5,10000,12,4) and np.isfinite(array).all(),"bootstrap")
    c["statistical_estimates"]=len(result["paired_statistics.csv"])
    c["bootstrap_estimates"]=array.size
    for filename,registry in [("metric_registry.csv",E.METRIC_REGISTRY),("contrast_registry.csv",E.REGISTRY)]:
        table(folder/filename,[dict(x,usage=marker(ctx)) for x in registry])
    write(folder/"statistical_configuration.json",dict(usage=marker(ctx),configuration=E.CONFIG))
    for name,items in result.items():
        table(folder/name,[dict(x,usage=marker(ctx)) for x in items])
    with (folder/"bootstrap_estimates.npy").open("xb") as stream:
        np.save(stream,array,allow_pickle=False)
    write(folder/"bootstrap_index_manifest.json",dict(usage=marker(ctx),order=E.LAYERS,
          indices=result["bootstrap_diagnostics.csv"],total_indices=80000,unit="case_list",
          shape=array.shape,distribution_sha256=E.fingerprint(array),source_sha256=pin))


def independent_statistics(ctx,schedules,folder,pin,c):
    """Call the 29.3 oracle primitives directly. Its release CLI only admits 29.3 fixtures."""
    t=time.perf_counter()
    check(sha(schedules/"manifest.json")==pin and E.hashes(schedules)==read(schedules/"manifest.json")["output_sha256"],
          "input seal")
    config=read(folder/"statistical_configuration.json")
    check(config["usage"]==marker(ctx),"statistical mode")
    E.check_config(config["configuration"])
    raw=D.records(schedules/S.FILES[0])
    strata,indices,means,points,dist=D.reconstruct(raw)
    check([len(k) for k,y in strata]==[2]*4 and {l for keys,y in strata for l in keys}==set(ctx["keys"]),
          "independent panel keys")
    c["independent_estimates"]=dist.size
    def get(name):
        data=D.records(folder/(name+".csv"))
        check(data and all(x.pop("usage")==marker(ctx) for x in data),"mixed output mode")
        return data
    results=get("paired_statistics")
    priorities=get("priority_results")
    diagnostic=get("bootstrap_estimate_diagnostics")
    estimated,sd,ci,diags=D.check_tables(results,priorities,diagnostic,[2,2,2,2,8],indices,dict(sha256=pin))
    for nature,file in E.SLICES.items():
        check(get(Path(file).stem)==[x for x in results if x["contrast_type"]==nature],"effect slice")
    im=read(folder/"bootstrap_index_manifest.json")
    draws=np.load(folder/"bootstrap_estimates.npy",allow_pickle=False)
    check(im["usage"]==marker(ctx) and im["total_indices"]==80000 and im["source_sha256"]==pin
          and draws.shape==(5,10000,12,4) and D.digest(draws)==im["distribution_sha256"],"distribution seal")
    lookup=get("bootstrap_diagnostics")
    check(lookup==[as_text(x) for x in im["indices"]] and len(lookup)==4,"index register")
    detail=D.keyed(get("paired_list_contrasts"),(*S.L,"contrast_id","metric"))
    summary=D.keyed(get("experiment_panel_summary"),("cohort","reference_scenario","model","policy","metric"))
    check(len(detail)==384 and len(summary)==120,"summary sizes")
    expected,actual,stages=[],[],[]
    for h,layer in enumerate(D.LEVELS):
        if h<4:
            ids,y=strata[h]
            item=lookup[h]
            check(item["index_sha256"]==indices[h] and item["seed"]=="42" and item["rng"]=="PCG64"
                  and item["n_draws"]==item["n_valid"]=="10000" and item["n_invalid"]=="0"
                  and item["n_lists"]=="2" and item["stratum"]=="/".join(layer)
                  and item["list_order_sha256"]==V.digest(json.dumps(ids,ensure_ascii=False).encode()),"shared draws")
            a,b,d=D.oracle(y)
            expected.append(d)
            block=np.empty_like(d)
            for i,l in enumerate(ids):
                for j,name in enumerate(D.IDS):
                    for k,metric in enumerate(D.OUTCOMES):
                        x=detail[l+(name,metric)]
                        D.verify_label(x,j)
                        check(x["source_run_id"]==schedules.name and x["configuration_id"]=="baseline" and
                              float(x["lhs"])==a[i,j,k] and float(x["rhs"])==b[i,j,k]
                              and x["contrast_value"]==x["difference"] and x["unit"]=="minutes","direction")
                        block[i,j,k]=float(x["difference"])
            actual.append(block)
            stages.append((h,"list",d))
        else:
            y=np.concatenate([z for ids,z in strata])
        for j,cell in enumerate(D.CELLS):
            for k,m in enumerate(D.OUTCOMES):
                x=summary[layer+cell+(m,)]
                v=y[:,j,k]
                for field,num in zip(("mean","median","minimum","maximum","standard_deviation"),
                    (means[h][j,k],np.median(v),min(v),max(v),v.std(ddof=1))):
                    check(abs(float(x[field])-num)<=D.TOL and int(x["n_lists"])==len(y),"descriptive statistics")
        stages.extend([(h,"point",estimated[h]),(h,"bootstrap",draws[h])])
        for j,name in enumerate(D.IDS):
            for k,m in enumerate(D.OUTCOMES):
                x=diags[layer+(name,m)]
                v=draws[h,:,j,k]
                check(x["distribution_sha256"]==D.digest(v) and float(x["minimum"])==v.min()
                      and float(x["maximum"])==v.max() and float(x["bootstrap_standard_error"])==sd[h,j,k],
                      "distribution diagnostics")
    axes=("level","contrast","metric")
    err=dict(lists=D.errors(np.stack(actual),np.stack(expected),("level","list",*axes[1:])),
        points=D.errors(estimated,points,axes),
        bootstrap=D.errors(draws,dist,("level","iteration",*axes[1:])),
        se=D.errors(sd,dist.std(axis=1,ddof=1),axes),
        endpoints=D.errors(ci,np.stack([D.linear(dist,p) for p in (.025,.975)]),("bound",*axes)))
    return dict(usage=marker(ctx),status="PASS",errors=err,identities=D.audit_identity(folder,stages),
                priority=4,summary=120,index_elements=80000,indices=indices,seconds=time.perf_counter()-t,
                tolerance=D.TOL,method="29.3 raw cell multiplicities and sorted rank interpolation")


REGRESSION=BASE/"regression_01"
REG_PIN="01524bc44cc32500e89837a4816db8bca1f2db078c8c792d884d8afdeb8e5fee"
STATEMENT_PIN="c1da49c45fa7082f795ca377d06703637dd84a1465f8a9bdc386c45792063ed4"
AUTHORISATION="df6c3a43e430e853d9de11121994b1f590b7761cf8a55f38e3397ba43c50955b"
APPROVAL=AUDIT/"smoke_execution_approval.json"
DENY=["formal validation","formal statistics","held-out test","model fits","additional selections",
      "other historical reuse","parameter changes","additional commits","Phase 29.5"]


def verify_regression():
    m=V.sealed(REGRESSION/"manifest.json",REG_PIN)
    check(m["output_sha256"]==E.hashes(REGRESSION) and m["git_head"]==S.git("rev-parse","HEAD")
          and all(sha(ROOT/k)==v for k,v in {**m["siblings"],**m["code_sha256"]}.items()),"regression binding")
    results=D.records(REGRESSION/"regression_test_results.csv")
    check(len(results)==6 and [int(z["tests"]) for z in results]==[8,7,13,58,162,124] and
          all(z["exit_code"]==z["failed"]==z["real_executions"]=="0" and z["tests"]==z["passed"] and
              z["status"]=="PASS" and sha(ROOT/z["evidence"])==z["sha256"] for z in results),"regression results")
    return {rel(REGRESSION/"manifest.json"):REG_PIN}


def assert_approved(record,expected):
    check(isinstance(record,dict) and record==expected and record["mode"]=="SMOKE" and
          record["smoke_execution_authorised"] is True and record["smoke_statistics_authorised"] is True
          and all(record[k] is False for k in LOCKS),"approval or release scope")
    check(V.digest(record["statement"].encode("utf-8"))==STATEMENT_PIN,"Peter statement mismatch")


def approval_fields(preflight,pin,statement):
    return dict(approval_id="P29.4-SMOKE-001",phase=SYSTEM,mode="SMOKE",author="Peter",
        approval_source_sha256=AUTHORISATION,statement=statement,usage=MARK,selection_rule=RULE,
        base=read(SYNC/"peter_commit_approval.json")["base"],current_head=S.git("rev-parse","HEAD"),
        source_sha256=file_bindings(),input_sha256=inputs(),receipt_sha256=sha(CURRENT),
        run_directories=[rel(BASE/n) for n in RUNS],preflight=rel(preflight),preflight_sha256=pin,
        previous=read(preflight/"manifest.json")["parent_manifests"],
        selection={k:sha(preflight/k) for k in (SELECT,MATRIX_FILE,PROJECT,HISTORY)},
        configuration=PROTOCOL,scope=LIMITS,allowed=OPERATIONS,forbidden=DENY,
        smoke_execution_authorised=True,smoke_statistics_authorised=True,**LOCKS)


def chain(*paths):
    return {rel(p):sha(p) for p in paths}


def execution_context(ctx,dest,origin,allowed):
    ctx.update(allowed=inspect_panel(ctx),run_id=dest.name,gate=marker(ctx),reuse_keys=set(allowed),
        origin=origin,frozen_hash={x["cohort"]:x["source_manifest_sha256"] for x in select_rows(ctx)},
        archive_hash="artificial" if ctx["synthetic"] else sha(ARCHIVE/"manifest.json"))
    check(ctx["reuse_keys"]=={(*l,p) for l in ctx["keys"] for p in POLICIES},"limited P1 release")
    return ctx


def validate_completion(c,synthetic):
    n=48 if synthetic else 32
    check(c==dict(counts(),solver_attempts=n,solver_successes=n,replays=n,completed=48,archive_mappings=16,
                  bootstrap_runs=1,bootstrap_estimates=2400000,independent_estimates=2400000,
                  statistical_estimates=240),"partial release")


def integrated(ctx,paths,c,parents):
    mode="SYNTHETIC" if ctx["synthetic"] else "SMOKE"
    dest,stats,ind=paths
    t=time.perf_counter()
    process_cells(ctx,dest,c)
    verified=validate_schedules(ctx,dest,c)
    duration=time.perf_counter()-t
    verify=seal(dest,mode,"scheduling",t,c,parents,verified)
    start=time.perf_counter()
    statistics(ctx,dest,stats,verify,c)
    sampling=time.perf_counter()-start
    second=seal(stats,mode,"statistics",start,c,chain(dest/"manifest.json"),
                dict(mark_all_files=marker(ctx),indices=80000,draws=10000,pointwise=True))
    start=time.perf_counter()
    verify_seal(stats,second,mode,"statistics")
    confirmed=validate_schedules(ctx,dest,c)
    check(confirmed==verified,"changed after publication")
    stat=independent_statistics(ctx,dest,stats,verify,c)
    validate_completion(c,ctx["synthetic"])
    write(ind/"statistical_independent_validation.json",stat)
    for name in ("scheduling","replay"):
        write(ind/(name+"_independent_validation.json"),dict(status="PASS",usage=marker(ctx),
              source_sha256=verify,method="ordered room recurrence from frozen inputs and published rows",
              focus=name,maximum_error=verified["maxima"]["schedule" if name=="scheduling" else name],
              validation=verified))
    write(ind/"execution_counters.json",dict(mode=mode,usage=marker(ctx),**c))
    table(ind/"runtime_diagnostics.csv",[dict(stage=k,seconds=v,usage=marker(ctx)) for k,v in
          [("scheduling",duration),("statistics",sampling),("verification",time.perf_counter()-start)]])
    third=seal(ind,mode,"independent",start,c,chain(dest/"manifest.json",stats/"manifest.json"),
               dict(usage=marker(ctx),status="PASS",validated=True))
    for path,pin,kind in zip(paths,(verify,second,third),("scheduling","statistics","independent")):
        verify_seal(path,pin,mode,kind)
    return verified,stat


def test_scope(ctx,paths,c,dest):
    """Run the production contracts on independently mutated, artificial inputs."""
    checks=[]
    def test(name,fn,negative=True):
        t=time.perf_counter()
        try:
            result=fn()
            ok=result is not False
            note="accepted" if ok else "false predicate"
        except (ValueError,KeyError,FileNotFoundError,FileExistsError,RuntimeError,AssertionError) as error:
            ok=False
            note=type(error).__name__+" "+str(error)[:160]
        checks.append(dict(test_id=f"SYS-{len(checks)+1:02d}",description=name,
            expected="REJECT" if negative else "PASS",observed="ACCEPT" if ok else "REJECT",
            status="PASS" if ok!=negative else "FAIL",diagnostic=note,seconds=time.perf_counter()-t))
    schedule,stats,ind=paths
    matrix=ctx["matrix"]
    lists=ctx["keys"]
    results,cases,rooms,cert=[D.records(schedule/k) for k in S.FILES]
    report=read(ind/"statistical_independent_validation.json")
    test("synthetic complete integrated panel",lambda:len(results)==48 and len(cases)==384 and len(rooms)==144,False)
    test("same list_id across cohorts",lambda:len(set(z[-1] for z in lists))<8,False)
    test("different widths across models",lambda:len({x["total_width"] for x in ctx["budgets"]})>=3,False)
    test("paired case-level budget equality",lambda:len(inspect_panel(ctx))==48,False)
    test("source certificates and arithmetic",lambda:validate_schedules(ctx,schedule,c)["new_optimal"]==32,False)
    test("artificial historical mappings",lambda:sum(z["solver_status"]=="not_run" for z in results)==16,False)
    test("independent statistics and priorities",lambda:report["priority"]==4 and report["status"]=="PASS",False)
    test("full synthetic acceptance counts",lambda:validate_completion(c,True),False)
    test("invalid descendant",lambda:version_scope(dict(status="UNVERIFIED",unauthorised_changes=0)))
    test("workspace drift",lambda:version_scope(dict(status="PASS_VERIFIED_DESCENDANT",unauthorised_changes=1)))
    for file in ("prediction manifest","list fingerprint","historical manifest"):
        with __import__("tempfile").TemporaryDirectory() as temp:
            f=Path(temp)/"fixture.json"
            write(f,{"source":file})
            pin=sha(f)
            f.write_bytes(b"{}")
            test(file+" changed",lambda:V.sealed(f,pin))
    def alter(change):
        data=copy.deepcopy(ctx)
        change(data)
        inspect_panel(data)
    test("missing projection",lambda:alter(lambda x:x["projection"].pop()))
    test("duplicate projection",lambda:alter(lambda x:x["projection"].append(x["projection"][0])))
    test("duplicate cell",lambda:verify_size(lists,matrix[1:]+[matrix[1]]))
    case_id=ctx["projection"][0]["LOG_ID"]
    for i,value in [(0,"alien"),(2,"test")]:
        def conflict(x):
            vals=list(x["subjects"][case_id])
            vals[i]=value
            x["subjects"][case_id]=tuple(vals)
        test(["patient conflict","","held-out partition"][i],lambda:alter(conflict))
    example=dict(mode="SMOKE",source="artificial",smoke_execution_authorised=True,
                 smoke_statistics_authorised=True,statement="fixture",**LOCKS)
    test("absent approval",lambda:assert_approved(None,example))
    test("wrong approval pin",lambda:V.sealed(schedule/"manifest.json","0"*64))
    for name,change in [("source mismatch",dict(source="changed")),("model fitting",dict(real_model_fitting_authorised=True)),
                        ("formal mode",dict(mode="FORMAL_VALIDATION")),("held-out mode",dict(mode="TEST"))]:
        test(name,lambda:assert_approved(dict(example,**change),example))
    test("ninth list",lambda:verify_size(lists+[lists[0]],matrix))
    test("49th row",lambda:verify_size(lists,matrix+[matrix[0]]))
    test("full matrix attempted",lambda:verify_size(lists*25,matrix*25))
    pair=next(iter(ctx["pairs"]))
    test("unequal budget",lambda:alter(lambda x:x["pairs"][pair]["fixed"][0].update(buffer=900)))
    def cell(m,index,field,value,remove=False):
        z=next(x for x in matrix if x["model"]==m)
        data=[[dict(y) for y in block if key(y)==key(z)] for block in (results,cases,rooms,cert)]
        if remove:
            data[index].pop()
        else:
            data[index][0][field]=value
            if index==3:
                data[0][0][field]=value
        validate_cell(ctx,z,(data[0][0],data[1],data[2],data[3][0]))
    for field,index,val in (("solver_status",3,"error"),("room_id",1,99),("planned_start",1,-25),
        ("actual_start",1,-1),("turnover",0,0),("total_start_delay",0,999999),("planned_finish",2,-1)):
        test("invalid "+field,lambda:cell("P0",index,field,val))
    test("case omitted",lambda:cell("P2",1,None,None,True))
    for field,index in (("p50",1),("buffer",1),("planned_duration",1),("capacity",0),("archived_solver_status",3)):
        test("historical "+field,lambda:cell("P1",index,field,-1))
    z=next(x for x in matrix if x["model"]=="P1")
    test("historical detail absent",lambda:reuse(dict(ctx,history={}),z))
    test("history without gate",lambda:reuse(dict(ctx,reuse_keys=set()),z))
    test("incomplete six cells",lambda:paired_data(ctx,results[1:]))
    test("mode contamination",lambda:paired_data(ctx,[dict(results[0],usage="FORMAL_VALIDATION"),*results[1:]]))
    test("foreign list",lambda:paired_data(ctx,[dict(results[0],list_id="alien"),*results[1:]]))
    test("resampling changes",lambda:E.check_config(dict(E.CONFIG,seed=13)))
    test("CI drift",lambda:D.errors(np.array([1.]),np.array([0.]),("ci",)))
    def bad_priority():
        def fetch(name):
            return [{k:v for k,v in x.items() if k!="usage"} for x in D.records(stats/name)]
        p=fetch("priority_results.csv")
        p[0]["estimate"]="999"
        D.check_tables(fetch("paired_statistics.csv"),p,fetch("bootstrap_estimate_diagnostics.csv"),
                       [2,2,2,2,8],report["indices"],dict(sha256=sha(schedule/"manifest.json")))
    test("priority mutation",bad_priority)
    with __import__("tempfile").TemporaryDirectory() as temp:
        f=Path(temp)/"manifest.json"
        write(f,dict(status="PASS"))
        test("incomplete manifest",lambda:verify_seal(f.parent,sha(f),"SYNTHETIC","system"))
    test("attempted overwrite",lambda:output(dest))
    test("partial release",lambda:validate_completion(dict(c,completed=47),True))
    table(dest/"synthetic_system_test_results.csv",checks)
    rejected=[x for x in checks if x["expected"]=="REJECT"]
    table(dest/"negative_test_results.csv",rejected)
    check(len(rejected)>=42 and all(x["status"]=="PASS" for x in checks),"system fixture assertions")
    return dict(total=len(checks),negative=len(rejected),failures=0)


_TICKET=object()


def version_scope(v):
    check(v["status"]=="PASS_VERIFIED_DESCENDANT" and v["unauthorised_changes"]==0,"unverified workspace")


def verify_suite(folder,pin):
    check(folder.parent==BASE and folder.resolve()==folder,"system test folder")
    manifest=verify_seal(folder,pin,"SYNTHETIC","system")
    validate_completion(manifest["observed_counts"],True)
    results=D.records(folder/"synthetic_system_test_results.csv")
    negative=D.records(folder/"negative_test_results.csv")
    check(negative==[z for z in results if z["expected"]=="REJECT"] and len(negative)>=42
          and len(results)==len(negative)+8 and all(z["status"]=="PASS" for z in results)
          and manifest["checks"]==dict(total=len(results),negative=len(negative),failures=0),"acceptance tests")
    return manifest


def test_run(args,dest,t,c):
    parents=verify_regression()
    ctx=prepare_context(True)
    paths=[dest/x for x in ("schedule","statistics","independent")]
    for path in paths:
        path.mkdir()
    execution_context(ctx,paths[0],"artificial", [(*l,p) for l in ctx["keys"] for p in POLICIES])
    integrated(ctx,paths,c,parents)
    evidence=test_scope(ctx,paths,c,dest)
    pin=seal(dest,"SYNTHETIC","system",t,c,parents,evidence)
    verify_suite(dest,pin)
    print(evidence,pin)


def authorised_workspace(args):
    v=current_protection(args)
    version_scope(v)
    closure=read(AUDIT/"phase29_3_closure_verification.json")
    check(closure["status"]=="CLOSED_ACCEPTED" and closure["approval_source_sha256"]==AUTHORISATION,
          "prior acceptance")
    parents=verify_regression()
    verify_suite(args.suite,args.suite_sha256)
    parents.update(chain(CURRENT,SYNC/"manifest.json",args.suite/"manifest.json",args.development,
                   AUDIT/"phase29_3_closure_verification.json",AUDIT/"protection_extension.json",
                   AUDIT/"protected_before.json",CLOSURE))
    return {**parents,**inputs()}


def historical_decision(ctx,folder):
    audit=D.records(folder/"historical_reuse_record_audit.csv")
    eligible=verify_history(audit,ctx["keys"])
    return dict(status="ELIGIBLE_FOR_SMOKE_REUSE",usage=MARK,technical=400,passed=len(audit),
        excluded_unexecuted=384,eligible=[list(k) for k in eligible],smoke_only=True,
        formal_reuse=0,phase_29_5_authorised=False,approval_source=AUTHORISATION,
        archived_manifest=sha(ARCHIVE/"manifest.json"),verification=sha(folder/"historical_reuse_record_audit.csv"),
        **LOCKS)


def locked_tables(ctx):
    return {SELECT:select_rows(ctx),MATRIX_FILE:ctx["matrix"],PROJECT:ctx["projection"],
            "smoke_budgets.csv":ctx["budgets"]}


def lock_run(args,dest,t,c):
    parents=authorised_workspace(args)
    args.component="statistics"
    args.precommit=False
    result=read_only(dest,args)
    ctx=prepare_context(False)
    for name,items in locked_tables(ctx).items():
        table(dest/name,items)
    gate=historical_decision(ctx,dest)
    write(dest/HISTORY,gate)
    write(dest/"preflight.json",dict(status="PASS",usage=MARK,checks=result,rule=RULE,
          limits=LIMITS,source=inputs(),distinct_validation_cases=64,distinct_validation_patients=64,
          matched_pairs=len(ctx["budgets"]),phase_29_5_authorised=False,**LOCKS))
    check(parents==authorised_workspace(args),"source drift")
    pin=seal(dest,"PREFLIGHT","selection",t,c,parents,dict(usage=MARK,selection=RULE,technical=400))
    verify_seal(dest,pin,"PREFLIGHT","selection")
    print("LOCK PASS",pin)


def open_gate(args):
    parents=authorised_workspace(args)
    f=args.preflight
    check(f and f==f.resolve() and f.parent==BASE and not any((BASE/k).exists() for k in RUNS),
          "one-shot output or preflight location")
    pm=verify_seal(f,args.preflight_sha256,"PREFLIGHT","selection")
    check(pm["parent_manifests"]==parents and pm["observed_counts"]==counts(),"preflight chain")
    rec=V.sealed(APPROVAL,args.approval_sha256)
    assert_approved(rec,approval_fields(f,args.preflight_sha256,rec["statement"]))
    ctx=prepare_context(False)
    for name,items in locked_tables(ctx).items():
        check(D.records(f/name)==[as_text(z) for z in items],"locked inputs changed "+name)
    gate=historical_decision(ctx,f)
    check(gate==read(f/HISTORY),"history changed")
    execution_context(ctx,BASE/RUNS[0],args.preflight_sha256,[tuple(k) for k in gate["eligible"]])
    # Reconcile the archival schema and exact inputs before calling any solver.
    for z in ctx["matrix"]:
        if z["model"]=="P1":
            (old,),cases,rooms,(cert,)=[d[(*listkey(z),z["policy"])] for d in ctx["history"]]
            check(old["split"]=="validation" and old["schedule_source"]=="milp"
                  and old["model"]=="P1" and cert["solver_status"]=="optimal" and
                  int(cert["solver_status_code"])==0 and cert["run_status"]=="success" and
                  len(cases)==8 and len(rooms)==3 and set(SUMMARY_FIELDS)<=old.keys()
                  and all(set(CASE_FIELDS)<=x.keys() for x in cases)
                  and all(set(ROOM_FIELDS)<=x.keys() for x in rooms),"archived certificate")
            records={x["case_id"]:x for x in cell_info(ctx,z)[1]}
            for x in cases:
                for field in ("p50","p90","buffer","planned_duration"):
                    A.exact(x[field],records[x["case_id"]][field])
                A.exact(x["actual_duration"],ctx["subjects"][x["case_id"]][1])
    check(parents==authorised_workspace(args) and sha(APPROVAL)==args.approval_sha256,"gate drift")
    return ctx,{**parents,**chain(APPROVAL,f/"manifest.json")}


def main():
    if "--preflight-only" in sys.argv:
        return entry()
    parser=argparse.ArgumentParser(allow_abbrev=False)
    modes=parser.add_mutually_exclusive_group(required=True)
    for opt in ("run-system-tests","lock-smoke","verify-approval-only","run-smoke"):
        modes.add_argument("--"+opt,action="store_true")
    parser.add_argument("--output",type=lambda s:Path(s).absolute())
    for opt in ("suite","development","preflight"):
        parser.add_argument("--"+opt,type=lambda s:Path(s).absolute())
        parser.add_argument("--"+opt+"-sha256")
    parser.add_argument("--approval-sha256")
    args=parser.parse_args()
    t=time.perf_counter()
    c=counts()
    dest=None
    try:
        if args.run_system_tests or args.lock_smoke:
            check(args.output and args.output.name not in RUNS,"test or preflight directory")
            dest=output(args.output)
            if args.run_system_tests:
                return test_run(args,dest,t,c)
            return lock_run(args,dest,t,c)
        check(not args.output,"fixed output only")
        ctx,parents=open_gate(args)
        if args.verify_approval_only:
            print("VERIFIED SMOKE SCOPE, NO EXECUTION")
            return
        check(args.run_smoke,"no non-smoke execution")
        dest=output(BASE/RUNS[0])
        paths=[dest,output(BASE/RUNS[1]),output(BASE/RUNS[2])]
        ctx["ticket"]=_TICKET
        integrated(ctx,paths,c,parents)
        ctx.pop("ticket")
        version_scope(current_protection(args))
        print(MARK,c)
    except Exception as error:
        if dest:
            failed=dest if not (dest/"manifest.json").exists() else AUDIT
            write(failed/(dest.name+"_failure.json"),dict(status="FAIL",error=str(error),
                  counters=c,mode=dest.name,seconds=time.perf_counter()-t,code_sha256=sha(SELF)))
        raise


if __name__=="__main__":
    main()
