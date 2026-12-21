"""
Exploratory complete-case sensitivity analysis.

Frozen dataset and sensitivity cohort preparation: Qian.
Reference LightGBM implementation: Peter.
Bootstrap methodology: aligned with Peter's Phase 26.
Incremental P2 sensitivity analysis: Qian.

Validation only.
No case-level predictions exported.
No modification of frozen datasets or reference scripts.
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from run_p2_paired_bootstrap import (
    ROOT,
    DATA,
    REFERENCE,
    P1_FEATURES,
    P2_FEATURES,
    N_JOBS,
    REPLICATES,
    SEED,
    BATCH_SIZE,
    METRICS,
    SCALES,
    require,
    sha256,
    read_json,
    check_configuration,
    verify_reproduction,
    case_values,
    load_reference_module,
)


COMPLETE_DATA = (
    DATA.parent / "complete_case_v1_with_split.csv"
)

SENSITIVITY_MANIFEST = (
    ROOT / "Unified_Dataset/outputs/"
    "sensitivity_manifest_v1.json"
)

PAIRED_SCRIPT = (
    Path(__file__).resolve().parent
    / "run_p2_paired_bootstrap.py"
)

EXPECTED_COMPLETE_SHA256 = (
    "fc3349222c62bac5a4dcd26cf47f17b307"
    "8bffcb2506ac914c6eed66fc722587"
)

# Peter's published Phase 26 values.
# These values were reported to three decimal places.
P1_PHASE26 = {
    "E2": {
        "p50_mae": 78.683,
        "p90_pinball": 25.093,
        "p90_exceedance": 10.484,
        "mean_width_minutes": 161.170,
        "unseen_n": 52,
    },
    "E3": {
        "p50_mae": 78.246,
        "p90_pinball": 24.995,
        "p90_exceedance": 10.265,
        "mean_width_minutes": 162.483,
        "unseen_n": 67,
    },
}


def development_split(df):

    train = df.loc[
        df["SPLIT"].eq("train")
    ].copy()

    val = df.loc[
        df["SPLIT"].eq("validation")
    ].copy()

    require(
        train["LOG_ID"].is_unique
        and val["LOG_ID"].is_unique,
        "Duplicate case IDs",
    )

    require(
        set(train["MRN"]).isdisjoint(
            set(val["MRN"])
        ),
        "Patient leakage detected",
    )

    require(
        train["AGE_YEARS"].notna().any(),
        "All training ages are missing",
    )

    for frame in (train, val):
        require(
            np.isfinite(
                frame["AGE_YEARS"].dropna()
            ).all(),
            "Invalid age values",
        )

    return train, val


def verify_subset(master, complete):

    expected = master.loc[
        master[
            ["HEIGHT_CM", "WEIGHT_KG", "BMI"]
        ].notna().all(axis=1)
    ].copy()

    require(
        set(expected["LOG_ID"])
        == set(complete["LOG_ID"]),
        "Complete-case membership mismatch",
    )

    columns = [
        "MRN",
        "SPLIT",
        "PRIMARY_PROCEDURE_NM",
        "AGE_YEARS",
        "SEX",
        "OR_DURATION_MIN",
        "HEIGHT_CM",
        "WEIGHT_KG",
        "BMI",
    ]

    expected = (
        expected.set_index("LOG_ID")
        .loc[complete["LOG_ID"], columns]
        .reset_index(drop=True)
    )

    observed = complete[
        columns
    ].reset_index(drop=True)

    pd.testing.assert_frame_equal(
        expected,
        observed,
        check_dtype=False,
        check_exact=False,
        rtol=0,
        atol=1e-10,
    )


def check_counts(train, val, expected):

    actual = (
        len(train),
        train["MRN"].nunique(),
        len(val),
        val["MRN"].nunique(),
    )

    require(
        actual == expected,
        f"Unexpected cohort counts: {actual}",
    )


def fit_pair(reference, train, val, archives=None):

    values = {}

    for model, features in (
        ("P1", P1_FEATURES),
        ("P2", P2_FEATURES),
    ):

        print(f"Fitting {model}...")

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

        if archives is not None:

            verify_reproduction(
                actual,
                archives[model],
                model,
            )

        values[model] = case_values(
            val,
            predictions,
            reference.TARGET,
        )

        np.testing.assert_allclose(
            values[model].mean(axis=0)[:4],
            [
                actual[key]
                for key in METRICS[:4]
            ],
            rtol=0,
            atol=1e-10,
        )

        del models, predictions

    return values


def verify_phase26_p1(
    experiment, values, train, val
):

    expected = P1_PHASE26[experiment]

    means = values["P1"].mean(axis=0) * SCALES

    actual = dict(zip(METRICS, means))

    actual["unseen_n"] = int(
        (~val["PRIMARY_PROCEDURE_NM"].isin(
            train["PRIMARY_PROCEDURE_NM"]
        )).sum()
    )

    for metric, expected_value in expected.items():

        tolerance = (
            0 if metric == "unseen_n"
            else 0.000500001
        )

        np.testing.assert_allclose(
            actual[metric],
            expected_value,
            rtol=0,
            atol=tolerance,
            err_msg=(
                f"{experiment} P1 Phase 26 "
                f"mismatch: {metric}"
            ),
        )

    print(
        f"PASS: {experiment} P1 agrees "
        "with Peter's Phase 26 report"
    )


def make_patient_totals(
    cases, differences, patients
):

    positions = patients.get_indexer(
        cases["MRN"]
    )

    require(
        (positions >= 0).all(),
        "Patient population mismatch",
    )

    require(
        len(cases) == len(differences),
        "Case contribution length mismatch",
    )

    totals = np.zeros(
        (len(patients), 1 + len(METRICS))
    )

    np.add.at(
        totals,
        positions,
        np.column_stack([
            np.ones(len(cases)),
            differences,
        ]),
    )

    return totals, positions


def bootstrap_population(
    population_cases,
    units,
    population_index,
):

    patients = pd.Index(
        sorted(
            population_cases["MRN"].unique()
        )
    )

    size = len(patients)

    require(
        size > 0,
        "Empty bootstrap population",
    )

    child = np.random.SeedSequence(
        SEED
    ).spawn(3)[population_index]

    rng = np.random.Generator(
        np.random.PCG64(child)
    )

    totals = {}
    positions = {}
    samples = {}

    for name, (cases, differences) in units.items():

        totals[name], positions[name] = (
            make_patient_totals(
                cases,
                differences,
                patients,
            )
        )

        samples[name] = np.empty(
            (REPLICATES, len(METRICS))
        )

    audited = 0
    max_error = 0.0

    for start in range(
        0, REPLICATES, BATCH_SIZE
    ):

        batch = min(
            BATCH_SIZE,
            REPLICATES - start,
        )

        draws = rng.integers(
            size,
            size=(batch, size),
            dtype=np.int64,
        )

        draws += (
            np.arange(batch, dtype=np.int64)
            * size
        )[:, None]

        weights = np.bincount(
            draws.ravel(),
            minlength=batch * size,
        ).reshape(batch, size)

        for name in units:

            combined = weights @ totals[name]

            require(
                (combined[:, 0] > 0).all(),
                f"Empty bootstrap panel: {name}",
            )

            estimates = (
                combined[:, 1:]
                / combined[:, 0, None]
            )

            samples[name][
                start:start + batch
            ] = estimates

            for index in (
                0,
                REPLICATES // 2,
                REPLICATES - 1,
            ):

                offset = index - start

                if 0 <= offset < batch:

                    repetitions = weights[
                        offset,
                        positions[name],
                    ]

                    direct = np.average(
                        units[name][1],
                        axis=0,
                        weights=repetitions,
                    )

                    np.testing.assert_allclose(
                        direct,
                        estimates[offset],
                        rtol=0,
                        atol=1e-10,
                    )

                    max_error = max(
                        max_error,
                        float(np.max(
                            np.abs(
                                direct
                                - estimates[offset]
                            )
                        )),
                    )

                    audited += 1

    for name in samples:

        require(
            np.isfinite(samples[name]).all(),
            f"Invalid bootstrap estimates: {name}",
        )

    require(
        audited == 3 * len(units),
        "Bootstrap audit incomplete",
    )

    diagnostics = {
        "population_index": population_index,
        "population_patients": size,
        "population_cases": len(population_cases),
        "bootstrap_replicates": REPLICATES,
        "valid_replicates": REPLICATES,
        "invalid_replicates": 0,
        "audited_unit_replicates": audited,
        "max_direct_audit_error": max_error,
    }

    return samples, diagnostics


def confidence_intervals(samples):

    return np.percentile(
        samples,
        [2.5, 97.5],
        axis=0,
        method="linear",
    )


def verify_master_statistics(
    values, samples, previous_path
):

    previous = pd.read_csv(
        previous_path
    ).set_index("metric").loc[METRICS]

    differences = (
        values["P2"] - values["P1"]
    )

    intervals = confidence_intervals(samples)

    checks = {
        "p1": values["P1"].mean(axis=0),
        "p2": values["P2"].mean(axis=0),
        "difference_p2_minus_p1":
            differences.mean(axis=0),
        "ci_lower": intervals[0],
        "ci_upper": intervals[1],
    }

    for column, actual in checks.items():

        np.testing.assert_allclose(
            actual * SCALES,
            previous[column].to_numpy(),
            rtol=0,
            atol=1e-10,
            err_msg=f"E1 statistics mismatch: {column}",
        )

    print("PASS: Previous E1 statistics reproduced")


def contrast_table(
    contrast,
    description,
    point,
    samples,
):

    intervals = confidence_intervals(samples)

    result = pd.DataFrame({
        "contrast": contrast,
        "comparison": description,
        "metric": METRICS,
        "unit": [
            "min", "min", "pp", "pp", "min"
        ],
        "estimate": point * SCALES,
        "ci_lower": intervals[0] * SCALES,
        "ci_upper": intervals[1] * SCALES,
    })

    result["ci_includes_zero"] = (
        result["ci_lower"].le(0)
        & result["ci_upper"].ge(0)
    )

    return result


def main():

    parser = argparse.ArgumentParser()

    for name in (
        "p1-run",
        "p2-run",
        "paired-run",
        "output",
    ):

        parser.add_argument(
            "--" + name,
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

    p1_config = read_json(
        args.p1_run / "model_config.json"
    )

    p2_config = read_json(
        args.p2_run / "model_config.json"
    )

    check_configuration(
        p1_config,
        p2_config,
        reference,
    )

    manifest = read_json(
        SENSITIVITY_MANIFEST
    )

    previous = read_json(
        args.paired_run / "analysis_config.json"
    )

    require(
        sha256(DATA)
        == manifest["source_sha256"]
        == previous["dataset_sha256"],
        "Master provenance mismatch",
    )

    require(
        sha256(COMPLETE_DATA)
        == manifest["complete_case"]["sha256"]
        == EXPECTED_COMPLETE_SHA256,
        "Complete-case provenance mismatch",
    )

    require(
        sha256(REFERENCE)
        == previous["reference_script_sha256"],
        "Reference provenance mismatch",
    )

    require(
        sha256(PAIRED_SCRIPT)
        == previous["analysis_script_sha256"],
        "Previous paired script has changed",
    )

    require(
        previous["bootstrap_replicates"]
        == REPLICATES
        and previous["seed"] == SEED
        and previous["test_evaluated"] is False,
        "Previous statistical protocol mismatch",
    )

    print("PASS: Frozen data and analysis provenance")

    master = reference.load_data(DATA)

    complete = reference.load_data(
        COMPLETE_DATA
    )

    mt, mv = development_split(master)
    ct, cv = development_split(complete)

    del master, complete

    check_counts(
        mt, mv,
        (40442, 26654, 8715, 5711),
    )

    check_counts(
        ct, cv,
        (31985, 21547, 6858, 4602),
    )

    verify_subset(mt, ct)
    verify_subset(mv, cv)

    print("PASS: Development cohort integrity")

    # E1: Master-trained, Master validation.
    # Predictions remain in memory.
    print("\n=== E1: Master / Master ===")

    e1 = fit_pair(
        reference,
        mt,
        mv,
        archives={
            "P1": args.p1_run / "selected_metrics.csv",
            "P2": args.p2_run / "selected_metrics.csv",
        },
    )

    # E2: Same fitted predictions, restricted
    # to the frozen Complete-case validation panel.
    print("\n=== E2: Master / Complete-case ===")

    indices = pd.Index(
        mv["LOG_ID"]
    ).get_indexer(
        cv["LOG_ID"]
    )

    require(
        (indices >= 0).all(),
        "E2 validation alignment failed",
    )

    e2 = {
        model: values[indices]
        for model, values in e1.items()
    }

    verify_phase26_p1(
        "E2", e2, mt, cv
    )

    # E3: Complete-case-trained models evaluated
    # on the same Complete-case validation cases.
    print("\n=== E3: Complete-case / Complete-case ===")

    e3 = fit_pair(
        reference,
        ct,
        cv,
    )

    verify_phase26_p1(
        "E3", e3, ct, cv
    )

    d1 = e1["P2"] - e1["P1"]
    d2 = e2["P2"] - e2["P1"]
    d3 = e3["P2"] - e3["P1"]

    # Common Master patient draws:
    # required for the evaluation-subset interaction.
    print("\nBootstrap: Master population")

    master_samples, master_diagnostics = (
        bootstrap_population(
            mv,
            {
                "E1": (mv, d1),
                "E2": (cv, d2),
            },
            population_index=0,
        )
    )

    verify_master_statistics(
        e1,
        master_samples["E1"],
        args.paired_run / "paired_contrasts.csv",
    )

    # Common Complete-case patient draws:
    # fixed-panel comparisons.
    print("\nBootstrap: Complete-case population")

    complete_samples, complete_diagnostics = (
        bootstrap_population(
            cv,
            {
                "E2": (cv, d2),
                "E3": (cv, d3),
            },
            population_index=1,
        )
    )

    contrasts = pd.concat([
        contrast_table(
            "C01",
            "E2: P2 minus P1",
            d2.mean(axis=0),
            complete_samples["E2"],
        ),
        contrast_table(
            "C02",
            "E3: P2 minus P1",
            d3.mean(axis=0),
            complete_samples["E3"],
        ),
        contrast_table(
            "C03",
            "Evaluation-subset effect: E2 gap minus E1 gap",
            d2.mean(axis=0) - d1.mean(axis=0),
            master_samples["E2"]
            - master_samples["E1"],
        ),
        contrast_table(
            "C04",
            "Training-cohort effect: E3 gap minus E2 gap",
            d3.mean(axis=0) - d2.mean(axis=0),
            complete_samples["E3"]
            - complete_samples["E2"],
        ),
    ], ignore_index=True)

    require(
        len(contrasts) == 20,
        "Unexpected contrast count",
    )

    metrics = []

    for experiment, values, train, val in (
        ("E1", e1, mt, mv),
        ("E2", e2, mt, cv),
        ("E3", e3, ct, cv),
    ):

        for model in ("P1", "P2"):

            scores = (
                values[model].mean(axis=0)
                * SCALES
            )

            metrics.append({
                "experiment": experiment,
                "model": model,
                "train_cases": len(train),
                "validation_cases": len(val),
                "validation_patients":
                    val["MRN"].nunique(),
                "unseen_n": int(
                    (~val[reference.PROC].isin(
                        train[reference.PROC]
                    )).sum()
                ),
                **dict(zip(METRICS, scores)),
            })

    metrics = pd.DataFrame(metrics)

    diagnostics = pd.DataFrame([
        master_diagnostics,
        complete_diagnostics,
    ])

    require(
        sha256(DATA) == previous["dataset_sha256"],
        "Master changed during experiment",
    )

    require(
        sha256(COMPLETE_DATA)
        == EXPECTED_COMPLETE_SHA256,
        "Complete-case changed during experiment",
    )

    require(
        sha256(REFERENCE)
        == previous["reference_script_sha256"],
        "Reference changed during experiment",
    )

    config = {
        "analysis": "P2_complete_case_sensitivity",
        "status": "exploratory",
        "split": "validation",
        "p1_features": P1_FEATURES,
        "p2_features": P2_FEATURES,
        "parameters": reference.PARAMS,
        "n_jobs": N_JOBS,
        "target_transform": "log1p",
        "quantiles": [0.5, 0.9],
        "crossing_rule": "P90=max(P50,P90_RAW)",
        "bootstrap_cluster": "MRN",
        "bootstrap_replicates": REPLICATES,
        "seed": SEED,
        "weighting": "case_equal",
        "confidence_level": 0.95,
        "ci_method": "percentile_linear",
        "multiplicity_adjustment": "none",
        "master_dataset_sha256": sha256(DATA),
        "complete_dataset_sha256": sha256(COMPLETE_DATA),
        "sensitivity_manifest_sha256":
            sha256(SENSITIVITY_MANIFEST),
        "reference_script_sha256":
            sha256(REFERENCE),
        "paired_script_sha256":
            sha256(PAIRED_SCRIPT),
        "previous_paired_config_sha256":
            sha256(
                args.paired_run / "analysis_config.json"
            ),
        "previous_paired_results_sha256":
            sha256(
                args.paired_run / "paired_contrasts.csv"
            ),
        "analysis_script_sha256":
            sha256(Path(__file__).resolve()),
        "versions": previous["versions"],
        "test_evaluated": False,
        "case_level_predictions_exported": False,
        "training_uncertainty_included": False,
        "duration_720_analysis": False,
    }

    output.mkdir(
        parents=True,
        exist_ok=True,
    )

    metrics.to_csv(
        output / "evaluation_metrics.csv",
        index=False,
        mode="x",
    )

    contrasts.to_csv(
        output / "paired_contrasts.csv",
        index=False,
        mode="x",
    )

    diagnostics.to_csv(
        output / "bootstrap_diagnostics.csv",
        index=False,
        mode="x",
    )

    with (
        output / "analysis_config.json"
    ).open("x", encoding="utf-8") as handle:

        json.dump(config, handle, indent=2)

    print("\n=== Evaluation Metrics ===")
    print(metrics.to_string(index=False))

    print("\n=== Paired Contrasts ===")
    print(contrasts.to_string(index=False))

    print("\n=== Bootstrap Diagnostics ===")
    print(diagnostics.to_string(index=False))

    print("\nPASS: Complete-case sensitivity completed")
    print("Results saved to:", output)


if __name__ == "__main__":
    main()