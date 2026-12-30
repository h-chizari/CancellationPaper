"""Phase 29.5. Explicitly scoped orchestration. No model training or test-set entry."""
import argparse
import copy
import importlib
import importlib.util
import json
import math
import os
import re
import sys
import time
import warnings
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np

F = importlib.import_module("29_formal_validation_readiness")
J, S, E, V = F.J, F.S, F.E, F.V
A, I = J.A, J.D
check, sha, read, write, table, rel = J.check, J.sha, J.read, J.write, J.table, J.rel
ROOT, BASE = F.ROOT, F.BASE
SELF = Path(__file__).resolve()
PREP = BASE / "readiness_audit_01"
LOCK = BASE / "formal_approval_02" / "formal_input_lock.json"
PLAN = BASE / "formal_preflight_05" / "formal_execution_plan.csv"
AUDIT = BASE / "reuse_audit_05"
DECISION = AUDIT / "reuse_decision.json"
REVIEW = BASE / "version_review_01"
DEV = BASE / "executor_development_01"
HEAD = "5ba26f21385ef0b3b4e0ef65c8f0a4674fa9eec3"
PINS = {
    LOCK: "c6b66fbc1f3cb113765fc3ead40a172971b5bb2b1b485404410d0afacae7b378",
    PLAN: "05750c5a2d83395e27b04aaa87457227b665750c5b85b34a7c0999e7a896a6a2",
    DECISION: "16909fdf5aaacbae9a0614ae12224a941e74827f703341e157fc14ea6710f918",
    PREP/"manifest.json": "b7a4949a040f128a7f4a7e4555291ec99e3e5715d4258d38ee78a073ed60b1bf",
}
HIST, SMOKE, NEW = "archived_baseline", "verified_smoke_reuse", "new_schedule_required"
FORMAL, SYN, PRE = "FORMAL_VALIDATION", "SYNTHETIC", "PREFLIGHT"
REUSE = {HIST:400, SMOKE:32, NEW:768}
DENY = dict(F.DENIED)
ZERO = dict(F.ZERO)
FORMAL_SCOPE = "P29.5/validation-only/scheduling-and-paired-statistics"
OUTPUT_NAMES = ("formal_run", "formal_statistics", "independent_validation")


def manifest(folder, mode, status, counts, inputs, checks, start, failures=()):
    write(folder/"manifest.json", dict(schema_version=1, phase="29.5", run_id=folder.name, mode=mode,
          status=status, created_at=J.now(), git_head=S.git("rev-parse","HEAD"), cli=sys.argv,
          code_sha256={**F.code_hashes(),rel(SELF):sha(SELF)}, packages=E.environment(),
          configuration=J.PROTOCOL, input_sha256=inputs, output_sha256=E.hashes(folder),
          parent_manifests={p:h for p,h in inputs.items() if p.endswith("manifest.json")},
          observed_counts=counts, checks=checks, failures=list(failures),
          seconds=time.perf_counter()-start, test_execution_authorised=False,
          formal_clearance=mode==FORMAL and status=="PASS",
          real_execution_authorised=mode==FORMAL, limitations=["Validation only. No test or final model selection."]))


def sealed(folder, pin, mode):
    m = V.sealed(folder/"manifest.json",pin)
    check(m["status"]=="PASS" and m["mode"]==mode and m["git_head"]==HEAD and not m["failures"]
          and not m["test_execution_authorised"] and m["output_sha256"]==E.hashes(folder)
          and m["code_sha256"][rel(SELF)]==sha(SELF), "run seal")
    return m


def unique(data):
    index = {J.key(z):z for z in data}
    check(len(index)==len(data), "duplicate experiment key")
    return index


def bind_files(mapping, *, archived_matrix=None):
    for path, pin in mapping.items():
        p = ROOT/path
        # The sealed 29.5.A audit indexes its matrix twice. Allow that exact duplicate
        # only in that manifest, with its relative twin, resolved destination and pin.
        pair=(archived_matrix is not None and path==J.MATRIX.as_posix() and p==J.MATRIX
              and p.resolve()==J.MATRIX and mapping.get(rel(J.MATRIX))==pin==archived_matrix)
        check((rel(p)==path or pair) and not p.is_symlink() and p.is_file() and sha(p)==pin, "source drift: "+path)


def verify_stat_contract(lock):
    # The readiness lock extends 29.3's dimension registry with eight audit requirements.
    expected=dict(E.EXPECTED,required_resamples_per_estimate=E.N,expected_index_elements=E.N*E.EXPECTED["lists"],
                  valid_resamples_per_estimate=E.N,expected_invalid=0,expected_se=E.EXPECTED["estimates"],
                  required_identity_checks="list, stratum, pooled and iteration",
                  primary_metric=E.METRICS[0],priority_ids=list(E.PRIORITY))
    check(lock["expected_formal_statistics"]==expected and
          lock["contrast_registry"]==[J.as_text(x) for x in E.REGISTRY], "statistical registry drift")
    E.check_config(E.CONFIG)


def repository():
    check(all(sha(p)==h for p,h in PINS.items()), "approved input fingerprint")
    outer = V.sealed(PREP/"manifest.json",PINS[PREP/"manifest.json"])
    lock = V.sealed(LOCK,PINS[LOCK])
    check(lock["head"]==HEAD and lock["status"]=="LOCKED_FOR_REVIEW_ONLY"
          and lock["locked_original_scheduling"]==J.PROTOCOL
          and lock["decision"]==read(DECISION) and lock["decision"]["planned_counts"]==REUSE
          and lock["formal_execution_plan_sha256"]==sha(PLAN) and sha(J.MATRIX)==lock["approved_design_matrix_sha256"]
          and all(lock[k] is False for k in DENY), "lock or design")
    verify_stat_contract(lock)
    for m in (outer,lock):
        for key in ("code_sha256","input_sha256","output_sha256"):
            bind_files(m.get(key,{}), archived_matrix=lock["approved_design_matrix_sha256"]
                       if m is outer and key=="input_sha256" else None)
    historical=F.protected()
    before=F.rows(PREP/"protected_assets.csv")
    check(historical=={x["relative_path"]:x["sha256_after"] for x in before}
          and len(before)==len(historical), "asset baseline")
    ws=read(PREP/"final_workspace_verification.json")
    receipt=V.sealed(REVIEW/"repository_version_receipt.json",ws["receipt_sha256"])
    authority=V.sealed(REVIEW/"version_scope_confirmation.json",receipt["approval_ref_sha256"])
    check(sha(J.CURRENT)==receipt["previous_receipt_sha256"] and authority["answer"]==receipt["approval_evidence"]
          and lock["inherited_version_sha256"]==ws["receipt_sha256"] and authority["approved_head"]==HEAD,
          "version chain")
    repo=V.Repository(ROOT)
    check(repo.text("branch","--show-current")=="main" and repo.text("rev-parse","HEAD")==HEAD
          and repo.text("rev-parse","origin/main")==HEAD and repo.text("remote","get-url","origin")
          ==read(REVIEW/"repository_verification.json")["origin"], "unreviewed checkout")
    root=V.sealed(E.WORK/"repository_version_continuity.json",receipt["continuity_sha256"])
    state=V.sealed(E.WORK/"repository_state.json",V.STATE_SHA)
    exclusions={**ws["untracked"],rel(SELF):sha(SELF)}
    check(repo.untracked()==set(exclusions), "unexpected untracked files")
    frozen={k:z["sha256"] for k,z in state["snapshot"].items() if k not in V.G_CODE}
    proof=V.verify_version(repo,root["historical_baseline_head"],root,receipt["continuity_sha256"],
                           frozen,exclusions,receipt)
    J.version_scope(dict(proof,unauthorised_changes=0))
    auth=S.sealed_record(S.BASE/"remediation_01/authorised_configuration_change.json",S.CHANGE_SHA)
    names=repo.text("ls-files","-z","--",":(icase)Unified_Dataset/outputs/predictions/*private*").rstrip("\0").split("\0")
    check(len(names)==11 and set(names)==auth["registered_private_files"].keys() and all(
        V.digest(repo.git("show",":"+k))==auth["registered_private_files"][k]["index_blob_sha256"]
        and sha(ROOT/k)==auth["registered_private_files"][k]["sha256"] for k in names), "controlled assets")
    check(lock["versions"]["python"]==sys.version.split()[0] and
          all(E.environment()[k]==lock["versions"][k] for k in ("numpy","pandas","scipy")), "environment")
    return dict(proof,registered_private=len(names),assets=len(historical),unapproved=0,
                receipt=ws["receipt_sha256"],local_executor=sha(SELF))


def schedule_pin(ctx,z):
    return F.schedule_digest(J.cell_info(ctx,z)[1],ctx["subjects"])


def plan_check(ctx,plan,a,b,overlap):
    wanted=F.validate_matrix(ctx["matrix"],ctx["lists"])
    check(set(unique(plan))==wanted and len(plan)==1200, "plan keys")
    choices=F.allocation(wanted,{k:x["status"] for k,x in a.items()},
                         {k:x["status"] for k,x in b.items()},overlap,True)
    check(Counter(choices.values())==REUSE, "whole group rejected: replan and reapprove")
    for i,(z,p) in enumerate(zip(ctx["matrix"],plan),1):
        k=J.key(z)
        check(all(p[f]==v for f,v in z.items()) and int(p["ordinal"])==i
              and all(float(z[f])==v if isinstance(v,(int,float)) else z[f]==v for f,v in S.SETTINGS.items())
              and p["approval"]=="PENDING_APPROVAL" and str(p["executed"])=="False", "matrix or configuration")
        candidate=a.get(k,b.get(k,{}))
        check(p["requested_source"]==choices[k] and p["candidate_group"]==("A" if k in a else "B" if k in b else "")
              and p["source_run"]==candidate.get("origin","") and p["source_manifest_sha256"]==candidate.get("source_manifest","")
              and p["original_key"]==candidate.get("source_run_key","")
              and p["schedule_input_sha256"]==schedule_pin(ctx,z)
              and (not candidate or candidate["schedule_input_sha256"]==p["schedule_input_sha256"]),
              "key/source conflict")
    check(Counter(p["model"] for p in plan if p["requested_source"]==NEW)=={"P0":384,"P2":384}, "new records")
    ctx.update(plan=plan,allowed=wanted)


def inspect_inputs(dest):
    proof=repository()
    facts=F.verify_records()
    ctx=F.frozen_inputs()
    evidence=dest/"source_audit"
    evidence.mkdir()
    current=S.inventory_inputs(S.PRED,evidence)
    old=read(PLAN.parent/"formal_preflight.json")
    check(facts==old["release_binding"] and current==old["source"], "released inputs")
    a,parents=F.historic(ctx,evidence)
    # Only load the historical receipt adapter after its approved bytes have been verified.
    path=REVIEW/"reviewed_archive_readiness.py"
    spec=importlib.util.spec_from_file_location("approved_archive_reader",path)
    reader=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
    b,overlap=reader.certify_smoke(ctx)
    for name,group in (("historical",a),("smoke",b)):
        file=evidence/(name+"_reuse_verification.csv")
        table(file,list(group.values()))
        check(sha(file)==sha(AUDIT/file.name),"candidate proof changed")
    check(parents==read(AUDIT/"source_fingerprints.json")["prior_cross_checks"], "historical proofs")
    plan_check(ctx,F.rows(PLAN),a,b,overlap)
    check(len(ctx["subjects"])==8715 and len(ctx["full"])==26145 and len(ctx["mapped"])==4800
          and len(ctx["pairs"])==600 and all(x[2]=="validation" for x in ctx["subjects"].values()), "partition")
    ctx.update(synthetic=False,mode=FORMAL,origin=PINS[LOCK],run_id="",frozen_hash={
        k:sha(folder/"manifest.json") for k,folder in zip(S.phase.COHORTS,S.LISTS)})
    check(repository()==proof,"workspace changed")
    return ctx,dict(repository=proof,validation_cases=len(ctx["subjects"]),
        validation_patients=len({x[0] for x in ctx["subjects"].values()}),projection=len(ctx["mapped"]),
        predictions=len(ctx["full"]),frozen_lists=len(ctx["lists"]),frozen_cases=len(ctx["frozen"]),
        policy_pairs=len(ctx["pairs"]),matrix=len(ctx["plan"]),group_a=len(a),group_b=len(b),
        excluded_duplicate_p1=len(overlap),planned_reuse=len(a)+len(b),planned_new=len(ctx["plan"])-len(a)-len(b))

def row_scope(ctx,z):
    synthetic=ctx["synthetic"]
    check(ctx["mode"]==(SYN if synthetic else FORMAL) and J.key(z) in ctx["allowed"], "not in scope")
    group=ctx["lists"][J.listkey(z)]
    check(all(ctx["subjects"][r["LOG_ID"]][2]==("synthetic" if synthetic else "validation")
              for r in group), "test or unapproved input")
    if not synthetic:
        check(ctx.get("permit") is _FORMAL and ctx["origin"]==PINS[LOCK], "approval required")


def new_counts():
    return dict(solver_attempts=0,solver_successes=0,solver_failures=0,replays=0,replay_failures=0,
                imported_A=0,imported_B=0,recovered=0,bootstrap_runs=0,completed=0,plan_reuse=0)


def log(path, event, **data):
    with (path/"events_PRIVATE.jsonl").open("a",encoding="utf-8") as f:
        f.write(json.dumps(dict(time=J.now(),event=event,**data),allow_nan=False)+"\n")
        f.flush()
        os.fsync(f.fileno())


def common(ctx,z):
    k=J.key(z)
    src=z["requested_source"]
    return dict(zip(S.K,[z[f] for f in S.K]),usage=ctx["mode"],schedule_source=src if src!=NEW else "milp_solve",
                execution_provenance=src if src!=NEW else "milp_solve",
                source_run_id=z["source_run"] or ctx["run_id"],source_run_key=z["original_key"] or "/".join(k),
                source_manifest_sha256=z["source_manifest_sha256"] or ctx["origin"],
                prediction_source="artificial" if ctx["synthetic"] else S.SOURCES[k[0]],
                prediction_manifest="artificial" if ctx["synthetic"] else S.PINS["manifest.json"],
                frozen_source=ctx["frozen_hash"][k[1]],schedule_input_sha256=z["schedule_input_sha256"],
                approval_sha256=ctx["approval_pin"],run_status="success",replay_status="success",
                failure_stage="",failure_reason="")


def solve(ctx,z,dest,c):
    row_scope(ctx,z)
    check(z["requested_source"]==NEW and z["model"] in ("P0","P2") and
          c["solver_attempts"]<ctx["budget"] and schedule_pin(ctx,z)==z["schedule_input_sha256"],"solve budget")
    budget,records,group=J.cell_info(ctx,z)
    cases=[S.opt.Case(x["case_id"],x["planned_duration"]) for x in records]
    actual={x["case_id"]:ctx["subjects"][x["case_id"]][1] for x in records}
    key=J.key(z)
    log(dest,"SOLVER_START",key=key,input_sha256=z["schedule_input_sha256"])
    start=time.perf_counter()
    c["solver_attempts"]+=1
    try:
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter("always")
            plan=S.opt.optimize_schedule(cases,n_rooms=S.SETTINGS["n_rooms"],capacity=S.SETTINGS["capacity"],
                 turnover=S.SETTINGS["turnover"],balance_weight=S.SETTINGS["balance_weight"],
                 time_limit=S.SOLVER["time_limit"])
        S.valid_solver(plan)
    except Exception as exc:
        c["solver_failures"]+=1
        log(dest,"SOLVER_FAILURE",key=key,reason=str(exc),status=str(getattr(exc,"status_code","")),
            gap=str(getattr(exc,"mip_gap","")),bound=str(getattr(exc,"dual_bound","")),
            warnings=[str(w.message) for w in seen])
        raise
    c["solver_successes"]+=1
    diag=dict(common(ctx,z),milp_called=True,replay_called=True,solver_status=plan["status"],solver_status_code=0,
              mip_gap=plan["mip_gap"],dual_bound=plan["dual_bound"],solve_seconds=time.perf_counter()-start,
              archived_solver_status="",archived_mip_gap="",archived_dual_bound="",archived_solve_seconds="",
              warnings=" | ".join(str(w.message) for w in seen))
    log(dest,"SOLVER_OPTIMAL",key=key,gap=diag["mip_gap"],bound=diag["dual_bound"],warnings=diag["warnings"])
    c["replays"]+=1
    try:
        result=S.replay.replay_schedule(plan,actual,capacity=S.SETTINGS["capacity"],turnover=S.SETTINGS["turnover"])
    except Exception as exc:
        c["replay_failures"]+=1
        log(dest,"REPLAY_FAILURE",key=key,reason=str(exc))
        raise
    main,cases,rooms=S.assemble_schedule_results(diag,budget,records,group,plan,result)
    main.update(experiment_id=z["experiment_id"],split="synthetic" if ctx["synthetic"] else "validation")
    return main,cases,rooms,diag


def index_tables(folder):
    parts=[]
    for name in S.FILES:
        ix=defaultdict(list)
        for row in S.csvrows(folder/name):
            ix[J.key(row)].append(row)
        parts.append(ix)
    keys=set(parts[0])
    check(all(set(d)==keys and all(len(g)==n for g in d.values())
              for d,n in zip(parts,(1,8,3,1))),"incomplete details or duplicate record")
    return {k:(parts[0][k][0],parts[1][k],parts[2][k],parts[3][k][0]) for k in keys}


def original_inputs(ctx,z):
    _,records,_=J.cell_info(ctx,z)
    return ([(x["case_id"],x["p50"],x["p90"]) for x in records],
            {x["case_id"]:ctx["subjects"][x["case_id"]][1] for x in records})


def import_record(ctx,z,source):
    row_scope(ctx,z)
    old,detail,rooms,cert=source
    check(len(detail)==8 and len(rooms)==3 and cert["solver_status"]=="optimal" and
          int(cert["solver_status_code"])==0 and cert["run_status"]=="success" and
          0<=float(cert["mip_gap"])<=S.SOLVER["max_gap"] and schedule_pin(ctx,z)==z["schedule_input_sha256"],
          "unqualified original")
    check(z["requested_source"] in (HIST,SMOKE) and (z["model"]=="P1")== (z["requested_source"]==HIST),
          "conflicting archive")
    diag=dict(common(ctx,z),milp_called=False,replay_called=False,solver_status="not_run",solver_status_code="",
              mip_gap="",dual_bound="",solve_seconds="",archived_solver_status=cert["solver_status"],
              archived_mip_gap=cert["mip_gap"],archived_dual_bound=cert["dual_bound"],
              archived_solve_seconds=cert["solve_seconds"],warnings=cert.get("warnings",""))
    budget,expected,group=J.cell_info(ctx,z)
    ref={x["LOG_ID"]:x for x in group}
    by_id={x["case_id"]:x for x in expected}
    check(set(ref)=={x["case_id"] for x in detail}, "archive members")
    header={k:diag[k] for k in S.K}
    cases=[]
    for r in detail:
        cid=r["case_id"]
        for f in ("p50","p90","buffer","planned_duration"):
            A.exact(r[f],by_id[cid][f])
        A.exact(r["actual_duration"],ctx["subjects"][cid][1])
        cases.append(dict(header,**{k:r[k] for k in J.CASE_FIELDS},case_order=ref[cid]["case_order"],
            reference_p50=ref[cid]["reference_p50"],reference_p90=ref[cid]["reference_p90"]))
    main=dict(diag,**budget,**S.SETTINGS,configuration="baseline",n_cases=8,pair_complete=True,
              split="synthetic" if ctx["synthetic"] else "validation",experiment_id=z["experiment_id"],
              **{k:old[k] for k in J.SUMMARY_FIELDS})
    return main,cases,[dict(header,**{k:r[k] for k in J.ROOM_FIELDS}) for r in rooms],diag


def import_a(ctx,plans):
    expected={k for k in ctx["allowed"] if k[0]=="P1"}
    check(len(plans)==len(expected)==400 and set(unique(plans))==expected,"whole A required")
    for z in plans:
        row_scope(ctx,z)
    if ctx["synthetic"]:
        origins=ctx["fixtures_A"]
    else:
        archive=A.grouped_archive(J.ARCHIVE)
        origins={}
        for z in plans:
            k=(*J.listkey(z),z["policy"])
            (main,),cases,rooms,(diag,)=[d[k] for d in archive]
            check(sha(J.ARCHIVE/"manifest.json")==z["source_manifest_sha256"] and
                  main["model"]=="P1" and main["split"]=="validation","A origin")
            origins[J.key(z)]=(main,cases,rooms,diag)
    check(set(origins)==expected,"A archive missing")
    return {J.key(z):import_record(ctx,z,origins[J.key(z)]) for z in plans},origins


def import_b(ctx,plans):
    check(len(plans)==32 and Counter((x["model"],x["policy"]) for x in plans)==
          {(m,p):8 for m in ("P0","P2") for p in S.POLICIES},"whole B required")
    for z in plans:
        row_scope(ctx,z)
    if ctx["synthetic"]:
        origins=ctx["fixtures_B"]
    else:
        archive=index_tables(F.RUN)
        origins={k:x for k,x in archive.items() if k[0]!="P1"}
        check(len(archive)==48 and all(z["source_manifest_sha256"]==sha(F.RUN/"manifest.json") for z in plans),
              "B origin")
        for item in origins.values():
            F.audit_smoke_source(item[0],sha(F.LOCK/"manifest.json"),E.RESOURCES)
    check(set(origins)==set(unique(plans)), "B source keys")
    return {J.key(z):import_record(ctx,z,origins[J.key(z)]) for z in plans},origins


def text_cell(cell):
    return [J.as_text(cell[0]),[J.as_text(x) for x in cell[1]],[J.as_text(x) for x in cell[2]],J.as_text(cell[3])]


def validate(ctx,z,cell):
    main,details,rooms,diag=cell
    row_scope(ctx,z)
    k=J.key(z)
    check(all(J.key(x)==k for x in [main,diag,*details,*rooms]) and
          all(str(main[f])==str(x) for f,x in diag.items()) and
          all(str(diag[f])==str(x) for f,x in common(ctx,z).items()) and
          main["experiment_id"]==z["experiment_id"] and str(main["pair_complete"])=="True"
          and int(main["n_cases"])==8 and main["split"]==("synthetic" if ctx["synthetic"] else "validation")
          and all(float(main[f])==x if isinstance(x,(int,float)) else main[f]==x for f,x in E.RESOURCES.items()),
          "metadata drift")
    _,expected,group=J.cell_info(ctx,z)
    lookup={x["LOG_ID"]:x for x in group}
    for x in details:
        y=lookup[x["case_id"]]
        for f in ("reference_p50","reference_p90","case_order"):
            A.exact(x[f],float(y[f]))
    archived=z["requested_source"]!=NEW
    if archived:
        check(text_cell(cell)==text_cell(ctx["imports"][k]),"import drift")
        old=ctx["originals"][k]
    else:
        check(diag["solver_status"]=="optimal" and str(diag["milp_called"])==str(diag["replay_called"])=="True"
              and int(diag["solver_status_code"])==0 and 0<=float(diag["mip_gap"])<=S.SOLVER["max_gap"],
              "new solve evidence")
    if ctx["synthetic"]:
        # 29.2's synthetic arithmetic interface expects the original synthetic solver certificate.
        cert=old[3] if archived else diag
        witness=dict(main,schedule_source="synthetic_test",execution_provenance="synthetic_test")
        fields=("solver_status","solver_status_code","run_status","failure_stage","failure_reason",
                "mip_gap","dual_bound","solve_seconds")
        proof={f:cert[f] for f in fields}
        witness.update(proof)
        return A.verify_schedule(witness,details,rooms,proof,*original_inputs(ctx,z))
    if z["requested_source"]==HIST:
        return A.verify_schedule(*old,*original_inputs(ctx,z),historical=True)
    if archived:
        original=dict(ctx,run_id=F.RUN.name,origin=sha(F.LOCK/"manifest.json"))
        return J.validate_cell(original,z,old)
    # 29.4's arithmetic reader has a fixed display marker. Adapt its private view only.
    # Validate the real marker, provenance, calls and bounds above and keep the published row intact.
    view=dict(diag,usage=J.marker(ctx),source_run_key="")
    check(all(str(view[f])==str(value) for f,value in J.source_meta(ctx,z).items()),
          "live solver provenance")
    return J.validate_cell(ctx,z,(dict(main,**view),details,rooms,view))

def prepare_imports(ctx):
    """Do not expose a partially qualified group or publish a partial schedule."""
    a,raw_a=import_a(ctx,[p for p in ctx["plan"] if p["requested_source"]==HIST])
    b,raw_b=import_b(ctx,[p for p in ctx["plan"] if p["requested_source"]==SMOKE])
    check(not set(a)&set(b) and len(a)==400 and len(b)==32, "group collision")
    ctx.update(imports={**a,**b},originals={**raw_a,**raw_b})
    for z in ctx["plan"]:
        if z["requested_source"]!=NEW:
            validate(ctx,z,ctx["imports"][J.key(z)])


def recovery(ctx,folder,pin):
    """Only sealed, verified cells can survive a failed attempt. Never edit a prior directory."""
    meta=V.sealed(folder/"failure.json",pin)
    check(meta["status"]=="BLOCKED" and meta["mode"]==ctx["mode"] and meta["input_pin"]==ctx["origin"]
          and meta["code"]==sha(SELF) and meta["stage"]=="schedule", "recovery scope")
    check(meta["completed_files"]=={k:h for k,h in E.hashes(folder).items() if k!="failure.json"},
          "recovery fingerprint")
    verified={}
    plans=unique(ctx["plan"])
    for z in meta["verified"]:
        k=tuple(z["key"])
        check(k in plans and k not in verified and z["input"]==plans[k]["schedule_input_sha256"],
              "recovery key")
        data=V.sealed(folder/z["file"],z["sha256"])
        check(z["file"] in meta["completed_files"] and J.key(data[0])==k,"checkpoint scope")
        prior=dict(ctx,approval_pin=meta["approval_pin"],run_id=meta["run_id"])
        if k in ctx["imports"]:
            prior["imports"]={k:import_record(prior,plans[k],ctx["originals"][k])}
        validate(prior,plans[k],data)
        # Retain original certificate under the previous failure seal. Link the new envelope.
        main,cases,rooms,diag=data
        update=common(ctx,plans[k])
        diag.update(update)
        main.update(update)
        validate(ctx,plans[k],data)
        verified[k]=data
    check(len(verified)==meta["counts"]["completed"] and
          list(verified)==[J.key(p) for p in ctx["plan"][:len(verified)]],"checkpoint prefix")
    return verified


def publish_panel(ctx,dest,c,verified,previous=None):
    prepare_imports(ctx)
    write(dest/"provenance.json",dict(mode=ctx["mode"],input_pin=ctx["origin"],
          approval_sha256=ctx["approval_pin"],bindings=ctx["bindings"],run_id=dest.name,
          original_sources=({"templates":"SYNTHETIC"} if ctx["synthetic"] else
                           read(AUDIT/"source_fingerprints.json")),
          eligibility=({} if ctx["synthetic"] else J.chain(DECISION,AUDIT/"historical_reuse_verification.csv",
                      AUDIT/"smoke_reuse_verification.csv",AUDIT/"excluded_duplicate_mapping.csv")),
          previous_failure=None if not previous else dict(folder=rel(previous[0]),sha256=previous[1])))
    cache=recovery(ctx,*previous) if previous else {}
    required=sum(p["requested_source"]==NEW and J.key(p) not in cache for p in ctx["plan"])
    check(required==ctx["budget"], "attempt count not approved")
    store=dest/"verified_PRIVATE"
    store.mkdir()
    columns=[[] for _ in S.FILES]
    table(dest/"initial_status.csv",[dict(experiment_id=p["experiment_id"],mode=ctx["mode"],
          source=p["requested_source"],status="PENDING") for p in ctx["plan"]])
    for z in ctx["plan"]:
        k=J.key(z)
        branch=z["requested_source"]
        ctx["pending_key"]=k
        log(dest,"START",key=k,source=branch,input_sha256=z["schedule_input_sha256"])
        if k in cache:
            data=cache[k]
            c["recovered"]+=1
            state="RECOVERED"
        elif branch in (HIST,SMOKE):
            data=ctx["imports"][k]
            c["imported_A" if branch==HIST else "imported_B"]+=1
            state="IMPORTED"
        else:
            data=solve(ctx,z,dest,c)
            state="SOLVED"
        log(dest,state,key=k)
        path=store/(str(z["ordinal"])+".json")
        write(path,data)
        log(dest,"PENDING_VERIFICATION",key=k)
        record=read(path)
        validate(ctx,z,record)
        entry=dict(key=k,file=path.relative_to(dest).as_posix(),sha256=sha(path),input=z["schedule_input_sha256"],
                   disposition=state,status="VERIFIED")
        verified.append(entry)
        log(dest,"VERIFIED",**entry)
        c["completed"]+=1
        ctx["pending_key"]=None
        if ctx["synthetic"] and ctx.get("interrupt_synthetic") and state=="SOLVED":
            raise ValueError("SYNTHETIC controlled interruption after verified solve")
        for col,item in zip(columns,record):
            col.extend(item if isinstance(item,list) else [item])
    check(c["completed"]==1200 and c["solver_attempts"]==c["solver_successes"]==c["replays"]==required
          and c["solver_failures"]==c["replay_failures"]==0,"attempt ledger")
    for name,col in zip(S.FILES,columns):
        table(dest/name,col)
    table(dest/"source_inventory.csv",[dict(mode=ctx["mode"],experiment_id=z["experiment_id"],
          source=z["requested_source"],run=z["source_run"] or ctx["run_id"],key=z["original_key"],
          manifest=z["source_manifest_sha256"] or ctx["origin"],input_sha256=z["schedule_input_sha256"],
          disposition=v["disposition"],status=v["status"],checkpoint=v["sha256"])
          for z,v in zip(ctx["plan"],verified)])
    table(dest/"model_budget_pairs.csv",ctx["budgets"])
    table(dest/"scenario_migration.csv",S.migration_summary(ctx["budgets"]))


def full_panel(ctx,dest,verified):
    cells=index_tables(dest)
    check(len(verified)==len(cells)==1200 and set(cells)==ctx["allowed"],"partial schedule")
    maxima=defaultdict(float)
    for z,v in zip(ctx["plan"],verified):
        k=J.key(z)
        cell=cells[k]
        check(tuple(v["key"])==k and text_cell(V.sealed(dest/v["file"],v["sha256"]))==text_cell(cell),
              "checkpoint/table mismatch")
        for label,error in validate(ctx,z,cell).items():
            maxima[label]=max(maxima[label],error)
    check(F.rows(dest/"model_budget_pairs.csv")==[J.as_text(b) for b in ctx["budgets"]]
          and F.rows(dest/"scenario_migration.csv")==[J.as_text(b) for b in S.migration_summary(ctx["budgets"])],
          "budget table")
    return dict(status="PASS",mode=ctx["mode"],experiments=len(cells),cases=sum(len(c[1]) for c in cells.values()),
                rooms=sum(len(c[2]) for c in cells.values()),maxima=dict(maxima),independent=True)


def statistics_panel(ctx,raw):
    # Source-specific certificates were cross-checked above. 29.3 accepts the original
    # solve provenance for Smoke and synthetic fixtures. Keep the actual ledger immutable.
    check(len(raw)==1200 and set(unique(raw))==ctx["allowed"],"partial panel")
    views=[]
    status=[]
    refs={}
    for x in raw:
        check(x["usage"]==ctx["mode"] and x["split"]==("synthetic" if ctx["synthetic"] else "validation")
              and x["run_status"]=="success" and x["replay_status"]=="success","statistics source")
        y=dict(x)
        k=J.key(x)
        source=x["schedule_source"]
        check(source==x["execution_provenance"] and source in ("milp_solve",HIST,SMOKE), "unknown source")
        imported=source!= "milp_solve"
        if imported:
            check(k in ctx["imports"] and J.as_text(ctx["imports"][k][0])==x, "reuse source discrepancy")
        status.append((x["archived_solver_status"] if imported else x["solver_status"],x["replay_status"]))
        if ctx["synthetic"] or source==SMOKE:
            if imported:
                original=ctx["originals"][k][3]
                for f in ("mip_gap","dual_bound","solve_seconds","solver_status","solver_status_code"):
                    y[f]=original[f]
                y.update(milp_called=True,replay_called=True)
            name="synthetic_test" if ctx["synthetic"] else "milp_solve"
            y.update(schedule_source=name,execution_provenance=name)
        elif source==HIST:
            refs[x["source_run_key"]]=y
        views.append(y)
    if not ctx["synthetic"]:
        F.state_for_stats(ctx["mode"],list(unique(raw)),ctx["allowed"],status,E.CONFIG)
    check(all(z==("optimal","success") for z in status),"unsuccessful panel")
    groups,pairs=E.panel(views,"integration" if ctx["synthetic"] else "contract",archive_evidence=refs)
    check([len(ids) for ids,_ in groups]==[50]*4 and len(pairs)==600,"pairing")
    return groups


def stats(ctx,sched,dest,pin,c):
    release=sealed(sched,pin,ctx["mode"])
    check(release["checks"]["independent"] and release["checks"]["experiments"]==1200 and
          release["checks"]["status"]=="PASS" and c["bootstrap_runs"]==0,"statistics gate")
    if not ctx["synthetic"]:
        check(ctx.get("permit") is _FORMAL and release["input_sha256"]==ctx["bindings"],"formal source")
    groups=statistics_panel(ctx,F.rows(sched/S.FILES[0]))
    dest.mkdir()
    c["bootstrap_runs"]+=1
    data,draws=E.estimate_tables(groups,sched.name,pin)
    check(draws.shape==(5,10000,12,4) and np.isfinite(draws).all(), "paired distributions")
    # Persist the deterministic index sequence only after matching the production fingerprints.
    rng=np.random.Generator(np.random.PCG64(E.SEED))
    ix=np.stack([rng.integers(0,len(ids),size=(E.N,len(ids)),dtype=np.int64) for ids,y in groups])
    check(all(E.fingerprint(index)==diag["index_sha256"] for index,diag in zip(ix,data["bootstrap_diagnostics.csv"])),
          "index serialisation")
    for name,values in data.items():
        table(dest/name,[dict(x,usage=ctx["mode"]) for x in values])
    table(dest/"metric_registry.csv",E.METRIC_REGISTRY)
    table(dest/"contrast_registry.csv",E.REGISTRY)
    write(dest/"statistical_configuration.json",E.CONFIG)
    for name,array in (("bootstrap_estimates",draws),("bootstrap_indices_PRIVATE",ix)):
        with (dest/(name+".npy")).open("xb") as f:
            np.save(f,array,allow_pickle=False)
    c.update(bootstrap_estimates=int(draws.size),index_elements=int(ix.size),
             summaries=len(data["experiment_panel_summary.csv"]),contrasts=len(data["paired_list_contrasts.csv"]),
             estimates=len(data["paired_statistics.csv"]),priority=len(data["priority_results.csv"]))
    check((c["summaries"],c["contrasts"],c["estimates"],c["priority"])==(120,9600,240,4),"statistics sizes")


def independent(ctx,sched,dest,pin):
    sealed(sched,pin,ctx["mode"])
    E.check_config(read(dest/"statistical_configuration.json"))
    raw=I.records(sched/S.FILES[0])
    check(len(raw)==1200 and all(x["usage"]==ctx["mode"] for x in raw),"independent source")
    layers,hashes,means,points,replicates=I.reconstruct(raw)
    indices=np.load(dest/"bootstrap_indices_PRIVATE.npy",allow_pickle=False)
    draws=np.load(dest/"bootstrap_estimates.npy",allow_pickle=False)
    check(indices.shape==(4,10000,50) and [I.digest(i) for i in indices]==hashes, "independent draws")
    def get(name):
        data=I.records(dest/(name+".csv"))
        check(all(x.pop("usage")==ctx["mode"] for x in data),"mixed statistical origin")
        return data
    results=get("paired_statistics")
    point,se,ci,diagnostics=I.check_tables(results,get("priority_results"),get("bootstrap_estimate_diagnostics"),
                                          [50]*4+[200],hashes,dict(sha256=pin))
    for kind,file in E.SLICES.items():
        check(get(Path(file).stem)==[x for x in results if x["contrast_type"]==kind],"effect partition")
    summary=I.keyed(get("experiment_panel_summary"),(*S.L[:2],"model","policy","metric"))
    detail=I.keyed(get("paired_list_contrasts"),(*S.L,"contrast_id","metric"))
    check(len(summary)==120 and len(detail)==9600, "independent summaries")
    stages,reported,ref=[],[],[]
    for h,level in enumerate(I.LEVELS):
        if h<4:
            keys,y=layers[h]
            left,right,expected=I.oracle(y)
            observed=np.empty_like(expected)
            for i,k in enumerate(keys):
                for j,label in enumerate(I.IDS):
                    for m,metric in enumerate(I.OUTCOMES):
                        row=detail[k+(label,metric)]
                        I.verify_label(row,j)
                        check(row["source_run_id"]==sched.name and float(row["lhs"])==left[i,j,m]
                              and float(row["rhs"])==right[i,j,m] and row["unit"]=="minutes"
                              and row["difference"]==row["contrast_value"],"list provenance")
                        observed[i,j,m]=float(row["difference"])
            reported.append(observed)
            ref.append(expected)
            stages.append((h,"list",observed))
        else:
            y=np.vstack([v for _,v in layers])
        for j,cell in enumerate(I.CELLS):
            for m,metric in enumerate(I.OUTCOMES):
                row=summary[level+cell+(metric,)]
                v=y[:,j,m]
                check(int(row["n_lists"])==len(y) and all(abs(float(row[f])-x)<=I.TOL for f,x in
                      zip(("mean","median","minimum","maximum","standard_deviation"),
                          (means[h][j,m],np.median(v),min(v),max(v),v.std(ddof=1)))), "summary arithmetic")
        stages.extend([(h,"point",point[h]),(h,"bootstrap",draws[h])])
        for j,label in enumerate(I.IDS):
            for m,metric in enumerate(I.OUTCOMES):
                check(I.digest(draws[h,:,j,m])==diagnostics[level+(label,metric)]["distribution_sha256"],
                      "distribution diagnostics")
    errors=dict(detail=I.errors(np.stack(reported),np.stack(ref)),points=I.errors(point,points),
                bootstrap=I.errors(draws,replicates),standard_errors=I.errors(se,replicates.std(axis=1,ddof=1)),
                endpoints=I.errors(ci,np.stack([I.linear(replicates,p) for p in (.025,.975)])))
    return dict(mode=ctx["mode"],errors=errors,status="PASS",summaries=len(summary),priority=4,
                identities=I.audit_identity(dest,stages),tolerance=I.TOL)

_FORMAL = object()


def check_mode(mode,approval=None):
    check(mode in (SYN,PRE,FORMAL),"TEST and other actions prohibited")
    if mode==FORMAL:
        check(approval is not None and approval.name=="peter_formal_execution.json"
              and approval.parent.parent==BASE and re.fullmatch(r"execution_authority_[0-9]{2}",approval.parent.name),
              "separate formal authorisation required")
    else:
        check(approval is None,"no approval in offline modes")


def scope(version,mode,expected_head,code,lock):
    check(mode==FORMAL and version.get("mode")==mode and version["approval_status"]=="APPROVED"
          and version["authorising_researcher"]=="Peter" and version["scope"]==FORMAL_SCOPE
          and version["split"]=="validation" and version["test_execution_authorised"] is False
          and version["approval_id"].strip() and version["statement"].strip()
          and datetime.fromisoformat(version["approved_at"]).tzinfo is not None, "invalid Peter approval")
    check(version["git_head"]==expected_head and version["executor_sha256"]==code
          and version["input_lock_sha256"]==lock,"version, executor or lock mismatch")


def output_scope(seq):
    check(re.fullmatch("[0-9]{2}",seq) and int(seq)>0, "run suffix")
    return tuple(BASE/(name+"_"+seq) for name in OUTPUT_NAMES)


def protected_output(path):
    check(path.parent==BASE and path.resolve()==path and not path.exists() and not path.is_symlink()
          and not S.git("ls-files","--",rel(path)) and
          "/outputs/**" in S.git("check-ignore","-v",rel(path/"manifest.json")),"unused controlled path")


def permit(args):
    """The pin must be supplied out of band by the approving operator, never read from the draft."""
    path=args.approval_record
    check_mode(args.mode,path)
    seq=path.parent.name[-2:]
    roots=output_scope(seq)
    check(path==path.resolve() and args.output==roots[0] and args.approval_sha256
          and args.approval_sha256==os.environ.get("P29_PETER_APPROVAL_SHA256"),
          "separate approval digest or output lock missing")
    approval=V.sealed(path,args.approval_sha256)
    scope(approval,args.mode,HEAD,sha(SELF),PINS[LOCK])
    check(approval["run_id"]==roots[0].name and approval["authorised_outputs"]==list(map(rel,roots))
          and approval["approved_plan"]==REUSE and approval["configuration"]==J.PROTOCOL
          and approval["formal_execution_authorised"] is True and approval["formal_statistics_authorised"] is True
          and approval["version_receipt"]==sha(REVIEW/"repository_version_receipt.json")
          and approval["plan_sha256"]==PINS[PLAN] and approval["reuse_sha256"]==PINS[DECISION]
          and approval["failure_policy"]==read(LOCK)["failure_policy"]
          and approval["execution_stage"]=="29.5.B" and approval["scope"]==FORMAL_SCOPE
          and approval["mode"]==FORMAL and approval["model_training_authorised"] is False,
          "execution scope")
    version=DEV/"proposed_executor_version.json"
    binding=V.sealed(version,approval["executor_version_sha256"])
    check(binding["code_sha256"]==sha(SELF) and binding["git_head"]==HEAD and
          binding["dependency_digest"]==J.payload_hash(binding["dependencies"])==approval["dependency_digest"] and
          binding["input_lock_sha256"]==PINS[LOCK] and binding["version_receipt"]==approval["version_receipt"]
          and binding["preflight_manifest"]==approval["preflight_manifest"]
          and binding["scientific_configuration"]==J.PROTOCOL, "development binding")
    bind_files(binding["dependencies"])
    acceptance=V.sealed(DEV/"manifest.json",approval["development_manifest_sha256"])
    check(acceptance["status"]=="EXECUTOR_READY_FOR_FORMAL_APPROVAL" and acceptance["git_head"]==HEAD
          and acceptance["output_sha256"][rel(version)]==sha(version),"development acceptance")
    bind_files(acceptance["output_sha256"])
    flight=ROOT/binding["preflight_directory"]
    verified=sealed(flight,approval["preflight_manifest"],PRE)
    check(verified["observed_counts"]==ZERO and verified["checks"]["planned_reuse"]==432 and
          verified["checks"]["planned_new"]==768,"preflight results")
    for folder in roots:
        protected_output(folder)
    prior=None
    existing={p.name for p in BASE.glob("formal_run_*")}
    if seq=="01":
        check(not existing and approval["previous_failure_sha256"] is None and approval["new_attempt_limit"]==768
              and list(map(rel,roots))==read(LOCK)["proposed_destinations"], "duplicate execution")
    else:
        check(existing=={f"formal_run_{n:02d}" for n in range(1,int(seq))} and approval["recovery_authorised"] is True,
              "missing recovery approval")
        folder=output_scope(f"{int(seq)-1:02d}")[0]
        prior=(folder,approval["previous_failure_sha256"])
        failure=V.sealed(folder/"failure.json",prior[1])
        check(not (folder/"manifest.json").exists() and failure["status"]=="BLOCKED"
              and failure["run_id"]==folder.name and failure["stage"]=="schedule","not recoverable")
    return roots,approval,prior


def run(ctx,folders,previous=None):
    sched,statsdir,ind=folders
    t=time.perf_counter()
    c=new_counts()
    checkpoints=[]
    stage="schedule"
    try:
        publish_panel(ctx,sched,c,checkpoints,previous)
        check(len(checkpoints)==1200,"incomplete checkpoints")
        table(sched/"configuration_summary.csv",[dict(mode=ctx["mode"],records=c["completed"],
              risk_lambda=.4,**S.SETTINGS)])
        validation=full_panel(ctx,sched,checkpoints)
        validation["plan_by_source"]=dict(Counter(p["requested_source"] for p in ctx["plan"]))
        validation["approval_sha256"]=ctx["approval_pin"]
        validation["unique_verified_inputs"]=len({tuple(z["key"]) for z in checkpoints})
        write(sched/"scheduling_integrity.json",validation)
        if not ctx["synthetic"]:
            repository()
            bind_files(ctx["bindings"])
        stage="statistics"
        manifest(sched,ctx["mode"],"PASS",c,ctx["bindings"],validation,t)
        pin=sha(sched/"manifest.json")
        start=time.perf_counter()
        stats(ctx,sched,statsdir,pin,c)
        stage="independent"
        audit=independent(ctx,sched,statsdir,pin)
        ind.mkdir()
        write(ind/"independent_statistics.json",audit)
        manifest(statsdir,ctx["mode"],"PASS",c,J.chain(sched/"manifest.json"),audit,start)
        manifest(ind,ctx["mode"],"PASS",c,J.chain(sched/"manifest.json",statsdir/"manifest.json"),audit,t)
        return c,audit
    except Exception as exc:
        # No successful statistics manifest is written for an incomplete panel.
        folder=sched if not (sched/"manifest.json").exists() else (statsdir if not (statsdir/"manifest.json").exists() else ind)
        folder.mkdir(exist_ok=True)
        log(folder,"BLOCKED",stage=stage,error=str(exc),key=ctx.get("pending_key"))
        write(folder/"failure.json",dict(mode=ctx["mode"],status="BLOCKED",stage=stage,reason=str(exc),
              code=sha(SELF),approval_pin=ctx["approval_pin"],run_id=ctx["run_id"],input_pin=ctx["origin"],
              failed_key=ctx.get("pending_key"),approved_attempt_limit=ctx["budget"],
              verified=checkpoints,counts=c,completed_files=E.hashes(folder),elapsed=time.perf_counter()-t))
        raise


def artificial(dest):
    """Expand four published artificial fixtures. Use real 17/18 solutions as archival templates only."""
    fixture_counts=S.counters()
    ctx=dict(mode=SYN,synthetic=True,lists={},subjects={},full={},legacy={},matrix=[],fixtures_A={},fixtures_B={},
             frozen_hash={cohort:"artificial" for cohort in S.phase.COHORTS},approval_pin="SYNTHETIC",
             origin="artificial",budget=768,run_id="schedule",bindings={})
    origins,proof_a,proof_b,overlap={},{},{},set()
    for name in A.FIXTURES:
        group,mapped,legacy,actual=A.fixture(name)
        for m,p in E.CELLS:
            diags=[]
            cell=S.execute_single_schedule(name,m,p,mode="synthetic",counters=fixture_counts,diagnostics=diags)
            A.verify_schedule(*cell,diags[0],*A.expected_input(name,m))
            origins[name,m,p]=(*cell,diags[0])
        for j in range(50):
            l=(*J.listkey(group[0])[:2],"fixture-%02d"%j)
            ctx["lists"][l]=[]
            ids={}
            for row in group:
                old=row["LOG_ID"]
                cid=ids[old]=old+"-"+str(j)
                item=dict(row,LOG_ID=cid,list_id=l[2])
                ctx["lists"][l].append(item)
                ctx["legacy"][cid]=legacy[old]
                ctx["subjects"][cid]=("synthetic-"+cid,actual[old],"synthetic")
                for m in S.MODELS:
                    ctx["full"][m,cid]=dict(mapped[m,old],**item)
            for m,p in E.CELLS:
                z=dict(zip(S.L,l),model=m,policy=p,risk_lambda=.4,n_cases=8,execution_status="PLANNED",
                       experiment_id="art-%04d"%len(ctx["matrix"]),**S.SETTINGS)
                ctx["matrix"].append(z)
                if m!="P1" and j>=2:
                    continue
                k=J.key(z)
                old,detail,rooms,diag=copy.deepcopy(origins[name,m,p])
                for x in (old,*detail,*rooms,diag):
                    x.update(zip(S.L,l))
                for x in detail:
                    x["case_id"]=ids[x["case_id"]]
                ctx["fixtures_A" if m=="P1" else "fixtures_B"][k]=(old,detail,rooms,diag)
                if m=="P1" and j<2:
                    overlap.add(k)
    summaries={l:dict(load_ratio=S.calculate_model_load_ratio([x["reference_p50"] for x in g]))
               for l,g in ctx["lists"].items()}
    ctx["budgets"],_,ctx["pairs"]=S.describe_inputs(ctx["lists"],ctx["full"],ctx["legacy"],summaries)
    plan=[]
    for ordinal,z in enumerate(ctx["matrix"],1):
        k=J.key(z)
        group="A" if k in ctx["fixtures_A"] else "B" if k in ctx["fixtures_B"] else ""
        pin=schedule_pin(ctx,z)
        rec=dict(status="PASS",origin="artificial_"+group,source_run_key="/".join(k),
                 source_manifest=J.payload_hash(ctx["fixtures_"+group][k]),schedule_input_sha256=pin) if group else {}
        if group:
            (proof_a if group=="A" else proof_b)[k]=rec
        plan.append(dict(z,ordinal=ordinal,requested_source={"A":HIST,"B":SMOKE,"":NEW}[group],candidate_group=group,
                         source_run=rec.get("origin",""),source_manifest_sha256=rec.get("source_manifest",""),
                         original_key=rec.get("source_run_key",""),schedule_input_sha256=pin,approval="PENDING_APPROVAL",
                         executed=False))
    plan_check(ctx,plan,proof_a,proof_b,overlap)
    write(dest/"artificial_sources.json",dict(mode=SYN,fixtures=fixture_counts,plans=len(plan),archive_templates=len(origins)))
    return ctx,proof_a,proof_b,overlap

def synthetic(dest):
    started=time.perf_counter()
    ctx,a,b,overlap=artificial(dest)
    tests=[]
    def test(name,fn,expected="REJECT"):
        tick=time.perf_counter()
        try:
            observed=fn()
            diagnostic="computed"
        except (ValueError,KeyError,PermissionError,FileExistsError) as exc:
            observed="REJECT"
            diagnostic=str(exc)
        ok=observed==expected
        tests.append(dict(test_id="B0-%02d"%(len(tests)+1),mode=SYN,description=name,expected=str(expected),
                          observed=str(observed),status="PASS" if ok else "FAIL",diagnostic=diagnostic,
                          seconds=time.perf_counter()-tick))
        log(dest,"CHECK",**tests[-1])
    test("locked six-cell key set",lambda:len(ctx["allowed"]),1200)
    def count(fa,fb):
        left,right=({k:"PASS" for k in x} for x in (a,b))
        if fa:
            left[min(left)]="FAIL_QUALIFICATION"
        if fb:
            right[min(right)]="FAIL_QUALIFICATION"
        return Counter(F.allocation(ctx["allowed"],left,right,overlap,True).values())[NEW]
    for fa,fb,n in ((False,False,768),(True,False,1168),(False,True,800),(True,True,1200)):
        test("whole-group plan A failure=%s B failure=%s"%(fa,fb),lambda:count(fa,fb),n)
    test("no partial A",lambda:import_a(ctx,[z for z in ctx["plan"] if z["requested_source"]==HIST][1:]))
    test("no partial B",lambda:import_b(ctx,[z for z in ctx["plan"] if z["requested_source"]==SMOKE][1:]))
    test("P1 duplication in B",lambda:plan_check(ctx,ctx["plan"],a,{**b,min(a):a[min(a)]},overlap))
    test("duplicate key",lambda:unique(ctx["plan"]+[ctx["plan"][0]]))
    test("matrix gap",lambda:F.validate_matrix(ctx["matrix"][:-1],ctx["lists"]))
    test("source conflict",lambda:plan_check(ctx,[dict(ctx["plan"][0],requested_source="wrong")]+ctx["plan"][1:],a,b,overlap))
    test("changed lambda",lambda:J.key(dict(ctx["plan"][0],risk_lambda=.5)))
    test("unknown model",lambda:F.validate_matrix([dict(ctx["matrix"][0],model="P3")]+ctx["matrix"][1:],ctx["lists"]))
    for field,value in (("turnover",5),("capacity",400),("balance_weight",0),("n_rooms",2)):
        test("changed "+field,lambda:plan_check(ctx,[dict(ctx["plan"][0],**{field:value})]+ctx["plan"][1:],a,b,overlap))
    test("configuration",lambda:E.check_config(dict(E.CONFIG,seed=0)))
    contract=dict(expected_formal_statistics=dict(E.EXPECTED,required_resamples_per_estimate=10000,
        expected_index_elements=2000000,valid_resamples_per_estimate=10000,expected_invalid=0,expected_se=240,
        required_identity_checks="list, stratum, pooled and iteration",primary_metric="total_actual_overtime",
        priority_ids=["M21_FIXED","M21_SPECIFIC","DELTA_P2","I21"]),
        contrast_registry=[J.as_text(x) for x in E.REGISTRY])
    test("full 22-field statistical contract",lambda:verify_stat_contract(contract) is None,True)
    test("incomplete statistical registry",lambda:verify_stat_contract(dict(contract,expected_formal_statistics=E.EXPECTED)))
    test("changed index count",lambda:verify_stat_contract(dict(contract,
             expected_formal_statistics=dict(contract["expected_formal_statistics"],expected_index_elements=80000))))
    test("changed contrast labels",lambda:verify_stat_contract(dict(contract,contrast_registry=[])))
    test("changed lock",lambda:F.sealed_input(dest/"artificial_sources.json","0"*64))
    marker=dest/"artificial_sources.json"
    test("unregistered absolute path",lambda:bind_files({marker.as_posix():sha(marker)},archived_matrix=sha(marker)))
    test("approved relative fixture",lambda:bind_files({rel(marker):sha(marker)}) is None,True)
    test("no approval",lambda:check_mode(FORMAL))
    test("draft is not approval",lambda:check_mode(FORMAL,LOCK.parent/"proposed_formal_approval.json"))
    test("obsolete directory",lambda:check_mode(FORMAL,BASE/"formal_approval_01"/"peter_formal_execution.json"))
    test("test mode",lambda:check_mode("TEST"))
    example=dict(mode=FORMAL,approval_status="APPROVED",authorising_researcher="Peter",scope=FORMAL_SCOPE,
                 split="validation",test_execution_authorised=False,approval_id="fixture",approved_at=J.now(),
                 statement="SYNTHETIC negative only",git_head="fixture",executor_sha256="dummy",input_lock_sha256="fake")
    for field in ("git_head","executor_sha256","input_lock_sha256","approval_status","split","test_execution_authorised"):
        test("negative fixture "+field,lambda:scope(dict(example,**{field:"invalid"}),FORMAL,"fixture","dummy","fake"))
    z=ctx["plan"][0]
    subjects=ctx["subjects"].copy()
    cid=ctx["lists"][J.listkey(z)][0]["LOG_ID"]
    subjects[cid]=("artificial",20,"test")
    test("test patient",lambda:row_scope(dict(ctx,subjects=subjects),z))
    fake_subjects={k:(v[0],v[1],"validation") for k,v in ctx["subjects"].items()}
    unapproved=dict(ctx,mode=FORMAL,synthetic=False,subjects=fake_subjects)
    test("real import without grant",lambda:row_scope(unapproved,z))
    test("no formal solve without grant",lambda:solve(unapproved,next(p for p in ctx["plan"]
          if p["requested_source"]==NEW),dest,new_counts()))
    test("smoke statistics rejected",lambda:statistics_panel(ctx,[dict(x,usage="SMOKE",split="synthetic")
                                                                  for x in ctx["plan"]]))
    test("empty panel",lambda:statistics_panel(ctx,[]))
    test("refuse overwrite",lambda:protected_output(dest))
    # Interruption between verified keys. The same execution machinery resumes the remaining keys.
    paths=tuple(dest/n for n in ("schedule","statistics","independent"))
    broken=dest/"interrupted"
    broken.mkdir()
    trial=dict(ctx,run_id=broken.name,approval_pin="SYNTHETIC_INITIAL",interrupt_synthetic=True)
    test("failure stops at sealed checkpoint",lambda:run(trial,(broken,dest/"no_stats",dest/"no_validation")))
    fail=read(broken/"failure.json")
    test("no partial publication",lambda:not (dest/"no_stats").exists() and not (broken/"manifest.json").exists(),True)
    check(fail["counts"]["solver_successes"]==1 and fail["stage"]=="schedule","failure injection missing")
    test("wrong recovery hash",lambda:recovery(ctx,broken,"0"*64))
    # Negative evidence is separate from the original failure and never rewrites a checkpoint.
    corrupt=dest/"synthetic_bad_recovery"
    corrupt.mkdir()
    write(corrupt/"failure.json",fail)
    test("missing prior checkpoint files",lambda:recovery(ctx,corrupt,sha(corrupt/"failure.json")))
    check(all(t["status"]=="PASS" for t in tests),"pre-execution synthetic failures")
    ctx["budget"]-=fail["counts"]["solver_successes"]
    paths[0].mkdir()
    c,audit=run(ctx,paths,(broken,sha(broken/"failure.json")))
    attempts=[tuple(x["key"]) for d in (broken,paths[0]) for x in
              map(json.loads,(d/"events_PRIVATE.jsonl").read_text("utf-8").splitlines()) if x["event"]=="SOLVER_START"]
    test("no repeated solve after recovery",lambda:len(attempts)==len(set(attempts))==768,True)
    test("recovered exact verified prefix",lambda:c["recovered"]==len(fail["verified"])>0,True)
    test("complete records",lambda:c["completed"],1200)
    test("complete verified archive",lambda:len(ctx["imports"]),432)
    test("contrasts",lambda:c["contrasts"],9600)
    test("summaries",lambda:c["summaries"],120)
    test("estimates",lambda:c["estimates"],240)
    test("draws",lambda:c["bootstrap_estimates"],2400000)
    test("independent CI endpoints",lambda:audit["errors"]["endpoints"]["count"],480)
    test("all independent results",lambda:sum(x["outside"] for x in audit["errors"].values()),0)
    test("formal rejects synthetic source",lambda:sealed(paths[0],sha(paths[0]/"manifest.json"),FORMAL))
    test("partial post-run panel",lambda:statistics_panel(ctx,F.rows(paths[0]/S.FILES[0])[:-1]))
    test("mismatched stored result",lambda:validate(ctx,z,(dict(ctx["imports"][J.key(z)][0],objective=-1),
                                                         *ctx["imports"][J.key(z)][1:])))
    table(dest/"test_results.csv",tests)
    check(all(t["status"]=="PASS" for t in tests),"synthetic failures")
    evidence=dict(total=len(tests),negative=sum(x["expected"]=="REJECT" for x in tests),failures=0,
                  attempts=len(attempts),prior_attempts=fail["counts"],statistical_verification=audit)
    manifest(dest,SYN,"PASS",c,{},evidence,started)
    print(SYN,len(tests),"PASS",len(attempts),"unique synthetic solves")


def regression():
    data=F.rows(DEV/"regression_test_results.csv")
    check([int(x["passed"]) for x in data]==[8,7,13,58,162,124,52] and
          all(x["passed"]==x["tests"] and x["exit"]=="0" and x["mode"]=="SYNTHETIC" and
              sha(ROOT/x["source"])==x["source_sha256"] and sha(ROOT/x["evidence"])==x["sha256"] and
              sha(ROOT/x["log"])==x["log_sha256"] for x in data), "424 tests")
    return sum(int(x["passed"]) for x in data)


def main():
    p=argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument("--mode",choices=(PRE,SYN,FORMAL,"TEST"),required=True)
    p.add_argument("--output",type=lambda x:Path(x).absolute(),required=True)
    p.add_argument("--suite",type=lambda x:Path(x).absolute())
    p.add_argument("--suite-sha256")
    p.add_argument("--approval-record",type=lambda x:Path(x).absolute())
    p.add_argument("--approval-sha256")
    args=p.parse_args()
    check_mode(args.mode,args.approval_record)
    dest=args.output
    start=time.perf_counter()
    if args.mode==FORMAL:
        roots,approval,previous=permit(args)
        # No directory is created before approval, source and output scope checks.
        dest.mkdir()
        try:
            ctx,proof=inspect_inputs(dest)
            check(sha(args.approval_record)==args.approval_sha256 and sha(SELF)==approval["executor_sha256"],
                  "approval or code changed")
            check(approval["configuration"]==J.PROTOCOL and approval["git_head"]==proof["repository"]["verified_head"],
                  "live configuration drift")
            ctx.update(permit=_FORMAL,budget=approval["new_attempt_limit"],approval_pin=args.approval_sha256,
                       bindings=J.chain(LOCK,PLAN,DECISION,PREP/"manifest.json",args.approval_record,SELF,
                                        DEV/"manifest.json"),run_id=dest.name)
            write(dest/"approved_inputs.json",proof)
        except Exception as exc:
            write(dest/"failure.json",dict(status="BLOCKED",stage="inputs",reason=str(exc),counts=ZERO))
            raise
        run(ctx,roots,previous)
        return
    F.reserve(dest,"executor_synthetic_" if args.mode==SYN else "executor_preflight_")
    try:
        if args.mode==SYN:
            synthetic(dest)
            return
        check(args.suite and args.suite.parent==BASE and args.suite.name.startswith("executor_synthetic_"),
              "synthetic acceptance required")
        unit=sealed(args.suite,args.suite_sha256,SYN)
        results=F.rows(args.suite/"test_results.csv")
        check(len(results)==unit["checks"]["total"] and len(results)>=35 and
              all(z["status"]=="PASS" for z in results) and unit["checks"]["attempts"]==768, "test suite")
        counts=regression()
        _,proof=inspect_inputs(dest)
        proof.update(regression=counts,synthetic_tests=len(results),formal_clearance=False,
                     real_execution_authorised=False,test_execution_authorised=False)
        write(dest/"formal_preflight.json",dict(status="PASS",mode=PRE,observed=ZERO,**proof))
        inputs=J.chain(*PINS,SELF,args.suite/"manifest.json",DEV/"regression_test_results.csv",
                       REVIEW/"repository_version_receipt.json")
        manifest(dest,PRE,"PASS",ZERO,inputs,proof,start)
        print(PRE,"PASS",proof["matrix"],proof["planned_reuse"],proof["planned_new"])
    except Exception as exc:
        write(dest/"failure.json",dict(status="BLOCKED",mode=args.mode,reason=str(exc),
              formal_counts=ZERO,seconds=time.perf_counter()-start))
        raise


if __name__=="__main__":
    main()
