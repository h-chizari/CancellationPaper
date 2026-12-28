"""Phase 29.5.A. Offline readiness only. This CLI has no research execution branch."""
import argparse
import copy
import hashlib
import importlib
import itertools
import json
import math
import os
import platform
import sys
import tempfile
import time
from collections import Counter, defaultdict
from importlib.metadata import version
from pathlib import Path

from scipy.optimize._highspy import _core

J = importlib.import_module("29_validate_model_scheduling_system")
S, E, V = J.S, J.E, J.V
check, read, sha, rel, write, table = J.check, J.read, J.sha, J.rel, J.write, J.table
ROOT = S.ROOT
SELF = Path(__file__).resolve()
BASE = S.H / "phase29_execution"
AUDIT = J.AUDIT
RUN, LOCK, VALID = (J.BASE / name for name in ("smoke_execution_01", "smoke_preflight_01", "independent_validation_01"))
REPORTS = ROOT / "Unified_Dataset/reports/phase29_execution"
CLOSE = REPORTS / "Phase_29_4_closure_record.md"
PIN = "88a2e5132b771f613181f28fc90d734e900a6800775fa32330ea71b7c1747e00"
SCRIPTPIN = "8340a350ecc0bedab56bcdefe0d2ea09dd8c7f6dee56e5f062b15c737eae17c8"
INDEX = "8d2a92d67248b40b1d874af1be899dc8f42b0e6d3e34784908c407d5a6b6ff93"
DENIED = dict(**J.LOCKS, formal_execution_authorised=False, formal_reuse_authorised=False,
              git_submission_authorised=False)
ZERO = dict(real_fits=0, new_milp=0, new_replay=0, formal_ingestion=0, formal_records=0,
            formal_statistics=0, formal_bootstrap=0, test_predictions=0, test_evaluations=0, test_scheduling=0)
L = S.L
MODE = "READINESS_ONLY"


def rows(f):
    return list(S.csvrows(f))


def protected():
    parent = V.sealed(AUDIT/"manifest.json", PIN)
    check(parent["status"] == "PASS_READY_FOR_REVIEW" and sha(J.SELF) == SCRIPTPIN
          and sha(AUDIT/"deliverables.csv") == INDEX, "signed-off release")
    prior = parent["output_sha256"]
    check(prior[rel(AUDIT/"deliverables.csv")] == INDEX and len(prior) == 266,
          "parent output count")
    register = AUDIT/"protected_assets.csv"
    check(sha(register) == prior[rel(register)], "parent register")
    original = rows(register)
    hashes = {x["relative_path"]:x["sha256_after"] for x in original}
    check(len(original) == len(hashes) == 1342 and all(x["status"] == "PASS_UNCHANGED"
          and x["sha256_before"] == x["sha256_after"] for x in original), "asset census")
    for path, digest in {**prior, rel(AUDIT/"manifest.json"):PIN}.items():
        check(hashes.setdefault(path, digest) == digest, "conflicting historical pins")
    check(all(V.fingerprint(ROOT, k) == v for k,v in hashes.items()), "asset integrity")
    check(parent["input_sha256"].items() <= hashes.items(), "source bindings")
    return hashes


def verify_state(head, receipt_head, loose, expected):
    check(head == receipt_head and loose == expected, "unapproved version or unregistered workspace")


def repository(workspace, pin):
    files = protected()
    packet = V.sealed(workspace, pin)
    expected = {rel(SELF),rel(CLOSE)}
    check(set(packet["new_local"]) == expected and packet["mode"] == MODE
          and packet["permissions"] == DENIED and packet["parent_pin"] == PIN,
          "workspace scope")
    check(all(V.fingerprint(ROOT, p) == h for p,h in packet["new_local"].items()), "development hash")
    check(all(V.fingerprint(ROOT, p) == h for p,h in packet["gate_inputs"].items()), "registered prerequisites")
    check(packet["gate_inputs"].keys() == {rel(BASE/k) for k in (
        "readiness_01/preparation_authority.json","readiness_01/repository_verification.json",
        "readiness_01/protected_before.csv","synthetic_execution_01/regression_bindings.json")}, "prerequisite scope")
    before = rows(BASE/"readiness_01/protected_before.csv")
    check(len(before)==len(files) and {x["path"]:x["sha256"] for x in before}==files,"baseline disagreement")
    workspace4 = read(AUDIT/"final_workspace_verification.json")
    registration = read(E.WORK/"repository_version_continuity.json")
    state = V.sealed(E.WORK/"repository_state.json", V.STATE_SHA)
    current = read(J.CURRENT)
    parent = V.sealed(E.EXEC/"manifest.json", E.EXECUTION_PIN)
    check(sha(E.RECEIPT)==current["previous_receipt_sha256"]==parent["receipt_sha256"]
          and sha(J.CURRENT)==workspace4["gn"] and sha(E.WORK/"repository_version_continuity.json")
          ==parent["continuity_sha256"], "receipt chain")
    permission = V.sealed(J.SYNC/"peter_commit_approval.json", J.APPROVAL_PIN)
    check(current["approval_ref_sha256"]==J.APPROVAL_PIN and permission["approval_status"]=="APPROVED"
          and read(E.RECEIPT)["verified_head"]==permission["base"],"commit authorisation")
    excluded = {**workspace4["local_only"], **workspace4["excluded"], **packet["new_local"]}
    repo = V.Repository(ROOT)
    verify_state(repo.text("rev-parse","HEAD"),current["verified_head"],repo.untracked(),set(excluded))
    snapshot = read(BASE/"readiness_01/repository_verification.json")
    check(repo.text("branch","--show-current")=="main" and snapshot["live"]["head"]==packet["head"]
          ==current["verified_head"]==repo.text("rev-parse","origin/main")
          and snapshot["origin"]==repo.text("remote","get-url","origin"), "repository reference mismatch")
    frozen = {k:d["sha256"] for k,d in state["snapshot"].items() if k not in V.G_CODE}
    proof = V.verify_version(repo, registration["historical_baseline_head"], registration,
                             parent["continuity_sha256"], frozen, excluded, current)
    J.version_scope(dict(proof,unauthorised_changes=0))
    change = S.sealed_record(S.BASE/"remediation_01/authorised_configuration_change.json",S.CHANGE_SHA)
    names = repo.text("ls-files","-z","--",":(icase)Unified_Dataset/outputs/predictions/*private*").rstrip("\0").split("\0")
    check(set(names)==change["registered_private_files"].keys() and len(names)==11 and
          all(V.digest(repo.git("show",":"+k))==change["registered_private_files"][k]["index_blob_sha256"]
              for k in names), "controlled index")
    return dict(proof,local=packet["new_local"],historical_assets=len(files),registered_private=len(names),
                new_worktree_approval="PENDING_APPROVAL",unauthorised=0)


def verify_records():
    meta, facts = S.inspect_inputs(S.PRED)
    change = S.sealed_record(S.BASE/"remediation_01/authorised_configuration_change.json", S.CHANGE_SHA)
    check(S.protection_status(facts["differences"],{p:sha(ROOT/p) for p in change["registered_private_files"]},
          facts["ignored_private_files"],change)=="PASS_AUTHORISED_CHANGE","original configuration")
    check(S.verify_changed_release(meta)["status"]=="PASS","29.1 independent prediction validation")
    for m in S.MODELS:
        item = read(S.PRED/(m+"_model_manifest.json"))
        check(item["feature_order"] == ["PRIMARY_PROCEDURE_NM"] + (["AGE_YEARS","SEX"] if m=="P2" else [])
              and item["quantiles"]==[.5,.9] and item["prediction_source"]==S.SOURCES[m]
              and [item[k] for k in ("train_n","train_patients","validation_n","validation_patients")]
              ==[40442,26654,8715,5711], "model identity")
        if m == "P0":
            check(item["parameters"]["threshold"]==1, "threshold")
        else:
            check(item["parameters"]==meta["training_protocol"]["parameters"] and item["n_jobs"]==4
                  and item["target_transform"]=="log1p/expm1" and item["crossing_rule"]=="P90=max(P50,P90_RAW)",
                  "matched training protocol")
    E.check_config(E.CONFIG)
    check(E.CONFIG==read(J.OLD_CHECK/"statistical_configuration.json") and
          E.EXPECTED==read(J.OLD_CHECK/"formal_preflight.json")["planned"],"statistical specification")
    return facts


def validate_matrix(matrix, keys):
    check(len(keys)==len(set(keys))==200 and Counter(k[:2] for k in keys)==dict.fromkeys(E.LAYERS,50),
          "invalid strata")
    wanted={(m,*l,p) for m,l,p in itertools.product(S.MODELS,keys,S.POLICIES)}
    check(len(matrix)==1200 and len({z["experiment_id"] for z in matrix})==1200
          and {J.key(z) for z in matrix}==wanted and all(z["execution_status"]=="PLANNED" for z in matrix),
          "incomplete or duplicated matrix")
    cells=Counter((x["model"],x["policy"],*J.listkey(x)[:2]) for x in matrix)
    check(len(cells)==24 and set(cells.values())=={50},"cell counts")
    return wanted


def audit_pair(b, pair, group, mapped, legacy):
    order=[x["LOG_ID"] for x in group]
    m=b["model"]
    qs=[legacy[i] if m=="P1" else S.quantiles(mapped[m,i]) for i in order]
    budget=math.fsum(.4*(hi-lo) for lo,hi in qs)
    ratio=S.calculate_model_load_ratio([lo for lo,_ in qs])
    check(b["model_load_ratio"]==ratio and S.classify_model_scenario(ratio)==b["model_adjusted_scenario"]
          and b["scenario_migration"]==S.migration(b["reference_scenario"],b["model_adjusted_scenario"]),"load")
    for p in S.POLICIES:
        records=pair[p]
        check([x["case_id"] for x in records]==order and len(order)==8,"ordered inputs")
        for x,(lo,hi) in zip(records,qs):
            buf=budget/8 if p=="fixed" else .4*(hi-lo)
            check((x["p50"],x["p90"],x["buffer"],x["planned_duration"])==(lo,hi,buf,lo+buf),
                  "unmatched buffer inputs")
        for col in ("buffer","p50","planned_duration"):
            check(math.isclose(math.fsum(x[col] for x in records),b["total_"+col],
                  abs_tol=S.TOL["budget_atol"],rel_tol=S.TOL["budget_rtol"]), "budget")
    check(b["total_planned_workload"]==b["total_planned_duration"]+100,"workload")


def frozen_inputs():
    subjects=S.validation_source()
    inputs,*_=S.archive.load_archive(S.H/"sensitivity",S.MASTER,S.ORIGINAL,S.LISTS)
    refs,lists,legacy,frozen,summaries=S.load_frozen_case_lists(inputs,subjects)
    full,mapped=S.load_prediction_integration(S.PRED,refs,subjects,frozen)
    matrix=S.load_experiment_matrix(lists)
    validate_matrix(matrix,lists)
    budgets,_,pairs=S.describe_inputs(lists,mapped,legacy,summaries)
    check(len(pairs)==len(budgets)==600 and len(frozen)==len({v[0] for v in frozen.values()})==1600,
          "frozen census")
    for b in budgets:
        k=J.listkey(b)
        audit_pair(b,pairs[b["model"],k],lists[k],mapped,legacy)
    return dict(matrix=matrix,lists=lists,subjects=subjects,frozen=frozen,full=full,mapped=mapped,
                legacy=legacy,pairs=pairs,budgets=budgets)


def verify_smoke_chain():
    approval=read(J.APPROVAL)
    J.assert_approved(approval,J.approval_fields(LOCK,sha(LOCK/"manifest.json"),approval["statement"]))
    for folder,mode,kind in ((LOCK,"PREFLIGHT","selection"),(RUN,"SMOKE","scheduling"),(VALID,"SMOKE","independent")):
        data=J.verify_seal(folder,sha(folder/"manifest.json"),mode,kind)
        check(data["input_sha256"]==data["parent_manifests"] and data["packages"]==J.PACKAGES,"environment")
    check(read(AUDIT/"real_smoke_01_cli.json")["exit_code"]==0 and read(AUDIT/"execution_counters.json")
          ["real_smoke"]["real_retries"]==0 and not list(RUN.glob("*failure*")),"Smoke run lineage")
    check(read(VALID/"scheduling_independent_validation.json")["status"]=="PASS" and
          read(VALID/"replay_independent_validation.json")["status"]=="PASS","independent evidence")
    J.validate_completion(read(VALID/"manifest.json")["observed_counts"],False)
    journal=[json.loads(z) for z in (RUN/"execution_log.jsonl").read_text(encoding="utf-8").splitlines()]
    check(Counter(z["event"] for z in journal)==dict(solver_start=32,solver_success_replay_start=32,cell=48),
          "attempt or event counts")
    cells={tuple(z["key"]):z["record"] for z in journal if z["event"]=="cell"}
    attempts={tuple(z["key"]) for z in journal if z["event"]=="solver_start"}
    check(len(cells)==48 and len(attempts)==32 and attempts=={k for k in cells if k[0]!="P1"} and
          attempts=={J.key(z["diagnostic"]) for z in journal if z["event"]=="solver_success_replay_start"},
          "attempt keys")
    return cells


def audit_smoke_input(x,desired,subject):
    check(x["case_id"]==desired["case_id"] and subject[2]=="validation"
          and float(x["actual_duration"])==subject[1] and
          all(float(x[f])==desired[f] for f in ("p50","p90","buffer","planned_duration")),"exact Smoke inputs")


def audit_smoke_source(row,pin,config):
    check(row["schedule_source"]==row["execution_provenance"]=="milp_solve" and row["split"]=="validation"
          and row["usage"]==J.MARK and row["source_run_id"]==RUN.name and row["source_manifest_sha256"]==pin
          and row["solver_status"]=="optimal" and row["replay_status"]=="success"
          and row["solver_status_code"]=="0" and 0<=float(row["mip_gap"])<=S.SOLVER["max_gap"]
          and all(row[k]==str(v) for k,v in config.items()),"Smoke provenance or configuration")


def schedule_digest(records,subjects):
    return J.payload_hash([[x["case_id"],*(float(x[k]).hex() for k in ("p50","p90","buffer","planned_duration")),
                            float(subjects[x["case_id"]][1]).hex()] for x in records])


def selection_match(local, stored):
    # Use the original 29.4 CSV writer's representation, including the exact decimal rank text.
    check([J.as_text(x) for x in J.select_rows(local)] == stored, "selection metadata")
    return "MATCH"


def certify_smoke(ctx):
    cells=verify_smoke_chain()
    keys=J.selected(ctx["lists"],50)
    matrix=[z for z in ctx["matrix"] if J.listkey(z) in keys]
    expected=J.verify_size(keys,matrix)
    check(set(cells)==expected and rows(LOCK/J.MATRIX_FILE)==matrix, "frozen selection")
    local=dict(ctx,keys=keys,synthetic=False,run_id=RUN.name,origin=sha(LOCK/"manifest.json"),
               frozen_hash={k:sha(p/"manifest.json") for k,p in zip(S.phase.COHORTS,S.LISTS)})
    selection_match(local,rows(LOCK/J.SELECT))
    check(rows(LOCK/J.PROJECT)==[ctx["mapped"][m,x["LOG_ID"]] for k in keys for x in ctx["lists"][k]
          for m in S.MODELS],"full to smoke projection")
    tables=[]
    for filename,n in zip(S.FILES,(1,8,3,1)):
        ix=defaultdict(list)
        for x in S.csvrows(RUN/filename):
            ix[J.key(x)].append(x)
        check(set(ix)==expected and all(len(a)==n for a in ix.values()),"Smoke detail link")
        tables.append(ix)
    output={}
    overlaps=set()
    for z in matrix:
        k=J.key(z)
        (main,),cases,rooms,(diag,)=[ix[k] for ix in tables]
        original=cells[k]
        check([J.as_text(original[0]),[J.as_text(y) for y in original[1]],[J.as_text(y) for y in original[2]],
               J.as_text(original[3])]==[main,cases,rooms,diag],"journal mismatch")
        if z["model"]=="P1":
            check(main["solver_status"]=="not_run" and main["schedule_source"]=="archived_baseline",
                  "historical duplicate")
            overlaps.add(k)
            continue
        audit_smoke_source(main,local["origin"],E.RESOURCES)
        _,records,_=J.cell_info(local,z)
        bycase={y["case_id"]:y for y in cases}
        for row in records:
            cid=row["case_id"]
            audit_smoke_input(bycase[cid],row,ctx["subjects"][cid])
        # Arithmetic-only validator. Never pass P1 here, and never issue a Smoke ticket.
        errors=J.validate_cell(local,z,(main,cases,rooms,diag))
        output[k]=dict(experiment_id=z["experiment_id"],**{f:z[f] for f in S.K},status="PASS",
            origin=RUN.name,source_manifest=sha(RUN/"manifest.json"),source_run_key="/".join(k),
            schedule_input_sha256=schedule_digest(records,ctx["subjects"]),solver_status=diag["solver_status"],
            mip_gap=diag["mip_gap"],source_approval_sha256=sha(J.APPROVAL),exact_input=True,
            passed_independent_check=True,case_rows=len(cases),room_rows=len(rooms),**errors)
    check(Counter((k[0],k[-1]) for k in output)==dict.fromkeys(itertools.product(("P0","P2"),S.POLICIES),8),
          "Smoke model/policy groups")
    return output,overlaps


def allocation(wanted, a, b, overlap, integrity):
    check(integrity is True, "integrity failure blocks all plans")
    check(len(wanted)==1200 and set(a)=={k for k in wanted if k[0]=="P1"} and len(a)==400,
          "Group A key identity")
    check(len(b)==32 and set(b)<=wanted and all(k[0] in ("P0","P2") for k in b)
          and not set(a)&set(b) and len(overlap)==16 and overlap<=set(a), "disjoint reuse population")
    check({("P1",*k[1:]) for k in b}==overlap,"smoke overlap")
    def eligible(group):
        check(all(x in ("PASS","FAIL_QUALIFICATION") for x in group.values()), "unresolved integrity")
        return all(x=="PASS" for x in group.values())
    ok_a,ok_b=eligible(a),eligible(b)
    return {k:("archived_baseline" if ok_a and k in a else "verified_smoke_reuse" if ok_b and k in b
               else "new_schedule_required") for k in wanted}


def historic(ctx, folder):
    prior=[S.BASE/k for k in ("historical_reuse_audit_03","preflight_03","preflight_04",
           "post_commit_"+read(E.RECEIPT)["verified_head"])]
    name="historical_reuse_record_audit.csv"
    parents={rel(d/name):sha(d/name) for d in [*prior,LOCK]}
    check(len(set(parents.values()))==1 and sha(folder/name) in parents.values(), "historical audit drift")
    original=J.ARCHIVE
    runs=J.A.grouped_archive(original)
    matrix={J.key(z):z for z in ctx["matrix"]}
    output={}
    for item in S.csvrows(folder/name):
        l=J.listkey(item)
        k=("P1",*l,item["policy"])
        ix=(*l,item["policy"])
        (main,),cases,rooms,(certificate,)=[t[ix] for t in runs]
        _,records,group=J.cell_info(ctx,matrix[k])
        lookup={z["case_id"]:z for z in cases}
        for x in records:
            audit_smoke_input(lookup[x["case_id"]],x,ctx["subjects"][x["case_id"]])
        check(item["status"]=="PASS" and item["exact_input"]==item["phase25_mapping"]=="True"
              and item["ordered_input_sha256"]==item["archived_input_sha256"] and certificate["solver_status"]=="optimal"
              and main["split"]=="validation" and len(group)==len(cases)==8 and len(rooms)==3
              and float(item["mip_gap"])<=S.SOLVER["max_gap"] and k not in output, "historical candidate")
        output[k]=dict(**item,model="P1",experiment_id=matrix[k]["experiment_id"],risk_lambda=.4,
            source_manifest=sha(original/"manifest.json"),origin=rel(original),
            source_run_key="/".join(["P1",*l,"baseline",item["policy"]]),
            solver_status=certificate["solver_status"],schedule_input_sha256=schedule_digest(records,ctx["subjects"]))
    return output,parents


def state_for_stats(mode, panel, expected, statuses, config):
    # Readiness contract test only. Never creates executable permission.
    check(mode=="FORMAL_VALIDATION" and len(panel)==len(set(panel))==1200 and set(panel)==expected,
          "statistics must start from full formal schedules")
    check(len(statuses)==1200 and all(x==("optimal","success") for x in statuses),"unsuccessful schedule")
    E.check_config(config)


def reject_execution(request):
    check(request=="READ_ONLY","no formal or held-out execution authority")


def sealed_input(path,digest):
    check(path.is_file() and not path.is_symlink() and sha(path)==digest,"locked asset changed")


def synthetic(dest):
    tests=[]
    def run(label,action,expected):
        start=time.perf_counter()
        try:
            actual=action()
            reason="computed"
        except (ValueError,KeyError,RuntimeError) as error:
            actual="REJECT"
            reason=str(error)[:110]
        tests.append(dict(test_id="PREP-%02d"%(len(tests)+1),description=label,expected=expected,
            actual=actual,status="PASS" if actual==expected else "FAIL",seconds=time.perf_counter()-start,
            diagnostic=reason))
    keys=[(*layer,"art-%03d"%i) for layer in E.LAYERS for i in range(50)]
    panel=[dict(zip(L,l),model=m,policy=p,risk_lambda=.4,experiment_id=str(i),execution_status="PLANNED")
           for i,(l,m,p) in enumerate(itertools.product(keys,S.MODELS,S.POLICIES))]
    wanted=validate_matrix(panel,keys)
    raw=[J.key(z) for z in panel]
    selected=set(J.selected(keys,50))
    fixture=dict(keys=sorted(selected),synthetic=True)
    saved=[J.as_text(x) for x in J.select_rows(fixture)]
    run("rank text round trip",lambda:selection_match(fixture,saved),"MATCH")
    run("reject padded or changed rank",lambda:selection_match(fixture,
        [dict(saved[0],canonical_rank="01"),*saved[1:]]),"REJECT")
    a={k:"PASS" for k in wanted if k[0]=="P1"}
    b={k:"PASS" for k in wanted if k[0]!="P1" and k[1:4] in selected}
    duplicate={k for k in a if k[1:4] in selected}
    def fail_one(data,failed):
        data=data.copy()
        if failed:
            data[min(data)]="FAIL_QUALIFICATION"
        return data
    for af,bf,new in [(False,False,768),(True,False,1168),(False,True,800),(True,True,1200)]:
        def count():
            d=allocation(wanted,fail_one(a,af),fail_one(b,bf),duplicate,True)
            return str(sum(x=="new_schedule_required" for x in d.values()))
        run(f"whole-group eligibility failure A={af} B={bf}",count,str(new))
    run("asset damage blocks recomputation",lambda:allocation(wanted,a,b,duplicate,False),"REJECT")
    run("Smoke P1 double count",lambda:allocation(wanted,a,{**b,min(duplicate):"PASS"},duplicate,True),"REJECT")
    run("missing Smoke provenance",lambda:allocation(wanted,a,{},duplicate,True),"REJECT")
    run("unverified candidate",lambda:allocation(wanted,a,{**b,min(b):"UNVERIFIED"},duplicate,True),"REJECT")
    run("unapproved descendant",lambda:verify_state("other","base",set(),set()),"REJECT")
    run("unregistered script",lambda:verify_state("base","base",{"x.py"},set()),"REJECT")
    for op in ("FORMAL_VALIDATION","TEST","SMOKE","STATISTICS"):
        run("unavailable "+op,lambda:reject_execution(op),"REJECT")
    with tempfile.TemporaryDirectory() as d:
        target=Path(d)/"approval.json"
        write(target,dict(permission=False))
        digest=sha(target)
        target.write_text('{"permission":true}',encoding="utf-8")
        run("approval tamper",lambda:V.sealed(target,digest),"REJECT")
        run("changed locked input",lambda:sealed_input(target,digest),"REJECT")
    run("missing cell",lambda:validate_matrix(panel[1:],keys),"REJECT")
    run("duplicate cell",lambda:validate_matrix([panel[1],*panel[1:]],keys),"REJECT")
    sample=dict(case_id="fake",p50=10.,p90=14.,buffer=1.6,planned_duration=11.6)
    for field in ("p50","p90","actual_duration","planned_duration","buffer"):
        run("changed Smoke "+field,lambda:audit_smoke_input(
            {**sample,"actual_duration":13.,field:9.},sample,("art",13.,"validation")),"REJECT")
    run("test subject",lambda:audit_smoke_input(dict(sample,actual_duration=13),sample,("art",13.,"test")),"REJECT")
    x=dict(E.RESOURCES,schedule_source="milp_solve",execution_provenance="milp_solve",split="validation",
           usage=J.MARK,source_run_id=RUN.name,source_manifest_sha256="fixture",solver_status="optimal",
           replay_status="success",solver_status_code="0",mip_gap="0")
    for fld,val in (("capacity",420),("source_run_id",""),("mip_gap",1),("solver_status","failed")):
        run("Smoke "+fld,lambda:audit_smoke_source(J.as_text({**x,fld:val}),"fixture",E.RESOURCES),"REJECT")
    good=[("optimal","success")]*1200
    for bad in [("failed","success"),("optimal","failed")]:
        run("block statistics after "+str(bad),lambda:state_for_stats("FORMAL_VALIDATION",raw,wanted,
                                                                    good[:-1]+[bad],E.CONFIG),"REJECT")
    run("no Smoke distributions",lambda:state_for_stats("SMOKE",raw,wanted,good,E.CONFIG),"REJECT")
    run("incomplete bootstrap input",lambda:state_for_stats("FORMAL_VALIDATION",raw[:48],wanted,good,E.CONFIG),"REJECT")
    run("wrong bootstrap configuration",lambda:state_for_stats("FORMAL_VALIDATION",raw,wanted,good,
                                                               dict(E.CONFIG,seed=9)),"REJECT")
    table(dest/"readiness_test_results.csv",tests)
    check(all(x["status"]=="PASS" for x in tests),"failed readiness tests")
    return dict(total=len(tests),negative=sum(z["expected"]=="REJECT" for z in tests),failure_count=0)


def preflight(args,dest,reuse):
    start=time.perf_counter()
    repo=repository(args.workspace,args.workspace_sha256)
    tests=V.sealed(args.tests/"manifest.json",args.tests_sha256)
    check(tests["mode"]=="SYNTHETIC" and tests["status"]=="PASS" and tests["code_sha256"]==code_hashes()
          and tests["output_sha256"]==E.hashes(args.tests) and tests["checks"]["failure_count"]==0,
          "readiness tests missing")
    regression=read(BASE/"synthetic_execution_01/regression_bindings.json")
    check(regression["total"]==424 and regression["status"]=="PASS" and all(sha(ROOT/p)==h for p,h in
          {**regression["code_sha256"],**regression["output_sha256"]}.items()),"regression evidence")
    facts=verify_records()
    ctx=frozen_inputs()
    checkpoint=time.perf_counter()
    inventory=S.inventory_inputs(S.PRED,reuse)
    check(inventory==read(LOCK/"preflight.json")["checks"]["inputs"],"previous source discrepancy")
    a,prior=historic(ctx,reuse)
    checkpoint2=time.perf_counter()
    b,overlap=certify_smoke(ctx)
    checkpoint3=time.perf_counter()
    wanted=validate_matrix(ctx["matrix"],ctx["lists"])
    selected=allocation(wanted,{k:z["status"] for k,z in a.items()},{k:z["status"] for k,z in b.items()},
                        overlap,True)
    table(reuse/"historical_reuse_verification.csv",list(a.values()))
    table(reuse/"smoke_reuse_verification.csv",list(b.values()))
    table(reuse/"excluded_duplicate_mapping.csv",[dict(experiment_id=a[k]["experiment_id"],
          original="/".join(k),reason="P1 baseline already counted once in A") for k in sorted(overlap)])
    ledger={rel(d):J.chain(*(d/name for name in (*S.FILES,"manifest.json"))) for d in (J.ARCHIVE,RUN)}
    write(reuse/"source_fingerprints.json",dict(**ledger,prior_cross_checks=prior))
    decision=dict(group_a=len(a),group_b=len(b),all_or_nothing=True,planned_counts=Counter(selected.values()),
                  excluded_smoke_p1=len(overlap),actual_reuse=0,planned_new_records=sum(
                  s=="new_schedule_required" for s in selected.values()),cache_enabled=False,
                  stage="CANDIDATE_PLAN_ONLY",approval_required=True,smoke_statistics_reusable=False,**DENIED)
    write(reuse/"reuse_decision.json",decision)
    plan=[]
    for i,z in enumerate(ctx["matrix"],1):
        k=J.key(z)
        records=J.cell_info(ctx,z)[1]
        pin=schedule_digest(records,ctx["subjects"])
        candidate=a.get(k,b.get(k,{}))
        check(not candidate or candidate["schedule_input_sha256"]==pin,"candidate lineage")
        plan.append(dict(ordinal=i,**z,requested_source=selected[k],candidate_group="A" if k in a else
                         "B" if k in b else "",source_run=candidate.get("origin",""),
                         source_manifest_sha256=candidate.get("source_manifest",""),
                         original_key=candidate.get("source_run_key",""),schedule_input_sha256=pin,
                         approval="PENDING_APPROVAL",executed=False))
    table(dest/"formal_execution_plan.csv",plan)
    check(rows(dest/"formal_execution_plan.csv")==[J.as_text(x) for x in plan],"plan persistence")
    pins=J.chain(args.workspace,args.tests/"manifest.json",AUDIT/"manifest.json",J.CURRENT,J.APPROVAL,
                 LOCK/"manifest.json",RUN/"manifest.json",VALID/"manifest.json",BASE/"synthetic_execution_01/regression_bindings.json")
    pins.update(J.inputs())
    duration=dict(input_verification=checkpoint-start,historical_audit_including_source_checks=checkpoint2-checkpoint,
                  smoke_audit=checkpoint3-checkpoint2)
    seal(reuse,"REUSE_AUDIT",pins,decision,checkpoint)
    pins.update(J.chain(reuse/"manifest.json"))
    check(repository(args.workspace,args.workspace_sha256)==repo,"workspace changed")
    status=dict(status="PASS",mode=MODE,source=inventory,release_binding=facts,repo=repo,
                prior_regression=regression["total"],additional_tests=tests["checks"],timings=duration,
                decision=decision,scientific_configuration=J.PROTOCOL,planned_formal=E.EXPECTED,
                matrix_sha256=sha(J.MATRIX),execution_plan_sha256=sha(dest/"formal_execution_plan.csv"),
                observed=ZERO,**DENIED)
    write(dest/"formal_preflight.json",status)
    seal(dest,MODE,pins,decision,start)
    print(decision["planned_counts"],"Formal execution remains locked")


def code_hashes():
    return {**J.file_bindings(),**J.chain(SELF,*S.S.glob("29_*.py"))}


def seal(folder,mode,parents,checks,start):
    outputs=E.hashes(folder)
    write(folder/"manifest.json",dict(schema_version=1,phase="29.5.A",run_id=folder.name,status="PASS",
          created_at=J.now(),mode=mode,git_head=S.git("rev-parse","HEAD"),cli=sys.argv,
          packages=dict(J.PACKAGES,lightgbm=version("lightgbm"),os=platform.platform(),git=S.git("--version"),
                        highs=[_core.HIGHS_VERSION_MAJOR,_core.HIGHS_VERSION_MINOR,_core.HIGHS_VERSION_PATCH]),
          code_sha256=code_hashes(),input_sha256=parents,parent_manifests={k:h for k,h in parents.items()
          if k.endswith("manifest.json")},output_sha256=outputs,
          rows={k:len(rows(folder/k)) for k in outputs if k.endswith(".csv")},
          approval_ref=sha(BASE/"readiness_01/preparation_authority.json"),configuration=J.PROTOCOL,
          checks=checks,seconds=time.perf_counter()-start,observed_counts=ZERO,failures=[],
          limitations=["preparation only","no formal experiment release"],**DENIED))


def reserve(path,prefix):
    check(path and path.parent==BASE and path==path.resolve() and path.name.startswith(prefix)
          and not path.exists() and not S.git("ls-files","--",rel(path))
          and "/outputs/**" in S.git("check-ignore","-v",rel(path/"manifest.json")), "unused controlled directory")
    path.mkdir()


def main():
    parser=argparse.ArgumentParser(allow_abbrev=False)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--synthetic-checks",action="store_true")
    mode.add_argument("--preflight-only",action="store_true")
    for k in ("output","reuse-output","workspace","tests"):
        parser.add_argument("--"+k,type=lambda p:Path(p).absolute(),required=k=="output")
    parser.add_argument("--workspace-sha256")
    parser.add_argument("--tests-sha256")
    args=parser.parse_args()
    t=time.perf_counter()
    reserve(args.output,"readiness_tests_" if args.synthetic_checks else "formal_preflight_")
    try:
        if args.synthetic_checks:
            results=synthetic(args.output)
            seal(args.output,"SYNTHETIC",{},results,t)
            print(results)
        else:
            reject_execution("READ_ONLY")
            reserve(args.reuse_output,"reuse_audit_")
            preflight(args,args.output,args.reuse_output)
    except Exception as exc:
        write(args.output/"failure.json",dict(status="BLOCKED",error_type=type(exc).__name__,
              reason=str(exc),elapsed=time.perf_counter()-t,counts=ZERO,**DENIED))
        raise


if __name__=="__main__":
    main()
