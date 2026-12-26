"""Arithmetic validation for 29.2. No optimizer or replay invocation in archive checks."""
import argparse
import csv
import hashlib
import importlib
import itertools
import json
import math
import os
import subprocess
import sys
import tempfile
import time
import traceback
from collections import Counter, defaultdict
from pathlib import Path
from unittest.mock import patch

P = importlib.import_module("29_prediction_to_scheduling")
if __name__ == "__main__":
    sys.modules[P.API] = sys.modules[__name__]


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def records(filename):
    with filename.open(encoding="utf-8-sig",newline="") as stream:
        yield from csv.DictReader(stream)


def minutes(left,right):
    error = abs(float(left)-right)
    check(error<=1e-7, "minute inconsistency")
    return error


def exact(left,right):
    check(float(left)==right and math.isfinite(right),"historical input not exact")


def verify_schedule(summary, cases, rooms, diag, expected, observed, *, historical=False):
    """Expected is a frozen input-order sequence of (case key, P50, P90)."""
    n=len(expected)
    check(len(cases)==n==int(summary["n_cases"]) and len(rooms)==3, "detail cardinality")
    check(len({x[0] for x in expected})==n and set(observed)=={x[0] for x in expected}, "input key")
    check(len({z["case_id"] for z in cases})==n and {z["case_id"] for z in cases}==set(observed),
          "case assignment")
    check({int(z["room_id"]) for z in rooms}=={1,2,3} and
          all(int(z["room_id"]) in (1,2,3) for z in cases), "room")
    check(summary["policy"] in ("fixed","case_specific") and str(summary["pair_complete"])=="True","policy")
    check(summary["configuration"]=="baseline" and summary["allocation_mode"]=="optimised" and
          float(summary["turnover"])==20 and float(summary["balance_weight"])==.1 and
          float(summary["risk_lambda"])==.4,"protocol")
    if historical:
        check(summary["model"]=="P1" and summary["split"]=="validation" and summary["schedule_source"]=="milp",
              "historical origin")
    else:
        check(summary["split"]=="synthetic" and summary["schedule_source"]=="synthetic_test" and
              int(summary["n_rooms"])==3 and float(summary["capacity"])==480 and
              summary["sequencing"]=="input_order","synthetic origin")
    for key in diag:
        check(diag[key]==summary[key],"diagnostic alignment")
    for detail in [*cases,*rooms]:
        check(all(detail[k]==summary[k] for k in (("model","cohort","scenario","list_id","policy","split",
              "configuration","turnover","balance_weight","risk_lambda","allocation_mode") if historical else P.K)),
              "detail metadata")
    check(diag["solver_status"]=="optimal" and int(diag["solver_status_code"])==0 and
          diag["run_status"]=="success" and not diag["failure_stage"] and not diag["failure_reason"],
          "missing optimal evidence")
    gap,bound,seconds = (float(diag[k]) for k in ("mip_gap","dual_bound","solve_seconds"))
    check(0<=gap<=1e-8 and math.isfinite(bound) and 0<=seconds<math.inf,"solver fields")
    # Sum per-case products in the prescribed historical order. Check the formula separately.
    widths = [hi-lo for _,lo,hi in expected]
    check(all(0<lo<=hi<math.inf for _,lo,hi in expected), "quantile range")
    total=math.fsum(.4*w for w in widths)
    check(math.isclose(total,.4*math.fsum(widths),abs_tol=1e-8,rel_tol=1e-12),"sum widths")
    ranks={cid:i for i,(cid,_,_) in enumerate(expected)}
    errors=[]
    def match(data, **values):
        for field,num in values.items():
            errors.append(minutes(data[field],num))
    base=math.fsum(lo for _,lo,_ in expected)
    if historical:
        ratio=(base+100)/1440
        match(summary,baseline_predicted_workload=base+100,predicted_workload=base+100,
              predicted_load_ratio=ratio,baseline_load_ratio=ratio)
        check(summary["scenario"]==summary["adjusted_scenario"] and summary["scenario_changed"]=="False",
              "archive strata")
    elif n==8:
        match(summary,total_width=math.fsum(widths),mean_width=math.fsum(widths)/8,
              model_load_ratio=(base+100)/1440,planned_load_ratio=(base+total+100)/1440)
    finishes, actuals, starts, simulated, delays = [],[],[],[],[]
    for room in rooms:
        seq=sorted((x for x in cases if int(x["room_id"])==int(room["room_id"])),key=lambda x:int(x["sequence"]))
        check(len(seq)==int(room["n_cases"]),"room census")
        last=-1
        end=done=0.
        for j,x in enumerate(seq,1):
            cid=x["case_id"]
            i=ranks[cid]
            check(i>last and int(x["sequence"])==j and int(x.get("case_order",i+1))==i+1,"input order")
            last=i
            _,lo,hi=expected[i]
            buf=total/n if summary["policy"]=="fixed" else .4*(hi-lo)
            duration=lo+buf
            for field,number in (("p50",lo),("p90",hi),("buffer",buf),("planned_duration",duration)):
                exact(x[field],number)
            tau=20. if j>1 else 0.
            start=end+tau
            actual=max(start,done+tau)
            end=start+duration
            check(0<observed[cid]<math.inf,"observed duration")
            done=actual+observed[cid]
            match(x,planned_start=start,planned_end=end,actual_duration=observed[cid],
                  actual_start=actual,actual_end=done,start_delay=actual-start)
            check(float(x["actual_start"])>=float(x["planned_start"]) and
                  float(x["start_delay"])>=0,"early start")
            starts.append(start)
            simulated.append(actual)
            delays.append(actual-start)
        match(room,planned_finish=end,actual_finish=done,planned_overtime=max(0,end-480),
              actual_overtime=max(0,done-480),planned_unused_capacity=max(0,480-end),
              actual_unused_capacity=max(0,480-done))
        finishes.append(end)
        actuals.append(done)
    check(sum(v>0 for v in finishes)==min(n,3),"used rooms")
    ot=sum(max(0,v-480) for v in finishes)
    idle=sum(max(0,480-v) for v in finishes)
    span=max(finishes)
    load=span-min(finishes)
    objective=ot+.25*idle+.5*span+.1*load
    match(summary,total_p50=base,total_buffer=total,total_planned_duration=base+total,
          total_planned_workload=base+total+20*max(0,n-3),planned_overtime=ot,planned_unused_capacity=idle,
          planned_makespan=span,planned_load_gap=load,mean_planned_start=math.fsum(starts)/n,
          mean_start_delay=math.fsum(delays)/n,total_start_delay=math.fsum(delays),
          mean_actual_start=math.fsum(simulated)/n,actual_makespan=max(actuals),
          total_actual_overtime=sum(max(0,v-480) for v in actuals),
          total_actual_unused_capacity=sum(max(0,480-v) for v in actuals))
    objerr=abs(float(summary["objective"])-objective)
    check(objerr<=1e-5+1e-8*abs(objective) and objerr<=1e-7, "objective reconstruction")
    check(abs(bound-objective)<=1e-5+1e-8*abs(objective),"dual discrepancy")
    return dict(max_arithmetic_error=max(errors),objective_error=objerr,
                dual_abs_error=abs(float(summary["objective"])-bound),mip_gap=gap)


def grouped_archive(folder):
    tables=[]
    for filename in P.FILES:
        by=defaultdict(list)
        for row in records(folder/filename):
            if row["configuration"]=="baseline":
                key=tuple(row[field] for field in ("cohort","scenario","list_id","policy"))
                by[key].append(row)
        tables.append(by)
    return tables


def verify_mapping(old,linked):
    check(len(old)==len(linked)==4,"four tables")
    for pos,(original,copy) in enumerate(zip(old,linked)):
        def identify(x):
            return x.get("case_id",x.get("room_id","single"))
        links={identify(x):x for x in copy}
        check(len(original)==len(copy)==len(links),"mapping cardinality")
        for row in original:
            x=links[identify(row)]
            check(x["schedule_source"]=="archived_baseline" and float(x["capacity"])==480
                  and x["sequencing"]=="input_order","mapping source")
            if pos in (0,3):
                check(x["solver_status"]=="not_run" and float(x["solve_seconds"])==0 and
                      all(not x[z] for z in ("solver_status_code","mip_gap","dual_bound")),"not_run mapping")
            for field,value in row.items():
                if field=="schedule_source":
                    continue
                name="archived_"+field if field in P.archive.SOLVER_FIELDS else field
                if x[name]!=value:
                    check(field not in ("case_id","list_id","model","cohort","policy","scenario"),"mapped key")
                    minutes(x[name],float(value))


def historical_status(results):
    return ("ELIGIBLE_PENDING_SYSTEM_ACCEPTANCE" if len(results)==400 and all(x["status"]=="PASS" for x in results)
            else "BLOCKED_PENDING_EVIDENCE")


def check_protocol(config, prediction_pin):
    check(config["prediction_sha256"]==prediction_pin, "prediction hash")
    check(config["model"]=="P1" and config["split"]=="validation" and config["risk_lambda"]==.4 and
          config["capacity"]==480 and config["rooms"]==3 and config["time_limit"]==60,"archive protocol")


def floating_audit(lists,legacy,full):
    original={x["LOG_ID"]:x for x in records(P.ORIGINAL)}
    selected={x["LOG_ID"]:x for group in lists.values() for x in group}
    metrics={}
    for i,q in enumerate(["P50","P90"]):
        ref="reference_"+q.lower()
        names=("original_text_vs_list_text","original_vs_panel","original_vs_list",
               "list_vs_21","panel_vs_21")
        data={name:[] for name in names}
        for key,x in selected.items():
            raw=original[key][q]
            source=float(raw)
            panel=float(full["P1",key][q])
            frozen=float(x[ref])
            actual=legacy[key][i]
            for name,delta in zip(names,[int(raw!=x[ref]),abs(source-panel),abs(source-frozen),
                                         abs(frozen-actual),abs(panel-actual)]):
                data[name].append(delta)
        metrics[q]={k:dict(different=sum(y!=0 for y in v),maximum=max(v)) for k,v in data.items()}
        check(metrics[q]["original_vs_panel"]["different"]==0 and
              metrics[q]["original_vs_list"]["different"]==(171 if i==0 else 125),"float provenance")
    # Numerical sensitivity of parsing only. No plan, assignment or replay is generated.
    def durations(group, source, fixed):
        vals=[source(x["LOG_ID"]) for x in group]
        specific=[.4*(hi-lo) for lo,hi in vals]
        common=math.fsum(specific)/len(group)
        return [lo+(common if fixed else buf) for (lo,_),buf in zip(vals,specific)]
    impact={}
    for policy in ("fixed","case_specific"):
        diffs=[]
        for group in lists.values():
            first=durations(group,lambda cid:P.quantiles(full["P1",cid]),policy=="fixed")
            second=durations(group,legacy.__getitem__,policy=="fixed")
            diffs.append([abs(v-w) for v,w in zip(first,second)])
        impact[policy]=dict(changed_lists=sum(any(z) for z in diffs),
                changed_durations=sum(v>0 for z in diffs for v in z),max_abs=max(map(max,diffs)))
    return dict(n=1600,columns=metrics,unadapted_panel_vs_historical_duration=impact,
                pandas=P.pd.__version__,prediction_sha256=P.sha(P.ORIGINAL),
                frozen_sha256=[P.sha(p/"case_lists_PRIVATE.csv") for p in P.LISTS],
                first_read="20 pandas default float parser, exact equality with frozen list via float(text)",
                second_read="21 pandas default parser on frozen list, then 24 case_order and 19",
                comparison="csv.DictReader and Python float on archived 24 text, no rounding",
                adapter="P1 scheduling uses second parse, reference uses frozen text, P0/P2 use panel floats",
                per_input_evidence="historical_reuse_record_audit.csv")


def audit_archive(path,lists,legacy,subjects,pairs,full,matrix,a24,a25):
    check_protocol(a24,P.sha(P.ORIGINAL))
    first=grouped_archive(P.H/"sensitivity/experiment")
    second=grouped_archive(P.H/"extended_sensitivity")
    candidates={tuple(x[k] for k in (*P.L,"policy")) for x in matrix if x["model"]=="P1"}
    check(len(candidates)==400 and all(set(z)==candidates for z in first+second),"baseline keys")
    fp=floating_audit(lists,legacy,full)
    results=[]
    for key in sorted(candidates):
        group=lists[key[:3]]
        expected=[(x["LOG_ID"],*legacy[x["LOG_ID"]]) for x in group]
        observed={cid:subjects[cid][1] for cid,_,_ in expected}
        old=[d[key] for d in first]
        later=[d[key] for d in second]
        evidence=dict(cohort=key[0],reference_scenario=key[1],list_id=key[2],policy=key[3],
                      status="FAIL",failure="",exact_input=False,n_cases=0,n_rooms=0,
                      max_arithmetic_error=None,objective_error=None,dual_abs_error=None,mip_gap=None,
                      ordered_input_sha256="",archived_input_sha256="",phase25_mapping=False)
        try:
            main,cases,rooms,diag=old
            check(len(main)==len(diag)==1,"summary key")
            order={x["case_id"]:x for x in cases}
            inputs=pairs["P1",key[:3]][key[3]]
            def fingerprint(rows):
                values=[[float(row[c]).hex() for c in ("p50","p90","buffer","planned_duration")] for row in rows]
                return hashlib.sha256(json.dumps(values,separators=(",",":")).encode()).hexdigest()
            evidence["ordered_input_sha256"]=fingerprint(inputs)
            evidence["archived_input_sha256"]=fingerprint([order[cid] for cid,_,_ in expected])
            check(evidence["ordered_input_sha256"]==evidence["archived_input_sha256"],"MILP inputs")
            evidence.update(exact_input=True,n_cases=len(cases),n_rooms=len(rooms))
            evidence.update(verify_schedule(main[0],cases,rooms,diag[0],expected,observed,historical=True))
            verify_mapping(old,later)
            ranked={cid:i for i,(cid,_,_) in enumerate(expected,1)}
            check(all(ranked[x["case_id"]]==int(x["case_order"]) for x in later[1]), "case order mapping")
            evidence.update(phase25_mapping=True,status="PASS")
        except (KeyError,ValueError,TypeError,IndexError) as exc:
            evidence["failure"]=str(exc) if type(exc) is ValueError and len(str(exc))<40 else type(exc).__name__
        results.append(evidence)
    P.table(path/"historical_reuse_record_audit.csv",results)
    fp.update(exact_schedule_inputs=sum(z["exact_input"] for z in results),records_checked=len(results))
    P.write(path/"floating_point_input_audit.json",fp)
    status=historical_status(results)
    passed=sum(x["status"]=="PASS" for x in results)
    maxima={k:max((v[k] for v in results if v[k] is not None),default=None)
            for k in ("objective_error","dual_abs_error","max_arithmetic_error","mip_gap")}
    P.write(path/"historical_reuse_eligibility.json",dict(status=status,technical_only=True,
            formal_reuse=0,formal_execution_allowed=False,source="Phase 24 baseline",corroboration="25 only",
            manifest_sha256=P.sha(P.H/"sensitivity/experiment/manifest.json"),
            reported_runner_sha256=a24["runner_sha256"],versions=a25["archive_code_differences"],
            passed=passed,failed=len(results)-passed,maxima=maxima,
            conditional_new_records=800 if passed==400 else None,
            scope="Archive certificate and arithmetic only. No fresh solver certification."))
    return status


# Deterministic, hand-set integer examples. No real input is used to construct these fixtures.
FIXTURES=("ref_low","ref_high","ind_low","ind_high")
SMALL={"one":[80], "two":[90,600], "three":[30,250,375], "enumerate":[36,77,252,132,310,405]}


def fixture(name):
    check(name in FIXTURES or name in SMALL,"unapproved fixture")
    number=FIXTURES.index(name) if name in FIXTURES else 0
    cohort=P.phase.COHORTS[number//2]
    ref=P.BANDS[1+number%2]
    # The same synthetic list number occurs in the two cohorts.
    length=SMALL.get(name,[115+11*i+number//2+45*(number%2) for i in range(8)])
    group,model_rows,original,actual=[],{}, {}, {}
    for j,v in enumerate(length,1):
        cid=f"fixture-{name}-{j}"
        width=15+7*(j%4)
        row=dict(LOG_ID=cid,case_order=str(j),list_id="fixture-"+ref,cohort=cohort,reference_scenario=ref,
                 reference_p50=str(v),reference_p90=str(v+width))
        group.append(row)
        original[cid]=(float(v),float(v+width))
        actual[cid]=float(v+(80 if j%2 else -20))
        for model,offset,extra in (("P0",-24,6),("P1",0,0),("P2",30,24)):
            lo=v+offset
            hi=lo+width+extra
            model_rows[model,cid]=dict(**row,MODEL=model,P50=str(lo),P90=str(hi),
                    P90_RAW="" if model=="P1" else str(hi),CROSSING="False",
                    crossing_source="derived_full_zero" if model=="P1" else "case_level_raw",
                    PREDICTION_SOURCE=P.SOURCES[model])
    return group,model_rows,original,actual


def expected_input(name,model):
    group,mapped,_,actual=fixture(name)
    return [(cid,float(mapped[model,cid]["P50"]),float(mapped[model,cid]["P90"])) for cid in actual],actual


def exhaustive(name,summary):
    inp,_=expected_input(name,"P1")
    d=[lo+.4*(hi-lo) for _,lo,hi in inp]
    best=math.inf
    for assignment in itertools.product(range(3),repeat=len(d)):
        if len(set(assignment))!=min(len(d),3):
            continue
        loads=[sum(t for t,r in zip(d,assignment) if r==room)+20*max(0,assignment.count(room)-1)
               for room in range(3)]
        best=min(best,sum(max(x-480,0)+.25*max(480-x,0) for x in loads)
                 +.5*max(loads)+.1*(max(loads)-min(loads)))
    check(abs(float(summary["objective"])-best)<=1e-5+1e-8*abs(best),"exhaustive optimum")
    return abs(float(summary["objective"])-best)


def synthetic_keys():
    return {(m,cohort,sc,"fixture-"+sc,.4,policy) for m,cohort,sc,policy in
            itertools.product(P.MODELS,P.phase.COHORTS,P.BANDS[1:3],P.POLICIES)}


def verify_artifacts(path):
    batches=[]
    for file in P.FILES:
        groups=defaultdict(list)
        for x in records(path/file):
            key=(x["model"],x["cohort"],x["reference_scenario"],x["list_id"],float(x["risk_lambda"]),x["policy"])
            groups[key].append(x)
        check(groups.keys()==synthetic_keys(),"synthetic coverage")
        batches.append(groups)
    max_error=0.
    for key in synthetic_keys():
        main,cases,rooms,diag=[batch[key] for batch in batches]
        check(len(main)==len(diag)==1,"summary completeness")
        name=FIXTURES[P.phase.COHORTS.index(key[1])*2+P.BANDS.index(key[2])-1]
        expected,actual=expected_input(name,key[0])
        ref={x[0]:x[1:] for x in expected_input(name,"P1")[0]}
        for z in cases:
            check((float(z["reference_p50"]),float(z["reference_p90"]))==ref[z["case_id"]],"reference output")
        stats=verify_schedule(main[0],cases,rooms,diag[0],expected,actual)
        max_error=max(max_error,stats["max_arithmetic_error"],stats["objective_error"])
    for filename,size in [("configuration_summary.csv",24),("model_budget_summary.csv",12),
                          ("workload_migration_summary.csv",48)]:
        check(len(list(records(path/filename)))==size,"aggregate count")
    return max_error


def audit_synthetic_manifest(path):
    meta=P.read(path/"synthetic_execution_manifest.json")
    check(meta["mode"]=="synthetic" and meta["status"]=="PASS" and not meta["real_execution_authorised"],
          "synthetic release type")
    check(all(P.sha(path/f)==v for f,v in meta["output_sha256"].items()),"synthetic digest")
    return verify_artifacts(path)


def authorisation_tests(path, test, link, change):
    # A fixed, artificial approval with its own precomputed test-vector digest.
    # No production pin, research file or Git reference is replaced for positive tests.
    registry = {f"unit/{i}_PRIVATE.csv": {"sha256": hashlib.sha256(bytes([i])).hexdigest()}
                for i in range(11)}
    sample = dict(change_id="P29.2-CONFIG-001", approval_status="APPROVED",
                  storage_and_sharing_authorisation="CONFIRMED_BY_PETER",
                  scope="phase29.2.R/preflight-only", relative_file_path="Unified_Dataset/.gitignore",
                  previous_sha256="1"*64, approved_current_sha256="2"*64, actual_verified_sha256="2"*64,
                  previous_git_head="3"*40, current_verified_git_head="5"*40, relevant_commits=["4"*40,"5"*40],
                  configuration_history=[{"commit": n*40} for n in "345"], registered_private_files=registry)
    data = json.dumps(sample, sort_keys=True, separators=(",",":")).encode()
    fixture_sha = "ee8c988b17f0474271d8d5f75932c57b67dbf6756b7cc7edf9a002a2efc2aba6"
    delta = dict(path=P.CONFIG_PATH, expected="1"*64, observed="2"*64)
    tracked = {name:item["sha256"] for name,item in registry.items()}
    with tempfile.TemporaryDirectory(dir=path) as tmp:
        approved = Path(tmp)/"fixture.json"
        approved.write_bytes(data)
        invalid = Path(tmp)/"corrupt.json"
        invalid.write_bytes(data.replace(b"APPROVED", b"REVOKED"))

        def gate(changes=None, files=None, source=approved):
            record = P.sealed_record(source,fixture_sha) if source else None
            return P.protection_status([delta] if changes is None else changes,
                                       tracked if files is None else files, False, record)

        test("AUTH","unchanged protected history",lambda:
             P.protection_status([],{},True)=="PASS_UNCHANGED")
        test("AUTH","authorised delta",lambda:gate()=="PASS_AUTHORISED_CHANGE")
        test("AUTH","missing approval",lambda:gate(source=None),"protected input")
        test("AUTH","wrong path",lambda:gate([dict(delta,path=".gitignore")]),"asset change")
        test("AUTH","wrong previous hash",lambda:gate([dict(delta,expected="7"*64)]),"asset change")
        test("AUTH","wrong current hash",lambda:gate([dict(delta,observed="7"*64)]),"asset change")
        test("AUTH","altered record",lambda:gate(source=invalid),"approval fingerprint")
        for name in ("extra/.gitignore","frozen/predictions.csv","frozen/case_lists.csv","archive/schedule.csv"):
            test("AUTH","unauthorised change "+name,lambda:gate([delta,dict(delta,path=name)]),"asset change")
        test("AUTH","all registered names and hashes",lambda:
             gate(files=dict(reversed(list(tracked.items()))))=="PASS_AUTHORISED_CHANGE")
        test("AUTH","new tracking",lambda:gate(files={**tracked,"unit/extra_PRIVATE.csv":"6"*64}),
             "unregistered prediction")
        test("AUTH","no real MILP",lambda:P.execute_single_schedule(
            "ref_low","P1","fixed",mode="validation",counters=P.counters(),diagnostics=[]),"Phase 29.2")
        test("AUTH","no test execution",lambda:P.execution_gate("test"),"Phase 29.2")
        test("AUTH","changed registered bytes",lambda:gate(files={**tracked,"unit/0_PRIVATE.csv":"7"*64}),
             "unregistered prediction")
        test("AUTH","synthetic record cannot authorise production",
             lambda:P.sealed_record(approved,P.CHANGE_SHA),"approval fingerprint")
        test("AUTH","no test predictions",lambda:link(change(split="test")),"validation only")
        with patch.object(P,"git",return_value="9"*40):
            test("AUTH","later HEAD rejected",lambda:P.verify_change_repository(
                P.sealed_record(approved,fixture_sha),dict(git_head="3"*40)),"repository drift")


def continuity_tests(test):
    """Build a disposable DAG using only hand-written artificial text.

    Expected changes are calculated from independent in-memory trees. No real
    repository, identity, authorisation, prediction or case is used as a fixture.
    """
    V = P.continuity
    with tempfile.TemporaryDirectory(prefix="p29-git-") as tmp:
        root = Path(tmp).resolve()
        check(not root.is_relative_to(P.ROOT), "fixture must be outside research repository")
        env = {k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)

        def fixture_git(*args, data=None):
            return subprocess.run(["git", "-C", str(root), *args], input=data, check=True,
                                  env=env, capture_output=True).stdout.decode().strip()

        fixture_git("init", "-q", "--template=", "-b", "main")
        fixture_git("config", "core.autocrlf", "false")
        primary = "Unified_Dataset/scripts/29_demo.py"
        report = "Unified_Dataset/reports/phase29_scheduling/demo.md"
        collab = "Joint_Experiments/qian_example.py"
        registered = "predictions/existing_PRIVATE.csv"
        original = {name: name+" artificial" for name in
                    (P.CONFIG_PATH, registered, "frozen.csv", "predictions.csv", "schedule.csv", "manifest.json")}
        trees, parents, commands = {}, {}, []

        def commit(number, previous, additions):
            trees[number] = {**(trees[previous[0]] if previous else {}), **additions}
            parents[number] = previous
            commands.extend([f"commit refs/heads/c{number}", f"mark :{number}",
                             "committer Fixture <example@example.invalid> 1000000000 +0000", "data 4", "demo"])
            for j, parent in enumerate(previous):
                commands.append(("merge" if j else "from") + f" :{parent}")
            for name, body in additions.items():
                commands.extend(["M 100644 inline "+name, "data "+str(len(body.encode())), body])
            commands.append("")

        commit(1, [], original)
        commit(2, [1], {primary:"artificial source"})
        commit(3, [2], {report:"artificial report"})
        commit(4, [1], {collab:"artificial collaboration"})
        commit(5, [3,4], {collab:trees[4][collab]})
        commit(6, [], {"foreign.md":"unrelated"})
        for number, name in enumerate(("frozen.csv","predictions.csv","schedule.csv","manifest.json",
                                       P.CONFIG_PATH,"extra_PRIVATE.csv",registered), 7):
            commit(number, [1], {name:"modified"})
        commit(14, [3,7], {})  # final diff hides an unapproved side-branch edit
        commit(15, [3], {primary:"authorised revision"})
        commit(16, [3], {"sample.csv":"unknown content"})
        fixture_git("fast-import","--quiet",data=("\n".join(commands)+"\ndone\n").encode())
        ids = {int(x.split()[1][1:]):x.split()[0] for x in
               fixture_git("for-each-ref","--format=%(objectname) %(refname:short)").splitlines()}
        repo = V.Repository(root)
        def pin(body):
            return hashlib.sha256(body.encode()).hexdigest()

        def changes(left, right):
            return [dict(path=k, change="M" if k in trees[left] else "A", mode="100644",
                         before_sha256=pin(trees[left][k]) if k in trees[left] else None,
                         after_sha256=pin(v)) for k,v in sorted(trees[right].items()) if trees[left].get(k)!=v]

        record = dict(schema_version=1,historical_baseline_head=ids[1],current_verified_head=ids[1],
                      verification_status="PASS_ORIGINAL_BASELINE", version_approval="PENDING_VERSION_APPROVAL",
                      research_execution_authorised=False,test_execution_authorised=False,changed_file_inventory=[])
        raw = json.dumps(record,sort_keys=True)
        record_sha = pin(raw)
        frozen = {k:pin(v) for k,v in original.items()}
        def reviewed(number):
            graph = {}
            def visit(n):
                if n == 1 or n in graph:
                    return
                graph[ids[n]] = {ids[p]:changes(p,n) for p in parents[n]}
                for parent in parents[n]:
                    visit(parent)
            visit(number)
            final = changes(1,number)
            return dict(schema_version=1,approval_status="APPROVED",authorising_researcher="Peter",
                        approval_evidence="ARTIFICIAL TEST ONLY",scope="reviewed-version/preflight-only",
                        historical_baseline_head=ids[1],verified_head=ids[number],continuity_sha256=record_sha,
                        research_execution_authorised=False,test_execution_authorised=False,
                        reviewed_range=dict(commits=graph,final_tree=final),reviewed_aggregate_sha256={},
                        worktree_sha256={i["path"]:i["after_sha256"] for i in final})

        def switch(n):
            fixture_git("symbolic-ref","HEAD",f"refs/heads/c{n}")
            fixture_git("read-tree","HEAD")
            for name in set().union(*trees.values()):
                path = root/name
                if name in trees[n]:
                    path.parent.mkdir(exist_ok=True, parents=True)
                    path.write_bytes(trees[n][name].encode())
                elif path.is_file():
                    path.unlink()

        def validate(n, receipt=None, start=None, modify=None, workspace=record, seal=record_sha):
            switch(n)
            if modify:
                modify()
            return V.verify_version(repo,start or ids[1],workspace,seal,frozen,{},receipt)

        def passing(n):
            return validate(n,reviewed(n))["status"] == "PASS_VERIFIED_DESCENDANT"

        def registered_submission():
            pending = [dict(z,worktree_sha256=z["after_sha256"]) for z in changes(1,3)]
            workspace = dict(record,changed_file_inventory=pending)
            seal = pin(json.dumps(workspace,sort_keys=True))
            def prepare():
                for item in pending:
                    file = root/item["path"]
                    file.parent.mkdir(parents=True,exist_ok=True)
                    file.write_bytes(trees[3][item["path"]].encode())
            before = validate(1,workspace=workspace,seal=seal,modify=prepare)
            after = validate(3,dict(reviewed(3),continuity_sha256=seal),workspace=workspace,seal=seal)
            return before["approval"]=="PENDING_VERSION_APPROVAL" and after["status"]=="PASS_VERIFIED_DESCENDANT"

        def case(title, fn, reject=None):
            test("GIT",title,fn,reject)

        case("approved baseline",lambda:validate(1)["status"]=="PASS_ORIGINAL_BASELINE")
        case("registered multi-commit range",lambda:validate(3,reviewed(3))["checked_commits"]==2)
        case("unrelated root",lambda:validate(6),"merge-base")
        case("missing baseline object",lambda:validate(2,start="f"*40),"rev-parse")
        case("approved research code",lambda:passing(2))
        case("approved report and pending inventory",lambda:registered_submission())
        missing = reviewed(3)
        del missing["reviewed_range"]["commits"][ids[2]]
        case("unregistered intermediate commit",lambda:validate(3,missing),"unregistered commit")
        for n,name in enumerate(("data","prediction","schedule","manifest"),7):
            case("frozen "+name,lambda:validate(n,reviewed(n)),"frozen asset")
        case("pinned configuration",lambda:passing(4) and V.fingerprint(root,P.CONFIG_PATH)==frozen[P.CONFIG_PATH])
        case("unapproved configuration",lambda:validate(11,reviewed(11)),"invalid path")
        case("new restricted asset",lambda:validate(12,reviewed(12)),"controlled or unreviewed")
        case("registered prediction content",lambda:validate(13,reviewed(13)),"frozen asset")
        invalid = root/".git"/"damaged.json"
        invalid.write_bytes((raw+" ").encode())
        case("damaged continuity record",lambda:V.sealed(invalid,record_sha),"continuity fingerprint")
        case("missing descendant approval",lambda:validate(3),"missing version approval")
        case("approved two-parent merge",lambda:validate(5,reviewed(5))["parent_edges"]==5)
        case("hidden frozen edit in merged branch",lambda:validate(14,reviewed(14)),"frozen asset")
        case("worktree drift",lambda:validate(3,reviewed(3),modify=lambda:(root/report).write_bytes(b"other")),
             "dirty worktree")
        case("no real MILP",lambda:P.execute_single_schedule(
            "ref_low","P1","fixed",mode="validation",counters=P.counters(),diagnostics=[]),"Phase 29.2")
        case("no Test",lambda:P.execution_gate("test"),"Phase 29.2")
        case("staged drift",lambda:validate(3,reviewed(3),modify=lambda:fixture_git("read-tree",ids[2])),
             "dirty worktree")
        case("wrong receipt binding",lambda:validate(3,dict(reviewed(3),continuity_sha256="0"*64)),
             "version approval scope")
        case("unlabelled data file",lambda:validate(16,reviewed(16)),"controlled or unreviewed")
        case("approved source revision",lambda:passing(15))
        bad_edge = reviewed(5)
        del bad_edge["reviewed_range"]["commits"][ids[5]][ids[4]]
        case("missing merge edge",lambda:validate(5,bad_edge),"unregistered commit")
        case("unregistered loose file",lambda:validate(3,reviewed(3),
             modify=lambda:(root/"loose.md").write_bytes(b"new")),"unregistered workspace")


def run_tests(path):
    start=time.perf_counter()
    results=[]
    live,small=P.counters(),P.counters()
    diagnostics,examples=[],[]
    tables={k:[] for k in P.FILES}
    worst={}
    def test(section,title,fn,reason=None):
        timer=time.perf_counter()
        try:
            value=fn()
            passed=not reason and bool(value)
            got="verified" if value else "false"
            evidence=str(value) if type(value) in (float,int) else "assertion"
        except Exception as exc:
            got=str(exc)[:140]
            passed=isinstance(exc,(PermissionError,ValueError,FileExistsError)) and bool(reason) and reason in got
            evidence=type(exc).__name__+" L"+str(traceback.extract_tb(exc.__traceback__)[-1].lineno)
        results.append(dict(test_id=f"{section}-{1+sum(x['test_id'].startswith(section+'-') for x in results):02d}",
            description=title,expected=reason or "verified",actual=got,status="PASS" if passed else "FAIL",
            runtime_seconds=time.perf_counter()-timer,diagnostic_evidence=evidence))
    group,project,legacy,actual=fixture("ref_low")
    refs={x["LOG_ID"]:x for x in group}
    keys=list(refs)
    patients={k:("subject"+k,actual[k],"validation") for k in refs}
    frozen={k:v[:2] for k,v in patients.items()}
    original={k:dict(P50=v[0],P90=v[1]) for k,v in legacy.items()}
    projections=list(project.values())
    panel=[{k:v for k,v in x.items() if k not in (*P.L,"case_order","reference_p50","reference_p90")}
           for x in projections]
    def link(rows=panel,proj=projections,subjects=patients,bindings=frozen):
        return P.validate_model_provenance(rows,proj,refs,subjects,bindings)
    def change(**kw):
        return [dict(panel[0],**kw),*panel[1:]]
    def detail(**kw):
        return [dict(projections[0],**kw),*projections[1:]]
    with tempfile.TemporaryDirectory(dir=path) as tmp:
        folder=Path(tmp)
        for name,data in [(P.PANEL,panel),(P.PROJECTION,projections)]:
            P.table(folder/name,data)
        P.write(folder/"manifest.json",dict(phase="29.1",mode="formal",status="PASS",
                output_sha256={k:P.sha(folder/k) for k in (P.PANEL,P.PROJECTION)}))
        code=P.sha(folder/"manifest.json")
        test("A","artificial prediction contract",lambda:P.validate_prediction_manifest(folder,code))
        test("A","wrong manifest digest",lambda:P.validate_prediction_manifest(folder,"bad"),"fingerprint")
        (folder/P.PANEL).write_bytes(b"fake fixture")
        test("A","prediction bytes altered",lambda:P.validate_prediction_manifest(folder,code),"output digest")
    test("A","relative and absolute CLI paths",lambda:P.rel(os.path.relpath(path))==P.rel(path))
    test("A","unordered prediction keys",lambda:link(panel[::-1]))
    test("A","missing model",lambda:link([x for x in panel if x["MODEL"]!="P0"]),"incomplete")
    test("A","duplicate",lambda:link(panel+panel[:1]),"duplicate")
    test("A","missing case",lambda:link(panel[1:]),"incomplete")
    test("A","extra case",lambda:link(panel+[dict(panel[0],LOG_ID="outside")]),"incomplete")
    test("A","wrong partition",lambda:link(change(split="train")),"validation only")
    test("A","conflicting patient",lambda:link(bindings={**frozen,keys[0]:("wrong",actual[keys[0]])}),"patient link")
    test("A","wrong duration",lambda:link(bindings={**frozen,keys[0]:(patients[keys[0]][0],10)}),"duration link")
    test("A","reference corruption",lambda:link(proj=detail(reference_p90="7")),"reference link")
    test("A","model value corruption",lambda:link(proj=detail(P90="7")),"model link")
    test("A","wrong order",lambda:link(proj=detail(case_order="8")),"reference link")
    test("A","cohort namespaces",lambda:len({k[1:4] for k in synthetic_keys()})==4)
    test("A","wrong reference stratum",lambda:P.validate_reference_provenance(
        {k:dict(v,reference_scenario="overloaded") for k,v in refs.items()},patients,original),"reference load")
    test("A","wrong prediction origin",lambda:link(change(PREDICTION_SOURCE="alien")),"prediction source")
    test("A","patient reuse",lambda:P.validate_reference_provenance(refs,
         {**patients,keys[0]:patients[keys[1]]},original),"overlap")
    test("A","frozen value changed",lambda:P.validate_reference_provenance(
         {**refs,keys[0]:dict(group[0],reference_p50="0")},patients,original),"frozen")
    test("A","invalid raw evidence",lambda:link(change(CROSSING="True")),"raw quantile")
    test("A","missing projection",lambda:link(proj=projections[1:]),"projection keys")

    def policies(widths=(0,20,100),lam=.4):
        return P.build_matched_buffer_policies([P.buffers.Prediction(str(i),10,10+w)
                                                 for i,w in enumerate(widths)],lam)
    def modelbudget(m):
        return P.construct_schedule_inputs(m,group,project,legacy,.95)[0]
    test("B","fixed uniform",lambda:[r["buffer"] for r in policies()["fixed"]]==[16]*3)
    test("B","specific vector",lambda:[r["buffer"] for r in policies()["case_specific"]]==[0,8,40])
    test("B","matched sums",lambda:all(sum(x["buffer"] for x in policies()[w])==48 for w in P.POLICIES))
    test("B","matched durations",lambda:all(sum(x["planned_duration"] for x in policies()[w])==78 for w in P.POLICIES))
    test("B","unequal cross-model budget",lambda:len({modelbudget(m)["total_buffer"] for m in P.MODELS})==3)
    test("B","zero lambda",lambda:policies(lam=0)["fixed"]==policies(lam=0)["case_specific"])
    test("B","zero width",lambda:policies([0,0])["total_buffer"]==0)
    test("B","equal widths",lambda:policies([5,5])["fixed"]==policies([5,5])["case_specific"])
    test("B","no cap on extreme width",lambda:policies([1e10,0])["fixed"][1]["planned_duration"]>1e9)
    for label,lo,hi in [("zero P50",0,1),("crossed",2,1),("NaN",math.nan,9),("Inf",1,math.inf)]:
        test("B",label,lambda:P.build_matched_buffer_policies([P.buffers.Prediction("a",lo,hi)]),"finite")
    for lam in [-.1,1.1,math.nan]:
        test("B","invalid lambda "+str(lam),lambda:policies(lam=lam),"lambda")
    for i,value in enumerate((.8,1.,1.2)):
        for tag,t,band in [("before",math.nextafter(value,0),i),("at",value,1 if i==0 else i),
                           ("after",math.nextafter(value,2),i+1)]:
            test("C",f"{tag} {value}",lambda:P.classify_model_scenario(t)==P.BANDS[band])
    test("C","100 minutes turnover",lambda:P.calculate_model_load_ratio([150]*8)==1300/1440)
    test("C","lower and higher shifts",lambda:{modelbudget(m)["scenario_migration"] for m in P.MODELS}
         =={"lower","stable","higher"})
    test("C","original stratum retained",lambda:all(modelbudget(m)["reference_scenario"]=="ordinary" for m in P.MODELS))
    def no_outcome():
        x=modelbudget("P1")
        with patch.dict(actual,{k:5000 for k in keys}):
            return modelbudget("P1")==x
    test("C","outcomes excluded from load",no_outcome)

    def integrate():
        for name,m,w in itertools.product(FIXTURES,P.MODELS,P.POLICIES):
            summary,cases,rooms=P.execute_single_schedule(name,m,w,mode="synthetic",counters=live,diagnostics=diagnostics)
            live["experiment_records"]+=1
            for f,vals in zip(P.FILES,([summary],cases,rooms,[diagnostics[-1]])):
                tables[f].extend(vals)
        P.validate_complete_experiment(tables,synthetic_keys())
        return live["successful_solves"]==24 and live["replays"]==24
    test("D","24 synthetic solves including ordinary and overloaded",integrate)
    def mini(name):
        out,cc,rr=P.execute_single_schedule(name,"P1","case_specific",mode="synthetic",counters=small,diagnostics=examples)
        small["experiment_records"]+=1
        verify_schedule(out,cc,rr,examples[-1],*expected_input(name,"P1"))
        worst[name]=exhaustive(name,out)
        return True
    for name in SMALL:
        test("D","exhaustive allocation "+name,lambda:mini(name))
    def deny_solver():
        fake=type("Failed",(),dict(status=1,message="time limit",mip_gap=.8,mip_dual_bound=9))()
        calls=P.counters()
        log=[]
        with patch.object(P.opt,"optimize_schedule",side_effect=P.opt.ScheduleSolveError(fake)):
            try:
                P.execute_single_schedule("one","P1","fixed",mode="synthetic",counters=calls,diagnostics=log)
            except P.opt.ScheduleSolveError:
                P.table(path/"injected_failure_diagnostics.csv",log)
                return calls["failed_solves"]==1 and not calls["replays"] and log[0]["solver_status_code"]==1
        return False
    test("D","mocked time limit retained, no replay",deny_solver)
    for issue in (dict(status="feasible"),dict(mip_gap=.01),dict(mip_gap=-.1),dict(dual_bound=math.nan)):
        test("D","reject "+str(issue),lambda:P.valid_solver({**dict(status="optimal",mip_gap=0.,
             dual_bound=200.,objective=200.),**issue}),"solver certificate")

    if live["experiment_records"]==24:
        # Select an artificial P1 cell with an occupied room sequence.
        nominal=next(x for x in tables[P.FILES[0]] if x["model"]=="P1" and x["policy"]=="fixed")
        def same(x):
            return all(x[k]==nominal[k] for k in P.K)
        blocks=[[x for x in tables[k] if same(x)] for k in P.FILES]
        def copy_blocks():
            return [[dict(x) for x in block] for block in blocks]
        def mutated(which,field,value=None,hist=False):
            root,cases,rooms,diags=copy_blocks()
            row=(root,cases,rooms,diags)[which][0]
            if hist:
                for item in root+cases+rooms+diags:
                    item.update(scenario="ordinary",split="validation",configuration="baseline",
                                turnover=20,balance_weight=.1,allocation_mode="optimised",schedule_source="milp")
                for item in root:
                    item.update(baseline_predicted_workload=item["total_p50"]+100,
                       predicted_workload=item["total_p50"]+100,baseline_load_ratio=item["model_load_ratio"],
                       predicted_load_ratio=item["model_load_ratio"],adjusted_scenario="ordinary",scenario_changed="False")
            if field:
                row[field]=row[field]+1 if value is None else value
                if which==0 and field in diags[0]:
                    diags[0][field]=row[field]
            return verify_schedule(root[0],cases,rooms,diags[0],*expected_input("ref_low","P1"),historical=hist)
        for field in ("planned_start","planned_end","actual_start","actual_end","start_delay","actual_duration"):
            test("D","case "+field,lambda:mutated(1,field),"minute")
        for field in ("planned_finish","actual_finish","planned_overtime","actual_overtime",
                      "planned_unused_capacity","actual_unused_capacity"):
            test("D","room "+field,lambda:mutated(2,field),"minute")
        for field in ("planned_makespan","planned_load_gap","actual_makespan","total_start_delay","mean_actual_start"):
            test("D","summary "+field,lambda:mutated(0,field),"minute")
        test("D","objective",lambda:mutated(0,"objective"),"objective")
        test("D","sequence gap",lambda:mutated(1,"sequence",22),"input order")
        test("D","incomplete allocation",lambda:mutated(1,"case_id","foreign"),"case assignment")
        test("D","inconsistent turnover",lambda:mutated(0,"turnover",30),"protocol")
        test("E","valid artificial historical row",lambda:mutated(0,None,hist=True))
        config=dict(model="P1",split="validation",risk_lambda=.4,capacity=480,rooms=3,time_limit=60,
                    prediction_sha256="fixture")
        test("E","historical hash",lambda:check_protocol(config,"wrong"),"prediction hash")
        test("E","historical capacity",lambda:check_protocol(dict(config,capacity=420),"fixture"),"protocol")
        for field,v in [("risk_lambda",.9),("turnover",0),("balance_weight",.5)]:
            test("E","historical "+field,lambda:mutated(0,field,v,True),"protocol")
        test("E","wrong planned input",lambda:mutated(1,"planned_duration",hist=True),"not exact")
        test("E","invalid historical status",lambda:mutated(0,"solver_status","failed",True),"optimal")
        test("E","historical excessive gap",lambda:mutated(0,"mip_gap",.01,True),"solver fields")
        test("E","historical nonfinite bound",lambda:mutated(0,"dual_bound",math.inf,True),"solver fields")
        test("E","historical incorrect bound",lambda:mutated(0,"dual_bound",1.,True),"dual discrepancy")
        test("E","invalid room",lambda:mutated(1,"room_id",4,True),"room")
        test("E","invalid replay",lambda:mutated(1,"actual_start",hist=True),"minute")
        test("E","missing record",lambda:historical_status([{"status":"PASS"}]*399)=="BLOCKED_PENDING_EVIDENCE")
        test("E","no partial reuse",lambda:historical_status([{"status":"PASS"}]*399+[{"status":"FAIL"}])
             =="BLOCKED_PENDING_EVIDENCE")
        test("E","missing mapping",lambda:verify_mapping(blocks,blocks[:3]),"four tables")
        def parsing():
            from io import StringIO
            text="0.1234567890123456789"
            parsed=P.pd.read_csv(StringIO("P50\n"+text+"\n")).P50.iloc[0]
            return float(text)!=parsed and abs(float(text)-parsed)<1e-10
        test("E","CSV round trip vs pandas default",parsing)
        def adapted():
            shifted=dict(legacy)
            lo,hi=shifted[keys[0]]
            shifted[keys[0]]=(math.nextafter(lo,0),hi)
            p1=P.build_model_case_list(group,project,"P1",shifted)
            p2=P.build_model_case_list(group,project,"P2",shifted)
            return (p1[0].p50==shifted[keys[0]][0]!=lo and p2[0].p50==lo+30
                    and float(group[0]["reference_p50"])==lo)
        test("E","adapter preserves two distinct source layers",adapted)
        test("E","adapter rejects material source change",lambda:P.build_model_case_list(
            group,project,"P1",{**legacy,keys[0]:(1.,2.)}),"P1 adapter")
        test("E","reject single ULP duration",lambda:mutated(1,"planned_duration",
             math.nextafter(blocks[1][0]["planned_duration"],math.inf),True),"not exact")
        def broken(i,delta):
            broken_tables=dict(tables)
            values=tables[P.FILES[i]]
            broken_tables[P.FILES[i]]=values[:-1] if delta<0 else values+values[:1]
            return P.validate_complete_experiment(broken_tables,synthetic_keys())
        for i,k,reason in [(0,-1,"incomplete"),(0,1,"duplicate experiment"),(1,-1,"missing case_id"),
                            (2,-1,"missing room_id"),(3,-1,"incomplete")]:
            test("F",f"invalid cardinality {P.FILES[i]} {k}",lambda:broken(i,k),reason)
        def reject_failed():
            with tempfile.TemporaryDirectory(dir=path) as tmp:
                data={**tables,P.FILES[0]:[dict(tables[P.FILES[0]][0],run_status="failed"),*tables[P.FILES[0]][1:]]}
                try:
                    P.publish_schedule_artifacts(Path(tmp),data,synthetic_keys(),live,start)
                except ValueError:
                    return not list(Path(tmp).iterdir())
            return False
        test("F","failed run never published",reject_failed)
    test("F","output exists",lambda:P.reserve(path),"new local output")
    test("F","no validation execution",lambda:P.execution_gate("validation"),"Phase 29.2")
    test("F","no test panel",lambda:link(change(split="test")),"validation only")
    test("F","no next phase",lambda:P.execution_gate("29.4"),"Phase 29.2")
    test("F","real file cannot be a fixture",lambda:fixture("clinical.csv"),"unapproved fixture")
    if live["experiment_records"]==24:
        def publication():
            dest=path/"integration"
            dest.mkdir()
            P.publish_schedule_artifacts(dest,tables,synthetic_keys(),live,start)
            worst["independent_minutes"]=audit_synthetic_manifest(dest)
            return True
        test("F","artificial end-to-end publish and independently re-read",publication)
        def reject_manifest():
            with tempfile.TemporaryDirectory(dir=path) as tmp:
                dest=Path(tmp)/"manifest.json"
                P.write(dest,P.read(path/"integration/synthetic_execution_manifest.json"))
                return P.validate_prediction_manifest(dest.parent,P.sha(dest))
        test("F","synthetic cannot be formal",reject_manifest,"formal prediction only")
    authorisation_tests(path, test, link, change)
    continuity_tests(test)
    P.table(path/"unit_test_results.csv",results)
    if diagnostics or examples:
        P.table(path/"solver_diagnostics.csv",diagnostics+examples)
    P.table(path/"runtime_diagnostics.csv",[dict(step=z["test_id"],seconds=z["runtime_seconds"]) for z in results])
    failures=[x["test_id"] for x in results if x["status"]!="PASS"]
    counts={k:live[k]+small[k] for k in live}
    checks=dict(integration=live,small=small,passed=len(results)-len(failures),failed=len(failures),
                errors=worst,simulated_failure_injections=1,diagnostic_label=P.LABEL)
    meta=P.manifest(path,"synthetic","FAIL" if failures else "PASS",start,counts=counts,
                    checks=checks,failures=failures)
    meta["output_sha256"].update({f.relative_to(path).as_posix():P.sha(f) for f in
                                  (path/"integration").glob("*") if f.is_file()})
    P.write(path/"manifest.json",meta)
    print(checks,failures)
    return int(bool(failures))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-unit-tests",action="store_true",required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    return run_tests(P.reserve(args.output))


if __name__=="__main__":
    sys.exit(main())

