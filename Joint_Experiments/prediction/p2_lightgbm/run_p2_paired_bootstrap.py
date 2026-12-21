"""
Exploratory P1 vs P2 paired validation analysis.

Dataset preparation and frozen patient split: Qian.
Reference LightGBM implementation: Peter.
Bootstrap methodology: aligned with Peter's Phase 26.
P2 incremental patient-feature analysis: Qian.

Validation only.
Case-level predictions remain in memory.
Booking-time feature availability is not independently verified.
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
import sklearn
import lightgbm as lgb

from run_p2_validation import (
    ROOT,
    DATA,
    REFERENCE,
    load_reference_module,
)


# Frozen experimental settings
P1_FEATURES = ["PRIMARY_PROCEDURE_NM"]

P2_FEATURES = [
    "PRIMARY_PROCEDURE_NM",
    "AGE_YEARS",
    "SEX",
]

N_JOBS = 4
REPLICATES = 10000
SEED = 42
BATCH_SIZE = 128

EXPECTED_TRAIN_N = 40442
EXPECTED_VALIDATION_N = 8715
EXPECTED_VALIDATION_PATIENTS = 5711

METRICS = [
    "p50_mae",
    "p90_pinball",
    "p90_exceedance",
    "p90_coverage",
    "mean_width_minutes",
]

SCALES = np.array([1, 1, 100, 100, 1])


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8")
    )


def check_configuration(p1, p2, reference):

    common = {
        "parameters": reference.PARAMS,
        "quantiles": [0.5, 0.9],
        "target_transform": "log1p",
        "n_jobs": N_JOBS,
        "train_n": EXPECTED_TRAIN_N,
        "validation_n": EXPECTED_VALIDATION_N,
        "crossing_rule": "P90=max(P50,P90_RAW)",
        "test_evaluated": False,
    }

    for key, expected in common.items():
        require(
            p1.get(key) == expected
            and p2.get(key) == expected,
            f"Configuration mismatch: {key}",
        )

    require(
        p1["features"] == P1_FEATURES,
        "Unexpected P1 features",
    )

    require(
        p2["features"] == P2_FEATURES,
        "Unexpected P2 features",
    )

    require(
        p1["lightgbm_version"] == lgb.__version__,
        "P1 LightGBM version mismatch",
    )

    versions = {
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "scipy": scipy.__version__,
        "scikit-learn": sklearn.__version__,
        "lightgbm": lgb.__version__,
    }

    require(
        p2["versions"] == versions,
        "P2 dependency version mismatch",
    )

    require(
        sha256(DATA) == p2["dataset_sha256"],
        "Frozen dataset hash mismatch",
    )

    require(
        sha256(REFERENCE)
        == p2["reference_script_sha256"],
        "Reference script hash mismatch",
    )

    print("PASS: Configuration and provenance")


def verify_reproduction(actual, archived_path, model):

    archived = pd.read_csv(archived_path)

    archived = archived.loc[
        archived["model"].eq(model)
        & archived["split"].eq("validation")
    ]

    require(
        len(archived) == 1,
        f"Unexpected archived metrics for {model}",
    )

    row = archived.iloc[0]

    for key, value in actual.items():
        require(
            key in row.index,
            f"Missing archived metric: {key}",
        )

        np.testing.assert_allclose(
            float(value),
            float(row[key]),
            rtol=0,
            atol=1e-10,
            err_msg=f"{model} mismatch: {key}",
        )

    print(f"PASS: {model} validation reproduced")


def case_values(cases, predictions, target):

    require(
        np.array_equal(
            cases["LOG_ID"].to_numpy(),
            predictions["LOG_ID"].to_numpy(),
        ),
        "Prediction alignment failed",
    )

    truth = cases[target].to_numpy()

    p50 = predictions["P50"].to_numpy()
    p90 = predictions["P90"].to_numpy()

    require(
        np.isfinite(p50).all()
        and np.isfinite(p90).all()
        and (p90 >= p50).all(),
        "Invalid quantile predictions",
    )

    error = truth - p90

    return np.column_stack([
        np.abs(truth - p50),
        np.maximum(0.9 * error, -0.1 * error),
        error > 0,
        error <= 0,
        p90 - p50,
    ])


def paired_bootstrap(cases, differences):

    patients = pd.Index(
        sorted(cases["MRN"].unique())
    )

    positions = patients.get_indexer(
        cases["MRN"]
    )

    require(
        len(patients)
        == EXPECTED_VALIDATION_PATIENTS,
        "Unexpected validation patient count",
    )

    require(
        (positions >= 0).all(),
        "Patient alignment failed",
    )

    n_patients = len(patients)

    # Store case counts and paired differences
    # for each validation patient.
    totals = np.zeros(
        (n_patients, 1 + len(METRICS))
    )

    np.add.at(
        totals,
        positions,
        np.column_stack([
            np.ones(len(cases)),
            differences,
        ]),
    )

    # Same Master-population seed construction
    # as Peter's Phase 26 implementation.
    child = np.random.SeedSequence(
        SEED
    ).spawn(3)[0]

    rng = np.random.Generator(
        np.random.PCG64(child)
    )

    samples = np.empty(
        (REPLICATES, len(METRICS))
    )

    audited = 0
    max_audit_error = 0.0

    for start in range(
        0, REPLICATES, BATCH_SIZE
    ):

        batch = min(
            BATCH_SIZE,
            REPLICATES - start,
        )

        draws = rng.integers(
            n_patients,
            size=(batch, n_patients),
            dtype=np.int64,
        )

        draws += (
            np.arange(batch, dtype=np.int64)
            * n_patients
        )[:, None]

        weights = np.bincount(
            draws.ravel(),
            minlength=batch * n_patients,
        ).reshape(batch, n_patients)

        combined = weights @ totals

        require(
            (combined[:, 0] > 0).all(),
            "Empty bootstrap replicate",
        )

        values = (
            combined[:, 1:]
            / combined[:, 0, None]
        )

        samples[start:start + batch] = values

        # Independently verify selected replicates.
        for index in (
            0,
            REPLICATES // 2,
            REPLICATES - 1,
        ):

            offset = index - start

            if 0 <= offset < batch:

                repetitions = weights[
                    offset, positions
                ]

                direct = np.average(
                    differences,
                    axis=0,
                    weights=repetitions,
                )

                np.testing.assert_allclose(
                    direct,
                    values[offset],
                    rtol=0,
                    atol=1e-10,
                )

                max_audit_error = max(
                    max_audit_error,
                    float(
                        np.max(
                            np.abs(
                                direct
                                - values[offset]
                            )
                        )
                    ),
                )

                audited += 1

    require(
        np.isfinite(samples).all(),
        "Invalid bootstrap results",
    )

    require(
        audited == 3,
        "Bootstrap audit incomplete",
    )

    intervals = np.percentile(
        samples,
        [2.5, 97.5],
        axis=0,
        method="linear",
    )

    diagnostics = {
        "bootstrap_replicates": REPLICATES,
        "valid_replicates": REPLICATES,
        "invalid_replicates": 0,
        "validation_patients": n_patients,
        "audited_replicates": audited,
        "max_direct_audit_error": max_audit_error,
    }

    return intervals, diagnostics


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--p1-run",
        type=Path,
        required=True,
    )

    parser.add_argument(
        "--p2-run",
        type=Path,
        required=True,
    )

    parser.add_argument(
        "--output",
        type=Path,
        required=True,
    )

    args = parser.parse_args()

    output = args.output.resolve()

    require(
        output != ROOT
        and ROOT not in output.parents,
        "Output must be outside repository",
    )

    require(
        not output.exists()
        or (
            output.is_dir()
            and not any(output.iterdir())
        ),
        "Output directory is not empty",
    )

    reference = load_reference_module()

    p1_config_path = (
        args.p1_run / "model_config.json"
    )

    p2_config_path = (
        args.p2_run / "model_config.json"
    )

    p1_metrics_path = (
        args.p1_run / "selected_metrics.csv"
    )

    p2_metrics_path = (
        args.p2_run / "selected_metrics.csv"
    )

    p1_config = read_json(p1_config_path)
    p2_config = read_json(p2_config_path)

    check_configuration(
        p1_config,
        p2_config,
        reference,
    )

    # Reuse frozen dataset integrity checks.
    df = reference.load_data(DATA)

    train = df.loc[
        df["SPLIT"].eq("train")
    ].copy()

    val = df.loc[
        df["SPLIT"].eq("validation")
    ].copy()

    require(
        len(train) == EXPECTED_TRAIN_N,
        "Unexpected training case count",
    )

    require(
        len(val) == EXPECTED_VALIDATION_N,
        "Unexpected validation case count",
    )

    require(
        set(train["MRN"]).isdisjoint(
            set(val["MRN"])
        ),
        "Patient leakage detected",
    )

    require(
        set(P2_FEATURES) <= set(df.columns),
        "Missing P2 features",
    )

    require(
        train["AGE_YEARS"].notna().any(),
        "All training ages are missing",
    )

    for cases in (train, val):
        require(
            np.isfinite(
                cases["AGE_YEARS"].dropna()
            ).all(),
            "Invalid age values",
        )

    # Do not use test cases for fitting or prediction.
    del df

    print("Training cases:", len(train))
    print("Validation cases:", len(val))
    print("Validation patients:", val["MRN"].nunique())

    values = {}

    for model, features, archived in (
        ("P1", P1_FEATURES, p1_metrics_path),
        ("P2", P2_FEATURES, p2_metrics_path),
    ):

        print(f"\nReproducing {model}...")

        models = reference.fit_models(
            train,
            features,
            N_JOBS,
        )

        predictions = reference.predict(
            models,
            val,
            features,
        )

        actual = reference.evaluate(
            val,
            predictions,
            set(train[reference.PROC]),
        )

        verify_reproduction(
            actual,
            archived,
            model,
        )

        values[model] = case_values(
            val,
            predictions,
            reference.TARGET,
        )

        # Verify independent metric calculations.
        np.testing.assert_allclose(
            values[model].mean(axis=0)[:4],
            [actual[key] for key in METRICS[:4]],
            rtol=0,
            atol=1e-10,
        )

        del models, predictions

    # Positive differences mean P2 minus P1.
    differences = values["P2"] - values["P1"]

    print("\nRunning paired patient-cluster bootstrap...")
    print("Replicates:", REPLICATES)

    intervals, diagnostics = paired_bootstrap(
        val,
        differences,
    )

    results = pd.DataFrame({
        "metric": METRICS,
        "unit": [
            "min", "min", "pp", "pp", "min"
        ],
        "p1": values["P1"].mean(axis=0) * SCALES,
        "p2": values["P2"].mean(axis=0) * SCALES,
        "difference_p2_minus_p1": (
            differences.mean(axis=0) * SCALES
        ),
        "ci_lower": intervals[0] * SCALES,
        "ci_upper": intervals[1] * SCALES,
    })

    results["ci_includes_zero"] = (
        results["ci_lower"].le(0)
        & results["ci_upper"].ge(0)
    )

    require(
        sha256(DATA) == p2_config["dataset_sha256"],
        "Dataset changed during experiment",
    )

    require(
        sha256(REFERENCE)
        == p2_config["reference_script_sha256"],
        "Reference script changed during experiment",
    )

    config = {
        "analysis": "P2_minus_P1",
        "status": "exploratory",
        "split": "validation",
        "p1_features": P1_FEATURES,
        "p2_features": P2_FEATURES,
        "train_n": len(train),
        "validation_n": len(val),
        "bootstrap_cluster": "MRN",
        "weighting": "case_equal",
        "seed": SEED,
        "seed_scheme": "SeedSequence(42).spawn(3)[0]",
        "confidence_level": 0.95,
        "ci_method": "percentile_linear",
        "multiplicity_adjustment": "none",
        "test_evaluated": False,
        "case_level_predictions_exported": False,
        "training_uncertainty_included": False,
        "dataset_sha256": sha256(DATA),
        "reference_script_sha256": sha256(REFERENCE),
        "analysis_script_sha256": sha256(
            Path(__file__).resolve()
        ),
        "p1_config_sha256": sha256(p1_config_path),
        "p2_config_sha256": sha256(p2_config_path),
        "p1_metrics_sha256": sha256(p1_metrics_path),
        "p2_metrics_sha256": sha256(p2_metrics_path),
        "versions": p2_config["versions"],
        **diagnostics,
    }

    output.mkdir(
        parents=True,
        exist_ok=True,
    )

    results.to_csv(
        output / "paired_contrasts.csv",
        index=False,
        mode="x",
    )

    with (output / "analysis_config.json").open(
        "x", encoding="utf-8"
    ) as handle:
        json.dump(config, handle, indent=2)

    print("\n=== Paired Results: P2 minus P1 ===")
    print(results.to_string(index=False))

    print("\n=== Bootstrap Diagnostics ===")
    print(json.dumps(diagnostics, indent=2))

    print("\nPASS: Paired analysis completed")
    print("Results saved to:", output)


if __name__ == "__main__":
    main()