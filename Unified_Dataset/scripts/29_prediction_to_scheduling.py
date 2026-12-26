"""Phase 29.2. Only built-in artificial fixtures can reach the scheduler.
Real CLI modes are read-only inspections. No authorisation switch for real solves.
"""
import argparse
import csv
import hashlib
import importlib
import itertools
import json
import math
import subprocess
import sys
import time
import traceback
import warnings
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import scipy

archive = importlib.import_module("25_extended_sensitivity")
phase = archive.phase
opt, replay, buffers = phase.opt, phase.replay, phase.buffers
ROOT = Path(__file__).resolve().parents[2]
U = ROOT / "Unified_Dataset"
S = U / "scripts"
OUT = U / "outputs"
H = OUT / "scheduling"
BASE = H / "phase29_framework"
INTEGRATION = OUT / "predictions/phase29_integration"
PRED = INTEGRATION / "route_c_master_01"
INDEX = INTEGRATION / "route_c_acceptance_01/deliverables.csv"
DESIGN = OUT / "phase29_design"
MASTER = U / "data/processed/master_cohort_v1_with_split.csv"
ORIGINAL = OUT / "predictions/lightgbm_P1_scheduling/validation_predictions_PRIVATE.csv"
LISTS = [H / "case_lists" / name for name in phase.COHORTS]
PANEL, PROJECTION = "model_predictions_PRIVATE.csv", "case_list_predictions_PRIVATE.csv"
PINS = {"manifest.json": "a6053ff04f4dd6cf5c10e1dfd38cdd217480cdc8771742a00ac65a1640be46a6",
        PANEL: "ccdcb5d59e6f1dee774dc479388f09d1c5ff890ec5b8edbfc2f6aa87ed776ee0",
        PROJECTION: "10db44d3102a97c98bf3394bd1e93ce42e687b190474f9f82082b3b6d748edb3"}
INDEX_SHA = "83eaf9cf84c4146d5daecb74a0d7e2472f8fa191a9cc255d8571b76936e5d557"
MODELS = ("P0", "P1", "P2")
SOURCES = dict(zip(MODELS, ("phase26_master", "scheduling_original", "matched_rebuild")))
POLICIES = ("fixed", "case_specific")
BANDS = ("below_ordinary", "ordinary", "overloaded", "above_overloaded")
L = ("cohort", "reference_scenario", "list_id")
K = ("model", *L, "risk_lambda", "policy")
SETTINGS = dict(n_rooms=3, capacity=480., turnover=20., balance_weight=.1,
                sequencing="input_order", allocation_mode="optimised")
SOLVER = dict(time_limit=60., mip_rel_gap=0., mip_feasibility_tolerance=1e-9,
              integrality_atol=1e-6, max_gap=1e-8)
TOL = dict(prediction_atol=1e-10, prediction_rtol=1e-12, reference_atol=1e-8,
           budget_atol=1e-8, budget_rtol=1e-12, arithmetic_atol=1e-7,
           replay_plan_atol=1e-6, objective_atol=1e-5, objective_rtol=1e-8)
Y = ("total_actual_overtime", "total_start_delay", "mean_actual_start", "actual_makespan")
ZERO = dict(real_model_fits=0, real_milp_solves=0, real_replay_executions=0,
            formal_historical_reuse=0, bootstrap_executions=0, test_predictions=0,
            test_evaluations=0, test_scheduling_runs=0)
LABEL = "SYNTHETIC TEST ONLY"
API = "29_validate_prediction_to_scheduling"
continuity = importlib.import_module("29_repository_continuity")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def csvrows(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def write(path, value):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, allow_nan=False, indent=2)
        stream.write("\n")


def table(path, data):
    with path.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)


def git(*args):
    return subprocess.check_output(["git", "--no-optional-locks", "-C", str(ROOT), *args]).decode().strip()


def rel(path):
    return Path(path).resolve().relative_to(ROOT).as_posix()


def reserve(path):
    path = Path(path).resolve()
    require(path.parent == BASE and not path.exists() and not path.is_symlink(), "new local output required")
    require(not git("ls-files", "--", rel(path)) and git("check-ignore", "-v", rel(path / "manifest.json"))
            and git("check-ignore", "-v", rel(path / "case_results_PRIVATE.csv")), "output protection")
    path.mkdir(parents=True, exist_ok=False)
    return path


def manifest(path, mode, status, start, *, counts=None, checks=None, failures=None, parents=None, inputs=None):
    files = [x for x in path.iterdir() if x.is_file()]
    return dict(schema_version=1, phase="29.2", run_id=path.name, mode=mode, status=status,
                created_at=datetime.now(timezone.utc).isoformat(), git_head=git("rev-parse", "HEAD"),
                code_sha256={rel(q): sha(q) for q in [Path(__file__).resolve(), S / (API+".py"),
                                                       Path(continuity.__file__)]},
                packages=dict(python=sys.version.split()[0], numpy=np.__version__, scipy=scipy.__version__,
                              pandas=pd.__version__), cli=sys.argv, parent_manifests=parents or {},
                input_sha256=inputs or {}, output_sha256={x.name: sha(x) for x in files},
                rows={x.name: sum(1 for _ in csvrows(x)) for x in files if x.suffix == ".csv"},
                configuration=dict(**SETTINGS, solver=SOLVER, tolerances=TOL, risk_lambda=.4,
                                   prediction_scope="P2 exploratory retrospective", cache_enabled=False),
                approval_ref="Peter Phase 29.2 only", observed_counts={**ZERO, **(counts or {})},
                checks=checks or {}, failures=failures or [], elapsed=time.perf_counter()-start,
                real_execution_authorised=False, next_phase_authorised=False)


def index(rows, fields, label):
    data = {}
    for row in rows:
        key = tuple(row[z] for z in fields)
        require(key not in data and all(str(v).strip() == str(v) and str(v) for v in key), label)
        data[key] = row
    return data


def validate_prediction_manifest(folder, expected):
    require(sha(folder/"manifest.json") == expected, "manifest fingerprint")
    m = read(folder/"manifest.json")
    require((m["phase"], m["mode"], m["status"]) == ("29.1","formal","PASS"), "formal prediction only")
    require({PANEL, PROJECTION} <= set(m["output_sha256"]), "prediction tables")
    for name, digest in m["output_sha256"].items():
        require(Path(name).name == name and sha(folder/name) == digest, "prediction output digest")
    return m


def inspect_inputs(folder):
    require(folder.resolve() == PRED, "unapproved input")
    m = validate_prediction_manifest(folder, PINS["manifest.json"])
    require(all(sha(folder/name) == ref for name, ref in PINS.items()) and sha(INDEX) == INDEX_SHA, "input pin")
    delivered = index(csvrows(INDEX), ["path"], "delivery index")
    require(len(delivered) == 65 and all(sha(ROOT/x["path"]) == x["sha256"] and
            (ROOT/x["path"]).stat().st_size == int(x["bytes"]) for x in delivered.values()), "delivery content")
    require(len(m["input_sha256"]) == 400 and len(m["output_sha256"]) == 31, "source inventory")
    require(all(sha(ROOT/k) == v for k,v in {**m["parent_manifests"],**m["code_sha256"]}.items()), "parent")
    mismatches = []
    for name, digest in m["input_sha256"].items():
        current = sha(ROOT/name) if (ROOT/name).is_file() else None
        if current != digest:
            mismatches.append(dict(path=name, expected=digest, observed=current))
    tracked = git("ls-files","--",rel(folder)+"/*PRIVATE*").splitlines()
    ignored = all(subprocess.run(["git","--no-optional-locks","-C",str(ROOT),"check-ignore","-q",
                                  rel(item)]).returncode == 0 for item in folder.glob("*PRIVATE*"))
    return m, dict(pins=PINS, delivery_sha256=INDEX_SHA, delivery_verified=65, formal_outputs=31,
                   protected_inputs=400, differences=mismatches, tracked_private_count=len(tracked),
                   ignored_private_files=ignored,protection_passed=not mismatches and not tracked and ignored)


# This is a single approval, not a hash supplied by the caller. The approved
# JSON binds the commit chain, exact path, both digests and all 11 file pins.
CHANGE_SHA = "a2541dae587f75eac105f9d16207ca644e477df3b9ca431a58b83b74e88e07c7"
CONFIG_PATH = "Unified_Dataset/.gitignore"


def sealed_record(path, trusted_digest):
    require(path is not None and path.is_file() and not path.is_symlink(), "missing approval")
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == trusted_digest, "approval fingerprint")
    return json.loads(raw)


def protection_status(differences, tracked, ignored, change=None):
    """Evaluate observed facts, without rewriting the historical manifest."""
    if change is None:
        require(not differences and not tracked and ignored, "protected input or tracked PRIVATE file")
        return "PASS_UNCHANGED"
    require(change["change_id"] == "P29.2-CONFIG-001" and change["approval_status"] == "APPROVED"
            and change["scope"] == "phase29.2.R/preflight-only"
            and change["storage_and_sharing_authorisation"] == "CONFIRMED_BY_PETER"
            and change["relative_file_path"] == CONFIG_PATH, "approval scope")
    expected = dict(path=CONFIG_PATH, expected=change["previous_sha256"],
                    observed=change["approved_current_sha256"])
    require(differences == [expected] and expected["observed"] == change["actual_verified_sha256"]
            and expected["expected"] != expected["observed"], "unapproved asset change")
    registered = change["registered_private_files"]
    require(len(registered) == 11 and tracked == {k: v["sha256"] for k, v in registered.items()},
            "unregistered prediction tracking")
    return "PASS_AUTHORISED_CHANGE"


def verify_change_repository(change, meta, *, options=None):
    history = change["configuration_history"]
    chain = [change["previous_git_head"], *change["relevant_commits"]]
    # With no explicit continuity evidence the original exact-HEAD gate still applies.
    version = continuity.verify(ROOT, change, options) if options else None
    expected_head = version["verified_head"] if version else chain[-1]
    require([x["commit"] for x in history] == chain and len(chain) == 3
            and chain[0] == meta["git_head"] and chain[-1] == change["current_verified_git_head"]
            and git("rev-parse", "HEAD") == expected_head and git("branch", "--show-current") == change["verified_branch"]
            and not git("diff", "--cached", "--name-only") and not git("diff", "--name-only"),
            "repository drift")
    for pos, item in enumerate(history):
        rev = item["commit"]
        if pos:
            require(git("show", "-s", "--format=%P", rev) == chain[pos-1], "commit chain")
        blob = subprocess.check_output(["git", "--no-optional-locks", "-C", str(ROOT),
                                        "show", rev+":"+CONFIG_PATH])
        require(hashlib.sha256(blob).hexdigest() == item["git_blob_sha256"] and
                hashlib.sha256(blob.replace(b"\n", b"\r\n")).hexdigest() == item["worktree_crlf_sha256"],
                "configuration history")
    require(not (ROOT/CONFIG_PATH).is_symlink() and
            sha(ROOT/CONFIG_PATH) == history[-1]["worktree_crlf_sha256"] == change["approved_current_sha256"]
            and history[0]["worktree_crlf_sha256"] == meta["input_sha256"][CONFIG_PATH],
            "configuration hash")
    tracked = git("ls-files", "-z", "--", ":(icase)Unified_Dataset/outputs/predictions/*private*")
    paths = set(tracked.rstrip("\0").split("\0"))
    require(paths == change["registered_private_files"].keys(), "unregistered prediction tracking")
    # Compare the worktree bytes to their own archived hashes. Some Git blobs
    # have LF endings, so check the index against separate recorded blob hashes.
    for name in paths:
        indexed = subprocess.check_output(["git", "--no-optional-locks", "-C", str(ROOT), "show", ":"+name])
        require(not (ROOT/name).is_symlink() and hashlib.sha256(indexed).hexdigest() ==
                change["registered_private_files"][name]["index_blob_sha256"], "prediction index")
    prior_path = BASE/"final_audit/manifest.json"
    require(sha(prior_path) == change["phase29_2_manifest_sha256"] and
            change["phase29_1_manifest_sha256"] == PINS["manifest.json"], "prior acceptance manifest")
    prior = read(prior_path)
    require(prior["git_head"] == chain[-1] and len(prior["input_sha256"]) == 497
            and set(change["authorised_code_paths"]) == set(prior["code_sha256"]), "prior baseline")
    for field in ("input_sha256", "output_sha256"):
        for name, digest in prior[field].items():
            src = ROOT/name
            if name in prior["code_sha256"]:
                src = BASE/"remediation_01"/(src.name+".before")
            require(sha(src) == digest, "historical research asset")
    tracked = {name: sha(ROOT/name) for name in paths}
    return (tracked, version) if version else tracked


def verify_changed_release(meta):
    """29.1 verify_real enforces an unconditional byte-identical snapshot.
    Keep that entry intact. Here inspect_inputs has checked each release file,
    and protection_status has validated the one permitted input difference.
    Recheck the original design, release bindings and independent table oracle.
    """
    validator = importlib.import_module("29_validate_model_predictions")
    origin = validator.P
    design, _ = origin.load_phase29_design()
    inventory = csvrows(DESIGN/"Phase_29_protected_assets_inventory.csv")
    expected = {x["path"]: x["sha256_after"] for x in inventory}
    expected.update({x["path"]: x["sha256"] for x in design["generated_deliverables"]})
    expected[rel(origin.DESIGN_FILE)] = origin.DESIGN_SHA
    require(expected == meta["input_sha256"] and set(origin.FORMAL_FILES) <= meta["output_sha256"].keys()
            and not (PRED/"failure.json").exists() and meta["selected_prediction_route"] == "matched-rebuild"
            and meta["actual_fit_count"] == meta["successful_fit_count"] == 4 and not meta["failed_fit_count"]
            and meta["checks"]["matched_protocol"] and
            meta["historical_reuse_status"] == "ELIGIBLE_PENDING_SCHEDULING_ACCEPTANCE", "release evidence")
    auth = read(PRED/"decision_approval_record.json")
    require(all(auth[k] == meta[k] for k in ("run_id","git_head","code_sha256"))
            and not auth["qian_archive_reuse"] and auth["max_fits"] == 4, "route binding")
    for model in ("P1", "P2"):
        enc = read(PRED/(model+"_encoding.json"))
        require([e["quantile"] for e in enc] == [.5,.9] and
                all(enc[0][k] == enc[1][k] for k in ("train","validation")), "quantile matrices")
        for e in enc:
            event = read(PRED/f"{model}_{e['quantile']}_end.json")
            require(e["names_verified"] and e["pipeline_booster_max_abs_minutes"] <= 1e-10
                    and event["status"] == "success" and event["features"] == e["feature_order"]
                    and event["encoded_feature_count"] == e["encoded_feature_count"]
                    and event["parameters"]["alpha"] == e["quantile"] and event["train_n"] == 40442
                    and event["validation_n"] == 8715, "matched fit evidence")
    result = validator.verify_tables(PRED)
    require(result == read(PRED/"prediction_integrity.json"), "independent release verification")
    return result


def validation_source():
    records = {}
    for row in csvrows(MASTER):
        if row["SPLIT"] == "validation":
            key = row["LOG_ID"]
            require(key and key == key.strip() and key not in records and row["MRN"], "validation IDs")
            duration = float(row["OR_DURATION_MIN"])
            require(math.isfinite(duration) and duration > 0, "observed minutes")
            records[key] = (row["MRN"], duration, row["SPLIT"])
    require(len(records)==8715 and len({z[0] for z in records.values()})==5711, "validation counts")
    return records


def quantiles(row):
    lower, upper = float(row["P50"]), float(row["P90"])
    require(0 < lower <= upper and math.isfinite(upper), "invalid quantiles")
    return lower, upper


def validate_model_provenance(panel, projection, reference, subjects, frozen):
    full = index(panel, ["MODEL","LOG_ID"], "duplicate model case")
    require(full.keys() == set(itertools.product(MODELS, subjects)), "incomplete model keys")
    for (model, case), row in full.items():
        require(subjects[case][2]=="validation" and row.get("split","validation")=="validation", "validation only")
        require(row["PREDICTION_SOURCE"] == SOURCES[model], "prediction source")
        p50,p90 = quantiles(row)
        if model == "P1":
            require(not row["P90_RAW"] and row["crossing_source"]=="derived_full_zero"
                    and row["CROSSING"]=="False", "P1 crossing source")
        else:
            raw = float(row["P90_RAW"])
            require(row["crossing_source"]=="case_level_raw" and math.isfinite(raw) and raw>0
                    and max(p50,raw)==p90 and row["CROSSING"]==str(raw<p50), "raw quantile")
    mapped = index(projection, ["MODEL","LOG_ID"], "duplicate projection")
    require(mapped.keys()==set(itertools.product(MODELS, reference)), "projection keys")
    for (model, case), x in mapped.items():
        ref = reference[case]
        require(all(x[k]==ref[k] for k in (*L,"case_order","reference_p50","reference_p90")), "reference link")
        require(all(x[k]==v for k,v in full[model,case].items()), "model link")
        require(frozen[case][0]==subjects[case][0], "patient link")
        require(frozen[case][1]==subjects[case][1], "duration link")
    return full, mapped


def load_prediction_integration(folder, reference, subjects, frozen):
    m = validate_prediction_manifest(folder, PINS["manifest.json"])
    require(m["checks"]["matched_protocol"] and m["p1_equivalence_status"]=="PASS"
            and m["observed_counts"]["test_prediction_count"]==0, "matched protocol")
    for model in MODELS:
        record = read(folder/(model+"_model_manifest.json"))
        require(record["model"]==model and record["rows"]==8715 and record["panel_sha256"]==PINS[PANEL]
                and record["projection_sha256"]==PINS[PROJECTION] and record["training_file_sha256"]==sha(MASTER)
                and record["approval_ref"]==m["approval_ref"], "model binding")
    full, mapped = validate_model_provenance(csvrows(folder/PANEL), csvrows(folder/PROJECTION),
                                             reference, subjects, frozen)
    for model, source in (("P0", OUT/"predictions/robustness/phase26_run/private/predictions_PRIVATE.csv"),
                          ("P1", ORIGINAL), ("P2", folder/"matched_p2_PRIVATE.csv")):
        seen = set()
        for x in csvrows(source):
            if model=="P0" and x["unit_id"]!="P0__master__master":
                continue
            cid=x["LOG_ID"]
            require(cid not in seen and cid in subjects and quantiles(x)==quantiles(full[model,cid]),
                    "source predictions")
            if model=="P2":
                require(x==full[model,cid], "matched raw predictions")
            seen.add(cid)
        require(seen==subjects.keys(),"incomplete source")
    return full, mapped


def calculate_model_load_ratio(p50):
    values = np.asarray(p50, dtype=np.float64)
    require(len(values)>=3 and np.isfinite(values).all() and (values>0).all(), "load inputs")
    return float((values.sum()+20*(len(values)-3))/1440)


def classify_model_scenario(ratio):
    require(math.isfinite(ratio) and ratio>=0, "load ratio")
    return (
        "below_ordinary" if ratio < .8 else "ordinary" if ratio <= 1 else
        "overloaded" if ratio <= 1.2 else "above_overloaded")


def migration(ref, band):
    delta = BANDS.index(band) - BANDS.index(ref)
    return "lower" if delta<0 else "higher" if delta>0 else "stable"


def validate_reference_provenance(ref, subjects, original):
    lists = defaultdict(list)
    patients = set()
    for cid, x in ref.items():
        patient, duration, split = subjects[cid]
        require(split=="validation" and patient and patient not in patients, "patient overlap")
        patients.add(patient)
        require(math.isfinite(duration) and duration>0 and cid==x["LOG_ID"], "case link")
        require(all(float(x["reference_"+q.lower()]) == original[cid][q] for q in ("P50","P90")),
                "frozen reference")
        lists[tuple(x[k] for k in L)].append(x)
    for key, group in lists.items():
        require(key[0] in phase.COHORTS and key[1] in BANDS[1:3], "reference stratum")
        require([int(x["case_order"]) for x in group]==list(range(1,9)), "reference order")
        require(classify_model_scenario(calculate_model_load_ratio([x["reference_p50"] for x in group]))
                ==key[1], "reference load")
    return lists


def load_frozen_case_lists(inputs, subjects):
    original = pd.read_csv(ORIGINAL, dtype={"LOG_ID":str}).set_index("LOG_ID").to_dict("index")
    references, legacy, frozen, summaries = {}, {}, {}, {}
    pool = phase.loader.load_pool(MASTER, ORIGINAL).set_index("LOG_ID")
    for cohort, folder in zip(phase.COHORTS, LISTS):
        frame, outcomes, _ = inputs[cohort]
        for row in frame.itertuples():
            legacy[row.LOG_ID] = (row.P50, row.P90)
            frozen[row.LOG_ID] = (pool.at[row.LOG_ID,"MRN"], outcomes[row.LOG_ID])
        for x in csvrows(folder/"case_lists_PRIVATE.csv"):
            case = x["LOG_ID"]
            require(case not in references, "duplicate reference case")
            references[case] = dict(LOG_ID=case, cohort=cohort, reference_scenario=x["scenario"],
                    list_id=x["list_id"], case_order=x["case_order"], reference_p50=x["P50"], reference_p90=x["P90"])
        for x in csvrows(folder/"case_list_summary.csv"):
            key = (cohort,x["scenario"],x["list_id"])
            require(key not in summaries, "duplicate original workload")
            summaries[key] = x
    require(len(references)==len(frozen)==1600 and references.keys()==legacy.keys(), "list cardinality")
    lists = validate_reference_provenance(references, subjects, original)
    require(set(summaries)==set(lists) and Counter(k[:2] for k in lists)==
            dict.fromkeys(itertools.product(phase.COHORTS,BANDS[1:3]),50), "strata")
    for key, group in lists.items():
        ratio = calculate_model_load_ratio([x["reference_p50"] for x in group])
        require(abs(ratio-float(summaries[key]["load_ratio"]))<=1e-8 and
                classify_model_scenario(float(summaries[key]["load_ratio"]))==key[1], "load summary")
    return references, lists, legacy, frozen, summaries


def load_experiment_matrix(lists):
    matrix = list(csvrows(DESIGN/"Phase_29_experiment_matrix.csv"))
    require(len(matrix)==1200 and len(index(matrix, ["experiment_id"],"experiment ID"))==1200, "matrix size")
    unique = index(matrix,K,"duplicate matrix key")
    expected = {(m,*key,"0.4",policy) for m,key,policy in itertools.product(MODELS, lists, POLICIES)}
    require(unique.keys()==expected, "design keys")
    for x in matrix:
        require(all(float(x[k])==v if isinstance(v,(int,float)) else x[k]==v for k,v in SETTINGS.items())
                and x["n_cases"]=="8" and x["execution_status"]=="PLANNED" and
                x["expected_execution_source"]==("archived_baseline" if x["model"]=="P1" else "milp_solve")
                and x["reuse_eligibility"]==("ELIGIBLE_FOR_REUSE" if x["model"]=="P1" else "NOT_APPLICABLE"),
                "matrix protocol")
    return matrix

def build_model_case_list(group, mapped, model, legacy):
    rows = []
    for x in group:
        cid = x["LOG_ID"]
        pair = quantiles(mapped[model,cid])
        if model == "P1":
            # The historical solver consumed the *second* pandas parse (file made by 20, read by 21).
            require(all(abs(a-b)<=1e-10+1e-12*abs(b) for a,b in zip(legacy[cid],pair)), "P1 adapter")
            pair = legacy[cid]
        rows.append(buffers.Prediction(cid,*pair))
    return rows


def build_matched_buffer_policies(predictions, risk_lambda=.4):
    pair = buffers.build_buffer_policies(predictions, risk_lambda)
    for name in POLICIES:
        values = pair[name]
        require([(x["case_id"], x["p50"],x["p90"]) for x in values]==
                [(x.case_id,x.p50,x.p90) for x in predictions], "buffer order")
        for key in ("p50","buffer","planned_duration"):
            require(math.isclose(math.fsum(x[key] for x in values),pair["total_"+key],
                                 abs_tol=1e-8, rel_tol=1e-12), "paired budget")
    return pair


def construct_schedule_inputs(model, group, mapped, legacy, reference_ratio):
    pred = build_model_case_list(group,mapped,model,legacy)
    pair = build_matched_buffer_policies(pred)
    total = math.fsum(x.p90-x.p50 for x in pred)
    ratio = calculate_model_load_ratio([x.p50 for x in pred])
    band = classify_model_scenario(ratio)
    workload = pair["total_planned_duration"]+100
    budget = dict(model=model, **{k:group[0][k] for k in L}, risk_lambda=.4,
                  reference_load_ratio=reference_ratio, model_load_ratio=ratio,
                  model_adjusted_scenario=band, scenario_migration=migration(group[0]["reference_scenario"],band),
                  total_p50=pair["total_p50"],mean_p50=pair["total_p50"]/8,
                  total_width=total,total_uncertainty_width=total,mean_width=total/8,mean_uncertainty_width=total/8,
                  total_buffer=pair["total_buffer"],total_planned_duration=pair["total_planned_duration"],
                  total_planned_workload=workload,planned_load_ratio=workload/1440)
    return budget, pair


def describe_inputs(lists, mapped, legacy, summaries):
    budgets, workload, pairs = [], [], {}
    for key, group in lists.items():
        local = {m:construct_schedule_inputs(m,group,mapped,legacy,float(summaries[key]["load_ratio"]))
                 for m in MODELS}
        for model,(budget,pair) in local.items():
            pairs[model,key] = pair
            for col in ("total_p50","total_buffer","total_planned_workload"):
                budget[col+"_minus_p1"] = budget[col]-local["P1"][0][col]
            budgets.append(budget)
            for policy in POLICIES:
                detail = {col:math.fsum(x[col] for x in pair[policy]) for col in ("buffer","p50","planned_duration")}
                workload.append(dict(**budget, policy=policy, observed_sum_buffer=detail["buffer"],
                    observed_sum_p50=detail["p50"],observed_sum_duration=detail["planned_duration"],
                    observed_workload=detail["planned_duration"]+100, matched=True))
    return budgets, workload, pairs


def migration_summary(budgets):
    counts = Counter((x["model"],x["cohort"],x["reference_scenario"],x["model_adjusted_scenario"]) for x in budgets)
    result = []
    for m,c,ref in itertools.product(MODELS,phase.COHORTS,BANDS[1:3]):
        n = sum(counts[m,c,ref,b] for b in BANDS)
        require(n>0,"empty stratum")
        for b in BANDS:
            number=counts[m,c,ref,b]
            result.append(dict(model=m,cohort=c,reference_scenario=ref,model_adjusted_scenario=b,
                               n_lists=number,denominator=n,share=number/n,scenario_migration=migration(ref,b)))
    return result


def valid_solver(plan):
    require(plan.get("status")=="optimal" and 0<=plan["mip_gap"]<=SOLVER["max_gap"]
            and math.isfinite(plan["dual_bound"]) and math.isfinite(plan["objective"])
            and np.isclose(plan["objective"],plan["dual_bound"],atol=1e-5,rtol=1e-8), "solver certificate")


def execution_gate(mode):
    if mode != "synthetic":
        raise PermissionError("Phase 29.2 permits only sealed synthetic schedules")


def execute_single_schedule(fixture_name, model, policy, *, mode, counters, diagnostics):
    """No patient, duration, path or approval token can be supplied by the caller."""
    execution_gate(mode)
    fixture = importlib.import_module(API).fixture(fixture_name)
    require(model in MODELS and policy in POLICIES, "synthetic cell")
    group, mapped, legacy, actual = fixture
    if len(group)==8:
        budget,pair = construct_schedule_inputs(model,group,mapped,legacy,
                  calculate_model_load_ratio([x["reference_p50"] for x in group]))
    else:
        pair = build_matched_buffer_policies(build_model_case_list(group,mapped,model,legacy))
        budget = dict(model=model, **{k:group[0][k] for k in L}, risk_lambda=.4,
                      **{k:pair[k] for k in ("total_buffer","total_p50","total_planned_duration")},
                      total_planned_workload=pair["total_planned_duration"]+20*max(0,len(group)-3))
    records = pair[policy]
    key = dict(model=model, **{k:budget[k] for k in L}, risk_lambda=.4, policy=policy)
    diag = dict(**key,schedule_source="synthetic_test",execution_provenance="synthetic_test",
                run_status="failed",solver_status="failed",solver_status_code=None,
                mip_gap=None,dual_bound=None,solve_seconds=None,archived_solver_status=None,
                archived_mip_gap=None,source_run_key=None,failure_stage="milp",failure_reason=None,
                milp_called=True,replay_called=False,warnings="")
    diagnostics.append(diag)
    cases = [opt.Case(x["case_id"],x["planned_duration"]) for x in records]
    counters["solver_attempts"]+=1
    start = time.perf_counter()
    try:
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter("always")
            plan = opt.optimize_schedule(cases, n_rooms=3,capacity=480.,turnover=20.,balance_weight=.1,
                                         time_limit=SOLVER["time_limit"])
        diag.update(solver_status=plan["status"],mip_gap=plan["mip_gap"],dual_bound=plan["dual_bound"])
        valid_solver(plan)
    except Exception as exc:
        counters["failed_solves"]+=1
        diag.update(failure_reason=type(exc).__name__,solver_status_code=getattr(exc,"status_code",None))
        for field in ("mip_gap","dual_bound"):
            if hasattr(exc,field):
                diag[field] = getattr(exc,field)
        raise
    finally:
        diag.update(solve_seconds=time.perf_counter()-start, warnings=" | ".join(str(w.message) for w in seen))
    counters["successful_solves"]+=1
    counters["replays"]+=1
    diag.update(solver_status_code=0,replay_called=True,failure_stage="replay")
    try:
        result = replay.replay_schedule(plan,actual,capacity=480.,turnover=20.)
        diag.update(run_status="success",failure_stage=None)
        return assemble_schedule_results(diag,budget,records,group,plan,result)
    except Exception as exc:
        diag.update(run_status="failed",failure_reason=type(exc).__name__)
        raise


def assemble_schedule_results(diag,budget,records,group,plan,result):
    key = {k:diag[k] for k in K}
    bycase = {x["case_id"]:x for x in records}
    refs = {x["LOG_ID"]:x for x in group}
    cases, rooms = [], []
    for x in result["cases"]:
        cid=x["case_id"]
        info = bycase[cid]
        ref=refs[cid]
        cases.append(dict(**key,**x,case_order=int(ref["case_order"]),reference_p50=float(ref["reference_p50"]),
                          reference_p90=float(ref["reference_p90"]),p50=info["p50"],p90=info["p90"],
                          buffer=info["buffer"]))
    for x in result["rooms"]:
        y=plan["rooms"][x["room_id"]-1]
        rooms.append(dict(**key,**x,planned_overtime=y["overtime"],planned_unused_capacity=y["unused_capacity"]))
    summary = dict(diag, **budget, **SETTINGS, configuration="baseline",split="synthetic",
                   experiment_id="/".join(str(diag[k]) for k in K), n_cases=len(cases),pair_complete=True,
                   planned_overtime=plan["total_overtime"],planned_unused_capacity=plan["total_unused_capacity"],
                   planned_makespan=plan["makespan"],planned_load_gap=plan["load_gap"],objective=plan["objective"],
                   mean_planned_start=math.fsum(x["planned_start"] for x in cases)/len(cases),
                   mean_start_delay=result["total_start_delay"]/len(cases),
                   **{k:result[k] for k in (*Y,"total_actual_unused_capacity")})
    return summary, cases, rooms


def validate_complete_experiment(tables, expected):
    main, cases, rooms, diag = (tables[k] for k in FILES)
    require(index(main,K,"duplicate experiment").keys()==expected==index(diag,K,"duplicate diagnostic").keys(),
            "incomplete experiment")
    require(all(x["run_status"]=="success" and x["solver_status"]=="optimal" for x in [*main,*diag]),
            "failed attempt")
    for detail,key,n in [(cases,"case_id",8),(rooms,"room_id",3)]:
        index(detail,(*K,key),"duplicate detail")
        require(Counter(tuple(x[k] for k in K) for x in detail)==dict.fromkeys(expected,n), "missing "+key)
    for x in main:
        require(x["pair_complete"] and x["n_cases"]==8 and x["split"]=="synthetic","non-synthetic")
        valid_solver(dict(x,status=x["solver_status"]))


FILES = (archive.SUMMARY,archive.CASES,archive.ROOMS,archive.DIAGNOSTICS)


def publish_schedule_artifacts(path, tables, expected, counts, start):
    """Write only complete synthetic output. A manifest is the final commit marker."""
    validate_complete_experiment(tables, expected)
    summaries = tables[FILES[0]]
    groups = defaultdict(list)
    for x in summaries:
        groups[x["model"],x["cohort"],x["reference_scenario"],x["policy"]].append(x)
    config = [dict(model=m,cohort=c,reference_scenario=sc,policy=w,risk_lambda=.4,**SETTINGS,
                  n_attempted=len(g),n_succeeded=len(g),n_failed=0,n_complete_pairs=len(g),
                  **{"avg_"+k:math.fsum(z[k] for z in g)/len(g) for k in Y}) for (m,c,sc,w),g in groups.items()]
    fields = ("model",*L,"risk_lambda","reference_load_ratio","model_load_ratio","model_adjusted_scenario",
              "scenario_migration","planned_load_ratio","mean_p50","total_p50","total_uncertainty_width",
              "mean_uncertainty_width","total_buffer","total_planned_duration","total_planned_workload")
    budgets=[{k:x[k] for k in fields} for x in summaries if x["policy"]=="fixed"]
    tables.update({"configuration_summary.csv":config,"model_budget_summary.csv":budgets,
                   "workload_migration_summary.csv":migration_summary(budgets)})
    require(not any(path.iterdir()),"nonempty output")
    for name,data in tables.items():
        table(path/name,data)
    schema = dict(keys=K, tables={name:list(data[0]) for name,data in tables.items()},
                  provenance=["archived_baseline","milp_solve","reused_identical_plan","synthetic_test"],
                  archived="not_run with current fields empty, archive evidence mandatory",
                  simulated_start=True, real_publication_enabled=False, expected_rows=[1200,9600,3600,1200])
    write(path/"scheduling_schema.json",schema)
    importlib.import_module(API).verify_artifacts(path)
    write(path/"synthetic_execution_manifest.json",manifest(path,"synthetic","PASS",start,counts=counts,
          checks={"label":LABEL,"independent_readback":True,"complete":True}))


def counters():
    return dict(experiment_records=0,solver_attempts=0,successful_solves=0,failed_solves=0,
                replays=0,plan_reuse=0,historical_reuse=0)


def audit_historical_reuse(*args):
    return importlib.import_module(API).audit_archive(*args)

def inventory_inputs(folder, path):
    """Check numerical evidence offline. No authority to clear a failed repository gate."""
    inventory = list(csvrows(folder/"prediction_source_inventory.csv"))
    require(len(inventory)==3 and {x["model"] for x in inventory}==set(MODELS),"inventory")
    for src in inventory:
        require(src["verification_status"]=="PASS" and sha((folder if src["model"]=="P2" else ROOT)
                /src["source_path"])==src["source_hash"],"inventory fingerprint")
    table(path/"prediction_source_inventory.csv",inventory)
    design = read(DESIGN/"Phase_29_readiness_manifest.json")
    require(len(design["generated_deliverables"])==8 and all(sha(ROOT/z["path"])==z["sha256"]
            for z in design["generated_deliverables"]), "design")
    old, ext = H/"sensitivity", H/"extended_sensitivity"
    validation=validation_source()
    inputs, _, _, _, lineage = archive.load_archive(old,MASTER,ORIGINAL,LISTS)
    references, lists, legacy, frozen, summaries = load_frozen_case_lists(inputs,validation)
    full, mapped = load_prediction_integration(folder,references,validation,frozen)
    matrix = load_experiment_matrix(lists)
    # Independent evidence reader, without importing a model trainer or running any evaluator.
    a24=read(old/"experiment/manifest.json")
    a25=archive.verified_manifest(ext)
    require(a25["phase24_archive"]==lineage and a25["mode"]=="full" and a25["model"]=="P1"
            and a25["split"]=="validation" and a25["n_failed"]==0,"Phase 25 link")
    for version, actual in (("pandas_version",pd.__version__),("numpy_version",np.__version__),
                            ("scipy_version",scipy.__version__)):
        require(a24[version]==a25[version]==actual, "archive environment")
    require(a24["time_limit"]==a25["time_limit"]==60 and a24["prediction_sha256"]==a25["prediction_sha256"]
            ==sha(ORIGINAL) and a25["cohort_sha256"]==sha(MASTER),"historical configuration")
    for mod, digest in a25["module_sha256"].items():
        name = "22_evaluate_schedules" if mod=="evaluation22" else mod
        require(sha(S/(name+".py"))==digest, "dependency hash")
    require(all(a25["module_sha256"][k]==v for k,v in a24["module_sha256"].items()) and
            a25["archive_code_differences"]["24_sensitivity_analysis"]==
            dict(archived=a24["runner_sha256"],current=sha(S/"24_sensitivity_analysis.py")), "archive versions")
    independent=read(LISTS[1]/"manifest.json")
    require(any(x["manifest_sha256"]==sha(LISTS[0]/"manifest.json") and
                x["case_lists_sha256"]==sha(LISTS[0]/"case_lists_PRIVATE.csv")
                for x in independent["exclusion_sources"]), "exclusion chain")
    counts=dict(rows=len(matrix),unique_lists=len(lists),cases_expected=8*len(matrix),rooms_expected=3*len(matrix),
                policy_pairs=len(matrix)//2,per_policy=Counter(z["policy"] for z in matrix),
                per_model=Counter(z["model"] for z in matrix),by_source=Counter(z["expected_execution_source"]
                for z in matrix),execution="PLANNED_ONLY")
    write(path/"experiment_matrix_integrity.json",counts)
    budgets, workload, pairs = describe_inputs(lists,mapped,legacy,summaries)
    table(path/"model_workload_diagnostics.csv",budgets)
    table(path/"buffer_budget_diagnostics.csv",workload)
    table(path/"scenario_migration_summary.csv",migration_summary(budgets))
    status = audit_historical_reuse(path,lists,legacy,validation,pairs,full,matrix,a24,a25)
    return dict(archive=status,validation_cases=len(validation),validation_patients=5711,projection_rows=len(mapped),
                panel_rows=len(full),distinct_list_cases=len(frozen),distinct_list_patients=len(frozen),
                reference_source=True,model_source=True,matched_pairs=len(budgets),matrix=counts,
                historical_sha={rel(x):sha(x) for x in [old/"experiment/manifest.json",ext/"manifest.json"]},
                original_runner=a24["runner_sha256"],documented_differences=a25["archive_code_differences"])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--preflight-only",action="store_true")
    mode.add_argument("--audit-historical-reuse",action="store_true")
    parser.add_argument("--prediction-input",type=Path,default=PRED)
    parser.add_argument("--authorised-change", type=Path, help="Pinned Phase 29.2.R preflight approval")
    parser.add_argument("--version-continuity", type=Path, help="Reviewed pre-commit file inventory")
    parser.add_argument("--continuity-sha256", help="Independently recorded inventory digest")
    parser.add_argument("--version-approval", type=Path, help="Separate human-reviewed descendant receipt")
    parser.add_argument("--version-approval-sha256", help="Receipt digest from the external review")
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    if args.authorised_change and not args.preflight_only:
        parser.error("--authorised-change is restricted to --preflight-only")
    if (bool(args.version_continuity) != bool(args.continuity_sha256)
            or bool(args.version_approval) != bool(args.version_approval_sha256)
            or (args.version_approval and not args.version_continuity)
            or (args.version_continuity and not args.authorised_change)):
        parser.error("continuity requires parent approval and each record with its independent digest")
    start=time.perf_counter()
    scope="preflight" if args.preflight_only else "read_only_archive_audit"
    path=reserve(args.output)
    findings, errors, parents, sources = {}, [], {}, {}
    status="BLOCKED"
    try:
        m, findings = inspect_inputs(args.prediction_input)
        parents={rel(PRED/"manifest.json"):PINS["manifest.json"],**m["parent_manifests"]}
        sources={**m["input_sha256"],rel(INDEX):INDEX_SHA}
        for change in findings["differences"]:
            # Record observed bytes separately from expectations sealed by 29.1.
            sources[change["path"]]=change["observed"]
        if args.preflight_only:
            if args.authorised_change is None:
                findings["configuration_status"] = protection_status(
                    findings["differences"], findings["tracked_private_count"], findings["ignored_private_files"])
                result = importlib.import_module("29_validate_model_predictions").verify_real(PRED)
            else:
                change = sealed_record(args.authorised_change, CHANGE_SHA)
                if args.version_continuity:
                    tracked, version = verify_change_repository(change, m, options=args)
                    findings["version_continuity"] = version
                    sources[rel(args.version_continuity)] = args.continuity_sha256
                    if args.version_approval:
                        sources[rel(args.version_approval)] = args.version_approval_sha256
                    parents[rel(BASE/"remediation_01/manifest.json")] = continuity.REMEDIATION_SHA
                else:
                    tracked = verify_change_repository(change, m)
                label = protection_status(findings["differences"], tracked, findings["ignored_private_files"], change)
                sources[rel(args.authorised_change)] = CHANGE_SHA
                parents[rel(BASE/"final_audit/manifest.json")] = change["phase29_2_manifest_sha256"]
                findings.update(configuration_status=label, authorised_change=change["change_id"],
                                authorisation_sha256=CHANGE_SHA, registered_tracked_predictions=len(tracked),
                                unchanged_historical_inputs=399, unauthorised_changes=0, protection_passed=True)
                result = verify_changed_release(m)
            findings["independent_prediction_check"] = result["status"]
        else:
            # The historical audit has no Git-policy dependency. Never grant preflight from this mode.
            require(all(z["path"]=="Unified_Dataset/.gitignore" for z in findings["differences"]),
                    "analytical input changed")
        findings.update(inventory_inputs(PRED,path))
        require(findings["archive"]=="ELIGIBLE_PENDING_SYSTEM_ACCEPTANCE","archive evidence")
        if args.authorised_change:
            approved_head = change["current_verified_git_head"]
            if args.version_continuity:
                require(verify_change_repository(change, m, options=args) == (tracked, version),
                        "repository changed during preflight")
                approved_head = version["verified_head"]
            require(git("rev-parse","HEAD") == approved_head and
                    sha(args.authorised_change) == CHANGE_SHA and all(sha(ROOT/k)==v for k,v in sources.items()),
                    "preflight input changed")
        status="PASS" if args.preflight_only else "AUDIT_ONLY"
    except Exception as exc:
        reason = "source or integrity gate"
        if isinstance(exc, FileNotFoundError):
            reason = "required local evidence missing: " + Path(exc.filename or "input").name
        elif type(exc) is ValueError and (str(exc) in ("protected input or tracked PRIVATE file",
                "archive evidence", "analytical input changed", "missing approval", "repository drift")
                or traceback.extract_tb(exc.__traceback__)[-1].filename == continuity.__file__):
            reason = str(exc)
        if args.version_continuity:
            findings["continuity_failure"] = "BLOCKED_UNAUTHORISED_CHANGE"
        errors.append(dict(error=type(exc).__name__,reason=reason,
                           stack=[(Path(f.filename).name,f.name,f.lineno)
                                  for f in traceback.extract_tb(exc.__traceback__)]))
    findings.update(status=status,scope=scope,formal_clearance=False,real_execution_authorised=False,
                    test_execution_authorised=False,real_runs=ZERO,failures=errors)
    write(path/("preflight.json" if args.preflight_only else "read_only_inventory.json"),findings)
    table(path/"runtime_diagnostics.csv",[dict(step=scope,seconds=time.perf_counter()-start,status=status)])
    write(path/"manifest.json",manifest(path,scope,status,start,checks=findings,failures=errors,
                                        parents=parents,inputs=sources))
    print(scope,status,errors)
    return 2 if errors else 0


if __name__=="__main__":
    sys.exit(main())

