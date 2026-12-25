"""Phase 28: LightGBM P2 observed duration <= 720 sensitivity.

Extension of the frozen P2 validation and complete-case analyses.
Use only development partitions; no patient-level output.
Reuse the original model and patient-cluster statistical functions.
"""
import argparse
import gc
import hashlib
import importlib.metadata
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = ROOT / "Joint_Experiments/prediction/p2_lightgbm"
DATA = ROOT / "Unified_Dataset/data/processed/master_cohort_v1_with_split.csv"
DURATION_DATA = DATA.parent / "duration_720_v1_with_split.csv"
MANIFEST = ROOT / "Unified_Dataset/outputs/sensitivity_manifest_v1.json"
REFERENCE = ROOT / "Unified_Dataset/scripts/14_quantile_uncertainty_LightGBM.py"
ARCHIVE_DEFAULT = Path.home() / "P2_prediction_archive_2026-12-21"
EXPECTED_HASHES = {
    DATA: "a7aa3cac5052c23810290d5f218b9dd153a6cb5bd99989a585982f70c6180662",
    DURATION_DATA: "ad0f5d1a7d343985e7a0ac4975fb9bbca08e9c4b7c4d4643f100d8435746540f",
    REFERENCE: "8dc29bdc72b0826b8bf16558a714a03fd97b4a472cbb39b663c9a6628a5b6bed",
    SCRIPTS / "run_p2_validation.py": "1f2c5f9dca0199ba6ef386f0ed0cab29d14d68009f926636fcdf49b3140aa4c7",
    SCRIPTS / "run_p2_paired_bootstrap.py": "e8abfad8822f515ca85cda772e136c10e33c71c3f0185954c7491160ee721090",
    SCRIPTS / "run_p2_complete_case.py": "09125d6f8f2fcc158ebd565a16303aaa29fb88122f7361b25c309793063fc1a7",
}
VERSIONS = {
    "numpy": "2.2.6", "pandas": "2.3.3", "scipy": "1.18.1",
    "scikit-learn": "1.10.0", "lightgbm": "4.6.0",
}
ARCHIVE_REQUIRED = [
    "p1_reproduction/model_config.json",
    "p1_reproduction/selected_metrics.csv",
    "p2_master_validation/model_config.json",
    "p2_master_validation/selected_metrics.csv",
    "paired_bootstrap/analysis_config.json",
    "paired_bootstrap/paired_contrasts.csv",
    "scripts/run_p2_validation.py",
    "scripts/run_p2_paired_bootstrap.py",
    "scripts/run_p2_complete_case.py",
]
TARGET = "OR_DURATION_MIN"
PROC = "PRIMARY_PROCEDURE_NM"

# Reference: Peter's Phase 26 report, Tables 2 and 4 and diagnostic table.
# Published at three decimal places; comparison tolerance is half a rounding unit.
P1_PHASE26 = {
    "D2": {"p50_mae": 71.996, "p90_pinball": 21.486,
           "p90_exceedance": 9.389, "mean_width_minutes": 159.665, "unseen_n": 66},
    "D3": {"p50_mae": 72.344, "p90_pinball": 21.636,
           "p90_exceedance": 9.992, "mean_width_minutes": 154.835, "unseen_n": 66},
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify_inputs():
    for path, expected in EXPECTED_HASHES.items():
        require(path.is_file(), f"Missing input: {path.name}")
        require(sha256(path) == expected, f"Hash mismatch: {path.name}")
        print(f"PASS: SHA256 {path.name}", flush=True)
    manifest = read_json(MANIFEST)
    require(manifest["source_sha256"] == EXPECTED_HASHES[DATA]
            and manifest["duration_720"]["sha256"] == EXPECTED_HASHES[DURATION_DATA],
            "Sensitivity manifest mismatch")
    return sha256(MANIFEST)


def verify_archive(archive):
    sums = {}
    for line in (archive / "SHA256SUMS.txt").read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        sums[name.lstrip("*")] = digest
    verified = {}
    for name in ARCHIVE_REQUIRED:
        actual = sha256(archive / name)
        require(sums.get(name) == actual, f"Archive integrity mismatch: {name}")
        verified[name] = actual
    for name in ["run_p2_validation.py", "run_p2_paired_bootstrap.py",
                 "run_p2_complete_case.py"]:
        require(verified["scripts/" + name] == EXPECTED_HASHES[SCRIPTS / name],
                f"Archive and working script differ: {name}")
    previous = read_json(archive / "paired_bootstrap/analysis_config.json")
    require(previous["dataset_sha256"] == EXPECTED_HASHES[DATA]
            and previous["reference_script_sha256"] == EXPECTED_HASHES[REFERENCE]
            and previous["analysis_script_sha256"]
                == EXPECTED_HASHES[SCRIPTS / "run_p2_paired_bootstrap.py"],
            "Previous paired analysis provenance mismatch")
    for key, name in {
        "p1_config_sha256": "p1_reproduction/model_config.json",
        "p2_config_sha256": "p2_master_validation/model_config.json",
        "p1_metrics_sha256": "p1_reproduction/selected_metrics.csv",
        "p2_metrics_sha256": "p2_master_validation/selected_metrics.csv",
    }.items():
        require(previous[key] == verified[name], f"Previous result provenance mismatch: {key}")
    require(previous["bootstrap_replicates"] == 10000 and previous["seed"] == 42
            and previous["test_evaluated"] is False
            and previous["case_level_predictions_exported"] is False,
            "Previous analysis protocol mismatch")
    print("PASS: Archived P1/P2 baseline and paired statistics provenance", flush=True)
    return verified, previous


def load_development(path, expected_counts):
    columns = ["LOG_ID", "MRN", "SPLIT", PROC, "AGE_YEARS", "SEX", TARGET]
    panels = []
    for chunk in pd.read_csv(path, usecols=columns,
                             dtype={"LOG_ID": str, "MRN": str}, chunksize=10000):
        panels.append(chunk.loc[chunk["SPLIT"].isin(["train", "validation"])].copy())
    df = pd.concat(panels, ignore_index=True)
    required = ["LOG_ID", "MRN", "SPLIT", PROC, TARGET]
    require(df[required].notna().all().all(), "Missing required development value")
    require(df["LOG_ID"].is_unique, "Duplicate development case")
    require(df[["LOG_ID", "MRN", PROC]].apply(
        lambda s: s.str.strip().ne("").all()).all(), "Blank identifier/procedure")
    require(np.isfinite(df[TARGET]).all() and
            df[TARGET].between(10, 1440, inclusive="neither").all(), "Invalid duration")
    require(np.isfinite(df["AGE_YEARS"].dropna()).all(), "Invalid age")
    train = df.loc[df["SPLIT"].eq("train")].copy()
    val = df.loc[df["SPLIT"].eq("validation")].copy()
    require(train["AGE_YEARS"].notna().any(), "No observed training age")
    require(set(train["MRN"]).isdisjoint(val["MRN"]), "Patient leakage")
    actual = (len(train), train["MRN"].nunique(), len(val), val["MRN"].nunique())
    require(actual == expected_counts, f"Unexpected cohort counts: {actual}")
    print(f"PASS: {path.name}: train {actual[0]}/{actual[1]}, "
          f"validation {actual[2]}/{actual[3]} cases/patients", flush=True)
    return train, val


def verify_subset(master, restricted):
    expected = master.loc[master[TARGET].le(720)].set_index("LOG_ID")
    observed = restricted.set_index("LOG_ID")
    require(set(expected.index) == set(observed.index), "Duration subset membership mismatch")
    columns = ["MRN", "SPLIT", PROC, "AGE_YEARS", "SEX", TARGET]
    pd.testing.assert_frame_equal(
        expected.loc[observed.index, columns], observed[columns],
        check_dtype=False, check_exact=False, rtol=0, atol=1e-10,
    )


def verify_phase26_p1(experiment, values, train, val, helper):
    means = dict(zip(helper.METRICS, values["P1"].mean(axis=0) * helper.SCALES))
    means["unseen_n"] = int((~val[PROC].isin(train[PROC])).sum())
    for metric, expected in P1_PHASE26[experiment].items():
        np.testing.assert_allclose(
            means[metric], expected, rtol=0,
            atol=0 if metric == "unseen_n" else 0.000500001,
            err_msg=f"{experiment} P1 Phase 26 mismatch: {metric}")
    print(f"PASS: {experiment} P1 agrees with Peter's Phase 26 report", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE_DEFAULT)
    parser.add_argument("--preflight-only", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    require(args.preflight_only or args.output is not None, "Provide --output for formal run")
    require(not (args.preflight_only and args.output), "Preflight does not write results")
    archive = args.archive.resolve()
    output = args.output.resolve() if args.output is not None else None
    if output is not None:
        require(output != ROOT and ROOT not in output.parents, "Output must be outside repository")
        require(output != archive and archive not in output.parents,
                "Output must not modify previous archive")
        require(not output.exists() or (output.is_dir() and not any(output.iterdir())),
                "Output must be new or empty")

    require(sys.version.split()[0] == "3.12.16", "Unexpected Python version")
    for package, version in VERSIONS.items():
        require(importlib.metadata.version(package) == version, f"Version mismatch: {package}")
    print("PASS: Frozen LightGBM and dependency versions", flush=True)
    manifest_hash = verify_inputs()
    archive_hashes, previous = verify_archive(archive)
    script_hash = sha256(Path(__file__).resolve())
    sys.path.insert(0, str(SCRIPTS))
    import run_p2_complete_case as helper
    reference = helper.load_reference_module()
    require(helper.P1_FEATURES == [PROC]
            and helper.P2_FEATURES == [PROC, "AGE_YEARS", "SEX"]
            and helper.N_JOBS == 4 and helper.SEED == 42 and helper.REPLICATES == 10000,
            "Reference feature/statistics contract mismatch")
    p1_config = read_json(archive / "p1_reproduction/model_config.json")
    p2_config = read_json(archive / "p2_master_validation/model_config.json")
    helper.check_configuration(p1_config, p2_config, reference)

    mt, mv = load_development(DATA, (40442, 26654, 8715, 5711))
    dt, dv = load_development(DURATION_DATA, (40114, 26541, 8627, 5687))
    verify_subset(mt, dt)
    verify_subset(mv, dv)
    print("PASS: Duration <=720 membership, predictors, target and inherited split", flush=True)
    if args.preflight_only:
        print("PASS: Phase 28 Duration <=720 preflight")
        print("Research model training performed: False")
        print("Held-out test evaluated: False")
        return

    print("\n=== D1: Master / Master (reproduction only) ===", flush=True)
    d1 = helper.fit_pair(reference, mt, mv, archives={
        "P1": archive / "p1_reproduction/selected_metrics.csv",
        "P2": archive / "p2_master_validation/selected_metrics.csv",
    })
    print("\n=== D2: Master / Duration <=720 ===", flush=True)
    indices = pd.Index(mv["LOG_ID"]).get_indexer(dv["LOG_ID"])
    require((indices >= 0).all(), "D2 alignment failed")
    d2 = {name: values[indices] for name, values in d1.items()}
    verify_phase26_p1("D2", d2, mt, dv, helper)
    gc.collect()

    print("\n=== D3: Duration <=720 / Duration <=720 ===", flush=True)
    d3 = helper.fit_pair(reference, dt, dv)
    verify_phase26_p1("D3", d3, dt, dv, helper)

    g1, g2, g3 = [x["P2"] - x["P1"] for x in (d1, d2, d3)]
    print("Bootstrap: Master population (shared draws)", flush=True)
    master_samples, master_diagnostics = helper.bootstrap_population(
        mv, {"D1": (mv, g1), "D2": (dv, g2)}, population_index=0)
    helper.verify_master_statistics(
        d1, master_samples["D1"], archive / "paired_bootstrap/paired_contrasts.csv")
    print("Bootstrap: Duration <=720 population (shared draws)", flush=True)
    duration_samples, duration_diagnostics = helper.bootstrap_population(
        dv, {"D2": (dv, g2), "D3": (dv, g3)}, population_index=2)

    contrasts = pd.concat([
        helper.contrast_table("C01", "D2: P2 minus P1",
                              g2.mean(axis=0), duration_samples["D2"]),
        helper.contrast_table("C02", "D3: P2 minus P1",
                              g3.mean(axis=0), duration_samples["D3"]),
        helper.contrast_table("C03", "Evaluation-subset effect: D2 gap minus D1 gap",
                              g2.mean(axis=0)-g1.mean(axis=0),
                              master_samples["D2"]-master_samples["D1"]),
        helper.contrast_table("C04", "Training-cohort effect: D3 gap minus D2 gap",
                              g3.mean(axis=0)-g2.mean(axis=0),
                              duration_samples["D3"]-duration_samples["D2"]),
    ], ignore_index=True)
    require(len(contrasts) == 20, "Unexpected contrast count")
    metric_rows = []
    for experiment, values, train, val in (
        ("D1", d1, mt, mv), ("D2", d2, mt, dv), ("D3", d3, dt, dv),
    ):
        for name in ("P1", "P2"):
            metric_rows.append({
                "experiment": experiment, "model": name,
                "train_cases": len(train), "validation_cases": len(val),
                "validation_patients": val["MRN"].nunique(),
                "unseen_n": int((~val[PROC].isin(train[PROC])).sum()),
                **dict(zip(helper.METRICS, values[name].mean(axis=0)*helper.SCALES)),
            })
    metrics = pd.DataFrame(metric_rows)
    diagnostics = pd.DataFrame([
        {"population": "master", **master_diagnostics},
        {"population": "duration_720", **duration_diagnostics},
    ])
    require(verify_inputs() == manifest_hash, "Manifest changed")
    require(verify_archive(archive)[0] == archive_hashes, "Archive changed")
    require(sha256(Path(__file__).resolve()) == script_hash, "Analysis script changed")

    config = {
        "analysis": "Phase 28 LightGBM P2 Duration <=720 sensitivity",
        "status": "exploratory", "split": "validation",
        "p1_features": helper.P1_FEATURES, "p2_features": helper.P2_FEATURES,
        "parameters": reference.PARAMS, "n_jobs": 4, "target_transform": "log1p",
        "quantiles": [0.5, 0.9], "crossing_rule": "P90=max(P50,P90_RAW)",
        "duration_restriction": "observed OR occupancy <=720 min (retrospective)",
        "bootstrap_cluster": "MRN", "bootstrap_replicates": 10000, "seed": 42,
        "population_seed_indices": {"master": 0, "duration_720": 2},
        "weighting": "case_equal", "confidence_level": 0.95,
        "ci_method": "percentile_linear", "multiplicity_adjustment": "none",
        "training_uncertainty_included": False, "test_evaluated": False,
        "case_level_predictions_exported": False,
        "booking_time_availability_independently_verified": False,
        "versions": VERSIONS, "python": sys.version.split()[0],
        "input_sha256": {str(p.relative_to(ROOT)): h for p,h in EXPECTED_HASHES.items()},
        "sensitivity_manifest_sha256": manifest_hash,
        "archived_input_sha256": archive_hashes, "analysis_script_sha256": script_hash,
        "phase26_p1_reference": P1_PHASE26, "duration_720_analysis": True,
    }
    output.mkdir(parents=True, exist_ok=True)
    metrics.to_csv(output / "evaluation_metrics.csv", index=False, mode="x")
    contrasts.to_csv(output / "paired_contrasts.csv", index=False, mode="x")
    diagnostics.to_csv(output / "bootstrap_diagnostics.csv", index=False, mode="x")
    with (output / "analysis_config.json").open("x", encoding="utf-8") as handle:
        json.dump(config, handle, indent=2, allow_nan=False)
    print("\n=== Evaluation Metrics ===")
    print(metrics.to_string(index=False))
    print("\n=== Paired Contrasts ===")
    print(contrasts.to_string(index=False))
    print("\n=== Bootstrap Diagnostics ===")
    print(diagnostics.to_string(index=False))
    print("PASS: Phase 28 Duration <=720 sensitivity completed")
    print("Held-out test evaluated: False")
    print("Results saved to:", output)


if __name__ == "__main__":
    main()
