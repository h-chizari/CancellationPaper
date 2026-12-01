
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

PROCESSED_DIR = ROOT / "data/processed"
AUDIT_DIR = ROOT / "outputs"

INPUT_FILE = PROCESSED_DIR / "master_cohort_v1.csv"
MANIFEST_FILE = AUDIT_DIR / "dataset_manifest_v1.json"

OUTPUT_FILE = PROCESSED_DIR / "master_cohort_v1_with_split.csv"
SPLIT_REPORT = AUDIT_DIR / "split_manifest_v1.json"

SEED = 42

# ==================================================
# 1. Verify frozen dataset
# ==================================================

print("=== 1. VERIFY FROZEN DATASET ===")

with open(MANIFEST_FILE, encoding="utf-8") as f:
    manifest = json.load(f)

actual_hash = hashlib.sha256(
    INPUT_FILE.read_bytes()
).hexdigest()

if actual_hash != manifest["sha256"]:
    raise ValueError("Frozen dataset fingerprint mismatch")

print("Dataset SHA256 verification: PASS")

df = pd.read_csv(
    INPUT_FILE,
    dtype={"LOG_ID": str, "MRN": str},
    low_memory=False
)

assert len(df) == 57807
assert df["MRN"].nunique() == 38077
assert df["LOG_ID"].is_unique
assert df["MRN"].notna().all()
assert "SPLIT" not in df.columns

print("Total surgical cases:", len(df))
print("Unique patients:", df["MRN"].nunique())

# ==================================================
# 2. Randomise unique patients
# ==================================================

print("\n=== 2. PATIENT-GROUPED SPLIT ===")

patients = np.array(
    sorted(df["MRN"].unique())
)

rng = np.random.default_rng(SEED)
shuffled_patients = rng.permutation(patients)

n_patients = len(shuffled_patients)

n_train = round(n_patients * 0.70)
n_validation = (n_patients - n_train) // 2

train_patients = set(
    shuffled_patients[:n_train]
)

validation_patients = set(
    shuffled_patients[
        n_train:n_train + n_validation
    ]
)

test_patients = set(
    shuffled_patients[
        n_train + n_validation:
    ]
)

# ==================================================
# 3. Assign one split to each patient
# ==================================================

split_mapping = {}

for mrn in train_patients:
    split_mapping[mrn] = "train"

for mrn in validation_patients:
    split_mapping[mrn] = "validation"

for mrn in test_patients:
    split_mapping[mrn] = "test"

df["SPLIT"] = df["MRN"].map(split_mapping)

# ==================================================
# 4. Validate patient-level separation
# ==================================================

print("\n=== 3. DATA LEAKAGE CHECKS ===")

checks = {
    "Train-validation MRN overlap":
        len(train_patients & validation_patients) == 0,

    "Train-test MRN overlap":
        len(train_patients & test_patients) == 0,

    "Validation-test MRN overlap":
        len(validation_patients & test_patients) == 0,

    "All patients assigned":
        len(split_mapping) == n_patients,

    "All cases assigned":
        df["SPLIT"].notna().all(),

    "One split per patient":
        df.groupby("MRN")["SPLIT"].nunique().eq(1).all(),

    "Unique surgical cases":
        df["LOG_ID"].is_unique,

    "Original cohort size preserved":
        len(df) == 57807,

    "Complete-case count preserved":
        df["ANTHROPOMETRIC_COMPLETE_CASE"].sum() == 45785,

    "Duration sensitivity count preserved":
        df["DURATION_WITHIN_720"].sum() == 57296
}

for name, passed in checks.items():
    print(f"{name}: {'PASS' if passed else 'FAIL'}")

if not all(checks.values()):
    raise ValueError("Split validation failed")

# ==================================================
# 5. Summarise actual split sizes
# ==================================================

print("\n=== 4. FINAL SPLIT SUMMARY ===")

summary = []

for split_name in ["train", "validation", "test"]:

    subset = df.loc[
        df["SPLIT"] == split_name
    ]

    row = {
        "split": split_name,
        "surgical_cases": len(subset),
        "unique_patients": int(
            subset["MRN"].nunique()
        ),
        "case_percentage": round(
            len(subset) / len(df) * 100, 2
        ),
        "patient_percentage": round(
            subset["MRN"].nunique()
            / n_patients * 100, 2
        )
    }

    summary.append(row)

summary_df = pd.DataFrame(summary)

print(summary_df.to_string(index=False))

print("\n=== 5. MRN OVERLAP COUNTS ===")

print("Train vs Validation:",
      len(train_patients & validation_patients))

print("Train vs Test:",
      len(train_patients & test_patients))

print("Validation vs Test:",
      len(validation_patients & test_patients))

# ==================================================
# 6. Save fixed split
# ==================================================

if OUTPUT_FILE.exists() or SPLIT_REPORT.exists():
    raise FileExistsError(
        "Frozen split files already exist. "
        "Do not overwrite the fixed split."
    )

df.to_csv(OUTPUT_FILE, index=False)

split_hash = hashlib.sha256(
    OUTPUT_FILE.read_bytes()
).hexdigest()

split_manifest = {
    "dataset_version": "v1",
    "source_sha256": actual_hash,
    "split_dataset_sha256": split_hash,
    "group_column": "MRN",
    "random_seed": SEED,
    "random_generator": "numpy.default_rng",
    "numpy_version": np.__version__,
    "pandas_version": pd.__version__,
    "target_ratios": {
        "train": 0.70,
        "validation": 0.15,
        "test": 0.15
    },
    "actual_split_summary": summary,
    "validation_checks": {
        name: bool(passed)
        for name, passed in checks.items()
    }
}

with open(
    SPLIT_REPORT,
    "w",
    encoding="utf-8"
) as f:
    json.dump(split_manifest, f, indent=4)

print("\n=== 6. FINAL STATUS ===")

print("Saved:", OUTPUT_FILE.name)
print("Saved:", SPLIT_REPORT.name)
print("Split dataset SHA256:", split_hash)

print("All split validation checks passed.")
print("Patient-grouped 70/15/15 split completed.")
print("No patients shared across splits.")
print("No cases removed.")
print("No missing values imputed.")
print("Frozen master dataset unchanged.")
print("No sensitivity subsets generated yet.")
