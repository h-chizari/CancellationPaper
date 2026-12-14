"""Paired validation-only statistics for a completed Phase 26 robustness run."""

import argparse
from dataclasses import dataclass
import importlib
import importlib.metadata
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd


R = importlib.import_module("26_prediction_robustness")
ROOT = R.ROOT
REPLICATES, SEED, BATCH_SIZE = 10_000, 42, 128
PERCENTILES = (2.5, 97.5)
TOL = 1e-10
SMOKE_TYPE = "phase26_system_acceptance_smoke"
SMOKE_LABEL = "SMOKE TEST — NOT FOR MANUSCRIPT RESULTS"
METRICS = {
    "p50_mae": ("primary", "minutes", 1.),
    "p90_pinball": ("primary", "minutes", 1.),
    "p90_exceedance": ("primary", "percentage_points", 100.),
    "p90_coverage": ("complementary", "percentage_points", 100.),
    "mean_width_minutes": ("supplementary", "minutes", 1.),
}
OUTPUTS = {
    "cohort_inventory.csv", "evaluation_metrics.csv", "procedure_support.csv",
    "private/predictions_PRIVATE.csv", "private/training_procedure_counts_PRIVATE.csv",
}
SOURCES = {
    ("P0", True): "reconstructed_master_quantile_table",
    ("P1", True): "archived_master_validation",
    ("P0", False): "subset_training_quantile_table",
    ("P1", False): "subset_training_lightgbm",
}
CODE = ("13_historical_quantiles.py", "14_quantile_uncertainty_LightGBM.py",
        "26_prediction_robustness.py", "26_validate_prediction_robustness.py")


class VerificationError(ValueError):
    """An error with a diagnostic safe to include in aggregate logs."""


def require(condition, message):
    if not condition:
        raise VerificationError(message)


def units_plan():
    return {R.unit_id(model, train, val): (family, model, train, val)
            for family, train, val in R.COMBINATIONS for model in ("P0", "P1")}


def contrast_plan():
    subtypes = {"model": "p1_minus_p0", "evaluation_subset": "within_model",
                "evaluation_subset_model_difference": "model_difference_interaction",
                "training_cohort": "within_model"}
    specs = []
    for item in R.contrasts_plan():
        a, b = (tuple(item[k]) if isinstance(item[k], list) else (item[k],)
                for k in ("current", "baseline"))
        effect = item["effect"]
        kind = "evaluation_subset" if effect.startswith("evaluation_subset") else effect
        specs.append(dict(contrast_id="__".join((effect, *a, "minus", *b)),
                          contrast_type=kind, contrast_subtype=subtypes[effect],
                          a=a, b=b, population=item["cluster_sampling_panel"]))
    require(len(specs) == len({s["contrast_id"] for s in specs}) == 15,
            "Incomplete or duplicate contrast plan")
    return specs


def sha_file(path):
    require(path.is_file() and not path.is_symlink(), "Missing or linked verification file")
    return R.sha(path.read_bytes())


def read_manifest(directory, pin=None, *, smoke=False):
    path = directory / "manifest.json"
    digest = sha_file(path)
    require(pin is None or digest == pin.lower(), "Input manifest checksum mismatch")
    manifest = R.read_json(path)
    if smoke:
        require(manifest.get("run_type") == SMOKE_TYPE and manifest.get("run_label") == SMOKE_LABEL,
                "Explicit Smoke provenance is required")
    else:
        require(manifest.get("run_type", "formal") == "formal", "Formal evaluation rejects Smoke artifacts")
    require(manifest["status"] == "complete" and manifest["units"] == 10
            and manifest["test_access"] == "structural_keys_only", "Incomplete or non-validation source run")
    stats = manifest["statistics"]
    require((stats["bootstrap_replicates"], stats["seed"], stats["ci"], stats["cluster"], stats["weighting"])
            == (REPLICATES, SEED, "pointwise_95_percentile", "patient", "case_equal")
            and stats["comparisons"] == R.contrasts_plan(), "Source statistical plan differs")
    require(manifest["private_predictions"] == {
        "patient_linkage": "join_case_key_to_frozen_validation_data_locally",
        "archived_raw_p90": "unavailable", "git_ignored": True,
    }, "Private prediction source metadata differs")
    require(manifest["packages"]["lightgbm"] == R.LGB_VERSION, "Unapproved LightGBM source version")
    require(set(manifest["outputs"]) == OUTPUTS, "Incomplete or unexpected Phase 26.1 outputs")
    for name, archived_hash in manifest["outputs"].items():
        path = directory / name
        require(path.resolve() == path and sha_file(path) == archived_hash, "Phase 26.1 output checksum mismatch")
    return manifest, digest


def verify_provenance(manifest, current, root):
    for field in ("inputs", "archived_p1_config", "prediction_protocol"):
        require(manifest[field] == current[field], f"Phase 26.1 source mismatch ({field})")
    require(set(manifest["code"]) == set(CODE), "Incomplete source code checksums")
    for name, digest in manifest["code"].items():
        require(sha_file(root / "scripts" / name) == digest, "Phase 26.1 source code checksum mismatch")
    require(manifest["frozen_data"].keys() == current["frozen_data"].keys(), "Frozen source set mismatch")
    for name, archived in manifest["frozen_data"].items():
        live = current["frozen_data"][name]
        expected = live["archived_sha256"]
        require(archived["archived_sha256"] == expected
                and archived["lf_sha256"] == live["lf_sha256"], "Frozen source content mismatch")
        if archived != live:
            require(archived["lf_sha256"] == expected and archived["git_index_eol"] == "lf",
                    "Unexplained frozen source provenance mismatch")
            if archived["verification"] == "exact_bytes":
                require(archived["raw_sha256"] == expected and archived["git_worktree_eol"] == "lf",
                        "Invalid archived LF provenance")
            else:
                lf = (root / name).read_bytes().replace(b"\r\n", b"\n")
                require(archived["verification"] == "verified_crlf_to_lf"
                        and archived["git_worktree_eol"] == "crlf" and b"\r" not in lf
                        and archived["raw_sha256"] == R.sha(lf.replace(b"\n", b"\r\n")),
                        "Invalid archived CRLF provenance")


def csv_table(path, *, private=False, smoke=False):
    dtype = {R.PROC: str}
    if private:
        dtype.update({R.ID: str, "CROSSING": str, "UNSEEN": str, "FALLBACK": str})
    frame = pd.read_csv(path, dtype=dtype, keep_default_na=False, float_precision="round_trip")
    if smoke:
        require("run_label" in frame and frame.run_label.eq(SMOKE_LABEL).all(), "Missing Smoke table label")
        frame = frame.drop(columns="run_label")
    return frame


def close(actual, expected, error):
    require(np.allclose(actual, expected, atol=TOL, rtol=0), error)
    return float(np.max(np.abs(np.asarray(actual) - np.asarray(expected))))


def columns_match(actual, expected):
    """Compare aggregate records without returning row content in errors."""
    require(set(actual) == set(expected), "Unexpected aggregate metric schema")
    errors = [0.]
    for key, value in expected.items():
        recorded = actual[key]
        if value is None:
            require(recorded == "", "Unexpected value for an inapplicable diagnostic")
        elif isinstance(value, str):
            require(recorded == value, "Evaluation source or diagnostic metadata mismatch")
        else:
            errors.append(close(float(recorded), float(value), "Evaluation metric mismatch"))
    return max(errors)


def boolean_column(series):
    require(series.isin(["True", "False"]).all(), "Invalid private Boolean flag")
    return series.eq("True")


def validate_panel_set(panels):
    require(set(panels) == set(R.PANELS), "Incomplete validation panel set")
    master = panels["master"]
    R.require_split(master, "validation")
    for name in R.PANELS[1:]:
        panel = panels[name]
        require(set(panel[R.ID]) < set(master[R.ID]), "Validation panel is not a proper Master subset")
        expected = master[master[R.ID].isin(panel[R.ID])]
        R.validate_panel_identity(expected, panel)


@dataclass
class Unit:
    model: str
    train: str
    panel: str
    cases: pd.DataFrame
    predictions: pd.DataFrame
    metrics: dict


def validate_units(frames, archive, summaries, private, historical=None):
    planned = units_plan()
    require(set(private) == {"unit_id", *R.PRIVATE_COLUMNS}, "Unexpected private prediction schema")
    require(summaries.unit_id.is_unique and set(summaries.unit_id) == set(planned)
            and set(private.unit_id) == set(planned), "Incomplete or repeated evaluation units")
    panels = {name: frame["validation"] for name, frame in frames.items()}
    validate_panel_set(panels)
    lookup = summaries.set_index("unit_id")
    evaluated, errors = {}, []
    for key, (family, model, train, val) in planned.items():
        cases = panels[val].sort_values([R.PATIENT, R.ID]).reset_index(drop=True)
        training = frames[train]["train"]
        R.require_split(training, "train")
        support = training[R.PROC].value_counts()
        try:
            data = R.align_keys(cases, private.loc[private.unit_id.eq(key)].drop(columns="unit_id"))
        except ValueError as exc:
            raise VerificationError(f"{key}: {exc}") from None
        archived_p1 = model == "P1" and train == "master"
        for col in ("P50", "P90"):
            data[col] = pd.to_numeric(data[col], errors="coerce")
        for col in ("CROSSING", "UNSEEN"):
            data[col] = boolean_column(data[col])
        if archived_p1:
            require(data.P90_RAW.eq("").all() and not data.CROSSING.any(), "Invalid archived P1 raw evidence")
            archived = archive.for_panel(cases)
            errors.append(close(data[["P50", "P90"]], archived[["P50", "P90"]],
                                "Private Master P1 predictions differ from the verified archive"))
            source = R.INFERRED_ZERO
            predictions = data.drop(columns=["CROSSING", "P90_RAW"])
        else:
            source = "case_level_raw"
            # This column is read as text when archived rows are blank. Use the
            # same round-trip float conversion as the official quantile columns.
            data["P90_RAW"] = data.P90_RAW.map(float)
            predictions = data
        if model == "P0":
            data["FALLBACK"] = boolean_column(data.FALLBACK)
            require(data.P90_RAW.eq(data.P90).all() and not data.CROSSING.any(),
                    "Unexpected raw crossing in the empirical P0 quantiles")
        scores, checked = R.evaluate(cases, predictions, support, model, crossing_source=source)
        for flag in ("CROSSING", "UNSEEN", "FALLBACK"):
            require(np.array_equal(data[flag], checked[flag]), "Private prediction flag mismatch")
        expected = dict(family=family, model=model, train_panel=train, validation_panel=val,
                        prediction_source=SOURCES[model, train == "master"],
                        train_cases=len(training), train_patients=training[R.PATIENT].nunique(),
                        validation_patients=cases[R.PATIENT].nunique(), **scores)
        errors.append(columns_match(lookup.loc[key].to_dict(), expected))
        evaluated[key] = Unit(model, train, val, cases, checked, scores)
        if historical is not None and (model, train, val) == ("P0", "master", "master"):
            R.reproduce(scores, historical,
                        ("n", "p50_mae", "p90_pinball", "p90_exceedance", "fallback_n", "unseen_n"))
    master = evaluated[R.unit_id("P0", "master", "master")].predictions.set_index(R.ID)
    for panel in R.PANELS[1:]:
        pred = evaluated[R.unit_id("P0", "master", panel)].predictions
        errors.append(close(pred[["P50", "P90"]], master.loc[pred[R.ID], ["P50", "P90"]],
                            "Master P0 predictions differ across overlapping panels"))
    return evaluated, max(errors)


def check_companions(directory, frames, units, *, smoke=False):
    counts = csv_table(directory / "private/training_procedure_counts_PRIVATE.csv", smoke=smoke).set_index(
        ["train_panel", R.PROC])["training_cases"]
    expected = {(panel, proc): n for panel, parts in frames.items()
                for proc, n in parts["train"][R.PROC].value_counts().items()}
    require(counts.index.is_unique and counts.to_dict() == expected, "Training procedure dictionary differs")
    inventory = csv_table(directory / "cohort_inventory.csv", smoke=smoke).set_index(["panel", "split"])
    support = csv_table(directory / "procedure_support.csv", smoke=smoke).set_index("unit_id")
    require(inventory.index.is_unique and len(inventory) == 6
            and support.index.is_unique and set(support.index) == set(units),
            "Unexpected cohort inventory or support units")
    errors = [0.]
    for row in R.inventory(frames):
        key = (row.pop("panel"), row.pop("split"))
        require(key in inventory.index, "Missing cohort inventory panel")
        errors.append(columns_match(inventory.loc[key].to_dict(), row))
    for key, unit in units.items():
        frequencies = frames[unit.train]["train"][R.PROC].value_counts()
        fields = ("unseen_n", "unseen_rate", "unseen_procedure_count", "fallback_n",
                  "fallback_rate", "fallback_usage")
        errors.append(columns_match(support.loc[key].to_dict(), dict(
            train_procedures=len(frequencies), train_procedures_with_one_case=int(frequencies.eq(1).sum()),
            **{field: unit.metrics[field] for field in fields})))
    return max(errors)


def load_input(directory, root, pin=None, *, smoke_setup=None):
    base = root / "outputs/predictions/robustness"
    require(directory.parent == base and directory.resolve() == directory and directory.is_dir(),
            "Input must be a completed Phase 26.1 run directly under robustness")
    smoke = smoke_setup is not None
    manifest, digest = read_manifest(directory, pin, smoke=smoke)
    for name in OUTPUTS:
        if name.startswith("private/"):
            require(R.git(root, "check-ignore", "--quiet", "--", (directory / name).relative_to(root),
                          ok=(0, 1)).returncode == 0, "Private input is not Git-ignored")
    frames, archive, historical, provenance = R.preflight(root)
    verify_provenance(manifest, provenance, root)
    if smoke:
        frames, expected = smoke_setup(frames)
        require(manifest["sampling"] == expected, "Smoke panel provenance mismatch")
        # The saved Master prediction panel is reduced. Historical full-panel reproduction
        # is checked separately by the system driver, before sampling.
        historical = None
    units, error = validate_units(frames, archive, csv_table(directory / "evaluation_metrics.csv", smoke=smoke),
                                  csv_table(directory / "private/predictions_PRIVATE.csv", private=True, smoke=smoke),
                                  historical)
    error = max(error, check_companions(directory, frames, units, smoke=smoke))
    read_manifest(directory, digest, smoke=smoke)
    return units, {name: frame["validation"] for name, frame in frames.items()}, error, dict(
        run=directory.relative_to(root).as_posix(), manifest_sha256=digest,
        externally_pinned_manifest=pin is not None, phase_26_1=manifest,
        current_frozen_sources=provenance["frozen_data"],
    )


def case_values(unit):
    """Additive contributions using the same official P90 rules as Phase 26.1."""
    truth = unit.cases[R.TARGET].to_numpy()
    p50, p90 = (unit.predictions[col].to_numpy(dtype=float) for col in ("P50", "P90"))
    error = truth - p90
    return np.column_stack((np.abs(truth - p50), np.maximum(.9 * error, -.1 * error),
                            error > 0, error <= 0, p90 - p50))


def patient_totals(unit, patients):
    positions = patients.get_indexer(unit.cases[R.PATIENT])
    require((positions >= 0).all(), "Validation patients missing from bootstrap population")
    totals = np.zeros((len(patients), 1 + len(METRICS)))
    np.add.at(totals, positions, np.column_stack((np.ones(len(positions)), case_values(unit))))
    return totals


def weight_batches(size, population, replicates):
    child = np.random.SeedSequence(SEED).spawn(len(R.PANELS))[R.PANELS.index(population)]
    rng = np.random.Generator(np.random.PCG64(child))
    for start in range(0, replicates, BATCH_SIZE):
        batch = min(replicates - start, BATCH_SIZE)
        draws = rng.integers(size, size=(batch, size), dtype=np.int64)
        draws += (np.arange(batch, dtype=np.int64) * size)[:, None]
        yield start, np.bincount(draws.ravel(), minlength=batch * size).reshape(batch, size)


class InvalidBootstrap(ValueError):
    def __init__(self, diagnostics):
        self.diagnostics = diagnostics
        super().__init__("Bootstrap produced a required panel with zero sampled cases")


def audit_replicate(unit, patients, weights, vectorized):
    repetitions = weights[patients.get_indexer(unit.cases[R.PATIENT])]
    indices = np.repeat(np.arange(len(repetitions)), repetitions)
    cases = unit.cases.iloc[indices]
    pred = unit.predictions.iloc[indices].reset_index(drop=True)
    # Legacy case scoring independently recomputes MAE, pinball and exceedance.
    metrics = R.official_scores(cases, pred)
    metrics["p90_coverage"] = (cases[R.TARGET].to_numpy() <= pred.P90).mean()
    metrics["mean_width_minutes"] = (pred.P90 - pred.P50).mean()
    return close([metrics[k] for k in METRICS], vectorized, "Direct case-level bootstrap audit differs")


def sample_population(units, panels, population, replicates):
    patients = pd.Index(sorted(panels[population][R.PATIENT].unique()))
    require(len(patients) > 0, "Empty bootstrap population")
    names = sorted(units)
    columns = len(METRICS) + 1
    totals = np.hstack([patient_totals(units[name], patients) for name in names])
    samples = np.empty((replicates, len(names), len(METRICS)))
    invalid_by_unit = np.zeros(len(names), dtype=int)
    invalid = 0
    audited, err = 0, 0.
    for start, weights in weight_batches(len(patients), population, replicates):
        combined = (weights @ totals).reshape(len(weights), len(names), columns)
        denominator = combined[:, :, 0]
        invalid_mask = denominator <= 0
        invalid_by_unit += invalid_mask.sum(axis=0)
        invalid += int(invalid_mask.any(axis=1).sum())
        if invalid_mask.any():
            continue
        batch = combined[:, :, 1:] / denominator[:, :, None]
        samples[start:start + len(weights)] = batch
        for index in (0, replicates // 2, replicates - 1):
            offset = index - start
            if 0 <= offset < len(weights):
                for j, name in enumerate(names):
                    err = max(err, audit_replicate(units[name], patients, weights[offset], batch[offset, j]))
                    audited += 1
    diagnostics = [dict(bootstrap_population=population, population_patients=len(patients),
                        population_cases=len(panels[population]), required_units=len(names),
                        validation_panel=panel, uses_master_subset_mask=population == "master" and panel != "master",
                        bootstrap_replicates=replicates, valid_replicates=replicates-invalid,
                        invalid_replicates=invalid,
                        empty_panel_replicates=int(invalid_by_unit[next(j for j, name in enumerate(names)
                                                                        if units[name].panel == panel)]),
                        audited_unit_replicates=audited, max_direct_replay_error=err,
                        invalid_rule="stop_if_any_required_panel_empty")
                   for panel in sorted({unit.panel for unit in units.values()})]
    if invalid:
        raise InvalidBootstrap(diagnostics)
    return dict(zip(names, samples.transpose(1, 0, 2), strict=True)), diagnostics


def signed(values, keys):
    return values[keys[0]] if len(keys) == 1 else values[keys[0]] - values[keys[1]]


def contrast_rows(spec, units, estimates, samples, replicates):
    a, b = spec["a"], spec["b"]
    unit_a, unit_b = units[a[0]], units[b[0]]
    left, right = unit_a.cases, unit_b.cases
    if unit_a.panel == unit_b.panel:
        R.validate_panel_identity(left, right)
    for keys in (a, b):
        if len(keys) == 2:
            R.validate_panel_identity(units[keys[0]].cases, units[keys[1]].cases)
    point_a, point_b = signed(estimates, a), signed(estimates, b)
    q = np.percentile(signed(samples, a) - signed(samples, b), PERCENTILES, axis=0, method="linear")
    interaction = len(a) == 2
    analysis_role = ("supplementary" if spec["contrast_type"] == "training_cohort"
                     or unit_a.train != "master" else "primary")
    for i, (metric, (role, unit, scale)) in enumerate(METRICS.items()):
        components = {}
        if interaction:
            components = {f"{side}_{units[key].model.lower()}_estimate": float(estimates[key][i])
                          for side, keys in (("a", a), ("b", b)) for key in keys}
            components["component_estimate_unit"] = "proportion" if scale == 100. else "minutes"
        side_scale = scale if interaction else 1.
        yield dict(
            contrast_id=spec["contrast_id"], contrast_type=spec["contrast_type"],
            contrast_subtype=spec["contrast_subtype"], analysis_role=analysis_role, metric=metric,
            metric_role=role,
            model=unit_a.model if len(a) == 1 and unit_a.model == unit_b.model else "P1_minus_P0",
            training_cohort_a=unit_a.train, training_cohort_b=unit_b.train,
            validation_panel_a=unit_a.panel, validation_panel_b=unit_b.panel,
            n_cases_a=len(left), n_cases_b=len(right),
            n_patients_a=left[R.PATIENT].nunique(), n_patients_b=right[R.PATIENT].nunique(),
            n_shared_cases=len(set(left[R.ID]) & set(right[R.ID])),
            n_shared_patients=len(set(left[R.PATIENT]) & set(right[R.PATIENT])),
            estimate_a=float(side_scale * point_a[i]), estimate_b=float(side_scale * point_b[i]),
            estimate_unit=unit if interaction or scale == 1. else "proportion",
            difference=float(scale * (point_a[i] - point_b[i])),
            ci_lower=float(scale * q[0, i]), ci_upper=float(scale * q[1, i]), unit=unit,
            bootstrap_population=spec["population"], bootstrap_replicates=replicates, seed=SEED,
            ci_method="pointwise_95_percentile_linear", **components,
        )


def calculate(units, panels, *, replicates=REPLICATES):
    require(replicates >= 3, "At least three bootstrap replicates are required")
    require(set(units) == set(units_plan()), "Incomplete ten-unit panel")
    validate_panel_set(panels)
    estimates = {}
    errors = [0.]
    for name, unit in units.items():
        R.validate_panel_identity(panels[unit.panel], unit.cases)
        estimates[name] = case_values(unit).mean(axis=0)
        errors.append(close(estimates[name], [unit.metrics[k] for k in METRICS],
                            "Case contribution point estimates differ from Phase 26.1"))
    rows, diagnostics = [], []
    plan = contrast_plan()
    for population in R.PANELS:
        specs = [s for s in plan if s["population"] == population]
        names = {name for spec in specs for name in (*spec["a"], *spec["b"])}
        try:
            samples, info = sample_population({name: units[name] for name in names}, panels, population, replicates)
        except InvalidBootstrap as exc:
            raise InvalidBootstrap(diagnostics + exc.diagnostics) from None
        diagnostics.extend(info)
        for spec in specs:
            rows.extend(contrast_rows(spec, units, estimates, samples, replicates))
    table = pd.DataFrame(rows)
    require(len(table) == 75 and not table.duplicated(["contrast_id", "metric"]).any()
            and np.isfinite(table[["difference", "ci_lower", "ci_upper"]]).all().all()
            and table.ci_lower.le(table.ci_upper).all(),
            "Incomplete or invalid preplanned intervals")
    coverage = table[table.metric.eq("p90_coverage")].set_index("contrast_id").sort_index()
    exceed = table[table.metric.eq("p90_exceedance")].set_index("contrast_id").sort_index()
    complement_error = close(coverage[["difference", "ci_lower", "ci_upper"]],
                             -exceed[["difference", "ci_upper", "ci_lower"]],
                             "Coverage and exceedance contrasts are not complementary")
    return table, diagnostics, dict(
        status="passed", validated_units=10, validated_contrasts=15, validated_intervals=75,
        max_abs_error_case_weighted_point_estimates=max(errors),
        max_abs_error_direct_bootstrap_replay=max(row["max_direct_replay_error"] for row in diagnostics),
        max_abs_error_complement_percentage_points=complement_error,
        direct_audit="First, middle and last replicate per unit and population, expanded to individual cases",
        invalid_replicates=0, coverage_note="Coverage and exceedance are complementary, not independent evidence",
    )


def destination(root, path):
    base = root / "outputs/predictions/robustness_statistics"
    require(not path.is_symlink(), "Statistics output cannot be a symbolic link")
    path = path.resolve()
    require(path.parent == base and base.resolve() == base and not path.exists(),
            "Statistics output must be a new direct child of robustness_statistics")
    return path


def write_json(path, value):
    with path.open("x", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, allow_nan=False)
        handle.write("\n")


def write_output(path, table, diagnostics, integrity, source):
    path.mkdir(parents=True, exist_ok=False)
    smoke = source.get("phase_26_1", {}).get("run_type") == SMOKE_TYPE
    label = dict(run_type=SMOKE_TYPE, run_label=SMOKE_LABEL) if smoke else {}
    diagnostics = pd.DataFrame(diagnostics)
    if smoke:
        diagnostics.insert(0, "run_label", SMOKE_LABEL)
    diagnostics.to_csv(path / "bootstrap_diagnostics.csv", mode="x", index=False)
    write_json(path / "statistics_integrity.json", {**label, **integrity})
    if table is not None:
        if smoke:
            table = table.assign(run_label=SMOKE_LABEL)
        table.to_csv(path / "paired_contrasts.csv", mode="x", index=False)
    files = sorted(path.iterdir())
    write_json(path / "manifest.json", dict(
        **label, status=integrity["status"], source=source,
        git_commit=R.git(ROOT, "rev-parse", "HEAD").stdout.strip(),
        code={name: sha_file(ROOT / "scripts" / name) for name in (
            *CODE, Path(__file__).name, "26_validate_prediction_robustness_statistics.py")},
        python_version=sys.version.split()[0],
        packages={name: importlib.metadata.version(name) for name in ("numpy", "pandas", "scikit-learn", "lightgbm")},
        statistical_protocol=dict(
            bootstrap_replicates=REPLICATES, seed=SEED, confidence_level=.95, ci_method="percentile",
            percentile_method="linear", pointwise=True, multiplicity_adjustment="none",
            batch_size=BATCH_SIZE, rng="numpy.random.Generator(PCG64)",
            seed_streams=dict(zip(R.PANELS, range(len(R.PANELS)), strict=True)),
            patient_order="lexicographic order of frozen string keys",
            case_order="patient key then case key, both lexicographic",
            sampling_unit="patient", weighting="case_equal",
            subset_resampling="shared Master patient draw masked to each validation subset",
            fixed_panel_resampling="patient draw from the corresponding validation panel",
            coverage="complementary to exceedance", width="difference between predicted quantiles",
        ),
        outputs={file.name: sha_file(file) for file in files},
    ))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--input-manifest-sha256", help="Optional independently retained Phase 26.1 manifest digest")
    args = parser.parse_args()
    try:
        path = destination(ROOT, args.output)
        require(not args.input.is_symlink(), "Input run cannot be a symbolic link")
        units, panels, error, source = load_input(args.input.resolve(), ROOT, args.input_manifest_sha256)
        try:
            table, diagnostics, integrity = calculate(units, panels)
        except InvalidBootstrap as exc:
            diagnostics = exc.diagnostics
            write_output(path, None, diagnostics, dict(status="failed", reason=str(exc)), source)
            raise
        integrity["max_abs_error_source_metrics"] = error
        write_output(path, table, diagnostics, integrity, source)
    except (ValueError, OSError, KeyError) as exc:
        # Unexpected parsing errors may contain restricted input values. Only emit our own messages.
        message = (str(exc) if isinstance(exc, (InvalidBootstrap, VerificationError))
                   else f"{type(exc).__name__}; verify input and destination")
        parser.exit(1, f"Statistics stopped. {message}\n")
    print("Complete: 15 preplanned contrasts and 75 pointwise intervals.")


if __name__ == "__main__":
    main()
