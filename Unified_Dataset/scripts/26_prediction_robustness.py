"""Validation-only robustness analysis of the frozen P0 and P1 protocols."""

import argparse
import csv
import hashlib
import importlib
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys
from dataclasses import dataclass

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_ROOT = ROOT / "outputs/predictions/robustness"
ID, PATIENT, SPLIT = "LOG_ID", "MRN", "SPLIT"
PROC, TARGET = "PRIMARY_PROCEDURE_NM", "OR_DURATION_MIN"
BODY = ("HEIGHT_CM", "WEIGHT_KG", "BMI")
FLAGS = ("ANTHROPOMETRIC_COMPLETE_CASE", "DURATION_WITHIN_720")
PANELS = ("master", "complete_case", "duration_720")
FILES = {panel: f"{'master_cohort' if panel == 'master' else panel}_v1_with_split.csv"
         for panel in PANELS}
P0 = importlib.import_module("13_historical_quantiles")
P1 = importlib.import_module("14_quantile_uncertainty_LightGBM")
THRESHOLD = 1
JOBS = 4
PARAMS = dict(objective="quantile", n_estimators=100, learning_rate=0.05,
              num_leaves=31, random_state=42, verbosity=-1)
LGB_VERSION = "4.6.0"
INFERRED_ZERO = "derived_from_verified_full_validation_zero"
COMBINATIONS = (
    ("evaluation_subset", "master", "master"),
    ("evaluation_subset", "master", "complete_case"),
    ("evaluation_subset", "master", "duration_720"),
    ("training_cohort", "complete_case", "complete_case"),
    ("training_cohort", "duration_720", "duration_720"),
)
PRIVATE_COLUMNS = [ID, "P50", "P90", "P90_RAW", "CROSSING", "UNSEEN", "FALLBACK"]
PROVENANCE_TOL = 1e-12


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git(root, *args, ok=(0,)):
    result = subprocess.run(["git", "-C", str(root), *map(str, args)],
                            capture_output=True, text=True)
    require(result.returncode in ok, f"Git verification failed ({args[0]})")
    return result


def frozen_hash(root, path, expected):
    raw = path.read_bytes()
    normalized = raw.replace(b"\r\n", b"\n")
    reported = git(root, "ls-files", "--eol", "--", path.relative_to(root)).stdout.strip()
    info = reported.split()
    require(len(info) >= 2 and info[0].startswith("i/") and info[1].startswith("w/"),
            "Frozen file Git line-ending information is missing")
    index_eol, worktree_eol = info[:2]
    raw_sha, lf_sha = sha(raw), sha(normalized)
    require(raw_sha == expected or (
        lf_sha == expected and normalized != raw and b"\r" not in normalized
        and raw == normalized.replace(b"\n", b"\r\n")
        and (index_eol, worktree_eol) == ("i/lf", "w/crlf")
    ), f"Unexplained frozen-data hash mismatch ({path.name})")
    return dict(raw_sha256=raw_sha, lf_sha256=lf_sha, archived_sha256=expected,
                git_index_eol=index_eol[2:], git_worktree_eol=worktree_eol[2:],
                verification="exact_bytes" if raw_sha == expected else "verified_crlf_to_lf")


@dataclass
class FrozenPanel:
    keys: dict
    rows: dict
    fields: tuple

    def frame(self, split):
        require(split in ("train", "validation"), "Only train and validation frames are available")
        return pd.DataFrame(
            [(case, row[PATIENT], row[PROC], float(row[TARGET]), split)
             for case, row in self.rows.items() if row[SPLIT] == split],
            columns=[ID, PATIENT, PROC, TARGET, SPLIT],
        )


def read_panel(path):
    keys, rows, patient_splits = {}, {}, {}
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = tuple(reader.fieldnames or ())
        require(len(set(fields)) == len(fields)
                and set((ID, PATIENT, PROC, TARGET, SPLIT, *BODY, *FLAGS)) <= set(fields),
                "Invalid frozen data schema")
        for row in reader:
            case, patient, split = (row[k] for k in (ID, PATIENT, SPLIT))
            require(all(value and value.strip() for value in (case, patient)),
                    "Missing frozen case or patient key")
            require(case not in keys, "Duplicate frozen case key")
            require(split in ("train", "validation", "test"), "Invalid split label")
            require(patient_splits.setdefault(patient, split) == split, "Patient split conflict")
            keys[case] = (patient, split)
            if split != "test":
                require(None not in row and None not in row.values(), "Malformed analysis row")
                require(row[PROC].strip() and 10 < float(row[TARGET]) < 1440,
                        "Invalid analysis procedure or duration")
                rows[case] = row
    require(set(patient_splits.values()) == {"train", "validation", "test"},
            "Frozen data must contain all three partitions")
    return FrozenPanel(keys, rows, fields)


def validate_subsets(panels):
    master = panels["master"]
    selected = {panel: set() for panel in PANELS[1:]}
    for case, row in master.rows.items():
        conditions = (all(row[k].strip() for k in BODY), float(row[TARGET]) <= 720)
        for panel, flag, matches in zip(PANELS[1:], FLAGS, conditions, strict=True):
            require(row[flag] == str(int(matches)), "Frozen subset flag mismatch")
            if matches:
                selected[panel].add(case)
    for panel, expected in selected.items():
        subset = panels[panel]
        require(subset.fields == master.fields, "Frozen subset schema mismatch")
        require(subset.keys.items() < master.keys.items(), "Frozen subset case or patient/split mismatch")
        require(subset.rows.keys() == expected, "Frozen subset selection rule mismatch")
        require(all(row == master.rows[case] for case, row in subset.rows.items()),
                "Retained analysis fields differ from Master")


def read_json(path):
    return json.loads(path.read_bytes())


def manifest_count_check(panels, split_manifest, sensitivity):
    for panel, data in panels.items():
        archived = [r for r in sensitivity["split_summary"] if r["dataset"] == panel]
        # Test contributes only to structural counts and patient/split identity.
        for split in ("train", "validation", "test"):
            patients = [patient for patient, label in data.keys.values() if label == split]
            source = list(archived)
            if panel == "master":
                source.extend(split_manifest["actual_split_summary"])
            matches = [r for r in source if r["split"] == split]
            require(len(matches) == (2 if panel == "master" else 1)
                    and all((r["surgical_cases"], r["unique_patients"])
                            == (len(patients), len(set(patients))) for r in matches),
                    "Frozen split counts differ from manifest")


def load_frozen(root):
    output = root / "outputs"
    data = root / "data/processed"
    manifests = [output / f"{name}_manifest_v1.json" for name in ("dataset", "split", "sensitivity")]
    baseline, split, sensitivity = map(read_json, manifests)
    require(split["source_sha256"] == baseline["sha256"]
            and sensitivity["source_sha256"] == split["split_dataset_sha256"]
            and all(m["dataset_version"] == "v1" for m in (baseline, split, sensitivity))
            and split["group_column"] == "MRN" and split["random_seed"] == 42
            and split["target_ratios"] == dict(train=.7, validation=.15, test=.15),
            "Frozen manifest chain or split protocol mismatch")
    paths = {panel: data / name for panel, name in FILES.items()}
    expected = {"master": split["split_dataset_sha256"],
                **{panel: sensitivity[panel]["sha256"] for panel in PANELS[1:]}}
    sources = {str(path.relative_to(root)): frozen_hash(root, path, expected[panel])
               for panel, path in paths.items()}
    unsplit = data / "master_cohort_v1.csv"
    sources[str(unsplit.relative_to(root))] = frozen_hash(root, unsplit, baseline["sha256"])
    panels = {panel: read_panel(path) for panel, path in paths.items()}
    validate_subsets(panels)
    manifest_count_check(panels, split, sensitivity)
    for panel, archive in (("master", baseline), *((p, sensitivity[p]) for p in PANELS[1:])):
        keys = panels[panel].keys
        require((len(keys), len({patient for patient, _ in keys.values()}))
                == (archive["surgical_cases"], archive["unique_patients"]),
                "Frozen cohort totals differ from manifest")
    manifest_hashes = {str(path.relative_to(root)): sha(path.read_bytes()) for path in manifests}
    return panels, sources, manifest_hashes


def require_split(frame, split):
    require(split in ("train", "validation") and len(frame) > 0
            and frame[SPLIT].notna().all() and frame[SPLIT].eq(split).all(),
            "Unexpected input partition")
    require(frame[[ID, PATIENT]].notna().all().all()
            and all(frame[k].astype(str).str.strip().ne("").all() for k in (ID, PATIENT))
            and frame[ID].is_unique, "Missing or duplicate analysis key")


def align_keys(cases, predictions):
    require_split(cases, "validation")
    require(predictions[ID].notna().all() and predictions[ID].astype(str).str.strip().ne("").all()
            and predictions[ID].is_unique, "Missing or duplicate prediction key")
    require(set(cases[ID]) == set(predictions[ID]), "Prediction case set differs from validation panel")
    paired = predictions.set_index(ID).loc[cases[ID]].reset_index()
    if PATIENT in paired:
        require(np.array_equal(cases[PATIENT], paired[PATIENT]), "Prediction patient key conflict")
    return paired


def align(cases, predictions):
    paired = align_keys(cases, predictions)
    numbers = paired[["P50", "P90"]].to_numpy(dtype=float)
    require(np.isfinite(numbers).all() and (numbers > 0).all(), "Invalid official quantile predictions")
    return paired


def validate_panel_identity(left, right):
    """Align a common validation panel for Phase 26.2, checking outcome and patient identity."""
    require_split(right, "validation")
    ordered = align_keys(left, right)
    require(np.array_equal(left[TARGET], ordered[TARGET]), "Validation outcome conflict")
    return ordered


def validation_metrics(path):
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows = [row for row in csv.DictReader(handle) if row["split"] == "validation"]
    require(len(rows) == 1, "Expected one historical validation metrics row")
    return rows[0]


def reproduce(actual, archived, fields):
    for field in fields:
        require(np.isclose(actual[field], float(archived[field]), rtol=0, atol=PROVENANCE_TOL),
                f"Historical validation metric mismatch ({field})")


def official_scores(cases, pred):
    """P0's legacy loss formulas apply to both models' official quantiles."""
    # TRAIN_N and FALLBACK are only used for legacy diagnostic counts, excluded here.
    legacy = P0.metrics(cases.reset_index(drop=True), pred.assign(TRAIN_N=1, FALLBACK=False))
    return {field: legacy[field] for field in ("n", "p50_mae", "p90_pinball", "p90_exceedance")}


def archive_zero_check(metrics, official):
    require(metrics["model"] == "P1", "Wrong model for archived crossing evidence")
    reproduce(official, metrics, ("n", "p50_mae", "p90_pinball", "p90_exceedance", "p90_coverage", "unseen_n"))
    require(int(metrics["crossing_n"]) == 0 and float(metrics["crossing_rate"]) == 0.,
            "Archived raw crossing cannot be derived from a nonzero full-validation count")
    require(float(metrics["raw_p90_pinball"]) == float(metrics["p90_pinball"])
            and float(metrics["raw_p90_exceedance"]) == float(metrics["p90_exceedance"]),
            "Archived raw metrics conflict with the zero-crossing claim")


@dataclass(frozen=True)
class VerifiedArchive:
    predictions: pd.DataFrame

    def for_panel(self, cases):
        require_split(cases, "validation")
        require(set(cases[ID]) <= set(self.predictions[ID]), "Unverified archived validation panel")
        return self.predictions.set_index(ID).loc[cases[ID]].reset_index()


def load_archive(root, master, train):
    predictions = root / "outputs/predictions"
    batch = predictions / "lightgbm_P1_scheduling"
    reference = predictions / "lightgbm_P1"
    archive = batch / "validation_predictions_PRIVATE.csv"
    historical = predictions / "historical/selected_metrics.csv"
    phase24 = root / "outputs/scheduling/sensitivity"
    preflight = phase24 / "preflight.json"
    experiment = phase24 / "experiment/manifest.json"
    release, provenance = read_json(experiment), read_json(preflight)
    archive_hash = sha(archive.read_bytes())
    pinned = [value for path, value in provenance["input_sha256"].items()
              if path.replace("\\", "/").endswith("/lightgbm_P1_scheduling/" + archive.name)]
    require(pinned == [archive_hash] and release["prediction_sha256"] == archive_hash
            and release["split"] == "validation" and release["model"] == "P1",
            "Archived P1 prediction hash or validation provenance mismatch")
    for name in ("model_config.json", "selected_metrics.csv"):
        require((batch / name).read_bytes() == (reference / name).read_bytes(),
                "Archived P1 reference and prediction batch disagree")
    config = read_json(batch / "model_config.json")
    expected = dict(model="P1", audit_status="retrospective_procedure_only", features=[PROC],
                    data_file=FILES["master"], registry_file=None, train_n=len(train),
                    validation_n=len(master), quantiles=[.5, .9], target=TARGET,
                    target_transform="log1p", parameters=PARAMS, n_jobs=JOBS, test_evaluated=False,
                    encoded_feature_count=train[PROC].nunique(), crossing_rule="P90=max(P50,P90_RAW)",
                    lightgbm_version=LGB_VERSION)
    require(config == expected, "Archived P1 model configuration mismatch")
    exported = pd.read_csv(archive, dtype={ID: str}, keep_default_na=False)
    require(list(exported.columns) == [ID, "P50", "P90"], "Unexpected archived P1 prediction schema")
    require(exported[["P50", "P90"]].apply(pd.to_numeric, errors="coerce").notna().all().all(),
            "Missing or invalid archived prediction values")
    exported[["P50", "P90"]] = exported[["P50", "P90"]].astype(float)
    pred = align(master, exported)
    require(pred.P90.ge(pred.P50).all(), "Archived official P1 contains crossing")
    actual = official_scores(master, pred)
    actual["p90_coverage"] = float(np.mean(master[TARGET].to_numpy() <= pred.P90.to_numpy()))
    actual["unseen_n"] = int((~master[PROC].isin(train[PROC])).sum())
    archive_zero_check(validation_metrics(batch / "selected_metrics.csv"), actual)
    locked = validation_metrics(historical)
    require(int(locked["threshold"]) == THRESHOLD and int(locked["n"]) == len(master),
            "Historical P0 lock does not match the Master panel")
    inputs = [archive, preflight, experiment, historical,
              *(directory / name for directory in (batch, reference)
                for name in ("model_config.json", "selected_metrics.csv"))]
    return VerifiedArchive(pred), locked, config, {
        str(path.relative_to(root)): sha(path.read_bytes()) for path in inputs
    }


def p0_predictions(train, cases):
    require_split(train, "train")
    require_split(cases, "validation")
    table, global_quantiles = P0.fit(train)
    pred = P0.predict(cases, table, global_quantiles, THRESHOLD)
    return pred.assign(P90_RAW=pred.P90, CROSSING=False)


def check_master_p0(train, cases, historical):
    pred = p0_predictions(train, cases)
    actual = P0.metrics(cases, pred)
    reproduce(actual, historical,
              ("n", "p50_mae", "p90_pinball", "p90_exceedance", "fallback_n", "unseen_n"))
    return pred


def fit_subset_p1(panel, train):
    require(panel in PANELS[1:], "Master P1 must be loaded from its archive")
    require_split(train, "train")
    require(P1.PARAMS == PARAMS and P1.lgb.__version__ == LGB_VERSION, "Runtime P1 configuration mismatch")
    features, _ = P1.select_features("P1", None)
    require(features == [PROC], "P1 must remain procedure-only")
    return P1.fit_models(train, features, JOBS)


def evaluate(cases, predictions, support, model, *, crossing_source="case_level_raw"):
    pred = align(cases, predictions)
    pred["UNSEEN"] = cases[PROC].map(support).fillna(0).eq(0).to_numpy()
    require(model in ("P0", "P1"), "Unexpected prediction model")
    if model == "P0":
        require(pred.FALLBACK.equals(pred.UNSEEN), "P0 fallback differs from the locked threshold")
    else:
        pred["FALLBACK"] = "not_applicable"
    adjusted_crossing = pred.P90.lt(pred.P50)
    require(not adjusted_crossing.any(), "Official quantiles cross")
    if crossing_source == INFERRED_ZERO:
        require(model == "P1" and not {"P90_RAW", "CROSSING"} & set(pred),
                "Archived raw quantiles cannot be replaced by official quantiles")
        pred["P90_RAW"] = np.nan
        # This Boolean is inferred from the verified full-panel zero count.
        pred["CROSSING"] = False
    else:
        require(crossing_source == "case_level_raw", "Unrecognized crossing evidence")
        raw = pred.P90_RAW.to_numpy(dtype=float)
        require(np.isfinite(raw).all() and (raw > 0).all()
                and np.array_equal(pred.CROSSING, raw < pred.P50)
                and np.array_equal(pred.P90, np.maximum(pred.P50, raw)),
                "Raw crossing or quantile correction mismatch")
    if model == "P1" and crossing_source == "case_level_raw":
        legacy = P1.evaluate(cases, pred, set(support.index))
        scores = {field: legacy[field] for field in ("n", "p50_mae", "p90_pinball", "p90_exceedance")}
    else:
        scores = official_scores(cases, pred)
    width = pred.P90 - pred.P50
    scores.update(
        p90_coverage=float(np.mean(cases[TARGET].to_numpy() <= pred.P90.to_numpy())),
        raw_crossing_n=int(pred.CROSSING.sum()), raw_crossing_rate=float(pred.CROSSING.mean()),
        raw_crossing_source=crossing_source, adjusted_crossing_n=int(adjusted_crossing.sum()),
        adjusted_crossing_rate=float(adjusted_crossing.mean()),
        mean_width_minutes=float(width.mean()), median_width_minutes=float(width.median()),
        unseen_n=int(pred.UNSEEN.sum()), unseen_rate=float(pred.UNSEEN.mean()),
        unseen_procedure_count=int(cases.loc[pred.UNSEEN.to_numpy(), PROC].nunique()),
        fallback_usage="global_train_quantiles" if model == "P0" else "not_applicable",
        fallback_n=int(pred.UNSEEN.sum()) if model == "P0" else None,
        fallback_rate=float(pred.UNSEEN.mean()) if model == "P0" else None,
        calibration_gap_pp=100 * abs(scores["p90_exceedance"] - .1),
    )
    return scores, pred[PRIVATE_COLUMNS]


def unit_id(model, train, validation):
    return f"{model}__{train}__{validation}"


def contrasts_plan():
    """Define planned comparisons and shared sampling without generating estimates."""
    rows = []

    def add(effect, panel, current, baseline, cluster_panel):
        rows.append(dict(effect=effect, validation_panel=panel, current=current,
                         baseline=baseline, cluster_sampling_panel=cluster_panel))

    for _, train, val in COMBINATIONS:
        add("model", val, unit_id("P1", train, val), unit_id("P0", train, val), val)
    for panel in PANELS[1:]:
        for model in ("P0", "P1"):
            master_full = unit_id(model, "master", "master")
            master_subset = unit_id(model, "master", panel)
            add("evaluation_subset", panel, master_subset, master_full, "master")
            add("training_cohort", panel, unit_id(model, panel, panel), master_subset, panel)
        add("evaluation_subset_model_difference", panel,
            [unit_id(m, "master", panel) for m in ("P1", "P0")],
            [unit_id(m, "master", "master") for m in ("P1", "P0")], "master")
    return rows


def inventory(frames):
    for panel, parts in frames.items():
        for split, frame in parts.items():
            duration = frame[TARGET]
            yield dict(panel=panel, split=split, cases=len(frame), patients=frame[PATIENT].nunique(),
                       procedures=frame[PROC].nunique(), min_minutes=duration.min(),
                       q25_minutes=duration.quantile(.25), median_minutes=duration.median(),
                       q75_minutes=duration.quantile(.75), p90_minutes=duration.quantile(.90),
                       max_minutes=duration.max(), mean_minutes=duration.mean())


def preflight(root):
    panels, frozen, hashes = load_frozen(root)
    frames = {panel: {split: data.frame(split) for split in ("train", "validation")}
              for panel, data in panels.items()}
    master = frames["master"]
    archive, historical, config, archive_inputs = load_archive(root, master["validation"], master["train"])
    return frames, archive, historical, dict(
        frozen_data=frozen, inputs={**hashes, **archive_inputs}, archived_p1_config=config,
        prediction_protocol=dict(p0_threshold=THRESHOLD, p1=dict(features=[PROC], encoding="one_hot",
                                 target_transform="log1p", quantiles=[.5, .9], parameters=PARAMS,
                                 n_jobs=JOBS, lightgbm_version=LGB_VERSION)),
    )


def run_units(frames, archive, historical):
    """Evaluate ten units. Only the two non-Master P1 variants are fitted."""
    master = frames["master"]
    baseline = check_master_p0(master["train"], master["validation"], historical)
    require(P1.PARAMS == PARAMS and P1.lgb.__version__ == LGB_VERSION, "Runtime P1 configuration mismatch")
    scores, details, support_rows = [], [], []
    for family, train_panel, val_panel in COMBINATIONS:
        train, cases = frames[train_panel]["train"], frames[val_panel]["validation"]
        support = train[PROC].value_counts()
        if train_panel == "master":
            ids = cases[ID].tolist()
            fits = {"P0": baseline.set_index(ID).loc[ids].reset_index(),
                    "P1": archive.for_panel(cases)}
            sources = {"P0": "reconstructed_master_quantile_table", "P1": "archived_master_validation"}
        else:
            models = fit_subset_p1(train_panel, train)
            fits = {"P0": p0_predictions(train, cases), "P1": P1.predict(models, cases, [PROC])}
            sources = {"P0": "subset_training_quantile_table", "P1": "subset_training_lightgbm"}
        for model, pred in fits.items():
            key = unit_id(model, train_panel, val_panel)
            source = sources[model]
            crossing_source = INFERRED_ZERO if source == "archived_master_validation" else "case_level_raw"
            metrics, private = evaluate(cases, pred, support, model, crossing_source=crossing_source)
            scores.append(dict(unit_id=key, family=family, model=model, train_panel=train_panel,
                               validation_panel=val_panel, prediction_source=source,
                               train_cases=len(train), train_patients=train[PATIENT].nunique(),
                               validation_patients=cases[PATIENT].nunique(), **metrics))
            details.append(private.assign(unit_id=key))
            support_rows.append(dict(unit_id=key, train_procedures=len(support),
                                     train_procedures_with_one_case=int(support.eq(1).sum()),
                                     unseen_n=metrics["unseen_n"], unseen_rate=metrics["unseen_rate"],
                                     unseen_procedure_count=metrics["unseen_procedure_count"],
                                     fallback_n=metrics["fallback_n"], fallback_rate=metrics["fallback_rate"],
                                     fallback_usage=metrics["fallback_usage"]))
    return scores, support_rows, pd.concat(details, ignore_index=True)


def output_paths(root, output):
    base = root / "outputs/predictions/robustness"
    require(not output.is_symlink(), "Output directory cannot be a symbolic link")
    output = output.resolve()
    require(output.parent == base.resolve() and base.resolve() == base,
            "Output must be a new direct child of outputs/predictions/robustness")
    require(not output.exists(), "Output directory already exists")
    private = output / "private"
    for name in ("predictions_PRIVATE.csv", "training_procedure_counts_PRIVATE.csv"):
        require(git(root, "check-ignore", "--quiet", "--", (private / name).relative_to(root),
                    ok=(0, 1)).returncode == 0, "Private destination is not Git-ignored")
    return output, private


def create_private_dir(path):
    path.mkdir(mode=0o700)
    if os.name == "nt":
        who = subprocess.run(["whoami", "/user", "/fo", "csv", "/nh"],
                             check=True, capture_output=True, text=True)
        sid = next(csv.reader([who.stdout.strip()]))[1]
        require(sid.startswith("S-1-"), "Cannot identify the current Windows account")
        acl = subprocess.run(["icacls", str(path), "/inheritance:r", "/grant:r", f"*{sid}:(OI)(CI)F"],
                             capture_output=True)
        require(acl.returncode == 0, "Cannot restrict the private predictions directory ACL")


def write_results(output, private_dir, frames, scores, support, details, manifest):
    output.mkdir(parents=True, exist_ok=False)
    create_private_dir(private_dir)
    dictionaries = [
        parts["train"][PROC].value_counts().rename("training_cases").reset_index().assign(train_panel=panel)
        for panel, parts in frames.items()
    ]
    tables = {
        output / "cohort_inventory.csv": pd.DataFrame(inventory(frames)),
        output / "evaluation_metrics.csv": pd.DataFrame(scores),
        output / "procedure_support.csv": pd.DataFrame(support),
        private_dir / "predictions_PRIVATE.csv": details[["unit_id", *PRIVATE_COLUMNS]],
        private_dir / "training_procedure_counts_PRIVATE.csv": pd.concat(dictionaries, ignore_index=True),
    }
    for path, table in tables.items():
        table.to_csv(path, index=False, mode="x")
    manifest.update(
        status="complete", units=len(scores), git_commit=git(ROOT, "rev-parse", "HEAD").stdout.strip(),
        code={name: sha((ROOT / "scripts" / name).read_bytes()) for name in (
            "13_historical_quantiles.py", "14_quantile_uncertainty_LightGBM.py", Path(__file__).name,
            "26_validate_prediction_robustness.py",
        )},
        packages={name: importlib.metadata.version(name) for name in (
            "numpy", "pandas", "scikit-learn", "lightgbm",
        )},
        python_version=sys.version.split()[0], test_access="structural_keys_only",
        metric_units=dict(loss="minutes", width="minutes", rates="proportions_0_to_1",
                          calibration_gap_pp="percentage_points"),
        statistics=dict(status="deferred_to_phase_26_2", bootstrap_replicates=10000, seed=42,
                        ci="pointwise_95_percentile", cluster="patient", weighting="case_equal",
                        comparisons=contrasts_plan()),
        private_predictions=dict(patient_linkage="join_case_key_to_frozen_validation_data_locally",
                                 archived_raw_p90="unavailable", git_ignored=True),
        outputs={path.relative_to(output).as_posix(): sha(path.read_bytes()) for path in tables},
    )
    with (output / "manifest.json").open("x", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2, allow_nan=False)
        handle.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--preflight-only", action="store_true", help="Verify frozen sources without fitting")
    mode.add_argument("--output", type=Path, help="Run all ten units in a new robustness run directory")
    args = parser.parse_args()
    destination = output_paths(ROOT, args.output) if args.output else None
    frames, archive, historical, provenance = preflight(ROOT)
    if args.preflight_only:
        print(json.dumps(dict(status="passed", **provenance, panels=list(inventory(frames))),
                         indent=2, allow_nan=False))
        return
    results = run_units(frames, archive, historical)
    write_results(*destination, frames, *results, provenance)
    print("Complete: 10 validation evaluation units")


if __name__ == "__main__":
    main()
