
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

# Load EPIC procedure events
events = pd.read_csv(
    ROOT / "data/raw/epic_patient_procedure_events.csv",
    dtype=str,
    low_memory=False
)

events.columns = (
    events.columns.str.strip()
    .str.upper()
    .str.replace(r"[^A-Z0-9]+", "_", regex=True)
    .str.strip("_")
)

# Only retain fields required for quality checks
events = events[
    ["LOG_ID", "MRN", "EVENT_DISPLAY_NAME", "EVENT_TIME"]
].copy()

for col in events.columns:
    events[col] = events[col].str.strip().replace("", pd.NA)

# Load candidate cohort
master = pd.read_csv(
    ROOT / "data/processed/master_cohort_candidate.csv",
    dtype=str,
    low_memory=False
)

print("=== 1. EVENT TYPES ===")

labels = events["EVENT_DISPLAY_NAME"]

print("Unique event types:", labels.nunique())

print("\nMost common event types:")
print(labels.value_counts().head(50).to_string())

# Search for possible operating room entry/exit events
print("\n=== 2. POSSIBLE OR EVENTS ===")

keywords = (
    r"wheel|room|arrival|depart|enter|exit|"
    r"transfer|anesth|anaesth|start|stop|"
    r"procedure|incision|closure"
)

matching = labels.str.contains(
    keywords,
    case=False,
    regex=True,
    na=False
)

print(
    labels[matching]
    .value_counts()
    .head(60)
    .to_string()
)

# Check timestamp parsing
print("\n=== 3. EVENT TIMESTAMP CHECK ===")

event_time = pd.to_datetime(
    events["EVENT_TIME"],
    errors="coerce",
    format="mixed"
)

print("Total event rows:", len(events))
print("Valid event timestamps:", event_time.notna().sum())
print("Invalid event timestamps:", event_time.isna().sum())

# Check linkage using both LOG_ID and MRN
print("\n=== 4. LOG_ID AND MRN LINKAGE ===")

event_keys = events[
    ["LOG_ID", "MRN"]
].drop_duplicates()

master_keys = master[
    ["LOG_ID", "MRN", "OR_DURATION_MIN"]
].copy()

for col in ["LOG_ID", "MRN"]:
    master_keys[col] = master_keys[col].str.strip()

linked = master_keys.merge(
    event_keys.assign(EVENT_MATCH=1),
    on=["LOG_ID", "MRN"],
    how="left",
    validate="one_to_one"
)

duration = pd.to_numeric(
    linked["OR_DURATION_MIN"],
    errors="coerce"
)

has_match = linked["EVENT_MATCH"].eq(1)
long_cases = duration > 720

log_only_match = linked["LOG_ID"].isin(
    event_keys["LOG_ID"]
)

print("Master surgical cases:", len(linked))
print("Matched by LOG_ID and MRN:", has_match.sum())

print(
    "LOG_ID match without matching MRN:",
    (log_only_match & ~has_match).sum()
)

print("Long-duration cases:", long_cases.sum())

print(
    "Long cases matched by both IDs:",
    (long_cases & has_match).sum()
)

print("\nAudit complete.")
print("No files modified.")
