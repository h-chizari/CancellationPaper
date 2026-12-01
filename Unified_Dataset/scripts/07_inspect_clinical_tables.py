
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

RAW_DIR = ROOT / "data/raw"

master = pd.read_csv(
    ROOT / "data/processed/master_cohort_candidate.csv",
    dtype=str,
    low_memory=False
)

for col in ["LOG_ID", "MRN"]:
    master[col] = master[col].str.strip()


def inspect_table(filename):

    print("\n" + "=" * 60)
    print(filename)
    print("=" * 60)

    df = pd.read_csv(
        RAW_DIR / filename,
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

    # 1. Dataset overview
    print("\n=== 1. DATASET OVERVIEW ===")
    print("Rows:", len(df))
    print("Columns:", len(df.columns))

    # 2. Column names
    print("\n=== 2. COLUMN NAMES ===")

    for col in df.columns:
        print(col)

    # 3. Missing values
    print("\n=== 3. MISSING VALUES ===")
    print(df.isna().sum().to_string())

    # 4. Duplicate records
    print("\n=== 4. DUPLICATE RECORDS ===")
    print("Exact duplicate rows:", df.duplicated().sum())

    # 5. Identifier coverage
    print("\n=== 5. IDENTIFIER LINKAGE ===")

    for key in ["MRN", "LOG_ID"]:

        if key in df.columns:

            source_ids = set(df[key].dropna())
            master_ids = master[key]

            print(f"Unique {key}:", len(source_ids))

            print(
                f"Master cases matched by {key}:",
                master_ids.isin(source_ids).sum()
            )

    # 6. Check joint identifier consistency
    if {"LOG_ID", "MRN"}.issubset(df.columns):

        keys = df[["LOG_ID", "MRN"]].drop_duplicates()

        linked = master[["LOG_ID", "MRN"]].merge(
            keys.assign(MATCH=1),
            on=["LOG_ID", "MRN"],
            how="left",
            validate="one_to_one"
        )

        print(
            "Matched by both LOG_ID and MRN:",
            linked["MATCH"].eq(1).sum()
        )

    # 7. Find potential date/time fields
    print("\n=== 6. POTENTIAL TIMESTAMP FIELDS ===")

    time_columns = [
        col for col in df.columns
        if any(
            keyword in col
            for keyword in [
                "DATE",
                "TIME",
                "DTTM",
                "RECORDED",
                "DOCUMENT",
                "ONSET",
                "CREATED",
                "UPDATED"
            ]
        )
    ]

    if time_columns:

        for col in time_columns:
            print(
                col,
                "| Non-missing:",
                df[col].notna().sum()
            )

    else:
        print("No obvious timestamp fields found.")

    # 8. Diagnosis field availability
    print("\n=== 7. DIAGNOSIS-RELATED FIELDS ===")

    for col in df.columns:

        if any(
            keyword in col
            for keyword in [
                "DIAG",
                "DX",
                "ICD",
                "DISEASE"
            ]
        ):

            print(
                col,
                "| Unique values:",
                df[col].nunique()
            )


inspect_table("epic_patient_history.csv")
inspect_table("epic_patient_visit.csv")

print("\nClinical table inspection complete.")
print("No diagnoses merged.")
print("No files modified.")
