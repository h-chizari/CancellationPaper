
from pathlib import Path
import hashlib
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

PROCESSED_DIR = ROOT / "data/processed"
AUDIT_DIR = ROOT / "outputs"

AUDIT_DIR.mkdir(parents=True, exist_ok=True)

INPUT_FILE = PROCESSED_DIR / "master_cohort_candidate.csv"
FINAL_FILE = PROCESSED_DIR / "master_cohort_v1.csv"

# ==================================================
# 1. Load candidate dataset
# ==================================================

df = pd.read_csv(
    INPUT_FILE,
    dtype={"LOG_ID": str, "MRN": str},
    low_memory=False
)

print("=== 1. DATASET OVERVIEW ===")

print("Total surgical cases:", len(df))
print("Unique patients:", df["MRN"].nunique())
print("Unique LOG_ID:", df["LOG_ID"].nunique())
print("Unique procedures:", df["PRIMARY_PROCEDURE_NM"].nunique())

# ==================================================
# 2. Final data quality checks
# ==================================================

print("\n=== 2. DATA QUALITY VALIDATION ===")

complete_mask = df[
    ["HEIGHT_CM", "WEIGHT_KG", "BMI"]
].notna().all(axis=1)

duration_mask = df["OR_DURATION_MIN"].le(720)

calculated_bmi = df["WEIGHT_KG"] / (
    df["HEIGHT_CM"] / 100
) ** 2

checks = {
    "Expected cohort size":
        len(df) == 57807,

    "Expected patient count":
        df["MRN"].nunique() == 38077,

    "Unique surgical LOG_ID":
        df["LOG_ID"].is_unique,

    "No missing LOG_ID":
        df["LOG_ID"].notna().all(),

    "No missing MRN":
        df["MRN"].notna().all(),

    "No missing primary procedure":
        df["PRIMARY_PROCEDURE_NM"].notna().all(),

    "Valid duration range":
        df["OR_DURATION_MIN"].between(
            10, 1440, inclusive="neither"
        ).all(),

    "Valid adult age":
        df["AGE_YEARS"].between(18, 100).all(),

    "Valid observed height":
        df["HEIGHT_CM"].dropna().between(
            121.92, 213.36
        ).all(),

    "Valid observed weight":
        df["WEIGHT_KG"].dropna().between(
            30, 250
        ).all(),

    "Valid observed BMI":
        df["BMI"].dropna().between(
            12, 70
        ).all(),

    "BMI calculation consistency":
        (
            df.loc[df["BMI"].notna(), "BMI"]
            - calculated_bmi[df["BMI"].notna()]
        ).abs().lt(1e-6).all(),

    "Height missing flag consistent":
        df["HEIGHT_MISSING"].eq(
            df["HEIGHT_CM"].isna().astype(int)
        ).all(),

    "Weight missing flag consistent":
        df["WEIGHT_MISSING"].eq(
            df["WEIGHT_KG"].isna().astype(int)
        ).all(),

    "BMI missing flag consistent":
        df["BMI_MISSING"].eq(
            df["BMI"].isna().astype(int)
        ).all(),

    "Complete-case flag consistent":
        df["ANTHROPOMETRIC_COMPLETE_CASE"].eq(
            complete_mask.astype(int)
        ).all(),

    "Duration sensitivity flag consistent":
        df["DURATION_WITHIN_720"].eq(
            duration_mask.astype(int)
        ).all(),

    "Expected complete-case count":
        int(complete_mask.sum()) == 45785,

    "Expected duration sensitivity count":
        int(duration_mask.sum()) == 57296,

    "Expected procedure categories":
        df["PRIMARY_PROCEDURE_NM"].nunique() == 1707,

    "No premature data split":
        "SPLIT" not in df.columns
}

for name, passed in checks.items():
    print(f"{name}: {'PASS' if passed else 'FAIL'}")

if not all(checks.values()):
    raise ValueError(
        "Final validation failed. Dataset not frozen."
    )

# ==================================================
# 3. Record sensitivity cohort sizes
# ==================================================

print("\n=== 3. SENSITIVITY COHORTS ===")

print("Main cohort:", len(df))
print("Anthropometric complete cases:",
      complete_mask.sum())

print("Duration <= 720 minutes:",
      duration_mask.sum())

print("Duration > 720 minutes:",
      (~duration_mask).sum())

print("Both sensitivity criteria:",
      (complete_mask & duration_mask).sum())

# ==================================================
# 4. Define feature usage policy
# ==================================================

feature_policy = {
    "identifiers": [
        "LOG_ID",
        "MRN"
    ],

    "target": [
        "OR_DURATION_MIN"
    ],

    "procedure_baseline": [
        "PRIMARY_PROCEDURE_NM"
    ],

    "patient_feature_candidates": [
        "AGE_YEARS",
        "SEX"
    ],

    "pending_booking_time_verification": [
        "HEIGHT_CM",
        "WEIGHT_KG",
        "BMI",
        "ASA_RATING",
        "PATIENT_CLASS_GROUP"
    ],

    "excluded_from_strict_booking_model": [
        "PRIMARY_ANES_TYPE_NM"
    ],

    "missingness_flags": [
        "HEIGHT_MISSING",
        "WEIGHT_MISSING",
        "BMI_MISSING"
    ],

    "sensitivity_flags_not_predictors": [
        "ANTHROPOMETRIC_COMPLETE_CASE",
        "DURATION_WITHIN_720"
    ],

    "split_policy": {
        "group_column": "MRN",
        "train": 0.70,
        "validation": 0.15,
        "test": 0.15,
        "random_seed": 42
    }
}

# ==================================================
# 5. Freeze dataset
# ==================================================

print("\n=== 4. FREEZE MASTER DATASET ===")

# Stable ordering for reproducibility
df = df.sort_values(
    "LOG_ID"
).reset_index(drop=True)

# Prevent accidental overwrite of frozen version
if FINAL_FILE.exists():
    raise FileExistsError(
        "master_cohort_v1.csv already exists. "
        "Do not overwrite a frozen dataset."
    )

df.to_csv(FINAL_FILE, index=False)

# Generate dataset fingerprint
sha256 = hashlib.sha256(
    FINAL_FILE.read_bytes()
).hexdigest()

# ==================================================
# 6. Save validation report and metadata
# ==================================================

metadata = {
    "dataset_version": "v1",
    "status": "frozen_before_split",
    "surgical_cases": len(df),
    "unique_patients": int(df["MRN"].nunique()),
    "unique_procedures": int(
        df["PRIMARY_PROCEDURE_NM"].nunique()
    ),
    "complete_cases": int(complete_mask.sum()),
    "duration_within_720": int(duration_mask.sum()),
    "duration_above_720": int((~duration_mask).sum()),
    "sha256": sha256,
    "validation_checks": {
        key: bool(value)
        for key, value in checks.items()
    },
    "feature_policy": feature_policy
}

with open(
    AUDIT_DIR / "dataset_manifest_v1.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(metadata, f, indent=4)

print("Saved:", FINAL_FILE.name)
print("SHA256:", sha256)

print("\n=== 5. FINAL STATUS ===")
print("All validation checks passed.")
print("Master Dataset v1 frozen.")
print("No cases removed.")
print("No missing values imputed.")
print("No train/validation/test split performed.")
print("Original raw files unchanged.")
