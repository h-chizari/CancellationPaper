
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

master = pd.read_csv(
    ROOT / "data/processed/master_cohort_candidate.csv",
    dtype=str,
    low_memory=False
)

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


print("=== 1. CANDIDATE COHORT ===")

print("Total surgical cases:", len(master))
print("Unique patients:", master["MRN"].nunique())
print("Unique LOG_ID:", master["LOG_ID"].nunique())

print("\n=== 2. CATEGORICAL STANDARDISATION AUDIT ===")

audit_records = []

for col in categorical_columns:

    original = master[col].astype("string")
    cleaned = standardise_text(original)

    changed = (
        original.fillna("")
        .ne(cleaned.fillna(""))
    ).sum()

    unique_before = original.nunique()
    unique_after = cleaned.nunique()

    new_missing = (
        original.notna() & cleaned.isna()
    ).sum()

    audit_records.append({
        "variable": col,
        "rows_changed": int(changed),
        "unique_before": unique_before,
        "unique_after": unique_after,
        "missing_before": int(original.isna().sum()),
        "missing_after": int(cleaned.isna().sum()),
        "new_missing": int(new_missing)
    })

    print(f"\nVariable: {col}")
    print("Rows changed:", changed)
    print("Unique categories before:", unique_before)
    print("Unique categories after:", unique_after)
    print("Original missing:", original.isna().sum())
    print("Missing after cleaning:", cleaned.isna().sum())
    print("New missing values:", new_missing)


print("\n=== 3. AUDIT SUMMARY ===")

audit = pd.DataFrame(audit_records)

print(audit.to_string(index=False))

print("\nAudit complete.")
print("No data files modified.")
print("No cases removed.")
print("No data split performed.")






print("\n=== 4. PROCEDURE CATEGORY MERGE CHECK ===")

original = master["PRIMARY_PROCEDURE_NM"].astype("string")

mapping = pd.DataFrame({
    "original": original,
    "standardised": standardise_text(original)
}).drop_duplicates()

counts = mapping.groupby(
    "standardised"
)["original"].nunique()

merged_categories = counts[counts > 1].index

for category in merged_categories:

    variants = mapping.loc[
        mapping["standardised"].eq(category),
        "original"
    ]

    print("\nStandardised:", repr(category))

    for value in variants:
        print("Original:", repr(value))

print("\nTotal merged category groups:",
      len(merged_categories))

print("No files modified.")

