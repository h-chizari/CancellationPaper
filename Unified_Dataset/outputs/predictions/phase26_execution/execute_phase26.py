"""Phase 26.4 audited execution driver. invocations use the unchanged project CLI."""
from contextlib import contextmanager
import csv
import importlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from time import perf_counter
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str((Path.cwd() / "Unified_Dataset/scripts").resolve()))
M = importlib.import_module("26_validate_prediction_robustness_system")
R, S = M.R, M.S
ROOT, BASE = M.ROOT, M.BASE
EXP = BASE / "robustness/phase26_run"
STAT = BASE / "robustness_statistics/phase26_run"
REPORT = BASE / "phase26_execution"
EXPECTED = {"master": (40442, 26654, 8715, 5711), "complete_case": (31985, 21547, 6858, 4602),
            "duration_720": (40114, 26541, 8627, 5687)}
PREDICT = ["-B", "Unified_Dataset/scripts/26_prediction_robustness.py", "--output",
           "Unified_Dataset/outputs/predictions/robustness/phase26_run"]
EVALUATE = ["-B", "Unified_Dataset/scripts/26_evaluate_prediction_robustness.py", "--input",
            "Unified_Dataset/outputs/predictions/robustness/phase26_run", "--output",
            "Unified_Dataset/outputs/predictions/robustness_statistics/phase26_run",
            "--input-manifest-sha256"]

def record(name, record):
    S.write_json(REPORT / name, record)

def manifests(directory):
    manifest = R.read_json(directory / "manifest.json")
    R.require(all(S.sha_file(directory / name) == digest for name, digest in manifest["outputs"].items()),
              "Output checksum verification failed")
    return manifest

def smoke_snapshot():
    directories = (M.ACCEPTANCE, M.EXPERIMENT, M.STATISTICS,
                   BASE / "phase26_system_acceptance_attempt1", BASE / "robustness/phase26_smoke_attempt1")
    R.require(all(d.is_dir() for d in directories), "Smoke directories or first attempt missing")
    return {file.relative_to(ROOT).as_posix(): S.sha_file(file)
            for directory in directories for file in sorted(directory.rglob("*")) if file.is_file()}

def verify_smoke():
    m = manifests(M.ACCEPTANCE)
    extra = R.read_json(M.ACCEPTANCE / "post_run_integrity_addendum.json")
    checklists = S.csv_table(M.ACCEPTANCE / "acceptance_checklist.csv", smoke=True)
    pre = R.read_json(M.ACCEPTANCE / "preflight.json")
    R.require(m["status"] == "PASS" and m["checks"] == dict(passed=13, failed=0)
              and len(checklists) == 13 and checklists.status.eq("PASS").all()
              and extra["status"] == "passed" and set(extra["checks"].values()) == {"PASS"}
              and len(extra["checks"]) == 4
              and extra["acceptance_manifest_sha256"] == S.sha_file(M.ACCEPTANCE / "manifest.json")
              and sum(test["passed"] for test in pre["regression"].values()) == 26
              and "**PASS**" in (M.ACCEPTANCE / "summary.md").read_text(encoding="utf-8"),
              "Phase 26.3 acceptance record differs")
    for path, digest in m["smoke_manifests"].items():
        R.require(S.sha_file(ROOT / path) == digest, "Smoke manifest checksum differs")
    manifests(M.EXPERIMENT)
    manifests(M.STATISTICS)
    manifests(BASE / "robustness/phase26_smoke_attempt1")
    R.require(m["prior_attempt_note_sha256"] ==
              S.sha_file(BASE / "phase26_system_acceptance_attempt1/attempt_note.json"),
              "First Smoke attempt archive differs")
    try:
        S.read_manifest(M.EXPERIMENT)
    except S.VerificationError as exc:
        R.require(str(exc) == "Formal evaluation rejects Smoke artifacts", "Unexpected rejection for Smoke input")
    else:
        raise ValueError("Formal evaluation accepted Smoke input")
    for name, digest in m["code"].items():
        R.require(S.sha_file(ROOT / "scripts" / name) == digest, "Phase 26.3 approved code hash differs")
    R.require(m["python"] == sys.version.split()[0] and m["git_commit"] == R.git(ROOT, "rev-parse", "HEAD").stdout.strip()
              and all(importlib.metadata.version(k) == v for k, v in m["packages"].items()),
              "Runtime versions or Git commit differ from Phase 26.3")
    return m, pre

def run_cli(args, key, timing):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(REPORT) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    log = REPORT / (key + "_instrumentation.jsonl")
    env.update(PHASE26_DIAGNOSTICS_MODE=key, PHASE26_DIAGNOSTICS_PATH=str(log),
               PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    with M.timed(timing, key + "_cli"):
        result = subprocess.run([sys.executable, *args], cwd=ROOT.parent, env=env,
                                capture_output=True, text=True, encoding="utf-8")
    # The instrumented trace contains only counters, timings and verified warning text.
    records = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()] if log.is_file() else []
    for row in records:
        if "seconds" in row:
            detail = "/".join(str(row[k]) for k in ("panel", "alpha", "train_cases", "cases", "calls") if k in row)
            timing.append(dict(phase=row["stage"], detail=detail,
                               seconds=row["seconds"], basis="measured_in_cli"))
    if result.returncode:
        # Failures are retained in a controlled directory in case an upstream error reveals input values.
        failure = REPORT / "failure_private"
        R.create_private_dir(failure)
        (failure / f"{key}_PRIVATE.log").write_text(result.stdout + result.stderr, encoding="utf-8")
        raise ValueError(f"{key} CLI returned {result.returncode}")
    (REPORT / f"{key}_cli.log").write_text(result.stdout + result.stderr, encoding="utf-8")
    R.require(records and records[0]["stage"] == "instrumentation_ready", "Missing CLI instrumentation")
    return records

def inherited_tests(timing):
    results = {}
    for name in ("26_validate_prediction_robustness.py", "26_validate_prediction_robustness_statistics.py"):
        with M.timed(timing, "regression_tests", name):
            result = subprocess.run([sys.executable, "-B", f"Unified_Dataset/scripts/{name}"],
                                    cwd=ROOT.parent, capture_output=True, text=True, encoding="utf-8")
        R.require(result.returncode == 0 and "Ran 13 tests in" in result.stderr, "Inherited suite failed")
        (REPORT / (Path(name).stem + ".log")).write_text(result.stdout + result.stderr, encoding="utf-8")
        results[name] = 13
    return results

def as_table(path, rows):
    with path.open("x", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def actual_counts(frames):
    return {panel: tuple(item for split in ("train", "validation")
                         for item in (len(parts[split]), parts[split][R.PATIENT].nunique()))
            for panel, parts in frames.items()}

def produce_summary(metrics, results, analysis, stats, timings, fits, total, memory, smoke_count):
    def metrics_table(table):
        cols = ("unit_id", "n", "p50_mae", "p90_pinball", "p90_exceedance", "p90_coverage", "calibration_gap_pp",
                "mean_width_minutes", "median_width_minutes", "raw_crossing_rate", "adjusted_crossing_rate",
                "unseen_n", "unseen_rate", "fallback_n", "fallback_rate")
        headings = ("Unit", "Cases", "MAE min", "Pinball min", "Exceedance %", "Coverage %", "Gap pp",
                    "Mean width min", "Median width min", "Raw crossing %", "Adjusted crossing %",
                    "Unseen n", "Unseen %", "Fallback n", "Fallback %")
        proportions = {"p90_exceedance", "p90_coverage", "raw_crossing_rate", "adjusted_crossing_rate",
                       "unseen_rate", "fallback_rate"}
        body = ["| " + " | ".join(headings) + " |", "| " + " | ".join("---" for _ in headings) + " |"]
        for item in table.to_dict("records"):
            values = []
            for col in cols:
                value = item[col]
                if col in proportions and value != "":
                    values.append(f"{100*float(value):.3f}")
                elif col == "unit_id":
                    values.append(value)
                elif value == "":
                    values.append("N/A")
                elif col.endswith("_n") or col == "n":
                    values.append(str(int(float(value))))
                else:
                    values.append(f"{float(value):.3f}")
            body.append("| " + " | ".join(values) + " |")
        return "\n".join(body)

    def contrasts_table(table):
        labels = ["MAE min", "Pinball min", "Exceedance pp", "Coverage pp", "Mean width min"]
        out = ["| Comparison | " + " | ".join(labels) + " |", "| --- | ---: | ---: | ---: | ---: | ---: |"]
        for _, group in table.groupby("contrast_id", sort=False):
            group = group.set_index("metric").loc[list(M.METRICS)]
            kind = group.iloc[0]
            a, b = kind.validation_panel_a, kind.validation_panel_b
            if kind.contrast_type == "model":
                label = f"P1 − P0 · train {kind.training_cohort_a} · validation {a}"
            elif kind.contrast_type == "training_cohort":
                label = f"{kind.model} · train {kind.training_cohort_a} − Master · validation {a}"
            else:
                label = f"{kind.model} · validation {a} − {b} · Master-trained"
            fields = [f"{row.difference:+.3f} [{row.ci_lower:+.3f}, {row.ci_upper:+.3f}]"
                      for row in group.itertuples()]
            out.append("| " + " | ".join([label, *fields]) + " |")
        return "\n".join(out)

    def elapsed(name):
        return sum(entry["seconds"] for entry in timings if entry["phase"] == name)

    a = metrics[metrics.family.eq("evaluation_subset")]
    b = metrics[metrics.family.eq("training_cohort")]
    model = results[results.contrast_type.eq("model")]
    evaluation = results[results.contrast_type.eq("evaluation_subset")]
    training = results[results.contrast_type.eq("training_cohort")]
    lines = [
        "# Phase 26.4 — Full Prediction Robustness Experiment", "",
        "**Technical verdict: PASS.** Formal validation-only execution, 10 evaluation units, 79,370 prediction records, "
        "15 comparisons and 75 pointwise intervals. Master P1 predictions were reused. Three P0 tables and four "
        "additional subset-trained LightGBM fits were completed in the production CLI. The separate P0 preflight "
        "regression rebuilt the historical table once.", "",
        "| Cohort | Training cases | Training patients | Validation cases | Validation patients |",
        "| --- | ---: | ---: | ---: | ---: |",
        *[f"| {name} | {a1:,} | {b1:,} | {c1:,} | {d1:,} |" for name, (a1,b1,c1,d1) in EXPECTED.items()], "",
        "## A. Master baseline and evaluation-subset sensitivity", "",
        "The first two rows reproduced the archived Master validation performance. All rows in this table use "
        "the frozen Master-trained version of each model. Master P1 raw values are unavailable and the zero raw "
        "crossing rate is inferred from the verified same-batch full validation zero count.", "",
        metrics_table(a), "", "### Master-trained model effects and evaluation-subset changes", "",
        contrasts_table(model[model.training_cohort_a.eq("master")]), "", contrasts_table(evaluation), "",
        "## B. Training-cohort sensitivity", "",
        "The four subset-trained units below are paired with their Master-trained versions on the same validation cases "
        "in section A. Unknown procedures and the P0 fallback use each model's training vocabulary.", "",
        metrics_table(b), "", contrasts_table(training), "",
        contrasts_table(model[model.training_cohort_a.ne("master")]), "",
        "## C. Calibration and interpretation", "",
        "Negative MAE and pinball differences indicate lower losses. Exceedance is interpreted relative to 10%. "
        "Coverage is the complement of exceedance, so the intervals represent the same calibration evidence. "
        "P90−P50 is the distance between predicted quantiles. Duration ≤ 720 conditions on observed duration "
        "and supports retrospective interpretation. Complete-case selection may change cohort composition. "
        "Intervals are exploratory and pointwise, with no multiplicity adjustment. Bootstrap uncertainty is conditional "
        "on the fitted models and excludes training parameter uncertainty.", "",
        "## D. Independent verification, diagnostics and timing", "",
        f"Independent recomputation errors were {analysis['max_abs_metric_error']:.3e} for the ten unit metrics, "
        f"{stats['max_abs_error_points']:.3e} for all 75 points and {stats['max_abs_error_intervals']:.3e} for all "
        "150 endpoints. Absolute tolerance was 1e-10. Each population used 10,000 patient-cluster replicates with "
        "seed 42, shared weights for related contrasts, and case-equal aggregation. There were zero invalid resamples.", "",
        "The four fitted quantile models retained the expected feature order and dimension. Known cases received the "
        "expected one-hot columns and unknown procedures encoded to all zeros. Pipeline output and name-checked Booster "
        "output matched exactly. The original feature-name metadata warnings were retained.", "",
        "| Measured stage | Seconds |", "| --- | ---: |",
        *[f"| {key} | {elapsed(value):.3f} |" for key, value in (
            ("Read-only preflight", "frozen_preflight"), ("Prediction CLI", "prediction_cli"),
            ("Three production P0 fits", "p0_table"), ("Four LightGBM fits", "lightgbm_fit"),
            ("Statistics CLI", "statistics_cli"), ("Bootstrap sampling and computation", "statistics_sample_population"),
            ("Independent Bootstrap", "independent_bootstrap"))],
        f"| Total before report serialization | {total:.3f} |", "",
        "| Formal P1 fit | Training cases | Encoded features | Seconds |", "| --- | ---: | ---: | ---: |",
        *[f"| {row['panel']} α={row['alpha']} | {row['train_cases']:,} | {row['encoded_features']} | {row['seconds']:.3f} |" for row in fits], "",
        f"Peak working sets in bytes by process were {memory}. All 255 historical files and {smoke_count} files "
        "in the accepted and initial-attempt Smoke archives matched their pre-run SHA-256 values. "
        "Private outputs remain access-controlled and Git-ignored. There was no held-out scoring, model selection, "
        "scheduling experiment, P2 approval change or paper update.", "",
        "## Exact production commands", "", "```powershell",
        "python " + " ".join(PREDICT), "python " + " ".join(EVALUATE), "```", "",
        "The prediction-manifest checksum was saved independently in prediction_manifest.sha256. "
        "Wait for human review before Phase 26.5.", "",
    ]
    (REPORT / "summary.md").write_text("\n".join(lines), encoding="utf-8")

def main():
    R.output_paths(ROOT, EXP)
    S.destination(ROOT, STAT)
    R.require(REPORT.resolve() == REPORT and not REPORT.exists(), "Execution report already exists or is linked")
    REPORT.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(Path(__file__), REPORT / "execute_phase26.py")
    shutil.copyfile(Path(__file__).with_name("sitecustomize.py"), REPORT / "sitecustomize.py")
    timing, checklist = [], []
    t0 = perf_counter()

    @contextmanager
    def check(name):
        try:
            yield
        except Exception:
            checklist.append(dict(check=name, status="FAIL"))
            raise
        checklist.append(dict(check=name, status="PASS"))

    try:
        with check("approved Smoke record, current code and versions, formal Smoke rejection"):
            smoke, smoke_pre = verify_smoke()
            frozen_before = M.protected()
            smoke_before = smoke_snapshot()
        with check("26 inherited tests"):
            regressions = inherited_tests(timing)
        with check("frozen cohorts, historical Master models, hash chain, P1 raw crossing evidence"):
            with M.timed(timing, "frozen_preflight"):
                frames, archive, historical, provenance = R.preflight(ROOT)
                master = frames["master"]
                master_pred = R.check_master_p0(master["train"], master["validation"], historical)
                R.require(actual_counts(frames) == EXPECTED and provenance["inputs"] == smoke["inputs"]
                          and provenance["frozen_data"] == smoke_pre["frozen_data"],
                          "Frozen data differ from the accepted preflight")
        record("preflight.json", dict(status="passed", **provenance, code=smoke["code"], packages=smoke["packages"],
                                    python=smoke["python"], git_commit=smoke["git_commit"],
                                    protected_sha256=frozen_before, smoke_sha256=smoke_before,
                                    existing_tests=regressions, expected_counts=EXPECTED, expected_predictions=79370,
                                    approved_smoke_manifest=S.sha_file(M.ACCEPTANCE / "manifest.json"),
                                    final_test_access="structural_keys_only", directories_confirmed_new=True))
        with check("unchanged formal prediction CLI, ten units, four formal fits and feature checks"):
            flow = run_cli(PREDICT, "prediction", timing)
            files = manifests(EXP)
            fits = [r for r in flow if r["stage"] == "lightgbm_fit" and r["status"] == "complete"]
            p0_fits = [r for r in flow if r["stage"] == "p0_table" and r["status"] == "complete"]
            encoding = [r for r in flow if r["stage"] == "encoding_check"]
            warns = [r for r in flow if r["stage"] == "lightgbm_warning"]
            R.require(len(fits) == len(encoding) == 4 and len(p0_fits) == 3
                      and {(r["panel"], r["alpha"]) for r in fits}
                      == {(name, q) for name in ("complete_case", "duration_720") for q in (.5,.9)}
                      and sorted(r["train_cases"] for r in p0_fits) == [31985, 40114, 40442]
                      and all(r["prediction_max_abs_error"] == 0. for r in encoding),
                      "Unexpected production fit counts or feature consistency")
            summary = S.csv_table(EXP / "evaluation_metrics.csv")
            R.require(files.get("run_type","formal") == "formal" and files["test_access"] == "structural_keys_only"
                      and len(summary) == 10 and summary.n.sum() == 79370, "Formal prediction dimensions differ")
            pin = S.sha_file(EXP / "manifest.json")
            (REPORT / "prediction_manifest.sha256").write_text(pin + "  robustness/phase26_run/manifest.json\n", encoding="ascii")
        with check("pinned statistics CLI, 15 comparisons and 75 complete intervals"):
            EVALUATE.append(pin)
            stat_flow = run_cli(EVALUATE, "statistics", timing)
            statistics_source = manifests(STAT)
            results = S.csv_table(STAT / "paired_contrasts.csv")
            diagnostic = S.csv_table(STAT / "bootstrap_diagnostics.csv")
            R.require(statistics_source["status"] == "passed"
                      and statistics_source["source"]["manifest_sha256"] == pin
                      and statistics_source["source"]["externally_pinned_manifest"]
                      and len(results) == 75 and results.contrast_id.nunique() == 15
                      and diagnostic.invalid_replicates.eq(0).all()
                      and diagnostic.bootstrap_replicates.eq(10000).all(), "Formal statistics completeness differs")
        with check("independent prediction metrics, archive reuse and fixed panel counts"):
            with M.timed(timing, "independent_prediction_metrics"):
                read_csv = S.csv_table
                # Reuse the accepted independent auditor on formal CSVs without Smoke labels.
                with patch.object(M, "EXPERIMENT", EXP), patch.object(
                    S, "csv_table", lambda path, private=False, smoke=False: read_csv(path, private=private)):
                    values, audited, error = M.independent_metrics(frames, master_pred, archive)
                R.require(sum(row["cases"] for row in audited) == 79370 and len(audited) == 10,
                          "Independent formal record count mismatch")
                for unit in audited:
                    row = summary.set_index("unit_id").loc[unit["unit_id"]]
                    R.require(unit["patients"] == row.validation_patients
                              == EXPECTED[row.validation_panel][3], "Independent validation patient count mismatch")
        with check("independent all 75 points and 150 endpoints, interaction and complement"):
            with M.timed(timing, "independent_bootstrap"):
                panels = {name: parts["validation"] for name, parts in frames.items()}
                independent = M.independent_bootstrap(values, panels, results)
        with check("protected histories, Smoke archives and private output protection"):
            R.require(M.protected() == frozen_before and smoke_snapshot() == smoke_before,
                      "Historical or Smoke files changed")
            for filename in files["outputs"]:
                if filename.startswith("private/"):
                    R.require(R.git(ROOT, "check-ignore", "--quiet", "--", (EXP / filename).relative_to(ROOT),
                                    ok=(0, 1)).returncode == 0, "Private output not ignored")
            public = [EXP / f for f in files["outputs"] if not f.startswith("private/")]
            public += [STAT / f for f in statistics_source["outputs"]]
            for path in public:
                payload = path.read_text(encoding="utf-8")
                R.require(R.ID not in payload and R.PATIENT not in payload, "Public identity column found")
        analysis = dict(status="passed", evaluated_units=audited, predictions=79370, formal_lightgbm_fits=fits,
                        formal_p0_tables=p0_fits, encoding_checks=encoding, actual_warnings=warns,
                        max_abs_metric_error=error, protected_files_unchanged=255, smoke_files_unchanged=len(smoke_before))
        record("experiment_integrity.json", analysis)
        record("statistics_integrity.json", dict(status="passed", source_manifest_sha256=pin, **independent))
        memory = {"verification": M.peak_memory()["bytes"],
                  **{mode: next(r["bytes"] for r in rows if r["stage"] == "peak_memory")
                     for mode,rows in (("prediction",flow),("statistics",stat_flow))}}
        total = perf_counter()-t0
        timing.append(dict(phase="total", detail="before final report serialization", seconds=total, basis="measured"))
        produce_summary(summary, results, analysis, independent, timing, fits, total, memory, len(smoke_before))
        as_table(REPORT / "runtime_diagnostics.csv", timing)
        as_table(REPORT / "acceptance_checklist.csv", checklist)
        record("manifest.json", dict(status="PASS", phase="26.4", git_commit=smoke["git_commit"],
                                    packages=smoke["packages"], code=smoke["code"], python=smoke["python"],
                                    input_sha256=provenance["inputs"], peak_process_memory_bytes=memory,
                                    commands=[PREDICT, EVALUATE], checks=dict(passed=len(checklist), failed=0),
                                    run_manifests={str(run.relative_to(ROOT)):S.sha_file(run/"manifest.json")
                                                   for run in (EXP,STAT)},
                                    outputs={file.name:S.sha_file(file) for file in sorted(REPORT.iterdir()) if file.is_file()}))
        print(json.dumps(dict(status="PASS", passed=len(checklist), failed=0, total_seconds=total,
                              peak_memory=memory, unit_error=error, independent=independent, pin=pin,
                              smoke_files=len(smoke_before))))
    except Exception as failure:
        as_table(REPORT / "acceptance_checklist.csv", checklist or [dict(check="startup",status="FAIL")])
        if timing:
            as_table(REPORT / "runtime_diagnostics.csv", timing)
        record("failure.json", dict(status="FAIL", stage=checklist[-1]["check"] if checklist else "startup",
                                    exception=type(failure).__name__, diagnostic=str(failure) if isinstance(
                                        failure,(S.VerificationError,S.InvalidBootstrap)) else "Consult the failed stage and CLI logs."))
        raise

if __name__ == "__main__":
    main()

