
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

# Load procedure events
events = pd.read_csv(
    ROOT / "data/raw/epic_patient_procedure_events.csv",
    dtype=str,
    low_memory=False
)

# Load candidate master cohort
master = pd.read_csv(
    ROOT / "data/processed/master_cohort_candidate.csv",
    dtype=str,
    low_memory=False
)

events.columns = (
    events.columns.str.strip()
    .str.upper()
    .str.replace(r"[^A-Z0-9]+", "_", regex=True)
    .str.strip("_")
)

for col in events.columns:
    events[col] = events[col].str.strip().replace("", pd.NA)

print("=== 1. PROCEDURE EVENTS OVERVIEW ===")
print("Total rows:", len(events))
print("Total columns:", len(events.columns))

print("\n=== 2. COLUMN NAMES ===")
for col in events.columns:
    print(col)

print("\n=== 3. MISSING VALUES ===")
print(events.isna().sum())

# Check case linkage
print("\n=== 4. CASE LINKAGE ===")

if "LOG_ID" in events.columns:

    event_ids = set(events["LOG_ID"].dropna())
    master_ids = master["LOG_ID"].str.strip()

    duration = pd.to_numeric(
        master["OR_DURATION_MIN"],
        errors="coerce"
    )

    long_cases = master.loc[duration > 720]

    print("Unique event LOG_IDs:", len(event_ids))
    print(
        "Master cases with event records:",
        master_ids.isin(event_ids).sum()
    )

    print("Long-duration cases:", len(long_cases))

    print(
        "Long cases with event records:",
        long_cases["LOG_ID"].str.strip().isin(event_ids).sum()
    )

else:
    print("LOG_ID column not found.")

# Locate possible Wheels In and Wheels Out labels
print("\n=== 5. WHEELS IN / OUT SEARCH ===")

for col in events.columns:

    wheels_in = events[col].str.contains(
        r"\bwheels[\s_-]*in\b",
        case=False,
        regex=True,
        na=False
    )

    wheels_out = events[col].str.contains(
        r"\bwheels[\s_-]*out\b",
        case=False,
        regex=True,
        na=False
    )

    if wheels_in.any() or wheels_out.any():
        print("Event label column:", col)
        print("Wheels In records:", wheels_in.sum())
        print("Wheels Out records:", wheels_out.sum())

print("\nInspection complete.")
print("No original or processed files modified.")
