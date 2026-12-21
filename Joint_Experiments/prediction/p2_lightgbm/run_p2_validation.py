import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
import sklearn
import lightgbm as lgb


# Repository paths
ROOT = Path(__file__).resolve().parents[3]

REFERENCE = (
    ROOT / "Unified_Dataset/scripts/"
    "14_quantile_uncertainty_LightGBM.py"
)

DATA = (
    ROOT / "Unified_Dataset/data/processed/"
    "master_cohort_v1_with_split.csv"
)

# Exploratory feature set agreed by Hassan
FEATURES = [
    "PRIMARY_PROCEDURE_NM",
    "AGE_YEARS",
    "SEX"
]

N_JOBS = 4


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_reference_module():
    spec = importlib.util.spec_from_file_location(
        "peter_prediction", REFERENCE
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    reference = load_reference_module()

    # Reuse the frozen dataset and integrity checks
    df = reference.load_data(DATA)

    train = df[df["SPLIT"] == "train"].copy()
    val = df[df["SPLIT"] == "validation"].copy()

    reference.require(
        set(FEATURES) <= set(df.columns),
        "Missing P2 features"
    )

    reference.require(
        len(train) == 40442 and len(val) == 8715,
        "Unexpected split sizes"
    )

    reference.require(
        train["AGE_YEARS"].notna().any(),
        "All training ages are missing"
    )

    development = pd.concat([train, val])

    reference.require(
        np.isfinite(
            development["AGE_YEARS"].dropna()
        ).all(),
        "Invalid age values"
    )

    print("[P2] Exploratory patient-enriched model")
    print("Features:", FEATURES)
    print("Training cases:", len(train))
    print("Validation cases:", len(val))

    # Reuse Peter's original training and prediction functions
    models = reference.fit_models(train, FEATURES, N_JOBS)
    predictions = reference.predict(models, val, FEATURES)

    metrics = reference.evaluate(
        val,
        predictions,
        set(train[reference.PROC])
    )

    results = pd.DataFrame([
        {"model": "P2", "split": "validation", **metrics}
    ])

    # Record configuration and provenance
    config = {
        "model": "P2",
        "status": "exploratory",
        "features": FEATURES,
        "quantiles": [0.5, 0.9],
        "target_transform": "log1p",
        "parameters": reference.PARAMS,
        "n_jobs": N_JOBS,
        "train_n": len(train),
        "validation_n": len(val),
        "crossing_rule": "P90=max(P50,P90_RAW)",
        "test_evaluated": False,
        "dataset_sha256": sha256(DATA),
        "reference_script_sha256": sha256(REFERENCE),
        "versions": {
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scipy": scipy.__version__,
            "scikit-learn": sklearn.__version__,
            "lightgbm": lgb.__version__
        }
    }

    output = args.output.resolve()

    reference.require(
        output != ROOT and ROOT not in output.parents,
        "Use an output directory outside the repository"
    )

    output.mkdir(parents=True, exist_ok=True)

    reference.require(
        not any(output.iterdir()),
        "Output directory is not empty"
    )

    results.to_csv(
        output / "selected_metrics.csv",
        index=False
    )

    (output / "model_config.json").write_text(
        json.dumps(config, indent=2),
        encoding="utf-8"
    )

    print(results.to_string(index=False))
    print("Results saved to:", output)


if __name__ == "__main__":
    main()