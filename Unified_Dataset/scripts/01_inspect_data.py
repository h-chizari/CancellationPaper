
from pathlib import Path
import pandas as pd
import re

# Step 1: Read the original EPIC patient information file
file_path = Path("data/raw/epic_patient_information.csv")

df = pd.read_csv(
    file_path,
    dtype=str,
    low_memory=False
)

print("=== 1. DATASET OVERVIEW ===")
print("Total rows:", len(df))
print("Total columns:", len(df.columns))

# Step 2: Standardize column names in memory
def clean_name(name):
    name = name.strip().upper()
    return re.sub(r"[^A-Z0-9]+", "_", name).strip("_")

new_names = [clean_name(c) for c in df.columns]

if len(new_names) != len(set(new_names)):
    raise ValueError("Duplicate names after normalization")

df.columns = new_names

print("\n=== 2. COLUMN NAMES ===")
for col in df.columns:
    print(col)

# Step 3: Check important fields
important_columns = [
    "LOG_ID",
    "MRN",
    "IN_OR_DTTM",
    "OUT_OR_DTTM",
    "PRIMARY_PROCEDURE_NM",
    "BIRTH_DATE",
    "HEIGHT",
    "WEIGHT",
    "ASA_RATING"
]

print("\n=== 3. MISSING VALUES ===")

for col in important_columns:
    if col in df.columns:
        values = df[col].str.strip()
        missing = values.isna() | values.eq("")
        print(f"{col}: {missing.sum()} missing")
    else:
        print(f"{col}: COLUMN NOT FOUND")

# Step 4: Check duplicate surgery IDs
if "LOG_ID" in df.columns:
    ids = df["LOG_ID"].str.strip()
    ids = ids[ids.notna() & ids.ne("")]

    print("\n=== 4. DUPLICATE CHECK ===")
    print("Unique LOG_ID:", ids.nunique())
    print("Duplicate extra rows:", ids.duplicated().sum())

# Step 5: Check patient measurement formats
if "HEIGHT" in df.columns:
    print("\n=== 5. HEIGHT FORMAT ===")
    print(df["HEIGHT"].dropna().unique()[:10])

if "WEIGHT" in df.columns:
    print("\n=== 6. RAW WEIGHT DISTRIBUTION ===")
    weight = pd.to_numeric(df["WEIGHT"], errors="coerce")
    print(weight.quantile([0.01, 0.50, 0.99]))

print("\nInspection finished. No data was modified.")
