
import pandas as pd

# Read original data without changing it
df = pd.read_csv(
    "data/raw/epic_patient_information.csv",
    dtype=str,
    low_memory=False
)

df.columns = (
    df.columns.str.strip()
    .str.upper()
    .str.replace(r"[^A-Z0-9]+", "_", regex=True)
    .str.strip("_")
)

for col in df.columns:
    df[col] = df[col].str.strip().replace("", pd.NA)

print("=== 1. DUPLICATE AUDIT ===")

print("Full duplicate rows:", df.duplicated().sum())

core = [
    "MRN",
    "PRIMARY_PROCEDURE_NM",
    "IN_OR_DTTM",
    "OUT_OR_DTTM"
]

counts = df.groupby("LOG_ID")[core].nunique(dropna=False)

conflicting_ids = counts.gt(1).any(axis=1).sum()

print("LOG_IDs with conflicting core fields:", conflicting_ids)
print("Unique LOG_ID:", df["LOG_ID"].nunique())

print("\n=== 2. DURATION AUDIT ===")

entry = pd.to_datetime(
    df["IN_OR_DTTM"], errors="coerce", format="mixed"
)
exit_time = pd.to_datetime(
    df["OUT_OR_DTTM"], errors="coerce", format="mixed"
)

duration = (exit_time - entry).dt.total_seconds() / 60

print("Valid timestamp pairs:", duration.notna().sum())
print("Non-positive durations:", (duration <= 0).sum())
print("Durations <= 10 min:", (duration <= 10).sum())
print("Durations > 720 min:", (duration > 720).sum())
print("Durations >= 1440 min:", (duration >= 1440).sum())

print("\n=== 3. HEIGHT AUDIT ===")

# Feet and inches, e.g. 5' 6
parts = df["HEIGHT"].str.extract(
    r"""^\s*(\d{1,2})\s*'\s*(\d{1,2})\s*"?\s*$"""
)

feet = pd.to_numeric(parts[0], errors="coerce")
inches = pd.to_numeric(parts[1], errors="coerce")

height_cm = (feet * 12 + inches) * 2.54

# Invalid inches within a foot
height_cm = height_cm.where(inches.between(0, 11))

valid_height = height_cm.between(121.92, 213.36)

print("Original missing:", df["HEIGHT"].isna().sum())
print("Successfully parsed:", height_cm.notna().sum())
print("Valid height range:", valid_height.sum())
print("Missing or invalid height:", (~valid_height).sum())

print("\n=== 4. WEIGHT AUDIT ===")

weight_oz = pd.to_numeric(df["WEIGHT"], errors="coerce")
weight_kg = weight_oz / 35.27396195

valid_weight = weight_kg.between(30, 250)

print("Original missing:", df["WEIGHT"].isna().sum())
print("Valid weight range:", valid_weight.sum())
print("Missing or invalid weight:", (~valid_weight).sum())

print("\nAudit complete. Original CSV unchanged.")
