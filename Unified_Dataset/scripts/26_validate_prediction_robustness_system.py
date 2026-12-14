"""Run Phase 26.3 real-data technical acceptance using only the frozen Smoke sample."""

import argparse
from collections import Counter
from contextlib import contextmanager
import csv
import importlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter
from unittest.mock import patch
import warnings

import numpy as np
import pandas as pd


S = importlib.import_module("26_evaluate_prediction_robustness")
R = S.R
ROOT = R.ROOT
ID, PATIENT, TARGET, PROC = R.ID, R.PATIENT, R.TARGET, R.PROC
LABEL = S.SMOKE_LABEL
TAG = dict(run_type=S.SMOKE_TYPE, run_label=LABEL)
BASE = ROOT / "outputs/predictions"
EXPERIMENT = BASE / "robustness/phase26_smoke"
STATISTICS = BASE / "robustness_statistics/phase26_smoke"
ACCEPTANCE = BASE / "phase26_system_acceptance"
PROTECTED_DIGEST = "6097472dc784447875b5026424fa4d25594ff29223757145147356919c65b1c7"
TOL = 1e-10
METRICS = ("p50_mae", "p90_pinball", "p90_exceedance", "p90_coverage", "mean_width_minutes")
SCALE = np.array([1., 1., 100., 100., 1.])


@contextmanager
def timed(rows, phase, detail=""):
    start = perf_counter()
    try:
        yield
    finally:
        rows.append(dict(phase=phase, detail=detail, seconds=perf_counter() - start, basis="measured"))


def protected():
    files = set()
    folders = ("reports", "outputs/predictions/historical", "outputs/predictions/lightgbm_P1",
               "outputs/predictions/lightgbm_P1_scheduling", "outputs/scheduling")
    for folder in folders:
        files.update(file for file in (ROOT / folder).rglob("*") if file.is_file())
    files.update((ROOT / "data/processed").glob("*v1*.csv"))
    files.update((ROOT / "outputs").glob("*manifest_v1.json"))
    files.update(ROOT / "scripts" / name for name in S.CODE)
    inventory = {str(file.relative_to(ROOT.parent)): S.sha_file(file) for file in sorted(files)}
    digest = R.sha(json.dumps(inventory, sort_keys=True).encode())
    R.require(len(inventory) == 255 and digest == PROTECTED_DIGEST,
              "Historical protection baseline does not match Phase 26.2")
    return inventory


def panel_hash(frame):
    return R.sha(json.dumps(sorted(zip(frame[ID], frame[PATIENT], strict=True)),
                            ensure_ascii=True, separators=(",", ":")).encode())


def sample(full):
    master = full["master"]
    draws = {}
    for split, size, index in (("train", 2000, 0), ("validation", 500, 1)):
        population = sorted(master[split][PATIENT].unique())
        rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(42, spawn_key=(index,))))
        chosen = set(rng.choice(population, size=size, replace=False))
        draws[split] = master[split][master[split][PATIENT].isin(chosen)]
        R.require(draws[split][PATIENT].nunique() == size, "Smoke patient sample count mismatch")
    frames = {panel: {split: data[data[ID].isin(draws[split][ID])].reset_index(drop=True)
                      for split, data in parts.items()}
              for panel, parts in full.items()}
    frames["master"]["train"] = master["train"]
    panels = {panel: parts["validation"] for panel, parts in frames.items()}
    S.validate_panel_set(panels)
    sizes = list(R.inventory(frames))
    for row in sizes:
        data = frames[row["panel"]][row["split"]]
        row["membership_sha256"] = panel_hash(data)
        row["source"] = ("full_master_training" if (row["panel"], row["split"]) == ("master", "train")
                         else "common_patient_sample_intersected_with_frozen_membership")
    return frames, dict(
        seed=42, method="PCG64 SeedSequence streams 0 (train), 1 (validation); sorted patients, without replacement",
        train_sample=dict(patients=2000, cases=len(draws["train"]),
                          procedures=draws["train"][PROC].nunique(), membership_sha256=panel_hash(draws["train"])),
        validation_sample=dict(patients=500, cases=len(draws["validation"]),
                               membership_sha256=panel_hash(draws["validation"])),
        panels=sizes, membership_digest="SHA-256 of sorted case/patient membership, never exported as rows",
    )


def regression(timing):
    results = {}
    for name in ("26_validate_prediction_robustness.py", "26_validate_prediction_robustness_statistics.py"):
        with timed(timing, "regression_tests", name):
            cmd = [sys.executable, "-B", f"Unified_Dataset/scripts/{name}"]
            result = subprocess.run(cmd, cwd=ROOT.parent, capture_output=True, text=True, encoding="utf-8")
        (ACCEPTANCE / f"{Path(name).stem}.log").write_text(
            f"{LABEL}\n" + result.stdout + result.stderr, encoding="utf-8")
        R.require(result.returncode == 0 and "Ran 13 tests in" in result.stderr, "Phase 26 regression suite failed")
        results[name] = dict(command=cmd[1:], passed=13, failed=0)
    return results


def p0_table(train, timing, panel):
    R.require_split(train, "train")
    with timed(timing, "p0_table", panel):
        return R.P0.fit(train)


def p0_predict(cases, table):
    R.require_split(cases, "validation")
    pred = R.P0.predict(cases, *table, R.THRESHOLD)
    return pred.assign(P90_RAW=pred.P90, CROSSING=False)


def encode_check(pipeline, train, cases, q, legacy_prediction):
    pre, model = (pipeline.named_steps[name] for name in ("preprocess", "model"))
    feature_names = pre.get_feature_names_out()
    procedures = sorted(train[PROC].unique())
    R.require(list(feature_names) == ["categorical__" + PROC + "_" + proc for proc in procedures]
              and model.n_features_in_ == len(procedures)
              and model.feature_name_ == [f"Column_{i}" for i in range(len(procedures))],
              "One-hot feature names or dimensions differ")
    lookup = {proc: i for i, proc in enumerate(procedures)}
    for panel in (train, cases):
        encoded = pre.transform(panel[[PROC]])
        dense = encoded.toarray() if hasattr(encoded, "toarray") else encoded
        expected = np.array([lookup.get(proc, -1) for proc in panel[PROC]])
        row, col = np.nonzero(dense)
        R.require(dense.shape == (len(panel), len(procedures))
                  and np.array_equal(row, np.flatnonzero(expected >= 0))
                  and np.array_equal(col, expected[expected >= 0])
                  and np.all(dense[row, col] == 1.), "One-hot column order or unknown coding differs")
    named = pd.DataFrame(dense, columns=model.feature_name_)
    checked = np.expm1(model.booster_.predict(named, validate_features=True, num_threads=R.JOBS))
    error = float(np.max(np.abs(legacy_prediction - checked)))
    R.require(error <= TOL, "Legacy and name-checked Booster predictions differ")
    params = model.get_params()
    R.require(params["alpha"] == q and params["n_jobs"] == R.JOBS
              and all(params[key] == val for key, val in R.PARAMS.items()), "Smoke model parameters differ")
    return dict(quantile=q, encoded_features=len(procedures), unknown_cases=int((expected < 0).sum()),
                train_cases=len(train), validation_cases=len(cases), prediction_max_abs_error=error,
                ordered_columns_verified=True, unknown_all_zero_verified=True)


def predict_smoke(frames, master_table, archive, timing):
    tables = {"master": master_table}
    for panel in R.PANELS[1:]:
        tables[panel] = p0_table(frames[panel]["train"], timing, panel)
    scores, details, support, encodings, logs = [], [], [], [], []
    for family, train_name, val_name in R.COMBINATIONS:
        train, cases = frames[train_name]["train"], frames[val_name]["validation"]
        counts = train[PROC].value_counts()
        if train_name != "master":
            original = R.P1.lgb.LGBMRegressor.fit

            def time_fit(model, *args, **kwargs):
                with timed(timing, "lightgbm_fit", f"{train_name}/alpha={model.alpha}"):
                    return original(model, *args, **kwargs)

            with patch.object(R.P1.lgb.LGBMRegressor, "fit", time_fit):
                models = R.fit_subset_p1(train_name, train)
        for model in ("P0", "P1"):
            key = R.unit_id(model, train_name, val_name)
            source = S.SOURCES[model, train_name == "master"]
            crossing_source = R.INFERRED_ZERO if source == "archived_master_validation" else "case_level_raw"
            with timed(timing, "prediction", key):
                if model == "P0":
                    pred = p0_predict(cases, tables[train_name])
                elif crossing_source == R.INFERRED_ZERO:
                    pred = archive.for_panel(cases)
                else:
                    with warnings.catch_warnings(record=True) as caught:
                        warnings.simplefilter("always")
                        pred = R.P1.predict(models, cases, [PROC])
                    for warning in caught:
                        message = str(warning.message)
                        R.require(message == "X does not have valid feature names, but LGBMRegressor was fitted with feature names",
                                  "Unexpected warning in Smoke LightGBM prediction")
                        logs.append(dict(training_panel=train_name, category=warning.category.__name__, message=message))
            if source == "subset_training_lightgbm":
                with timed(timing, "feature_encoding_audit", train_name):
                    for q, pipeline in models.items():
                        legacy = pred["P50" if q == .5 else "P90_RAW"].to_numpy()
                        encodings.append(dict(training_panel=train_name, **encode_check(pipeline, train, cases, q, legacy)))
                    R.require(np.array_equal(pred.P90, np.maximum(pred.P50, pred.P90_RAW))
                              and np.array_equal(pred.CROSSING, pred.P90_RAW.lt(pred.P50)),
                              "Raw quantile correction mismatch")
            metrics, private = R.evaluate(cases, pred, counts, model, crossing_source=crossing_source)
            scores.append(dict(unit_id=key, family=family, model=model, train_panel=train_name,
                               validation_panel=val_name, prediction_source=source, train_cases=len(train),
                               train_patients=train[PATIENT].nunique(), validation_patients=cases[PATIENT].nunique(),
                               **metrics))
            details.append(private.assign(unit_id=key))
            fields = ("unseen_n", "unseen_rate", "unseen_procedure_count", "fallback_n", "fallback_rate", "fallback_usage")
            support.append(dict(unit_id=key, train_procedures=len(counts),
                                train_procedures_with_one_case=int(counts.eq(1).sum()),
                                **{field: metrics[field] for field in fields}))
    return scores, support, pd.concat(details, ignore_index=True), encodings, logs


def mark_experiment_tables():
    path = EXPERIMENT / "manifest.json"
    manifest = R.read_json(path)
    for name in manifest["outputs"]:
        file = EXPERIMENT / name
        # Preserve CSV numerical text and blank raw values without a dataframe round trip.
        with file.open(encoding="utf-8", newline="") as handle:
            header, *rows = csv.reader(handle)
        with file.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(["run_label", *header])
            writer.writerows([LABEL, *row] for row in rows)
        manifest["outputs"][name] = S.sha_file(file)
    path.write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def max_error(actual, expected, description):
    residual = np.abs(np.asarray(actual, dtype=float) - np.asarray(expected, dtype=float))
    maximum = float(np.max(residual))
    R.require(np.isfinite(maximum) and maximum <= TOL, f"Independent discrepancy ({description})")
    return maximum


def independent_metrics(frames, master_pred, archive):
    metrics = S.csv_table(EXPERIMENT / "evaluation_metrics.csv", smoke=True).set_index("unit_id")
    data = S.csv_table(EXPERIMENT / "private/predictions_PRIVATE.csv", private=True, smoke=True)
    values, checks, errors = {}, [], []
    for key, score in metrics.iterrows():
        expected = frames[score.validation_panel]["validation"].sort_values(ID)
        private = data[data.unit_id.eq(key)].sort_values(ID)
        R.require(list(expected[ID]) == list(private[ID]), "Independent case panel mismatch")
        y = expected[TARGET].to_numpy()
        p50, p90 = private.P50.to_numpy(), private.P90.to_numpy()
        error = y - p90
        contributions = np.column_stack((abs(y - p50), np.where(error >= 0, .9*error, -.1*error),
                                         y > p90, y <= p90, p90 - p50))
        rate = contributions[:, 2].mean()
        training = frames[score.train_panel]["train"]
        unseen = ~expected[PROC].isin(set(training[PROC])).to_numpy()
        adjusted = p90 < p50
        R.require(not adjusted.any() and np.array_equal(unseen, private.UNSEEN.eq("True")),
                  "Independent unseen or adjusted crossing mismatch")
        if score.model == "P0":
            R.require(np.array_equal(unseen, private.FALLBACK.eq("True")), "Independent P0 fallback mismatch")
            if score.train_panel == "master":
                errors.append(max_error(private[["P50", "P90"]],
                                        master_pred.set_index(ID).loc[private[ID], ["P50", "P90"]],
                                        "full-training Master P0 reuse"))
            errors.append(max_error([unseen.sum(), unseen.mean()], [score.fallback_n, score.fallback_rate],
                                    "P0 fallback totals"))
            R.require(score.fallback_usage == "global_train_quantiles", "P0 fallback source mismatch")
        else:
            R.require(private.FALLBACK.eq("not_applicable").all()
                      and score.fallback_usage == "not_applicable"
                      and score.fallback_n == score.fallback_rate == "", "P1 fallback metadata mismatch")
        if score.model == "P1" and score.train_panel == "master":
            R.require(private.P90_RAW.eq("").all() and score.raw_crossing_source == R.INFERRED_ZERO,
                      "Independent Master P1 raw provenance mismatch")
            reference = archive.predictions.set_index(ID).loc[private[ID], ["P50", "P90"]]
            errors.append(max_error(private[["P50", "P90"]], reference, "Master P1 archived reuse"))
            crossing = np.zeros(len(private), dtype=bool)
        else:
            raw = private.P90_RAW.to_numpy(dtype=float)
            crossing = raw < p50
            R.require(np.array_equal(np.maximum(p50, raw), p90)
                      and score.raw_crossing_source == "case_level_raw", "Independent P90 correction mismatch")
        R.require(np.array_equal(crossing, private.CROSSING.eq("True")), "Independent raw crossing flag mismatch")
        extras = dict(n=len(y), median_width_minutes=np.median(p90-p50), calibration_gap_pp=abs(rate-.1)*100,
                      raw_crossing_n=crossing.sum(), raw_crossing_rate=crossing.mean(),
                      adjusted_crossing_n=adjusted.sum(), adjusted_crossing_rate=adjusted.mean(),
                      unseen_n=unseen.sum(), unseen_rate=unseen.mean(),
                      unseen_procedure_count=expected.loc[unseen, PROC].nunique())
        point = contributions.mean(axis=0)
        errors.append(max_error([*point, *extras.values()], score[[*METRICS, *extras]].to_numpy(float), "unit metrics"))
        values[key] = (expected[PATIENT].to_numpy(), contributions)
        checks.append(dict(unit_id=key, cases=len(y), patients=expected[PATIENT].nunique(),
                           unseen_cases=int(unseen.sum()), raw_crossing_cases=int(crossing.sum()),
                           adjusted_crossing_cases=int(adjusted.sum())))
    return values, checks, max(errors)


def independent_bootstrap(values, panels, results):
    plan = S.contrast_plan()
    errors, point_errors, identities, complements = [], [], [], []
    points = {key: rows.mean(axis=0) for key, (_, rows) in values.items()}
    for stream, population in enumerate(R.PANELS):
        specs = [item for item in plan if item["population"] == population]
        patients = sorted(set(panels[population][PATIENT]))
        mapping = {patient: i for i, patient in enumerate(patients)}
        keys = sorted({unit for spec in specs for unit in (*spec["a"], *spec["b"])})
        coords = {unit: np.array([mapping[p] for p in values[unit][0]]) for unit in keys}
        generator = np.random.Generator(np.random.PCG64(np.random.SeedSequence(42, spawn_key=(stream,))))
        resampled = {unit: np.empty((10_000, len(METRICS))) for unit in keys}
        # Unlike the production implementation, compute weights for each individual case.
        for start in range(0, 10_000, 125):
            length = min(125, 10_000 - start)
            draws = generator.integers(len(patients), size=(length, len(patients)))
            frequency = np.zeros((length, len(patients)), dtype=int)
            np.add.at(frequency, (np.arange(length)[:, None], draws), 1)
            for unit in keys:
                weights = frequency[:, coords[unit]]
                denominator = weights.sum(axis=1)
                R.require((denominator > 0).all(), "Independent bootstrap found an empty required panel")
                resampled[unit][start:start+length] = (weights @ values[unit][1]) / denominator[:, None]
        for spec in specs:
            a, b = spec["a"], spec["b"]
            observed = results[results.contrast_id.eq(spec["contrast_id"])].set_index("metric").loc[list(METRICS)]
            point = points[a[0]] - points[b[0]]
            replicates = resampled[a[0]] - resampled[b[0]]
            if len(a) == 2:
                point = point + points[b[1]] - points[a[1]]
                replicates = replicates + resampled[b[1]] - resampled[a[1]]
                components = np.column_stack([points[key] for key in (*a, *b)])
                names = ["a_p1_estimate", "a_p0_estimate", "b_p1_estimate", "b_p0_estimate"]
                identities.append(max_error(observed[names], components, "interaction components"))
                identities.append(max_error(observed.estimate_a - observed.estimate_b, point*SCALE,
                                            "interaction four-term identity"))
            interval = np.quantile(replicates * SCALE, [.025, .975], axis=0).T
            point_errors.append(max_error(observed.difference, point*SCALE, "contrast point"))
            errors.append(max_error(observed[["ci_lower", "ci_upper"]], interval, "full bootstrap interval"))
            cov, exc = observed.loc["p90_coverage"], observed.loc["p90_exceedance"]
            complements.append(max_error([cov.difference, cov.ci_lower, cov.ci_upper],
                                         [-exc.difference, -exc.ci_upper, -exc.ci_lower], "coverage complement"))
    return dict(replicates_per_population=10000, checked_contrasts=len(plan), checked_intervals=len(results),
                interval_endpoints=2*len(results), max_abs_error_points=max(point_errors),
                max_abs_error_intervals=max(errors), max_interaction_error=max(identities),
                max_complement_error_percentage_points=max(complements), absolute_tolerance=TOL,
                discrepancies=0, method="Independent individual case weights from shared patient draws")


def write_table(path, rows):
    frame = pd.DataFrame(rows)
    frame.insert(0, "run_label", LABEL)
    frame.to_csv(path, index=False, mode="x")


def record(name, value):
    S.write_json(ACCEPTANCE / name, {**TAG, **value})


def peak_memory():
    try:
        if sys.platform == "win32":
            import ctypes
            from ctypes import wintypes

            class Counters(ctypes.Structure):
                _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                            *((name, ctypes.c_size_t) for name in (
                                "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage",
                                "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage"))]

            values = Counters()
            values.cb = ctypes.sizeof(values)
            ctypes.windll.kernel32.GetCurrentProcess.restype = wintypes.HANDLE
            handle = ctypes.windll.kernel32.GetCurrentProcess()
            check = ctypes.windll.psapi.GetProcessMemoryInfo
            check.argtypes = (wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD)
            if check(handle, ctypes.byref(values), values.cb):
                return dict(bytes=int(values.PeakWorkingSetSize), method="Windows process peak working set")
        else:
            import resource
            peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            return dict(bytes=int(peak * (1 if sys.platform == "darwin" else 1024)), method="Process peak RSS")
    except (OSError, AttributeError, ImportError):
        pass
    return dict(bytes=None, method="Unavailable")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-smoke", action="store_true", required=True)
    parser.parse_args()
    _, private = R.output_paths(ROOT, EXPERIMENT)
    S.destination(ROOT, STATISTICS)
    R.require(ACCEPTANCE.resolve() == ACCEPTANCE and not ACCEPTANCE.exists(), "Acceptance directory already exists or linked")
    ACCEPTANCE.mkdir(parents=True, exist_ok=False)
    started = perf_counter()
    timing, checklist = [], []

    @contextmanager
    def check(name):
        try:
            yield
        except Exception:
            checklist.append(dict(check=name, status="FAIL"))
            raise
        checklist.append(dict(check=name, status="PASS"))

    command = "python -B Unified_Dataset/scripts/26_validate_prediction_robustness_system.py --run-smoke"
    version = dict(git_commit=R.git(ROOT, "rev-parse", "HEAD").stdout.strip(),
                   python=sys.version.split()[0], packages={name: importlib.metadata.version(name)
                             for name in ("numpy", "pandas", "scikit-learn", "lightgbm", "scipy")},
                   code={f.name: S.sha_file(f) for f in sorted((ROOT / "scripts").glob("26*.py"))})
    try:
        with check("protected Phase 26.2 baseline"), timed(timing, "historical_snapshot_before"):
            before = protected()
        with check("26 inherited tests and synthetic failure paths"):
            regressions = regression(timing)
        with check("frozen partition, P1 archive, configuration and raw zero-crossing evidence"):
            with timed(timing, "full_data_preflight"):
                full, archive, historical, provenance = R.preflight(ROOT)
        with check("full 40,442-case Master P0 historical regression"):
            master_table = p0_table(full["master"]["train"], timing, "master")
            with timed(timing, "prediction", "master_p0_full_historical_regression"):
                master_pred = p0_predict(full["master"]["validation"], master_table)
                reference = R.P0.metrics(full["master"]["validation"], master_pred)
                R.reproduce(reference, historical,
                            ("n", "p50_mae", "p90_pinball", "p90_exceedance", "fallback_n", "unseen_n"))
        with check("deterministic common patient samples and frozen subset masks"), timed(timing, "sample"):
            frames, sampling = sample(full)
        record("preflight.json", dict(**provenance, **version, sampling=sampling, regression=regressions,
                                     protected_sha256=before, master_p0_historical_metrics=reference,
                                     test_access="structural_keys_only"))
        with check("ten predictions and four real Smoke LightGBM encoding checks"):
            scores, support, details, encodings, warning_log = predict_smoke(frames, master_table, archive, timing)
            R.require(len(scores) == 10 and len(encodings) == 4
                      and sum(row["phase"] == "lightgbm_fit" for row in timing) == 4,
                      "Unexpected Smoke evaluation or model fit count")
            record("feature_name_diagnostics.json", dict(checks=encodings, warnings=warning_log))
        with check("controlled output and formal ingestion rejects Smoke"), timed(timing, "prediction_output"):
            R.write_results(EXPERIMENT, private, frames, scores, support, details,
                            dict(**provenance, **TAG, sampling=sampling, phase="26.3"))
            mark_experiment_tables()
            try:
                S.read_manifest(EXPERIMENT)
            except S.VerificationError as failure:
                R.require(str(failure) == "Formal evaluation rejects Smoke artifacts", "Unexpected manifest rejection")
            else:
                raise ValueError("Formal mode accepted Smoke artifacts")
        with check("prediction artifacts ingested with production provenance and key checks"):
            with timed(timing, "statistics_input_validation"):
                units, panels, source_error, source = S.load_input(
                    EXPERIMENT, ROOT, S.sha_file(EXPERIMENT / "manifest.json"), smoke_setup=sample)
        with check("production 15 contrasts and 75 intervals"):
            population_sampler = S.sample_population

            def time_population(units, panels, population, replicates):
                with timed(timing, "bootstrap_population", population):
                    return population_sampler(units, panels, population, replicates)

            with timed(timing, "bootstrap_and_contrast_evaluation"):
                with patch.object(S, "sample_population", time_population):
                    table, diagnostics, integrity = S.calculate(units, panels)
        with check("independent unit metrics, P0 fallback and P1 archive/crossing"):
            with timed(timing, "independent_prediction_metrics"):
                values, checks, unit_error = independent_metrics(frames, master_pred, archive)
        with check("independent points, 150 interval endpoints, interaction and coverage complement"):
            with timed(timing, "independent_bootstrap"):
                independent = independent_bootstrap(values, panels, table)
        with check("255 protected SHA-256 values unchanged"), timed(timing, "historical_snapshot_after"):
            R.require(protected() == before, "Protected files changed during acceptance")
        record("experiment_integrity.json", dict(status="passed", units=checks, fits=4, p0_tables=3,
                                                 max_abs_metric_error=unit_error, feature_checks=encodings,
                                                 prediction_rows=len(details), historical_files_unchanged=255))
        integrity.update(max_abs_error_source_metrics=source_error, independent=independent,
                         independent_unit_max_abs_error=unit_error)
        record("statistics_integrity.json", integrity)
        with check("statistics output hashes and aggregate-only schema"), timed(timing, "statistics_output"):
            S.write_output(STATISTICS, table, diagnostics, integrity, source)
            outbound = R.read_json(STATISTICS / "manifest.json")
            R.require(all(S.sha_file(STATISTICS / name) == digest for name, digest in outbound["outputs"].items())
                      and not {ID, PATIENT} & set(table), "Smoke statistics output integrity differs")
        status = "PASS"
    except (ValueError, OSError, KeyError, TypeError) as exc:
        status = "FAIL"
        # Validation errors written here use aggregate-only diagnostics.
        record("failure.json", dict(status="failed", stage=checklist[-1]["check"] if checklist else "startup",
                                   error=str(exc) if isinstance(exc, S.InvalidBootstrap) else type(exc).__name__,
                                   bootstrap_diagnostics=getattr(exc, "diagnostics", [])))
    elapsed = perf_counter() - started
    timing.append(dict(phase="total", detail="excluding final report serialization", seconds=elapsed, basis="measured"))
    write_table(ACCEPTANCE / "runtime_diagnostics.csv", timing)
    write_table(ACCEPTANCE / "acceptance_checklist.csv", checklist)
    failures = sum(row["status"] == "FAIL" for row in checklist)
    summary = [f"# Phase 26.3 system acceptance\n\n{LABEL}\n", f"Verdict **{status}**, "
               f"{len(checklist)-failures} system checks passed, {failures} failed. Total measured {elapsed:.3f} s.\n",
               f"Command: `{command}`\n"]
    memory = peak_memory()
    prior_attempt = BASE / "phase26_system_acceptance_attempt1/attempt_note.json"
    if prior_attempt.is_file():
        summary.append("The initial attempt is archived separately. Its four small fits completed before a CSV "
                       "numeric conversion error in independent verification. The accepted run repeated the "
                       "same deterministic sample to obtain complete per-stage timing.\n")
    if status == "PASS":
        maximum = max(unit_error, source_error, *(independent[key] for key in (
            "max_abs_error_points", "max_abs_error_intervals", "max_interaction_error", "max_complement_error_percentage_points")))
        summary.extend([
            "All 26 inherited tests passed. The Smoke run produced 10 units, 15 contrasts and 75 intervals. "
            "Three P0 tables were constructed and four sampled-cohort LightGBM fits completed. Master P1 was reused.\n",
            "| Panel | Train cases | Train patients | Validation cases | Validation patients |\n"
            "| --- | ---: | ---: | ---: | ---: |\n" + "\n".join(
                f"| {panel} | {len(parts['train'])} | {parts['train'][PATIENT].nunique()} | "
                f"{len(parts['validation'])} | {parts['validation'][PATIENT].nunique()} |"
                for panel, parts in frames.items()) + "\n",
            f"Maximum independent error {maximum:.3e}, tolerance {TOL:.1e}. Historical file hashes matched for all 255 paths. "
            f"Peak memory {memory['bytes']} bytes ({memory['method']}, excludes child processes).\n",
            "The full Master validation population has 5,711 patients versus 500 in this Smoke run. "
            "With unchanged bootstrap settings, Master weight generation therefore processes about 11.4 times "
            "as many patient draws. Full-cohort training and wall time were not measured. The batched calculation "
            "keeps working arrays bounded by patient count and batch size. Smoke effect sizes are technical checks only.\n",
            "No held-out performance, scheduling experiment, feature approval change or formal ten-unit run. "
            "Phase 26.4 awaits separate approval.\n",
        ])
    (ACCEPTANCE / "summary.md").write_text("\n".join(summary), encoding="utf-8")
    record("manifest.json", dict(
        status=status, command=command, **version, peak_process_memory=memory,
        checks=dict(passed=len(checklist)-failures, failed=failures),
        inputs=provenance["inputs"] if "provenance" in locals() else {},
        prior_attempt_note_sha256=S.sha_file(prior_attempt) if prior_attempt.is_file() else None,
        smoke_manifests={path.relative_to(ROOT).as_posix(): S.sha_file(path)
                         for path in (EXPERIMENT / "manifest.json", STATISTICS / "manifest.json") if path.exists()},
        outputs={file.name: S.sha_file(file) for file in sorted(ACCEPTANCE.iterdir()) if file.is_file()},
    ))
    print(f"{LABEL}\n{status}: {len(checklist)-failures} checks passed, {failures} failed ({elapsed:.2f} s)")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
