"""Phase 28: exploratory XGBoost feature-addition robustness, validation only.

Reuse the frozen P2 preprocessing and paired patient-cluster bootstrap.
Hyperparameters are fixed before inspecting XGBoost validation results.
No patient-level output and no held-out test prediction or evaluation.
"""
import argparse
import gc
import hashlib
import importlib.metadata
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp
import xgboost as xgb

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = ROOT / "Joint_Experiments/prediction/p2_lightgbm"
DATA = ROOT / "Unified_Dataset/data/processed/master_cohort_v1_with_split.csv"
REFERENCE = ROOT / "Unified_Dataset/scripts/14_quantile_uncertainty_LightGBM.py"

INPUT_HASHES = {
    DATA: "a7aa3cac5052c23810290d5f218b9dd153a6cb5bd99989a585982f70c6180662",
    REFERENCE: "8dc29bdc72b0826b8bf16558a714a03fd97b4a472cbb39b663c9a6628a5b6bed",
    SCRIPTS / "run_p2_validation.py": "1f2c5f9dca0199ba6ef386f0ed0cab29d14d68009f926636fcdf49b3140aa4c7",
    SCRIPTS / "run_p2_paired_bootstrap.py": "e8abfad8822f515ca85cda772e136c10e33c71c3f0185954c7491160ee721090",
}
VERSIONS = {
    "numpy": "2.2.6", "pandas": "2.3.3", "scipy": "1.18.1",
    "scikit-learn": "1.10.0", "lightgbm": "4.6.0", "xgboost": "3.3.0",
}
FEATURES = {
    "XGB_P1": ["PRIMARY_PROCEDURE_NM"],
    "XGB_P2": ["PRIMARY_PROCEDURE_NM", "AGE_YEARS", "SEX"],
}
PARAMS = {
    "objective": "reg:quantileerror", "n_estimators": 100,
    "learning_rate": 0.05, "max_depth": 6, "subsample": 0.8,
    "colsample_bytree": 0.8, "tree_method": "hist", "random_state": 42,
    "n_jobs": 4, "device": "cpu",
}
QUANTILES = (0.5, 0.9)
TARGET = "OR_DURATION_MIN"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def verify_inputs():
    for path, expected in INPUT_HASHES.items():
        require(path.is_file(), f"Missing input: {path.name}")
        require(sha256(path) == expected, f"Hash mismatch: {path.name}")
        print(f"PASS: SHA256 {path.name}", flush=True)


def check_versions():
    require(sys.version.split()[0] == "3.12.16", "Unexpected Python version")
    print("PASS: Python 3.12.16", flush=True)
    for name, expected in VERSIONS.items():
        actual = importlib.metadata.version(name)
        require(actual == expected, f"{name}: expected {expected}, got {actual}")
        print(f"PASS: {name} {actual}", flush=True)


def load_development_data():
    columns = ["LOG_ID", "MRN", "SPLIT", TARGET] + FEATURES["XGB_P2"]
    development = []
    # Keep only train/validation rows before any modelling or feature checks.
    for chunk in pd.read_csv(
        DATA, usecols=columns, dtype={"LOG_ID": str, "MRN": str},
        chunksize=10000,
    ):
        development.append(chunk.loc[chunk["SPLIT"].isin(["train", "validation"])].copy())
    df = pd.concat(development, ignore_index=True)
    del development
    required = ["LOG_ID", "MRN", "SPLIT", TARGET, "PRIMARY_PROCEDURE_NM"]
    require(df[required].notna().all().all(), "Missing required development values")
    require(df["LOG_ID"].is_unique, "Duplicate development case")
    require(df[["LOG_ID", "MRN", "PRIMARY_PROCEDURE_NM"]].apply(
        lambda s: s.str.strip().ne("").all()).all(), "Blank development identifier/procedure")
    require(np.isfinite(df[TARGET]).all()
            and df[TARGET].between(10, 1440, inclusive="neither").all(), "Invalid duration")
    require(np.isfinite(df["AGE_YEARS"].dropna()).all(), "Invalid age")
    train = df.loc[df["SPLIT"].eq("train")].copy()
    val = df.loc[df["SPLIT"].eq("validation")].copy()
    require((len(train), train["MRN"].nunique()) == (40442, 26654), "Wrong training cohort")
    require((len(val), val["MRN"].nunique()) == (8715, 5711), "Wrong validation cohort")
    require(set(train["MRN"]).isdisjoint(val["MRN"]), "Patient leakage")
    require(train["AGE_YEARS"].notna().any(), "No observed training ages")
    print("PASS: Train 40442 cases / 26654 patients", flush=True)
    print("PASS: Validation 8715 cases / 5711 patients", flush=True)
    print("PASS: No train/validation patient overlap", flush=True)
    return train, val


def dense_float32(matrix):
    # XGBoost's sparse tree input treats implicit entries as missing.
    # Preserve the explicit zero meaning of the existing one-hot encoder.
    if sp.issparse(matrix):
        matrix = matrix.astype(np.float32, copy=False).toarray()
    else:
        matrix = np.asarray(matrix, dtype=np.float32)
    require(matrix.ndim == 2 and np.isfinite(matrix).all(), "Invalid transformed input")
    return matrix


def run_group(train, val, features, reference, helpers, label):
    preprocessor = reference.build_preprocessor(features)
    X_train = dense_float32(preprocessor.fit_transform(train[features]))
    X_val = dense_float32(preprocessor.transform(val[features]))
    require(X_train.shape[1] == X_val.shape[1], "Encoded feature mismatch")
    print(f"{label}: encoded features = {X_train.shape[1]}, "
          f"dense arrays = {(X_train.nbytes + X_val.nbytes) / (1024 ** 2):.1f} MiB", flush=True)
    y = np.log1p(train[TARGET].to_numpy(dtype=np.float64))
    predictions = {}
    for q in QUANTILES:
        print(f"{label}: fitting quantile {q}", flush=True)
        model = xgb.XGBRegressor(quantile_alpha=q, missing=np.nan, **PARAMS)
        model.fit(X_train, y)
        pred = np.expm1(model.predict(X_val).astype(np.float64))
        require(pred.shape == (len(val),), "Unexpected prediction shape")
        require(np.isfinite(pred).all() and (pred > 0).all(), "Invalid forecast")
        predictions[q] = pred
        del model
        gc.collect()
        print(f"PASS: {label} quantile {q}", flush=True)

    p50, raw_p90 = predictions[0.5], predictions[0.9]
    pred_frame = pd.DataFrame({
        "LOG_ID": val["LOG_ID"].to_numpy(),
        "P50": p50, "P90": np.maximum(p50, raw_p90),
        "P90_RAW": raw_p90, "CROSSING": raw_p90 < p50,
    })
    actual = reference.evaluate(val, pred_frame, set(train[reference.PROC]))
    values = helpers.case_values(val, pred_frame, TARGET)
    np.testing.assert_allclose(values.mean(axis=0)[:4],
        [actual[key] for key in helpers.METRICS[:4]], rtol=0, atol=1e-10)
    actual["mean_width_minutes"] = float(values.mean(axis=0)[4])
    row = {"model": label, "split": "validation", **actual}
    print(f"PASS: {label} independent metric check", flush=True)
    del X_train, X_val, preprocessor, pred_frame
    gc.collect()
    return row, values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight-only", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    require(args.preflight_only or args.output is not None, "Provide --output for formal run")
    require(not (args.preflight_only and args.output), "Preflight does not write results")
    output = None
    if args.output is not None:
        output = args.output.resolve()
        require(output != ROOT and ROOT not in output.parents,
                "Output must be outside repository")
        require(not output.exists() or
                (output.is_dir() and not any(output.iterdir())), "Output must be new or empty")
    verify_inputs()
    check_versions()
    script_hash = sha256(Path(__file__).resolve())
    sys.path.insert(0, str(SCRIPTS))
    import run_p2_paired_bootstrap as helpers
    reference = helpers.load_reference_module()
    require(FEATURES["XGB_P1"] == helpers.P1_FEATURES
            and FEATURES["XGB_P2"] == helpers.P2_FEATURES, "Feature contract mismatch")
    require(helpers.REPLICATES == 10000 and helpers.SEED == 42
            and helpers.N_JOBS == 4, "Bootstrap configuration mismatch")
    require(helpers.METRICS == [
        "p50_mae", "p90_pinball", "p90_exceedance", "p90_coverage", "mean_width_minutes"
    ] and np.array_equal(helpers.SCALES, [1, 1, 100, 100, 1]), "Metric contract mismatch")
    require(reference.TARGET == TARGET, "Target mismatch")
    train, val = load_development_data()
    print("PASS: Feature and bootstrap contracts", flush=True)
    print("Fixed XGBoost parameters:", json.dumps(PARAMS, sort_keys=True), flush=True)
    if args.preflight_only:
        print("PASS: Phase 28 XGBoost preflight", flush=True)
        print("Research model training performed: False")
        print("Held-out test evaluated: False")
        return

    rows, values = [], {}
    for name, features in FEATURES.items():
        row, values[name] = run_group(train, val, features, reference, helpers, name)
        rows.append(row)

    differences = values["XGB_P2"] - values["XGB_P1"]
    print("Running paired patient-cluster bootstrap...", flush=True)
    intervals, diagnostics = helpers.paired_bootstrap(val, differences)
    results = pd.DataFrame({
        "metric": helpers.METRICS,
        "level_unit": ["min", "min", "%", "%", "min"],
        "difference_unit": ["min", "min", "pp", "pp", "min"],
        "xgb_p1": values["XGB_P1"].mean(axis=0) * helpers.SCALES,
        "xgb_p2": values["XGB_P2"].mean(axis=0) * helpers.SCALES,
        "difference_p2_minus_p1": differences.mean(axis=0) * helpers.SCALES,
        "ci_lower": intervals[0] * helpers.SCALES,
        "ci_upper": intervals[1] * helpers.SCALES,
    })
    results["ci_includes_zero"] = (results["ci_lower"] <= 0) & (results["ci_upper"] >= 0)
    verify_inputs()
    require(sha256(Path(__file__).resolve()) == script_hash, "Analysis script changed")
    config = {
        "analysis": "Phase 28 XGBoost P2 minus P1",
        "status": "exploratory",
        "split": "validation", "feature_groups": FEATURES,
        "parameters": PARAMS, "missing_value": "NaN", "quantiles": list(QUANTILES),
        "target_transform": "log1p", "crossing_rule": "P90=max(P50,P90_RAW)",
        "preprocessor": "frozen reference build_preprocessor, fitted on train only",
        "encoded_representation": "dense float32; zero is valid, NaN is missing",
        "train_n": len(train), "validation_n": len(val),
        "bootstrap_cluster": "MRN", "weighting": "case_equal",
        "seed": 42, "seed_scheme": "SeedSequence(42).spawn(3)[0]",
        "confidence_level": 0.95, "ci_method": "percentile_linear",
        "multiplicity_adjustment": "none", "training_uncertainty_included": False,
        "test_evaluated": False, "case_level_predictions_exported": False,
        "booking_time_availability_independently_verified": False,
        "versions": VERSIONS, "python": sys.version.split()[0],
        "input_sha256": {str(p.relative_to(ROOT)): h for p, h in INPUT_HASHES.items()},
        "analysis_script_sha256": script_hash, **diagnostics,
    }
    output.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(output / "selected_metrics.csv", index=False, mode="x")
    results.to_csv(output / "paired_contrasts.csv", index=False, mode="x")
    with (output / "analysis_config.json").open("x", encoding="utf-8") as handle:
        json.dump(config, handle, indent=2, allow_nan=False)
    print(pd.DataFrame(rows).to_string(index=False))
    print(results.to_string(index=False))
    print(json.dumps(diagnostics, indent=2))
    print("PASS: Phase 28 XGBoost paired validation analysis")
    print("Held-out test evaluated: False")
    print("Results saved to:", output)


if __name__ == "__main__":
    main()
