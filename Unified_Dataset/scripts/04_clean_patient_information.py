
from pathlib import Path
import pandas as pd

# ==================================================
# 1. Load original data
# ==================================================

ROOT = Path(__file__).resolve().parents[1]

RAW_FILE = ROOT / "data/raw/epic_patient_information.csv"
OUTPUT_DIR = ROOT / "data/processed"
AUDIT_DIR = ROOT / "outputs"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
AUDIT_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(
    RAW_FILE,
    dtype=str,
    low_memory=False
)

df.columns = (
    df.columns.str.strip()
    .str.upper()
    .str.replace(r"[^A-Z0-9]+", "_", regex=True)
    .str.strip("_")
)

if df.columns.duplicated().any():
    raise ValueError("Duplicate normalized column names")

for col in df.columns:
    df[col] = df[col].str.strip().replace("", pd.NA)

audit = []


def record_step(step, before, after):
    audit.append({
        "step": step,
        "before": before,
        "removed": before - after,
        "remaining": after
    })

    print(
        f"{step}: {before} -> {after} "
        f"(removed {before - after})"
    )


print("=== 1. COHORT CONSTRUCTION ===")

record_step("Original data", len(df), len(df))


# ==================================================
# 2. Remove exact duplicates
# ==================================================

before = len(df)
df = df.drop_duplicates().copy()

record_step("Remove exact duplicates", before, len(df))


# ==================================================
# 3. Validate identifiers
# ==================================================

before = len(df)

df = df.dropna(
    subset=["LOG_ID", "MRN"]
).copy()

record_step("Valid identifiers", before, len(df))


# ==================================================
# 4. Quarantine unresolved duplicate IDs
# ==================================================

before = len(df)

duplicate_mask = df.duplicated(
    subset="LOG_ID",
    keep=False
)

conflicts = df.loc[duplicate_mask].copy()

print(
    "Quarantined LOG_IDs:",
    conflicts["LOG_ID"].nunique()
)

# Restricted patient-level audit file.
# Sharing requires applicable MOVER permission and an authorised private repository.
# Never publish this file in a public repository.
conflicts.to_csv(
    OUTPUT_DIR / "quarantined_duplicate_cases.csv",
    index=False
)

df = df.loc[~duplicate_mask].copy()

record_step(
    "Quarantine unresolved duplicate IDs",
    before,
    len(df)
)


# ==================================================
# 5. Construct operating room duration
# ==================================================

entry = pd.to_datetime(
    df["IN_OR_DTTM"],
    errors="coerce",
    format="mixed"
)

exit_time = pd.to_datetime(
    df["OUT_OR_DTTM"],
    errors="coerce",
    format="mixed"
)

df["OR_DURATION_MIN"] = (
    exit_time - entry
).dt.total_seconds() / 60

before = len(df)

df = df.dropna(
    subset=["OR_DURATION_MIN"]
).copy()

record_step(
    "Valid OR timestamps",
    before,
    len(df)
)


# ==================================================
# 6A. Apply provisional duration eligibility
# ==================================================

before = len(df)

df = df.loc[
    (df["OR_DURATION_MIN"] > 10)
    & (df["OR_DURATION_MIN"] < 1440)
].copy()

record_step(
    "Duration > 10 and < 1440 minutes",
    before,
    len(df)
)



# ==================================================
# 6B. Standardise categorical text
# ==================================================

categorical_columns = [
    "PRIMARY_PROCEDURE_NM",
    "PRIMARY_ANES_TYPE_NM",
    "PATIENT_CLASS_GROUP",
    "ASA_RATING",
    "SEX"
]


def standardise_text(series):
    return (
        series.astype("string")
        .str.replace("\u00a0", " ", regex=False)
        .str.replace("Ã‚Â", "", regex=False)
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
        .replace("", pd.NA)
    )


print("\n=== CATEGORICAL STANDARDISATION ===")

for col in categorical_columns:

    original = df[col].copy()

    df[col] = standardise_text(df[col])

    changed = (
        original.fillna("")
        .ne(df[col].fillna(""))
    ).sum()

    print(
        f"{col}: "
        f"{original.nunique()} -> "
        f"{df[col].nunique()} categories, "
        f"{changed} rows changed"
    )




# ==================================================
# 7. Validate primary procedure
# ==================================================

before = len(df)

df = df.dropna(
    subset=["PRIMARY_PROCEDURE_NM"]
).copy()

record_step(
    "Valid primary procedure",
    before,
    len(df)
)


# ==================================================
# 8. Adult cohort
# ==================================================

df["AGE_YEARS"] = pd.to_numeric(
    df["BIRTH_DATE"],
    errors="coerce"
)

before = len(df)

df = df.loc[
    df["AGE_YEARS"].between(18, 100)
].copy()

record_step(
    "Adult age eligibility",
    before,
    len(df)
)


# ==================================================
# 9. Height conversion: feet/inches -> cm
# Supports decimal inches
# ==================================================

height_parts = df["HEIGHT"].str.extract(
    r"""^\s*(\d{1,2})\s*'\s*(\d+(?:\.\d+)?|\.\d+)\s*"?\s*$"""
)

feet = pd.to_numeric(
    height_parts[0],
    errors="coerce"
)

inches = pd.to_numeric(
    height_parts[1],
    errors="coerce"
)

total_inches = feet * 12 + inches

valid_height = (
    feet.notna()
    & inches.ge(0)
    & inches.lt(12)
    & total_inches.between(48, 84)
)

df["HEIGHT_CM"] = (
    total_inches * 2.54
).where(valid_height)

df["HEIGHT_MISSING"] = (
    df["HEIGHT_CM"].isna().astype(int)
)


# ==================================================
# 10. Weight conversion: ounces -> kg
# ==================================================

weight_oz = pd.to_numeric(
    df["WEIGHT"],
    errors="coerce"
)

weight_kg = weight_oz / 35.27396195

df["WEIGHT_KG"] = weight_kg.where(
    weight_kg.between(30, 250)
)

df["WEIGHT_MISSING"] = (
    df["WEIGHT_KG"].isna().astype(int)
)


# ==================================================
# 11. BMI construction
# ==================================================

bmi = df["WEIGHT_KG"] / (
    df["HEIGHT_CM"] / 100
) ** 2

df["BMI"] = bmi.where(
    bmi.between(12, 70)
)

df["BMI_MISSING"] = (
    df["BMI"].isna().astype(int)
)


# ==================================================
# 12. Sensitivity analysis flags
# ==================================================

df["ANTHROPOMETRIC_COMPLETE_CASE"] = (
    df[
        ["HEIGHT_CM", "WEIGHT_KG", "BMI"]
    ].notna().all(axis=1).astype(int)
)

df["DURATION_WITHIN_720"] = (
    df["OR_DURATION_MIN"] <= 720
).astype(int)


# ==================================================
# 13. Select candidate research variables
# ==================================================

selected_columns = [
    "LOG_ID",
    "MRN",
    "PRIMARY_PROCEDURE_NM",
    "PRIMARY_ANES_TYPE_NM",
    "PATIENT_CLASS_GROUP",
    "ASA_RATING",
    "SEX",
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

master = df[selected_columns].copy()

# These administrative features are retained as candidates.
# Booking-time availability must be verified before modelling.


# ==================================================
# 14. Validate output
# ==================================================

assert master["LOG_ID"].is_unique
assert master["LOG_ID"].notna().all()
assert master["MRN"].notna().all()

assert master["OR_DURATION_MIN"].between(
    10, 1440, inclusive="neither"
).all()

complete_cases = master.loc[
    master["ANTHROPOMETRIC_COMPLETE_CASE"] == 1
].copy()


# ==================================================
# 15. Save local datasets and aggregate audit
# ==================================================

master.to_csv(
    OUTPUT_DIR / "master_cohort_candidate.csv",
    index=False
)

complete_cases.to_csv(
    OUTPUT_DIR / "complete_case_candidate.csv",
    index=False
)

pd.DataFrame(audit).to_csv(
    AUDIT_DIR / "cleaning_audit.csv",
    index=False
)


# ==================================================
# 16. Print aggregate results
# ==================================================

print("\n=== 2. FINAL CANDIDATE COHORT ===")

print("Total surgical cases:", len(master))
print("Unique patients:", master["MRN"].nunique())
print("Unique LOG_ID:", master["LOG_ID"].nunique())

print(
    "Missing height:",
    master["HEIGHT_CM"].isna().sum()
)

print(
    "Missing weight:",
    master["WEIGHT_KG"].isna().sum()
)

print(
    "Missing BMI:",
    master["BMI"].isna().sum()
)

print(
    "Anthropometric complete cases:",
    len(complete_cases)
)

print(
    "Cases exceeding 720 minutes:",
    (master["OR_DURATION_MIN"] > 720).sum()
)

print("\n=== 3. NUMERIC SUMMARY ===")

print(
    master[
        [
            "AGE_YEARS",
            "HEIGHT_CM",
            "WEIGHT_KG",
            "BMI",
            "OR_DURATION_MIN"
        ]
    ].describe().round(2)
)

print("\n=== 4. MISSING VALUES ===")
print(master.isna().sum())

print("\nCandidate datasets saved locally.")
print("Original CSV unchanged.")
print("No missing values imputed.")
print("No train/test split performed.")
