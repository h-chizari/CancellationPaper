"""Phase 29.1 validation prediction integration. No implicit model generation."""
import argparse
import ast
import csv
import hashlib
import importlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time
import uuid
import warnings
from collections import Counter
from datetime import datetime, timezone

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = ROOT.parent
OUT = ROOT / "outputs"
DESIGN = OUT / "phase29_design"
DESIGN_FILE = DESIGN / "Phase_29_readiness_manifest.json"
DESIGN_SHA = "5a1596e3d55754f12cd7f393ffc945037f3ca08bba7131245e6a156287ee5491"
REQUEST_SHA = "a3288b869c4d41059e777e139ed4bbd70291e098391d87cd6f48af94fc0eb960"
PRED = OUT / "predictions"
BASE = PRED / "phase29_integration"
ARCH = PRED / "robustness/phase26_run"
P0_FILE = ARCH / "private/predictions_PRIVATE.csv"
P1_DIR = PRED / "lightgbm_P1_scheduling"
P1_FILE = P1_DIR / "validation_predictions_PRIVATE.csv"
P1_SHA = "29d6c2e7b2362c215f06fe427a73a4e35d3dc82b607b1ca14d8eaf45452e29d0"
LISTS = OUT / "scheduling/case_lists"
COHORTS = ("P1_expanded", "P1_independent")
MASTER = ROOT / "data/processed/master_cohort_v1_with_split.csv"
JOINT = REPO / "Joint_Experiments"
ROB = importlib.import_module("26_prediction_robustness")
LGB = ROB.P1
ID, PAT, PROC, Y = ROB.ID, ROB.PATIENT, ROB.PROC, ROB.TARGET
FEATURES = {"P0": [PROC], "P1": [PROC], "P2": [PROC, "AGE_YEARS", "SEX"]}
Q = ["P50", "P90"]
KEY = ["cohort", "reference_scenario", "list_id"]
FIELDS = [ID, "MODEL", *Q, "P90_RAW", "CROSSING", "crossing_source", "PREDICTION_SOURCE"]
PANEL = "model_predictions_PRIVATE.csv"
PROJECTION = "case_list_predictions_PRIVATE.csv"
CONTROL = "matched_p1_PRIVATE.csv"
FORMAL_FILES = [PANEL, PROJECTION, CONTROL, "prediction_metrics.csv",
                "P0_model_manifest.json", "P1_model_manifest.json", "P2_model_manifest.json"]
TOL = dict(atol=1e-10, rtol=1e-12, archived_metric_atol=ROB.PROVENANCE_TOL)
FITS = {"archive": 0, "p2-rebuild": 2, "matched-rebuild": 4}
require = ROB.require


def now():
    return datetime.now(timezone.utc).isoformat()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rel(path):
    return path.relative_to(REPO).as_posix()


def git(*args):
    return subprocess.check_output(["git", "--no-optional-locks", *args], cwd=REPO).decode().strip()


def read(path):
    return json.loads(Path(path).read_bytes())


def write(path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False, allow_nan=False)


def frame(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")


def dump(path, rows):
    pd.DataFrame(rows).to_csv(path, index=False, mode="x", encoding="utf-8", lineterminator="\n")


def packages():
    return {name: importlib.metadata.version(name) for name in
            ("numpy", "pandas", "scipy", "lightgbm", "scikit-learn", "xgboost")}


def code():
    return {rel(x): sha(x) for x in (Path(__file__).resolve(), HERE/"29_validate_model_predictions.py")}


def validate_design_manifest(path, digest, root):
    require(sha(path) == digest, "design fingerprint")
    info = read(path)
    files = info["generated_deliverables"]
    require(len(files) == len({v["path"] for v in files}) == 8 and
            info["phase"] == "29.0" and info["audit_status"] == "CONDITIONAL_READINESS"
            and not any(info["execution_counts"].values()), "design contract")
    for item in files:
        src = root / item["path"]
        require(src.stat().st_size == item["bytes"] and sha(src) == item["sha256"], "design item")
    return info


def load_phase29_design():
    info = validate_design_manifest(DESIGN_FILE, DESIGN_SHA, REPO)
    data = frame(DESIGN / "Phase_29_experiment_matrix.csv")
    require(len(data) == data.experiment_id.nunique() == 1200 and
            data.execution_status.eq("PLANNED").all() and data.risk_lambda.eq("0.4").all()
            and not data.duplicated(KEY + ["model", "policy"]).any()
            and set(data.model) == set(FEATURES) and set(data.policy) == {"fixed", "case_specific"}
            and data.groupby(KEY).ngroups == 200 and data.groupby(KEY).size().eq(6).all()
            and data.expected_execution_source.eq(np.where(data.model.eq("P1"),
                                                          "archived_baseline", "milp_solve")).all(),
            "design matrix")
    return info, data


def snapshot():
    info, _ = load_phase29_design()
    inv = frame(DESIGN / "Phase_29_protected_assets_inventory.csv")
    expected = dict(zip(inv.path, inv.sha256_after))
    expected.update({x["path"]: x["sha256"] for x in info["generated_deliverables"]})
    expected[rel(DESIGN_FILE)] = DESIGN_SHA
    require(len(expected) == 400, "asset count")
    actual = {key: sha(REPO/key) for key in expected}
    require(expected == actual, "protected history mismatch")
    return actual


def decision_record():
    decisions = [
 [
  "D29-01",
  "P0/P1 优先复用；P2 优先采用可核验归档，否则建立同环境匹配对照",
  "CONDITIONAL_APPROVAL"
 ],
 [
  "D29-02",
  "强制进行同协议比较及 P1 逐病例等价验证",
  "APPROVED"
 ],
 [
  "D29-03",
  "冻结原200组清单及原始分层",
  "APPROVED"
 ],
 [
  "D29-04",
  "统一 λ=0.4，不视为所有模型的最终最优参数",
  "APPROVED"
 ],
 [
  "D29-05",
  "满足全部条件后复用 Phase 24 的400条 P1 历史调度记录",
  "CONDITIONAL_APPROVAL"
 ],
 [
  "D29-06",
  "Total Actual Overtime 为主要终点",
  "APPROVED"
 ],
 [
  "D29-07",
  "总体加班的两项 P2−P1、Δ_P2 和 I_21 为优先比较",
  "APPROVED"
 ],
 [
  "D29-08",
  "240项探索性点态95% CI",
  "APPROVED"
 ],
 [
  "D29-09",
  "默认不启动预算标准化补充实验",
  "APPROVED"
 ],
 [
  "D29-10",
  "四层各取稳定排序后的前2组，共8组 Smoke Test",
  "APPROVED"
 ],
 [
  "D29-11",
  "保留原 MILP 参数、60秒限时及历史验收门槛",
  "APPROVED"
 ],
 [
  "D29-12",
  "新增七个独立模块，保持历史核心代码不变",
  "APPROVED"
 ]
]
    stages = [1, 1, 1, 2, 2, 3, 3, 3, 5, 4, 2, 1]
    evidence = ["Matched provenance or separately authorised rebuild", "Matched control and full key comparison",
                "Original lists and split", "Frozen scheduling configuration", "Exact P1 and scheduling gates",
                "Endpoint specification", "Prespecified contrasts", "Pointwise CI labelling",
                "Separate supplemental approval", "Deterministic sampling", "Solver diagnostics", "Independent review"]
    items = []
    for n, (key, text, approval) in enumerate(decisions):
        items.append(dict(decision_id=key, decision=text, peter_approval=approval,
                          hassan_academic_approval="NOT_DOCUMENTED_FOR_THIS_PHASE",
                          qian_source_confirmation="PENDING" if n < 2 else "NOT_REQUIRED",
                          required_evidence=evidence[n], effective_stage=f"29.{stages[n]}",
                          conditions="Separate stage authorisation. " + evidence[n],
                          current_status="PETER_" + approval))
    return dict(design_audit_status="CONDITIONAL_READINESS", closure_status="CONDITIONAL_CLOSURE",
                peter_execution_decisions="CONFIRMED", next_phase="29.1", decisions=items,
                unresolved_technical_items=["P2 source", "P1 casewise equivalence"],
                design_manifest_sha256=DESIGN_SHA, request_sha256=REQUEST_SHA,
                decision_register_sha256=sha(ROOT/"reports/phase29_design/Phase_29_decision_register.md"),
                scope="Development, synthetic tests and read-only preflight. No real fit authority.")


def verify_frozen_data():
    panels, files, _ = ROB.load_frozen(ROOT)
    for name, evidence in files.items():
        path = ROOT / name
        content = subprocess.check_output(["git", "show", ":" + rel(path)], cwd=REPO)
        evidence["index_sha256"] = hashlib.sha256(content).hexdigest()
        require(evidence["index_sha256"] == evidence["lf_sha256"] == evidence["archived_sha256"]
                and evidence["raw_sha256"] == read(ARCH/"manifest.json")["frozen_data"][name]["raw_sha256"],
                "frozen index")
    return panels["master"], files


def check_ids(ids):
    require(all(isinstance(v, str) and v and v == v.strip() for v in ids), "invalid identifier")
    require(ids.is_unique, "duplicate key")


def load_development_partitions(panel):
    result = []
    for split, n, npat in (("train", 40442, 26654), ("validation", 8715, 5711)):
        df = panel.frame(split)
        check_ids(df[ID])
        ROB.require_split(df, split)
        require((len(df), df[PAT].nunique()) == (n, npat), "population")
        for field in ("AGE_YEARS", "SEX"):
            df[field] = [panel.rows[i][field] or np.nan for i in df[ID]]
        df["AGE_YEARS"] = pd.to_numeric(df.AGE_YEARS, errors="raise")
        require(df.AGE_YEARS.notna().any() and np.isfinite(df.AGE_YEARS.dropna()).all(), "age protocol")
        result.append(df)
    require(not set(result[0][PAT]).intersection(result[1][PAT]), "patient overlap")
    return tuple(result)


def population_hash(df):
    return hashlib.sha256(df[[ID, PAT, "SPLIT", *FEATURES["P2"], Y]].to_csv(
        index=False, lineterminator="\n").encode()).hexdigest()


def validate_complete_validation_keys(val, pred):
    check_ids(pred[ID])
    if "SPLIT" in pred:
        require(pred.SPLIT.eq("validation").all(), "non-validation")
    ordered = ROB.align_keys(val, pred)
    if Y in ordered:
        require(np.array_equal(ordered[Y].astype(float), val[Y]), "outcome conflict")
    return ordered


def validate_quantile_values(df, derived=False):
    values = df[Q].to_numpy(float)
    require(np.isfinite(values).all() and (values > 0).all(), "nonpositive or nonfinite")
    require(df.P90.ge(df.P50).all(), "quantile order")
    if derived:
        require(df.MODEL.eq("P1").all() and df.P90_RAW.isna().all() and
                df.crossing_source.eq("derived_full_zero").all() and df.CROSSING.eq(False).all(),
                "derived evidence")
    else:
        raw = df.P90_RAW
        require(np.isfinite(raw).all() and raw.gt(0).all(), "raw missing")
        require(np.array_equal(df.CROSSING, raw < df.P50) and
                np.array_equal(df.P90, np.maximum(df.P50, raw)), "raw correction")


def standardise_prediction_panel(val, pred, model, source, *, zero_evidence=False):
    df = validate_complete_validation_keys(val, pred)
    require(model in FEATURES and source and ("MODEL" not in df or df.MODEL.eq(model).all()),
            "model source")
    df["MODEL"], df["PREDICTION_SOURCE"] = model, source
    for col in Q:
        df[col] = df[col].astype(float)
    if zero_evidence:
        require("P90_RAW" not in df and "CROSSING" not in df, "derived overwrites raw")
        df["P90_RAW"], df["CROSSING"] = np.nan, False
        df["crossing_source"] = "derived_full_zero"
    else:
        require({"P90_RAW", "CROSSING"} <= set(df), "raw missing")
        df["P90_RAW"] = df.P90_RAW.astype(float)
        flags = df.CROSSING.astype(str)
        require(flags.isin(["True", "False"]).all(), "invalid crossing")
        df["CROSSING"] = flags.eq("True")
        df["crossing_source"] = "case_level_raw"
    validate_quantile_values(df, zero_evidence)
    return df[FIELDS]


def scores(train, val, pred):
    z = ROB.official_scores(val, pred)
    width = pred.P90 - pred.P50
    raw = int(pred.CROSSING.sum())
    unseen = int((~val[PROC].isin(train[PROC])).sum())
    return dict(**z, p90_coverage=float((val[Y] <= pred.P90).mean()),
                mean_width_minutes=float(width.mean()), median_width_minutes=float(width.median()),
                raw_crossing_n=raw, raw_crossing_rate=raw/len(val),
                adjusted_crossing_n=int((pred.P90 < pred.P50).sum()), unseen_n=unseen,
                fallback_n=unseen if pred.MODEL.iloc[0] == "P0" else None,
                raw_available=bool(pred.P90_RAW.notna().all()),
                calibration_gap_pp=abs(float(z["p90_exceedance"]) - .1)*100)


def compare_p1_casewise_equivalence(reference, candidate):
    for x in (reference, candidate):
        check_ids(x[ID])
    left, right = set(reference[ID]), set(candidate[ID])
    result = dict(missing_keys=len(left-right), extra_keys=len(right-left), tolerances=TOL,
                  compared_rows=0, equivalent=False)
    if left != right or not left:
        return result
    x = reference.set_index(ID)
    y = candidate.set_index(ID).loc[x.index]
    result["compared_rows"] = len(x)
    result["crossing_disagreement_count"] = int((x.CROSSING != y.CROSSING).sum())
    ok = result["crossing_disagreement_count"] == 0
    for col in [*Q, "P90_RAW"]:
        if col == "P90_RAW" and (x[col].isna().any() or y[col].isna().any()):
            result[col] = "NOT_COMPARABLE"
            continue
        delta = (x[col]-y[col]).abs()
        require(np.isfinite(delta).all(), "nonfinite difference")
        outside = int((delta > TOL["atol"] + TOL["rtol"]*x[col].abs()).sum())
        result[col] = dict(exact=int(delta.eq(0).sum()), non_exact=int(delta.ne(0).sum()),
                           max_absolute=float(delta.max()), mean_absolute=float(delta.mean()),
                           max_relative=float((delta/x[col].abs()).max()), outside=outside)
        ok = ok and not outside
    result["equivalent"] = ok
    return result


def protocol(model, train, val):
    features = FEATURES[model]
    cats = [x for x in features if x in LGB.CAT]
    numeric = [x for x in features if x in LGB.NUM]
    return dict(model=model, feature_order=features, categorical_features=cats,
                numerical_features=numeric, transformer_order=cats+numeric,
                parameters=LGB.PARAMS if model != "P0" else dict(threshold=1, interpolation="linear",
                                                               fallback="global training quantiles"),
                train_n=len(train), train_patients=train[PAT].nunique(), validation_n=len(val),
                validation_patients=val[PAT].nunique(), training_hash=population_hash(train),
                validation_hash=population_hash(val), training_file_sha256=sha(MASTER),
                reference_script_sha256=sha(Path(ROB.P0.__file__ if model == "P0" else LGB.__file__)),
                target_transform="identity" if model == "P0" else "log1p/expm1",
                quantiles=[.5, .9], crossing_rule="P90=max(P50,P90_RAW)",
                encoding="empirical" if model == "P0" else "constant __MISSING__, one-hot ignore unknown; numeric median and standard scaler",
                n_jobs=None if model == "P0" else 4, seed=None if model == "P0" else 42,
                integration_packages=packages(), scope="exploratory retrospective validation")


def validate_model_source(actual, expected):
    require(isinstance(actual, dict) and bool(expected), "source configuration missing")
    for k, v in expected.items():
        require(k in actual and actual[k] == v, "source mismatch " + k)


def verify_protocol():
    m = read(ARCH/"manifest.json")
    require(m["status"] == "complete" and m["units"] == 10, "phase26 status")
    for base, section in ((ROOT, "inputs"), (ARCH, "outputs"), (HERE, "code")):
        for name, digest in m[section].items():
            require(sha(base/name) == digest, "archive fingerprint")
    require(m["prediction_protocol"]["p0_threshold"] == ROB.THRESHOLD == 1, "threshold")
    config = read(P1_DIR/"model_config.json")
    validate_model_source(config, dict(model="P1", features=FEATURES["P1"], n_jobs=4,
                          train_n=40442, validation_n=8715, target_transform="log1p",
                          parameters=LGB.PARAMS, quantiles=[.5,.9], lightgbm_version="4.6.0",
                          crossing_rule="P90=max(P50,P90_RAW)", test_evaluated=False))
    require(m["archived_p1_config"] == config and LGB.PARAMS == ROB.PARAMS and
            sha(P1_FILE) == P1_SHA and packages()["lightgbm"] == "4.6.0", "P1 protocol")
    for file, feature_map in (("run_p2_validation.py", {"FEATURES": FEATURES["P2"]}),
                              ("run_p2_paired_bootstrap.py", {"P1_FEATURES": FEATURES["P1"],
                                                              "P2_FEATURES": FEATURES["P2"]})):
        tree = ast.parse((JOINT/"prediction/p2_lightgbm"/file).read_text(encoding="utf-8-sig"))
        attrs = {n.targets[0].id: ast.literal_eval(n.value) for n in tree.body
                 if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                 and n.targets[0].id in {*feature_map, "N_JOBS"}}
        validate_model_source(attrs, dict(feature_map, N_JOBS=4))
        require({"fit_models","predict","evaluate"} <= {n.attr for n in ast.walk(tree)
                if isinstance(n, ast.Attribute) and ast.unparse(n.value) == "reference"}, "P2 reference")
    return config


def master_unit(name, model):
    df = frame(ARCH/name)
    sub = df[df.unit_id.eq(model+"__master__master")].reset_index(drop=True)
    return sub


def load_archived_p0(train, val):
    raw = master_unit("private/predictions_PRIVATE.csv", "P0")
    pred = standardise_prediction_panel(val, raw, "P0", "phase26_master")
    support = frame(ARCH/"private/training_procedure_counts_PRIVATE.csv")
    support = support[support.train_panel.eq("master")].set_index(PROC, verify_integrity=True)
    require(support.training_cases.astype(int).to_dict() == train[PROC].value_counts().to_dict(),
            "procedure support")
    mask = ~val[PROC].isin(train[PROC])
    aligned = raw.set_index(ID).loc[val[ID]].reset_index()
    require(aligned.FALLBACK.eq(mask.astype(str)).all() and aligned.UNSEEN.equals(aligned.FALLBACK),
            "fallback")
    hist = ROB.validation_metrics(PRED/"historical/selected_metrics.csv")
    require(int(hist["threshold"]) == 1, "P0 support threshold")
    ROB.reproduce(scores(train,val,pred), hist, ("n","p50_mae","p90_pinball","p90_exceedance","fallback_n","unseen_n"))
    return pred


def load_archived_p1(train, val):
    raw = frame(P1_FILE)
    require(list(raw) == [ID, *Q] and sha(P1_FILE) == P1_SHA, "P1 original")
    aligned = validate_complete_validation_keys(val, raw).astype({"P50":float,"P90":float})
    official = ROB.official_scores(val, aligned)
    official.update(p90_coverage=float((val[Y] <= aligned.P90).mean()),
                    unseen_n=int((~val[PROC].isin(train[PROC])).sum()))
    ROB.archive_zero_check(ROB.validation_metrics(P1_DIR/"selected_metrics.csv"), official)
    pred = standardise_prediction_panel(val, raw, "P1", "scheduling_original", zero_evidence=True)
    repeated = master_unit("private/predictions_PRIVATE.csv", "P1")
    require(repeated.P90_RAW.eq("").all() and repeated.CROSSING.eq("False").all(), "derived provenance")
    other = standardise_prediction_panel(val, repeated[[ID,*Q]], "P1", "phase26_master", zero_evidence=True)
    eq = compare_p1_casewise_equivalence(pred, other)
    require(eq["equivalent"], "P1 historical equivalence")
    return pred, eq


def validate_reference_source(lists, val, p1, size=8):
    check_ids(lists[ID])
    require(set(lists[ID]) <= set(val[ID]) and lists[KEY].ne("").all().all(), "list membership")
    people = val.set_index(ID).loc[lists[ID], PAT]
    require(people.is_unique and not people.isna().any(), "patient reuse")
    groups = lists.groupby(KEY)
    require(groups.size().eq(size).all() and
            lists.case_order.eq(groups.cumcount()+1).all(), "case order")
    require(np.allclose(lists[["reference_p50","reference_p90"]].to_numpy(float),
                        p1.set_index(ID).loc[lists[ID], Q].to_numpy(float),
                        atol=1e-8, rtol=1e-12), "reference predictions")


def load_frozen_case_lists(val, p1, matrix):
    from24 = read(OUT/"scheduling/sensitivity/experiment/manifest.json")
    require(from24["prediction_sha256"] == P1_SHA and from24["cohort_sha256"] == sha(MASTER),
            "historical inputs")
    parts = []
    for idx, cohort in enumerate(COHORTS):
        directory = LISTS / cohort
        m = read(directory/"manifest.json")
        link = from24["cohorts"][cohort]
        validate_model_source(m, dict(model="P1", split="validation", n_lists=50, n_cases=8,
                              rooms=3, turnover=20, capacity=480, seed=42+idx, pool_n=len(val),
                              max_attempts=100000, prediction_sha256=P1_SHA))
        require(sha(directory/"case_lists_PRIVATE.csv") == m["case_lists_sha256"] == link["case_lists_sha256"]
                and sha(directory/"manifest.json") == link["case_list_manifest_sha256"], "list lineage")
        if idx:
            ref = from24["cohorts"][COHORTS[0]]
            require(m["cohort_sha256"] == sha(MASTER) and
                    any(x["manifest_sha256"] == ref["case_list_manifest_sha256"] and
                        x["case_lists_sha256"] == ref["case_lists_sha256"] for x in m["exclusion_sources"]),
                    "exclusion source")
        rows = frame(directory/"case_lists_PRIVATE.csv").astype({"case_order":int,"P50":float,"P90":float})
        summary = frame(directory/"case_list_summary.csv").set_index(["scenario","list_id"],verify_integrity=True)
        total = rows.groupby(["scenario","list_id"]).P50.sum()
        require(set(summary.index) == set(total.index) and Counter(total.index.get_level_values(0))
                == {"ordinary":50,"overloaded":50}, "scenario counts")
        summary = summary.loc[total.index]
        ratio = (total+100)/1440
        require(ratio.between(.8,1.2).all() and np.array_equal(total.index.get_level_values(0),
                np.where(ratio<=1,"ordinary","overloaded")) and summary.n_cases.eq("8").all(),
                "reference strata")
        for k,v in (("total_p50",total),("load_ratio",ratio),("baseline_workload",total+100)):
            require(np.allclose(summary[k].astype(float),v,atol=1e-8,rtol=0),"list summary")
        parts.append(rows.assign(cohort=cohort).rename(columns={"scenario":"reference_scenario",
                                                            "P50":"reference_p50","P90":"reference_p90"}))
    lists = pd.concat(parts, ignore_index=True)
    validate_reference_source(lists,val,p1)
    require(len(lists)==1600 and set(map(tuple,lists[KEY].values)) == set(map(tuple,matrix[KEY].values)),
            "design lists")
    return lists


def complete_panel(val, models):
    require(set(models) == set(FEATURES), "model set")
    rows = []
    for model in FEATURES:
        df = validate_complete_validation_keys(val, models[model])
        require(df.MODEL.eq(model).all() and df.PREDICTION_SOURCE.ne("").all(), "model label")
        validate_quantile_values(df, df.crossing_source.eq("derived_full_zero").all())
        rows.append(df[FIELDS])
    return pd.concat(rows,ignore_index=True)


def project_predictions_to_case_lists(val, models, lists):
    panel = complete_panel(val, models)
    validate_reference_source(lists,val,models["P1"])
    rows = [lists.merge(group, on=ID, how="left", validate="one_to_one") for _,group in panel.groupby("MODEL")]
    result = pd.concat(rows,ignore_index=True)
    require(result.MODEL.notna().all() and not result.duplicated(KEY+["case_order","MODEL"]).any()
            and result.groupby(KEY).size().eq(24).all(), "projection")
    return result


def discover_p2_sources():
    roots = [JOINT, PRED, Path.home()/"P2_prediction_archive_2026-12-21"]
    return [str(x) for directory in roots if directory.exists() for x in directory.rglob("*")
            if x.is_file() and BASE not in x.parents and x.suffix.lower() in {".csv",".json",".parquet"}
            and any("p2" in part.lower() or "matched" in part.lower() for part in x.parts)]


def resolve_prediction_route(archive_models):
    if {"P1","P2"} <= archive_models:
        return "archive"
    if archive_models == {"P1"}:
        return "p2-rebuild"
    return "matched-rebuild"


def check_route_approval(record, route, run_id):
    require(record is not None, "missing execution authority")
    validate_model_source(record, dict(phase="29.1", route=route, run_id=run_id, max_fits=FITS[route],
                          peter_approval="APPROVED", hassan_academic_approval="CONFIRMED",
                          scope="retrospective_master_validation", design_sha256=DESIGN_SHA,
                          code_sha256=code(), packages=packages(), git_head=git("rev-parse","HEAD"),
                          equivalence_tolerances=TOL, python=platform.python_version(),
                          test_evaluation_authorised=False, scheduling_execution_authorised=False,
                          protocol_final_freeze_completed=False))
    for role in ["peter","hassan"] + (["qian"] if route!="matched-rebuild" else []):
        evidence = record.get(role+"_evidence", {})
        require(bool(evidence.get("path")) and sha(Path(evidence["path"]))==evidence.get("sha256"),
                "missing authority evidence")
    require(record.get("qian_source_confirmation") == ("NOT_USING_QIAN_PREDICTIONS"
            if route=="matched-rebuild" else "CONFIRMED"), "source confirmation")
    require(record.get("reviewed_sources") == "APPROVED_FOR_THIS_ROUTE", "route evidence")
    if route == "matched-rebuild":
        validate_model_source(record, dict(qian_archive_reuse=False,
            prediction_generation_source="PETER_LOCAL_MATCHED_REBUILD",
            fit_order=[["P1", .5], ["P1", .9], ["P2", .5], ["P2", .9]]))


def load_matched_archive(path, digest, train, val):
    require(sha(path)==digest,"matched manifest hash")
    meta = read(path)
    require(meta.get("status")=="verified" and meta.get("mode")=="formal" and
            set(meta["models"]) in ({"P1"},{"P1","P2"}), "archive mode")
    result = {}
    for model, item in meta["models"].items():
        validate_model_source(item,protocol(model,train,val))
        file = path.parent/item["file"]
        require(file.resolve().parent==path.resolve().parent and file.suffix==".csv" and
                sha(file)==item["sha256"] and item["generation_packages"]==packages(),
                "matched prediction hash or environment")
        result[model] = standardise_prediction_panel(val,frame(file),model,"verified_matched_archive")
    return result


def build_model_manifest(model,train,val,df):
    meta = protocol(model,train,val)
    meta.update(prediction_source=df.PREDICTION_SOURCE.iloc[0], raw_available=bool(df.P90_RAW.notna().all()),
                crossing_source=df.crossing_source.iloc[0], rows=len(df),
                encoded_feature_count=None if model=="P0" else
                int(train[PROC].nunique() + (train.SEX.fillna("__MISSING__").nunique()+1 if model=="P2" else 0)),
                prediction_values_sha256=hashlib.sha256(df[FIELDS].to_csv(index=False,lineterminator="\n").encode()).hexdigest())
    return meta


def fit_matched_quantile_models(train, val, model, approval, route, run_id, log, stage):
    """Use 14's pipeline components, with one ledger entry per estimator."""
    check_route_approval(approval,route,run_id)
    require(model in {"matched-rebuild":["P1","P2"],"p2-rebuild":["P2"],"archive":[]}[route],
            "fit scope")
    ROB.require_split(train,"train")
    ROB.require_split(val,"validation")
    require(population_hash(train)==approval["training_hash"] and
            population_hash(val)==approval["validation_hash"],"approved population fingerprints")
    return _quantile_pair(train,val,model,FITS[route],log,stage)


def check_encoding(pipeline, train, val, model, alpha, legacy):
    """Phase 26 named-Booster check, extended to both categorical blocks and age."""
    pre, estimator = pipeline["preprocess"], pipeline["model"]
    features = FEATURES[model]
    cats = [PROC] if model=="P1" else [PROC,"SEX"]
    numeric = [] if model=="P1" else ["AGE_YEARS"]
    categorical = pre.named_transformers_["categorical"]
    encoder = categorical["encoder"]
    imputer = categorical["imputer"]
    require(list(pre.feature_names_in_) == features and pre.transformers_[0][2] == cats
            and encoder.handle_unknown=="ignore" and imputer.strategy=="constant"
            and imputer.fill_value=="__MISSING__", "categorical protocol")
    levels = [sorted(train[k].fillna("__MISSING__").unique()) for k in cats]
    require([list(v) for v in encoder.categories_]==levels,"fitted categories")
    names = [f"categorical__{key}_{value}" for key, group in zip(cats,levels) for value in group]
    if numeric:
        names.append("numeric__AGE_YEARS")
        age = pre.named_transformers_["numeric"]
        median = float(train.AGE_YEARS.median())
        require(pre.transformers_[1][2]==numeric and age["imputer"].strategy=="median"
                and age["imputer"].statistics_[0]==median,"age preprocessing")
        observed = train.AGE_YEARS.fillna(median).to_numpy(float)
        mu, sigma = observed.mean(), observed.std() or 1.
        require(np.allclose([mu,sigma],[age["scaler"].mean_[0],age["scaler"].scale_[0]],
                            atol=1e-12,rtol=0),"training scaler")
    columns = estimator.feature_name_
    require(names==list(pre.get_feature_names_out()) and len(names)==estimator.n_features_in_
            and columns==[f"Column_{i}" for i in range(len(names))]
            and columns==estimator.booster_.feature_name(),"encoded names or dimensions")
    validate_model_source(estimator.get_params(),dict(LGB.PARAMS,alpha=alpha,n_jobs=4))
    result = dict(quantile=alpha,feature_order=features,transformer_order=cats+numeric,
                  encoded_feature_count=len(names),names_verified=True,
                  feature_names_sha256=hashlib.sha256(json.dumps(names).encode()).hexdigest(),
                  booster_names_sha256=hashlib.sha256(json.dumps(columns).encode()).hexdigest())
    error = 0.
    for split, data in (("train",train),("validation",val)):
        transformed = pre.transform(data[features])
        require(transformed.shape==(len(data),len(names)),"feature matrix shape")
        h = hashlib.sha256()
        unknown = Counter()
        for start in range(0,len(data),1024):
            batch = data.iloc[start:start+1024]
            block = transformed[start:start+len(batch)]
            matrix = block.toarray() if hasattr(block,"toarray") else block
            h.update(matrix.tobytes())
            offset=0
            for key,group in zip(cats,levels):
                codes = pd.Index(group).get_indexer(batch[key].fillna("__MISSING__"))
                rows,cols = np.nonzero(matrix[:,offset:offset+len(group)])
                require(np.array_equal(rows,np.flatnonzero(codes>=0))
                        and np.array_equal(cols,codes[codes>=0])
                        and np.all(matrix[rows,offset+cols]==1.),"one-hot mapping")
                unknown[key]+=int((codes<0).sum())
                offset+=len(group)
            if numeric:
                expected=(batch.AGE_YEARS.fillna(median).to_numpy(float)-mu)/sigma
                require(np.allclose(matrix[:,-1],expected,atol=1e-12,rtol=0),"age mapping")
            if split=="validation":
                named=pd.DataFrame(matrix,columns=columns)
                checked=np.expm1(estimator.booster_.predict(named,validate_features=True,num_threads=4))
                require(np.isfinite(checked).all(),"nonfinite Booster result")
                error=max(error,float(np.max(np.abs(legacy[start:start+len(batch)]-checked))))
        result[split]=dict(rows=len(data),matrix_sha256=h.hexdigest(),unknown=dict(unknown),
                           missing={k:int(data[k].isna().sum()) for k in features})
    result["pipeline_booster_max_abs_minutes"]=error
    return result


def _quantile_pair(train, val, model, limit, log, stage):
    """Called behind the real-data gate or on the validator's generated fixture."""
    features = FEATURES[model]
    models = {}
    for alpha in (.5,.9):
        require(len(log)<limit and all((x["model"],x["quantile"])!=(model,alpha) for x in log),
                "fit limit")
        pipe = LGB.Pipeline([("preprocess",LGB.build_preprocessor(features)),
                             ("model",LGB.lgb.LGBMRegressor(alpha=alpha,n_jobs=4,**LGB.PARAMS))])
        item = dict(model=model,quantile=alpha,start=now(),status="attempted",
                    features=features,parameters=pipe["model"].get_params(),train_n=len(train),
                    train_patients=train[PAT].nunique(),validation_n=len(val),validation_patients=val[PAT].nunique())
        log.append(item)
        write(stage/f"{model}_{alpha}_start.json", item)
        start = time.perf_counter()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            try:
                pipe.fit(train[features],np.log1p(train[Y].to_numpy()))
                item.update(status="success",encoded_feature_count=int(pipe["model"].n_features_in_))
                models[alpha] = pipe
            finally:
                if item["status"] != "success":
                    item["status"] = "failed"
                item.update(end=now(),seconds=time.perf_counter()-start,
                            warnings=[str(w.message) for w in caught])
                write(stage/f"{model}_{alpha}_end.json",item)
    started = time.perf_counter()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            prediction = LGB.predict(models,val,features)
        finally:
            write(stage/f"{model}_prediction.json",dict(seconds=time.perf_counter()-started,
                  warnings=[str(w.message) for w in caught]))
    candidate=standardise_prediction_panel(val,prediction,model,"matched_rebuild")
    dump(stage/(CONTROL if model=="P1" else "matched_p2_PRIVATE.csv"),candidate)
    enc=[check_encoding(models[q],train,val,model,q,prediction[field].to_numpy(float))
         for q,field in ((.5,"P50"),(.9,"P90_RAW"))]
    write(stage/f"{model}_encoding.json",enc)
    require(all(enc[0][k]==enc[1][k] for k in ("train","validation","feature_names_sha256","booster_names_sha256"))
            and all(z["pipeline_booster_max_abs_minutes"]<=1e-10 for z in enc),
            "quantile encodings or named Booster mismatch")
    return candidate


def preflight():
    info, matrix = load_phase29_design()
    require(info["environment"]["packages"] == packages() and platform.python_version() ==
            info["environment"]["python"],"environment differs")
    panel, fingerprints = verify_frozen_data()
    train,val = load_development_partitions(panel)
    config = verify_protocol()
    p0 = load_archived_p0(train,val)
    p1, equivalence = load_archived_p1(train,val)
    lists = load_frozen_case_lists(val,p1,matrix)
    candidates = discover_p2_sources()
    result = dict(environment=dict(python=sys.version,executable=sys.executable,packages=packages(),
                  operating_system=platform.platform(),cpu=platform.processor(),logical_cpus=os.cpu_count(),
                  n_jobs=4,git_root=git("rev-parse","--show-toplevel"),branch=git("branch","--show-current"),
                  git_status=git("status","--short","-uall"),staged=git("diff","--cached","--name-only")),
                  design_version=info["request_version"],fingerprints=fingerprints,
                  master_cases=len(panel.keys),master_patients=len({v[0] for v in panel.keys.values()}),
                  partitions={k:dict(cases=sum(v[1]==k for v in panel.keys.values()),
                  patients=len({v[0] for v in panel.keys.values() if v[1]==k})) for k in ("train","validation","test")},
                  training_hash=population_hash(train),validation_hash=population_hash(val),
                  archived_p1_configuration=config,validation_only=True,
                  archived_models=["P0","P1"], candidate_paths=candidates,
                  frozen_lists=lists.groupby(KEY).ngroups,unique_projectable_patients=len(lists),
                  strata=lists.drop_duplicates(KEY).groupby(["cohort","reference_scenario"]).size().tolist(),
                  independent_hash_note="Abbreviated attachment digest superseded by pinned frozen manifest.",
                  diagnostic_equivalence=equivalence)
    return train,val,{"P0":p0,"P1":p1},lists,result


def reserve(target):
    require(target.parent.resolve()==BASE.resolve() and BASE.resolve()==BASE and
            not target.exists() and not target.is_symlink() and not target.name.startswith("."),
            "output exists or unsafe")
    require("outputs/" in git("check-ignore","-v",rel(target/"manifest.json")) and
            not git("ls-files","--",rel(target)), "output not protected")
    stage = BASE/(".partial-"+uuid.uuid4().hex)
    stage.mkdir(parents=True)
    return stage


def publish_prediction_artifacts(stage,target):
    require(not target.exists() and not target.is_symlink(),"output exists")
    stage.rename(target)


def run_manifest(stage, run_id, mode, status, baseline, route, log, **extra):
    outputs = {p.name:sha(p) for p in stage.iterdir() if p.is_file() and p.name!="manifest.json"}
    rows = {}
    for filename in outputs:
        if filename.endswith(".csv"):
            with (stage/filename).open(encoding="utf-8-sig",newline="") as stream:
                rows[filename] = sum(1 for _ in csv.DictReader(stream))
    finished = sum(y["status"]=="success" for y in log)
    counts = dict(validation_prediction_count=rows.get(PANEL,0),projection_count=rows.get(PROJECTION,0),
                  actual_fit_count=len(log),successful_fit_count=finished,failed_fit_count=len(log)-finished,
                  synthetic_fit_count=0,test_prediction_count=0,test_evaluation_count=0,milp_solve_count=0,
                  replay_count=0,bootstrap_count=0,test_scheduling_count=0,actual_reused_records=0)
    data = dict(schema_version="1.0",run_id=run_id,phase="29.1",mode=mode,status=status,created_at=now(),
                git_head=git("rev-parse","HEAD"),code_sha256=code(),packages=packages(),
                parent_manifests={rel(DESIGN_FILE):DESIGN_SHA,rel(ARCH/"manifest.json"):sha(ARCH/"manifest.json")},
                input_sha256=baseline,output_sha256=outputs,rows=rows,configuration={"features":FEATURES},
                approval_ref=REQUEST_SHA,checks={},observed_counts=counts,failures=[],
                selected_prediction_route=route,expected_fit_count=FITS.get(route,0),
                p0_source=rel(P0_FILE),p1_source=rel(P1_FILE),p2_source="NOT_PRODUCED",
                training_protocol=dict(parameters=LGB.PARAMS,n_jobs=4,threshold=1),
                prediction_protocol="Master validation, log1p/expm1 LightGBM, adjusted P90; empirical P0",
                equivalence_tolerances=TOL,p1_equivalence_status="NOT_EXECUTED",
                historical_reuse_status="BLOCKED_PENDING_EVIDENCE",historical_changes=0,
                next_phase_authorisation=False,**counts)
    data.update(extra)
    data["observed_counts"] = {key:data[key] for key in counts}
    data["formal_assets"] = {k:("PRODUCED" if status=="PASS" and k in outputs else "NOT_PRODUCED")
                             for k in FORMAL_FILES}
    write(stage/"manifest.json",data)


def verify_manifest(directory,mode,status):
    m = read(directory/"manifest.json")
    validate_model_source(m,dict(phase="29.1",mode=mode,status=status,code_sha256=code(),packages=packages()))
    require(set(m["output_sha256"]) == {x.name for x in directory.iterdir() if x.name!="manifest.json"}
            and all(sha(directory/name)==v for name,v in m["output_sha256"].items()),"output digest")
    return m


def execution(args, stage, verifier, history, log):
    test = verify_manifest(args.tests,"synthetic","PASS")
    results = frame(args.tests/"unit_test_results.csv")
    require(test["checks"]["passed"]==len(results) and not test["failures"] and
            results.status.eq("PASS").all() and results.test_id.is_unique and
            {f"UT29.1-{i:02}" for i in range(1,41)} <= set(results.test_id), "synthetic gate")
    t = time.perf_counter()
    train,val,models,lists,pre = preflight()
    elapsed = time.perf_counter()-t
    route = resolve_prediction_route(set())
    inventory = []
    for model,path in zip(FEATURES,[P0_FILE,P1_FILE,None]):
        inventory.append(dict(model=model,source_type="archive" if path else "pending",
                              source_path=rel(path) if path else "",source_hash=sha(path) if path else "",
                              source_status="verified" if path else "unavailable",
                              generation_protocol="empirical" if model=="P0" else "matched LightGBM",
                              approval_reference=REQUEST_SHA,verification_status="PASS" if path else "PENDING"))
    t = time.perf_counter()
    verification = verifier.audit_archives()
    for name,pred in models.items():
        production = scores(train,val,pred)
        independent = verification[name]["metrics"]
        delta = max(abs(v-independent[k]) for k,v in production.items() if v is not None)
        require(delta<=TOL["archived_metric_atol"],"independent scoring discrepancy")
        verification[name].update(production=production,production_max_error=delta)
    for field in Q:
        require(verification["archive_equivalence"][field]==pre["diagnostic_equivalence"][field],
                "casewise diagnostics disagreement")
    pre["read_only_checks"] = "PASS"
    pre["output_new_and_ignored"] = True
    times = [dict(step="source_preflight",seconds=elapsed),
             dict(step="independent_archives",seconds=time.perf_counter()-t)]
    reuse = dict(status="BLOCKED_PENDING_EVIDENCE",expected_historical_records=None,expected_new_records=None,
                 actual_reused_records=0,conditional_counts=[[400,800],[0,1200]],
                 conditions="Matched P1 and P2, casewise control, exact scheduling archive",
                 remaining_gates=["29.2","29.4","29.5"],supporting_evidence=DESIGN_SHA)
    approval = None
    matched = {}
    if args.route:
        require(args.approval_record and args.approval_sha256 and
                sha(args.approval_record)==args.approval_sha256, "approval missing or altered")
        approval = read(args.approval_record)
        check_route_approval(approval,args.route,args.output.name)
        require(approval["test_manifest_sha256"]==sha(args.tests/"manifest.json"),"test provenance")
        previous = Path(approval["preflight_directory"])
        verify_manifest(previous,"preflight","PREFLIGHT_CONDITIONAL")
        require(sha(previous/"manifest.json")==approval["preflight_manifest_sha256"] and
                all(approval[k]==pre[k] for k in ("training_hash","validation_hash")),
                "preflight binding")
        if args.route!="matched-rebuild":
            matched = load_matched_archive(Path(approval["archive_manifest"]),approval["archive_sha256"],train,val)
        route = resolve_prediction_route(set(matched))
        require(route==args.route,"route does not match evidence")
        if route=="matched-rebuild":
            require(not pre["candidate_paths"] or approval.get("archive_review")=="INSUFFICIENT",
                    "review archive candidates")
            require(approval["model_protocols"]=={k:protocol(k,train,val) for k in FEATURES}
                    and approval["frozen_fingerprints"]==pre["fingerprints"]
                    and approval["previous_design_decisions"]==decision_record()["decisions"],
                    "protocol or source binding")
    write(stage/"decision_approval_record.json",approval or decision_record())
    pre.update(selected_route=route,expected_fits=FITS[route],authorised=bool(approval),
               status="PREFLIGHT_PASS" if approval else "PREFLIGHT_CONDITIONAL",
               route_review={"archive":"requires verified paired archive","p2-rebuild":"requires matched P1 evidence",
                             "matched-rebuild":"matched control required if paired evidence unavailable"},
               limitations="Summary agreement alone cannot isolate added features. Peter real-run and Hassan scope evidence required. Qian confirmation required for archive routes.",
               formal_integration_allowed=bool(approval), unit_test_manifest=sha(args.tests/"manifest.json"))
    pre["model_protocols"]={k:protocol(k,train,val) for k in FEATURES}
    pre["equivalence_tolerances"]=TOL
    pre["source_scope"]="Qian code and aggregate reports reviewed; no matched equivalence inferred"
    write(stage/"preflight.json",pre)
    write(stage/"archive_integrity.json",verification)
    result = dict(archive_comparison=pre["diagnostic_equivalence"],matched_comparison="NOT_EXECUTED")
    checks = dict(unit_tests=test["checks"],archive_checks="passed",design=True,matched_protocol=False)
    extra = {}
    status = pre["status"]
    if approval:
        extra["approval_ref"] = args.approval_sha256
        extra["source_evidence"]={k:v for k,v in approval.items() if k.endswith(("_sha256","_evidence"))}
        require(history==snapshot(),"pre-generation history")
        # An interrupted or failed real execution must not silently consume a second budget.
        if route=="matched-rebuild":
            with (BASE/("."+args.output.name+".attempted.json")).open("x",encoding="utf-8") as token:
                json.dump(dict(run_id=args.output.name,approval_sha256=args.approval_sha256,
                               start=now(),limit=FITS[route]),token)
        if "P1" in matched:
            check = compare_p1_casewise_equivalence(models["P1"],matched["P1"])
            if not check["equivalent"]:
                write(stage/"p1_casewise_equivalence.json",check)
                raise ValueError("matched archive control mismatch")
        for name in ("P1","P2"):
            if name not in matched:
                t = time.perf_counter()
                matched[name] = fit_matched_quantile_models(train,val,name,approval,route,args.output.name,log,stage)
                times.append(dict(step=name+"_fit_and_predict",seconds=time.perf_counter()-t))
        require(len(log)==FITS[route],"fit count")
        if not (stage/CONTROL).exists():
            dump(stage/CONTROL,matched["P1"])
        eq = compare_p1_casewise_equivalence(models["P1"],matched["P1"])
        result["matched_comparison"] = eq
        old = master_unit("private/predictions_PRIVATE.csv","P1")
        archived = standardise_prediction_panel(val,old[[ID,*Q]],"P1","phase26_master",zero_evidence=True)
        result["matched_vs_phase26"] = compare_p1_casewise_equivalence(archived,matched["P1"])
        write(stage/"p1_casewise_equivalence.json",result)
        dump(stage/"matched_metrics.csv",[dict(model=k,**scores(train,val,v)) for k,v in matched.items()])
        require(eq["equivalent"] and result["matched_vs_phase26"]["equivalent"],
                "P1 changed: separate authorisation required; withdraw reuse")
        models["P2"] = matched["P2"]
        t = time.perf_counter()
        panel = complete_panel(val,models)
        projection = project_predictions_to_case_lists(val,models,lists)
        require(len(panel)==26145 and len(projection)==4800,"formal counts")
        dump(stage/PANEL,panel)
        dump(stage/PROJECTION,projection)
        dump(stage/"prediction_metrics.csv",[dict(model=k,**scores(train,val,v)) for k,v in models.items()])
        for model,df in models.items():
            details = build_model_manifest(model,train,val,df)
            details.update(panel_sha256=sha(stage/PANEL),projection_sha256=sha(stage/PROJECTION),
                           approval_ref=args.approval_sha256,route=route,code_sha256=code(),
                           fit_events=[z for z in log if z["model"]==model and model=="P2"],
                           input_source_sha256=sha({"P0":P0_FILE,"P1":P1_FILE,"P2":stage/PANEL}[model]))
            write(stage/(model+"_model_manifest.json"),details)
        write(stage/"matched_control_manifest.json",dict(build_model_manifest("P1",train,val,matched["P1"]),
              fit_events=[z for z in log if z["model"]=="P1"],control_sha256=sha(stage/CONTROL)))
        inventory[-1].update(source_type=route,source_path=PANEL,source_hash=sha(stage/PANEL),
                             source_status="verified",approval_reference=args.approval_sha256,verification_status="PASS")
        times.append(dict(step="integration",seconds=time.perf_counter()-t))
        t = time.perf_counter()
        independent = verifier.verify_tables(stage)
        write(stage/"prediction_integrity.json",independent)
        write(stage/"qian_report_consistency.json",independent["qian"])
        times.append(dict(step="independent_validation",seconds=time.perf_counter()-t))
        checks.update(matched_protocol=True,full_panel=True,projection=True,independent_verification=True)
        reuse.update(status="ELIGIBLE_PENDING_SCHEDULING_ACCEPTANCE",expected_historical_records=400,expected_new_records=800)
        extra.update(p2_source=route,p1_equivalence_status="PASS")
        status="PASS"
    else:
        write(stage/"p1_casewise_equivalence.json",result)
        write(stage/"prediction_integrity.json",dict(archive_checks="PASS",full_panel="NOT_EXECUTED",
             projection="NOT_EXECUTED",source="archive_integrity.json"))
        write(stage/"blocking_conditions.json",dict(missing=["No approved route record supplied in preflight-only mode"],
             recommended_route=route,training_plan=["P1 P50","P1 P90","P2 P50","P2 P90"],
             rejected={"A":"No verified paired predictions","B":"No paired casewise control"},
             downstream="No formal predictions or reuse released"))
    write(stage/"historical_reuse_eligibility.json",reuse)
    dump(stage/"prediction_source_inventory.csv",inventory)
    dump(stage/"runtime_diagnostics.csv",times)
    require(history==snapshot(),"history changed")
    run_manifest(stage,args.output.name,"formal" if approval else "preflight",status,history,route,log,
                 checks=checks,historical_reuse_status=reuse["status"],**extra)
    return status


def main():
    parser = argparse.ArgumentParser()
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--preflight-only",action="store_true")
    action.add_argument("--route",choices=FITS)
    parser.add_argument("--tests",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--approval-record",type=Path)
    parser.add_argument("--approval-sha256")
    args = parser.parse_args()
    sys.modules.setdefault("29_prepare_model_predictions",sys.modules[__name__])
    verifier = importlib.import_module("29_validate_model_predictions")
    args.output = args.output.absolute()
    stage = reserve(args.output)
    history, log = {}, []
    try:
        history = snapshot()
        status = execution(args,stage,verifier,history,log)
        if args.route:
            verifier.verify_real(stage)
        else:
            verify_manifest(stage,"preflight",status)
        publish_prediction_artifacts(stage,args.output)
        print(status)
    except Exception as exc:
        if stage.exists():
            failure = dict(status="FAILED",error_type=type(exc).__name__,fit_log=log,
                           attempted=len(log),successful=sum(e["status"]=="success" for e in log))
            # Never copy exception messages containing input values into the run log.
            failure["location"] = [dict(module=Path(f.filename).name,line=f.lineno,function=f.name)
                                   for f in __import__("traceback").extract_tb(exc.__traceback__)]
            if str(exc).startswith("Qian precision mismatch ") or str(exc) in ("missing execution authority","approval missing or altered",
                            "matched archive control mismatch","P1 changed: separate authorisation required; withdraw reuse"):
                failure["reason"] = str(exc)
            if history:
                after={k:sha(REPO/k) if (REPO/k).is_file() else None for k in history}
                failure["changed_assets"]={k:after[k] for k in history if history[k]!=after[k]}
            write(stage/"failure.json",failure)
            if not (stage/"manifest.json").exists():
                run_manifest(stage,args.output.name,"failure","FAILED",history,args.route,log,
                             failures=[type(exc).__name__],historical_changes=len(failure.get("changed_assets",{})))
            print("BLOCKED: diagnostic directory",stage.name)
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
