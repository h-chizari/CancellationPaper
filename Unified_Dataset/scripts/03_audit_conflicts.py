
import pandas as pd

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

# 1. Remove exact duplicates in memory only
dedup = df.drop_duplicates().copy()

print("=== 1. EXACT DUPLICATE CHECK ===")
print("Original rows:", len(df))
print("Exact duplicates removed:", len(df) - len(dedup))
print("Remaining rows:", len(dedup))

# 2. Audit remaining duplicate IDs
duplicates = dedup[
    dedup.duplicated("LOG_ID", keep=False)
].copy()

print("\n=== 2. REMAINING DUPLICATE IDS ===")
print("Affected rows:", len(duplicates))
print("Affected LOG_IDs:", duplicates["LOG_ID"].nunique())

core_fields = [
    "MRN",
    "PRIMARY_PROCEDURE_NM",
    "IN_OR_DTTM",
    "OUT_OR_DTTM",
    "BIRTH_DATE",
    "HEIGHT",
    "WEIGHT",
    "SEX",
    "ASA_RATING",
    "PRIMARY_ANES_TYPE_NM",
    "PATIENT_CLASS_GROUP"
]

if not duplicates.empty:
    grouped = duplicates.groupby("LOG_ID")

    print("\nFields with different non-missing values:")

    for col in core_fields:
        conflicts = grouped[col].nunique(dropna=True)
        print(col, ":", int((conflicts > 1).sum()))

    print("\nFields with mixed missing/non-missing values:")

    for col in core_fields:
        mixed = grouped[col].agg(
            lambda x: x.isna().any() and x.notna().any()
        )
        print(col, ":", int(mixed.sum()))

# 3. Audit height formats
print("\n=== 3. HEIGHT FORMAT CHECK ===")

height = df["HEIGHT"]

parts = height.str.extract(
    r"""^\s*(\d{1,2})\s*'\s*(\d{1,2})\s*"?\s*$"""
)

feet = pd.to_numeric(parts[0], errors="coerce")
inches = pd.to_numeric(parts[1], errors="coerce")

parsed = feet.notna() & inches.between(0, 11)

unparsed = height[
    height.notna() & ~parsed
]

print("Non-missing but unparsed:", len(unparsed))

# Mask all numeric values, retaining format information
patterns = unparsed.str.replace(
    r"\d", "D", regex=True
)

print("\nMost common unparsed height formats:")
print(patterns.value_counts().head(20))

# 4. Audit duration after exact deduplication
print("\n=== 4. DURATION AFTER EXACT DEDUP ===")

entry = pd.to_datetime(
    dedup["IN_OR_DTTM"],
    format="mixed",
    errors="coerce"
)

exit_time = pd.to_datetime(
    dedup["OUT_OR_DTTM"],
    format="mixed",
    errors="coerce"
)

duration = (
    exit_time - entry
).dt.total_seconds() / 60

print("Valid timestamp pairs:", duration.notna().sum())

print(
    "Duration > 10 and <= 720:",
    ((duration > 10) & (duration <= 720)).sum()
)

print(
    "Duration > 10 and < 1440:",
    ((duration > 10) & (duration < 1440)).sum()
)

print(
    "Duration > 5 and < 1440:",
    ((duration > 5) & (duration < 1440)).sum()
)

print("\nAudit complete. No files modified.")
