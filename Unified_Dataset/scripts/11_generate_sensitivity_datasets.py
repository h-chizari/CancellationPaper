
from pathlib import Path
import hashlib
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

PROCESSED_DIR = ROOT / "data/processed"
AUDIT_DIR = ROOT / "outputs"

INPUT_FILE = (
    PROCESSED_DIR / "master_cohort_v1_with_split.csv"
)

SPLIT_MANIFEST = (
    AUDIT_DIR / "split_manifest_v1.json"
)

COMPLETE_FILE = (
    PROCESSED_DIR / "complete_case_v1_with_split.csv"
)

DURATION_FILE = (
    PROCESSED_DIR / "duration_720_v1_with_split.csv"
)

REPORT_FILE = (
    AUDIT_DIR / "sensitivity_manifest_v1.json"
)


def sha256_file(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


# ==================================================
# 1. Verify frozen split dataset
# ==================================================

print("=== 1. VERIFY SOURCE DATASET ===")

with open(SPLIT_MANIFEST, encoding="utf-8") as f:
    manifest = json.load(f)

source_hash = sha256_file(INPUT_FILE)

if source_hash != manifest["split_dataset_sha256"]:
    raise ValueError("Source dataset fingerprint mismatch")

print("Source SHA256 verification: PASS")

master = pd.read_csv(
    INPUT_FILE,
    dtype={"LOG_ID": str, "MRN": str},
    low_memory=False
)

assert len(master) == 57807
assert master["LOG_ID"].is_unique
assert master["MRN"].notna().all()
assert master["SPLIT"].notna().all()

assert set(master["SPLIT"].unique()) == {
    "train", "validation", "test"
}

assert master.groupby(
    "MRN"
)["SPLIT"].nunique().eq(1).all()

print("Master surgical cases:", len(master))
print("Master unique patients:", master["MRN"].nunique())


# ==================================================
# 2. Generate anthropometric complete-case subset
# ==================================================

print("\n=== 2. COMPLETE-CASE DATASET ===")

complete_mask = master[
    ["HEIGHT_CM", "WEIGHT_KG", "BMI"]
].notna().all(axis=1)

assert complete_mask.astype(int).eq(
    master["ANTHROPOMETRIC_COMPLETE_CASE"]
).all()

complete_cases = master.loc[
    complete_mask
].copy()

assert len(complete_cases) == 45785

print("Surgical cases:", len(complete_cases))
print("Unique patients:", complete_cases["MRN"].nunique())
print(
    "Excluded cases:",
    len(master) - len(complete_cases)
)


# ==================================================
# 3. Generate duration sensitivity subset
# ==================================================

print("\n=== 3. DURATION <= 720 DATASET ===")

duration_mask = master[
    "OR_DURATION_MIN"
].le(720)

assert duration_mask.astype(int).eq(
    master["DURATION_WITHIN_720"]
).all()

duration_cases = master.loc[
    duration_mask
].copy()

assert len(duration_cases) == 57296

print("Surgical cases:", len(duration_cases))
print("Unique patients:", duration_cases["MRN"].nunique())
print(
    "Excluded long-duration cases:",
    len(master) - len(duration_cases)
)


# ==================================================
# 4. Validate sensitivity subsets
# ==================================================

print("\n=== 4. SUBSET VALIDATION ===")


def validate_subset(subset, name):

    reference = master.set_index("LOG_ID")

    aligned = reference.loc[
        subset["LOG_ID"], ["MRN", "SPLIT"]
    ].reset_index(drop=True)

    observed = subset[
        ["MRN", "SPLIT"]
    ].reset_index(drop=True)

    train = set(
        subset.loc[
            subset["SPLIT"] == "train", "MRN"
        ]
    )

    validation = set(
        subset.loc[
            subset["SPLIT"] == "validation", "MRN"
        ]
    )

    test = set(
        subset.loc[
            subset["SPLIT"] == "test", "MRN"
        ]
    )

    checks = {
        "Unique LOG_ID":
            subset["LOG_ID"].is_unique,

        "All cases belong to master":
            subset["LOG_ID"].isin(
                master["LOG_ID"]
            ).all(),

        "Original MRN and SPLIT preserved":
            observed.equals(aligned),

        "Train-validation overlap":
            len(train & validation) == 0,

        "Train-test overlap":
            len(train & test) == 0,

        "Validation-test overlap":
            len(validation & test) == 0,

        "One split per patient":
            subset.groupby(
                "MRN"
            )["SPLIT"].nunique().eq(1).all()
    }

    print(f"\n{name}")

    for check, passed in checks.items():
        print(
            f"{check}: "
            f"{'PASS' if passed else 'FAIL'}"
        )

    if not all(checks.values()):
        raise ValueError(
            f"{name} validation failed"
        )

    return {
        key: bool(value)
        for key, value in checks.items()
    }


complete_checks = validate_subset(
    complete_cases,
    "Complete-case dataset"
)

duration_checks = validate_subset(
    duration_cases,
    "Duration <= 720 dataset"
)

assert complete_cases[
    ["HEIGHT_CM", "WEIGHT_KG", "BMI"]
].notna().all().all()

assert duration_cases[
    "OR_DURATION_MIN"
].between(
    10, 720, inclusive="right"
).all()

print("\nSubset eligibility checks: PASS")


# ==================================================
# 5. Summarise all datasets
# ==================================================

print("\n=== 5. FINAL DATASET SUMMARY ===")

datasets = {
    "master": master,
    "complete_case": complete_cases,
    "duration_720": duration_cases
}

summary = []

for dataset_name, dataset in datasets.items():

    for split_name in [
        "train", "validation", "test"
    ]:

        subset = dataset.loc[
            dataset["SPLIT"] == split_name
        ]

        summary.append({
            "dataset": dataset_name,
            "split": split_name,
            "surgical_cases": len(subset),
            "unique_patients": int(
                subset["MRN"].nunique()
            ),
            "case_percentage": round(
                len(subset) / len(dataset) * 100,
                2
            )
        })

summary_df = pd.DataFrame(summary)

print(summary_df.to_string(index=False))


# ==================================================
# 6. Freeze sensitivity datasets
# ==================================================

for path in [
    COMPLETE_FILE,
    DURATION_FILE,
    REPORT_FILE
]:
    if path.exists():
        raise FileExistsError(
            f"{path.name} already exists. "
            "Do not overwrite frozen datasets."
        )

complete_cases.to_csv(
    COMPLETE_FILE,
    index=False
)

duration_cases.to_csv(
    DURATION_FILE,
    index=False
)

report = {
    "dataset_version": "v1",
    "source_sha256": source_hash,
    "split_policy": (
        "Inherited from frozen MRN-grouped "
        "70/15/15 master split"
    ),
    "complete_case": {
        "surgical_cases": len(complete_cases),
        "unique_patients": int(
            complete_cases["MRN"].nunique()
        ),
        "sha256": sha256_file(COMPLETE_FILE),
        "validation_checks": complete_checks
    },
    "duration_720": {
        "surgical_cases": len(duration_cases),
        "unique_patients": int(
            duration_cases["MRN"].nunique()
        ),
        "sha256": sha256_file(DURATION_FILE),
        "validation_checks": duration_checks
    },
    "split_summary": summary
}

with open(
    REPORT_FILE,
    "w",
    encoding="utf-8"
) as f:
    json.dump(report, f, indent=4)


# ==================================================
# 7. Final status
# ==================================================

print("\n=== 6. FINAL STATUS ===")

print("Saved:", COMPLETE_FILE.name)
print("Saved:", DURATION_FILE.name)
print("Saved:", REPORT_FILE.name)

print("All sensitivity validation checks passed.")
print("Original split assignments preserved.")
print("No patient overlap across splits.")
print("No new random split performed.")
print("No missing values imputed.")
print("Frozen master dataset unchanged.")
