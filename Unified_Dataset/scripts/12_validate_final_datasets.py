
from pathlib import Path
import hashlib
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed"
OUTPUTS = ROOT / "outputs"


def load_json(name):
    with open(OUTPUTS / name, encoding="utf-8") as f:
        return json.load(f)


def sha256_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, name):
    print(f"{name}: {'PASS' if condition else 'FAIL'}")

    if not condition:
        raise ValueError(f"Validation failed: {name}")


# ==================================================
# 1. Load manifests and verify saved files
# ==================================================

print("=== 1. FILE INTEGRITY ===")

dataset_manifest = load_json("dataset_manifest_v1.json")
split_manifest = load_json("split_manifest_v1.json")
sensitivity_manifest = load_json(
    "sensitivity_manifest_v1.json"
)

files = {
    "frozen": DATA / "master_cohort_v1.csv",
    "master": DATA / "master_cohort_v1_with_split.csv",
    "complete": DATA / "complete_case_v1_with_split.csv",
    "duration": DATA / "duration_720_v1_with_split.csv"
}

expected_hashes = {
    "frozen": dataset_manifest["sha256"],
    "master": split_manifest["split_dataset_sha256"],
    "complete": sensitivity_manifest["complete_case"]["sha256"],
    "duration": sensitivity_manifest["duration_720"]["sha256"]
}

for name, path in files.items():
    require(path.exists(), f"{name} file exists")

    require(
        sha256_file(path) == expected_hashes[name],
        f"{name} SHA256"
    )

require(
    split_manifest["source_sha256"]
    == expected_hashes["frozen"],
    "Master split source fingerprint"
)

require(
    sensitivity_manifest["source_sha256"]
    == expected_hashes["master"],
    "Sensitivity source fingerprint"
)


# ==================================================
# 2. Reload all datasets
# ==================================================

numeric_columns = [
    "AGE_YEARS",
    "HEIGHT_CM",
    "WEIGHT_KG",
    "BMI",
    "HEIGHT_MISSING",
    "WEIGHT_MISSING",
    "BMI_MISSING",
    "ANTHROPOMETRIC_COMPLETE_CASE",
    "DURATION_WITHIN_720",
    "OR_DURATION_MIN"
]


def load_dataset(path):

    df = pd.read_csv(
        path,
        dtype=str,
        keep_default_na=False,
        low_memory=False
    )

    for col in numeric_columns:
        df[col] = pd.to_numeric(
            df[col].replace("", float("nan")),
            errors="raise"
        )

    return df


frozen = load_dataset(files["frozen"])
master = load_dataset(files["master"])
complete = load_dataset(files["complete"])
duration = load_dataset(files["duration"])


# ==================================================
# 3. Validate full dataset consistency
# ==================================================

print("\n=== 2. MASTER DATASET CONSISTENCY ===")

require(len(frozen) == 57807, "Frozen cohort size")
require(len(master) == 57807, "Master cohort size")

require(
    list(master.columns) == list(frozen.columns) + ["SPLIT"],
    "Only SPLIT column added"
)


def compare_frames(actual, expected, name):

    actual = actual.sort_values(
        "LOG_ID"
    ).reset_index(drop=True)

    expected = expected.sort_values(
        "LOG_ID"
    ).reset_index(drop=True)

    pd.testing.assert_frame_equal(
        actual,
        expected,
        check_dtype=False,
        check_exact=False,
        rtol=1e-12,
        atol=1e-10
    )

    print(f"{name}: PASS")


compare_frames(
    master.drop(columns="SPLIT"),
    frozen,
    "Master values unchanged after split"
)

require(
    master["MRN"].nunique() == 38077,
    "Master patient count"
)

require(
    master["PRIMARY_PROCEDURE_NM"].nunique() == 1707,
    "Standardised procedure categories"
)


# ==================================================
# 4. Validate sensitivity datasets
# ==================================================

print("\n=== 3. SENSITIVITY DATASET CONSISTENCY ===")

expected_complete = master.loc[
    master[["HEIGHT_CM", "WEIGHT_KG", "BMI"]]
    .notna().all(axis=1)
].copy()

expected_duration = master.loc[
    master["OR_DURATION_MIN"].le(720)
].copy()

require(len(complete) == 45785, "Complete-case size")
require(len(duration) == 57296, "Duration subset size")

compare_frames(
    complete,
    expected_complete,
    "Complete-case values and split unchanged"
)

compare_frames(
    duration,
    expected_duration,
    "Duration subset values and split unchanged"
)

require(
    complete["MRN"].nunique() == 30826,
    "Complete-case patient count"
)

require(
    duration["MRN"].nunique() == 37911,
    "Duration subset patient count"
)


# ==================================================
# 5. Independently verify patient separation
# ==================================================

print("\n=== 4. PATIENT LEAKAGE CHECKS ===")

datasets = {
    "master": master,
    "complete_case": complete,
    "duration_720": duration
}

for name, df in datasets.items():

    print(f"\nDataset: {name}")

    require(
        df["LOG_ID"].is_unique,
        "Unique LOG_ID"
    )

    require(
        df["LOG_ID"].str.strip().ne("").all(),
        "No missing LOG_ID"
    )

    require(
        df["MRN"].str.strip().ne("").all(),
        "No missing MRN"
    )

    require(
        set(df["SPLIT"].unique())
        == {"train", "validation", "test"},
        "Valid split labels"
    )

    require(
        df.groupby("MRN")["SPLIT"]
        .nunique().eq(1).all(),
        "One split per patient"
    )

    train = set(
        df.loc[df["SPLIT"] == "train", "MRN"]
    )

    validation = set(
        df.loc[df["SPLIT"] == "validation", "MRN"]
    )

    test = set(
        df.loc[df["SPLIT"] == "test", "MRN"]
    )

    require(
        len(train & validation) == 0,
        "Train-validation overlap"
    )

    require(
        len(train & test) == 0,
        "Train-test overlap"
    )

    require(
        len(validation & test) == 0,
        "Validation-test overlap"
    )


# ==================================================
# 6. Verify final split counts
# ==================================================

print("\n=== 5. FROZEN SPLIT COUNTS ===")

expected_counts = {
    "master": [40442, 8715, 8650],
    "complete_case": [31985, 6858, 6942],
    "duration_720": [40114, 8627, 8555]
}

for name, df in datasets.items():

    actual_counts = [
        int(df["SPLIT"].eq(split).sum())
        for split in ["train", "validation", "test"]
    ]

    require(
        actual_counts == expected_counts[name],
        f"{name} split counts"
    )


# ==================================================
# 7. Verify original missingness
# ==================================================

print("\n=== 6. MISSINGNESS PRESERVATION ===")

expected_missing = {
    "HEIGHT_CM": 11832,
    "WEIGHT_KG": 1911,
    "BMI": 12022
}

for col, count in expected_missing.items():

    require(
        int(master[col].isna().sum()) == count,
        f"{col} missingness preserved"
    )

require(
    int(master["ASA_RATING"].eq("").sum()) == 2058,
    "ASA missingness preserved"
)

require(
    int(master["PRIMARY_ANES_TYPE_NM"].eq("").sum()) == 48,
    "Anaesthesia type missingness preserved"
)


# ==================================================
# 8. Final status
# ==================================================

print("\n=== 7. FINAL VALIDATION STATUS ===")

print("All final dataset validation checks passed.")
print("All dataset fingerprints verified.")
print("Original feature values preserved.")
print("Sensitivity subset membership verified.")
print("No patient overlap across splits.")
print("Missing values preserved.")
print("No dataset files modified.")
print("Dataset v1 structural validation: PASS")
