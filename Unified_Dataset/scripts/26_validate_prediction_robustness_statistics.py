"""Independent synthetic validation of Phase 26.2 paired statistics."""

import importlib
import json
from pathlib import Path
import shutil
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import uuid4

import numpy as np
import pandas as pd


S = importlib.import_module("26_evaluate_prediction_robustness")
V = importlib.import_module("26_validate_prediction_robustness")
R = S.R
ID, PATIENT, TARGET = R.ID, R.PATIENT, R.TARGET


def fixture(directory):
    cohorts = V.fixtures()
    # Give every Master patient at least one case in each subset for successful replay.
    for rows in cohorts.values():
        rows.append(V.row("10", "va2", "validation", "A", 45))
    frozen = V.read_fixture(directory, cohorts)
    R.validate_subsets(frozen)
    frames = {name: {split: item.frame(split) for split in ("train", "validation")}
              for name, item in frozen.items()}
    master = frames["master"]["validation"]
    archive = R.VerifiedArchive(pd.DataFrame({ID: master[ID], "P50": 41., "P90": 75.}))
    scores, support, details = [], [], []
    for key, (family, model, train, val) in S.units_plan().items():
        cases = frames[val]["validation"]
        training = frames[train]["train"]
        known = training[R.PROC].value_counts()
        if model == "P0":
            pred = R.p0_predictions(training, cases)
            evidence = "case_level_raw"
        elif train == "master":
            pred = archive.for_panel(cases)
            evidence = R.INFERRED_ZERO
        else:
            base = 48. if train == "complete_case" else 32.
            p50 = base + cases[ID].astype(int).to_numpy()
            raw = p50 + np.where(cases[ID].astype(int) % 2 == 0, 23., -4.)
            pred = pd.DataFrame({ID: cases[ID], "P50": p50, "P90": np.maximum(p50, raw),
                                 "P90_RAW": raw, "CROSSING": raw < p50})
            evidence = "case_level_raw"
        metrics, private = R.evaluate(cases, pred, known, model, crossing_source=evidence)
        scores.append(dict(unit_id=key, family=family, model=model, train_panel=train,
                           validation_panel=val, prediction_source=S.SOURCES[model, train == "master"],
                           train_cases=len(training), train_patients=training[PATIENT].nunique(),
                           validation_patients=cases[PATIENT].nunique(), **metrics))
        support.append(dict(unit_id=key, train_procedures=len(known), train_procedures_with_one_case=int(known.eq(1).sum()),
                            **{f: metrics[f] for f in ("unseen_n", "unseen_rate", "unseen_procedure_count",
                                                       "fallback_n", "fallback_rate", "fallback_usage")}))
        details.append(private.assign(unit_id=key))
    directory = directory / "phase26_1"
    stats = dict(
        frozen_data={}, inputs={}, archived_p1_config={}, prediction_protocol={},
    )
    R.write_results(directory, directory / "private", frames, scores, support,
                    pd.concat(details, ignore_index=True), stats)
    summaries = S.csv_table(directory / "evaluation_metrics.csv")
    private = S.csv_table(directory / "private/predictions_PRIVATE.csv", private=True)
    return directory, frames, archive, summaries, private


def independent_draws(patients, population, replicates):
    sequence = np.random.SeedSequence(42, spawn_key=(R.PANELS.index(population),))
    generator = np.random.Generator(np.random.PCG64(sequence))
    return generator.integers(len(patients), size=(replicates, len(patients)))


def direct_score(unit, sampled_patients):
    # Expand by patient, then calculate each loss per individual synthetic case.
    rows = []
    for patient in sampled_patients:
        for i in np.flatnonzero(unit.cases[PATIENT].to_numpy() == patient):
            truth = float(unit.cases.iloc[i][TARGET])
            median = float(unit.predictions.iloc[i].P50)
            upper = float(unit.predictions.iloc[i].P90)
            error = truth - upper
            pinball = .9 * error if error > 0 else -.1 * error
            rows.append((abs(truth - median), pinball, truth > upper, truth <= upper, upper - median))
    return np.asarray(rows).mean(axis=0)


class StatisticsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.directory = Path(temporary.name)
        cls.input, cls.frames, cls.archive, cls.summaries, cls.private = fixture(cls.directory)
        cls.panels = {name: frame["validation"] for name, frame in cls.frames.items()}
        cls.units, _ = S.validate_units(cls.frames, cls.archive, cls.summaries, cls.private)
        cls.table, cls.diagnostics, cls.integrity = S.calculate(cls.units, cls.panels)

    def test_15_contrasts_and_75_intervals(self):
        specs = S.contrast_plan()
        self.assertEqual(len({s["contrast_id"] for s in specs}), 15)
        kinds = self.table.groupby("contrast_type").contrast_id.nunique().to_dict()
        self.assertEqual(kinds, dict(model=5, evaluation_subset=6, training_cohort=4))
        self.assertEqual(len(self.table), 75)
        self.assertTrue(self.table.groupby("contrast_id").metric.nunique().eq(5).all())
        self.assertTrue(self.table.bootstrap_replicates.eq(10_000).all())
        self.assertTrue(self.table.ci_lower.le(self.table.ci_upper).all())

    def test_manifest_checksums_and_unexpected_files(self):
        path = self.input / "manifest.json"
        digest = S.sha_file(path)
        manifest, checked = S.read_manifest(self.input, digest)
        self.assertEqual(digest, checked)
        S.verify_provenance(manifest, manifest, S.ROOT)
        self.assertEqual(S.check_companions(self.input, self.frames, self.units), 0.)
        with self.assertRaisesRegex(ValueError, "manifest checksum"):
            S.read_manifest(self.input, "0"*64)
        with tempfile.TemporaryDirectory() as other:
            folder = Path(other) / "copy"
            shutil.copytree(self.input, folder)
            with (folder / "evaluation_metrics.csv").open("a") as handle:
                handle.write("\n")
            with self.assertRaisesRegex(ValueError, "output checksum"):
                S.read_manifest(folder)

    def test_full_input_loader_reconciles_provenance_and_scores(self):
        root = self.directory / "synthetic_repository"
        path = root / "outputs/predictions/robustness" / "run"
        path.parent.mkdir(parents=True)
        shutil.copytree(self.input, path)
        (root / "scripts").mkdir()
        for name in S.CODE:
            shutil.copyfile(S.ROOT / "scripts" / name, root / "scripts" / name)
        manifest, digest = S.read_manifest(path)
        checked = {k: manifest[k] for k in ("frozen_data", "inputs", "archived_p1_config", "prediction_protocol")}
        with patch.object(R, "git", return_value=SimpleNamespace(returncode=0)), \
             patch.object(R, "preflight", return_value=(self.frames, self.archive, None, checked)):
            units, panels, error, sources = S.load_input(path, root, digest)
            self.assertEqual(set(units), set(self.units))
            self.assertEqual(set(panels), set(R.PANELS))
            self.assertLess(error, 1e-12)
            self.assertTrue(sources["externally_pinned_manifest"])
            checked["prediction_protocol"] = {"different": True}
            with self.assertRaisesRegex(ValueError, "source mismatch"):
                S.load_input(path, root, digest)

    def test_complete_keys_flags_and_metrics_are_enforced(self):
        missing = self.private.iloc[1:].copy()
        duplicate = pd.concat([self.private, self.private.iloc[:1]], ignore_index=True)
        bad_key = self.private.copy()
        bad_key.iloc[0, bad_key.columns.get_loc(ID)] = ""
        for private in (missing, duplicate, bad_key):
            with self.assertRaisesRegex(ValueError, "case set|prediction key"):
                S.validate_units(self.frames, self.archive, self.summaries, private)
        with self.assertRaisesRegex(ValueError, "repeated evaluation units"):
            S.validate_units(self.frames, self.archive, self.summaries.iloc[1:], self.private)
        with self.assertRaisesRegex(ValueError, "metric mismatch"):
            S.validate_units(self.frames, self.archive,
                             self.summaries.assign(p90_coverage=.99), self.private)
        for col, value, mask, error in (
            ("P90_RAW", 75., self.private.unit_id.str.startswith("P1__master"), "archived P1 raw"),
            ("P90", 76., self.private.unit_id.str.startswith("P1__master"), "verified archive"),
            ("P50", float("inf"), self.private.unit_id.str.startswith("P0__"), "Invalid official"),
        ):
            altered = self.private.copy()
            altered.loc[mask, col] = value
            with self.assertRaisesRegex(ValueError, error):
                S.validate_units(self.frames, self.archive, self.summaries, altered)

    def test_patient_and_outcome_conflicts_are_rejected(self):
        for column, value, expected in ((PATIENT, "wrong", "patient key"), (TARGET, 900., "outcome")):
            panels = dict(self.panels)
            panels["complete_case"] = panels["complete_case"].assign(**{column: value})
            with self.assertRaisesRegex(ValueError, expected):
                S.validate_panel_set(panels)

    def test_patient_multiplicity_and_case_weighting(self):
        unit = self.units[R.unit_id("P1", "master", "master")]
        patients = pd.Index(sorted(unit.cases[PATIENT].unique()))
        totals = S.patient_totals(unit, patients)
        np.testing.assert_array_equal(totals[:, 0], [2, 2, 2])
        subset = self.units[R.unit_id("P1", "master", "complete_case")]
        totals = S.patient_totals(subset, patients)
        np.testing.assert_array_equal(totals[:, 0], [2, 1, 2])
        weight = np.array([0, 2, 1])
        actual = weight @ totals
        point = actual[1:] / actual[0]
        np.testing.assert_allclose(point, direct_score(subset, ["va2", "va2", "va3"]), atol=1e-12)
        unweighted = np.average(totals[1:, 1] / totals[1:, 0], weights=weight[1:])
        self.assertNotAlmostEqual(unweighted, point[0])

    def test_shared_draws_and_direction_for_all_intervals_against_direct_cases(self):
        replicates = 37
        vectorized, _, _ = S.calculate(self.units, self.panels, replicates=replicates)
        errors = []
        for population in R.PANELS:
            patients = np.array(sorted(self.panels[population][PATIENT].unique()))
            sampled = patients[independent_draws(patients, population, replicates)]
            plans = [s for s in S.contrast_plan() if s["population"] == population]
            needed = {name for s in plans for name in (*s["a"], *s["b"])}
            direct = {name: np.vstack([direct_score(self.units[name], draw) for draw in sampled])
                      for name in needed}
            for spec in plans:
                # Explicit sign expansion gives both signed terms of the paired interaction.
                expected = direct[spec["a"][0]] - direct[spec["b"][0]]
                if len(spec["a"]) == 2:
                    expected = expected - direct[spec["a"][1]] + direct[spec["b"][1]]
                expected_ci = np.quantile(expected, [.025, .975], axis=0).T
                compared = vectorized.loc[vectorized.contrast_id.eq(spec["contrast_id"])].set_index("metric")
                actual_ci = compared.loc[list(S.METRICS), ["ci_lower", "ci_upper"]].to_numpy()
                expected_ci *= np.array([factor for _, _, factor in S.METRICS.values()])[:, None]
                errors.append(float(np.max(np.abs(expected_ci - actual_ci))))
        self.assertLess(max(errors), 1e-10)
        print(f"Independent expansion of all 75 synthetic intervals: max error {max(errors):.3e}")

    def test_interaction_components_rates_and_complement(self):
        interaction = self.table.loc[self.table.contrast_subtype.eq("model_difference_interaction")]
        self.assertEqual(len(interaction), 10)
        scale = np.where(interaction.unit.eq("percentage_points"), 100., 1.)
        np.testing.assert_allclose(interaction.estimate_a, scale * (interaction.a_p1_estimate - interaction.a_p0_estimate))
        np.testing.assert_allclose(interaction.estimate_b, scale * (interaction.b_p1_estimate - interaction.b_p0_estimate))
        for spec in S.contrast_plan():
            rows = self.table.loc[self.table.contrast_id.eq(spec["contrast_id"])].set_index("metric")
            exceed, coverage = rows.loc["p90_exceedance"], rows.loc["p90_coverage"]
            self.assertEqual(exceed.unit, "percentage_points")
            interaction_row = spec["contrast_subtype"] == "model_difference_interaction"
            self.assertEqual(exceed.estimate_unit, "percentage_points" if interaction_row else "proportion")
            self.assertAlmostEqual(exceed.difference,
                                   (1 if interaction_row else 100)*(exceed.estimate_a - exceed.estimate_b))
            self.assertAlmostEqual(coverage.difference, -exceed.difference)
            self.assertAlmostEqual(coverage.ci_lower, -exceed.ci_upper)
            self.assertAlmostEqual(coverage.ci_upper, -exceed.ci_lower)
            self.assertEqual(rows.loc["p90_pinball", "unit"], "minutes")

    def test_fixed_panel_and_masked_population_are_distinct(self):
        train = self.table.loc[self.table.contrast_type.eq("training_cohort")]
        for row in train.itertuples():
            self.assertEqual(row.validation_panel_a, row.validation_panel_b)
            self.assertEqual(row.validation_panel_a, row.bootstrap_population)
            self.assertEqual(row.n_cases_a, row.n_shared_cases)
        evaluations = self.table.loc[self.table.contrast_type.eq("evaluation_subset")]
        self.assertTrue(evaluations.bootstrap_population.eq("master").all())
        self.assertTrue(evaluations.validation_panel_b.eq("master").all())
        self.assertTrue(evaluations.n_shared_cases.eq(evaluations.n_cases_a).all())
        self.assertTrue(any(row["uses_master_subset_mask"] for row in self.diagnostics))
        self.assertTrue(any(not row["uses_master_subset_mask"] and row["bootstrap_population"] == "complete_case"
                            for row in self.diagnostics))

    def test_input_order_and_seed_reproducibility(self):
        frames = {name: {split: frame.sample(frac=1, random_state=12)
                         for split, frame in parts.items()} for name, parts in self.frames.items()}
        units, _ = S.validate_units(frames, self.archive, self.summaries.iloc[::-1],
                                    self.private.sample(frac=1, random_state=99))
        panels = {name: frame["validation"] for name, frame in frames.items()}
        result, diagnostics, integrity = S.calculate(units, panels)
        pd.testing.assert_frame_equal(self.table, result, check_exact=True)
        self.assertEqual(self.diagnostics, diagnostics)
        self.assertEqual(self.integrity, integrity)
        for population in R.PANELS:
            draws = independent_draws(range(11), population, 259)
            expected = np.vstack([np.bincount(draw, minlength=11) for draw in draws])
            batched = np.vstack([weights for _, weights in S.weight_batches(11, population, 259)])
            np.testing.assert_array_equal(batched, expected)

    def test_empty_population_and_invalid_bootstrap(self):
        unit = self.units[R.unit_id("P0", "master", "complete_case")]
        cases, predictions = unit.cases.iloc[:1], unit.predictions.iloc[:1]
        small = S.Unit(unit.model, unit.train, unit.panel, cases, predictions, {})
        with self.assertRaisesRegex(ValueError, "Empty bootstrap"):
            S.sample_population({"small": small}, {"master": self.panels["master"].iloc[:0]}, "master", 37)
        with self.assertRaises(S.InvalidBootstrap) as caught:
            S.sample_population({"small": small}, self.panels, "master", 37)
        row = caught.exception.diagnostics[0]
        self.assertGreater(row["invalid_replicates"], 0)
        self.assertEqual(row["invalid_replicates"], row["empty_panel_replicates"])
        self.assertEqual(row["valid_replicates"] + row["invalid_replicates"], 37)
        path = self.directory / "failed_bootstrap"
        S.write_output(path, None, caught.exception.diagnostics, dict(status="failed"), {})
        self.assertFalse((path / "paired_contrasts.csv").exists())
        self.assertTrue((path / "bootstrap_diagnostics.csv").is_file())

    def test_summary_outputs_redact_keys_and_refuse_overwrite(self):
        path = self.directory / "statistics"
        S.write_output(path, self.table, self.diagnostics, self.integrity, {})
        self.assertEqual({p.name for p in path.iterdir()}, {
            "paired_contrasts.csv", "bootstrap_diagnostics.csv", "statistics_integrity.json", "manifest.json",
        })
        manifest = json.loads((path / "manifest.json").read_bytes())
        for name, digest in manifest["outputs"].items():
            self.assertEqual(S.sha_file(path / name), digest)
        for file in path.iterdir():
            payload = file.read_text()
            for prohibited in (ID, PATIENT, "va1", "NO_TEST_ACCESS"):
                self.assertNotIn(prohibited, payload)
        with self.assertRaises(FileExistsError):
            S.write_output(path, self.table, self.diagnostics, self.integrity, {})
        base = S.ROOT / "outputs/predictions/robustness_statistics"
        probe = base / f"probe-{uuid4().hex}"
        self.assertEqual(S.destination(S.ROOT, probe), probe)
        self.assertFalse(probe.exists())

    def test_legacy_lightgbm_name_warning_schema_probe(self):
        small = self.frames["complete_case"]["train"]
        train = pd.concat([small] * 40, ignore_index=True)
        train[ID] = [f"synthetic_{i}" for i in range(len(train))]
        long_cases = train[R.PROC].eq("D")
        train.loc[long_cases, TARGET] = np.linspace(650., 850., long_cases.sum())
        valid = self.frames["complete_case"]["validation"]
        fitted = R.fit_subset_p1("complete_case", train)
        for pipeline in fitted.values():
            preprocessing = pipeline.named_steps["preprocess"]
            model = pipeline.named_steps["model"]
            train_array = preprocessing.transform(train[[R.PROC]])
            valid_array = preprocessing.transform(valid[[R.PROC]])
            names = preprocessing.get_feature_names_out()
            self.assertEqual(train_array.shape[1], valid_array.shape[1])
            self.assertEqual(len(names), model.n_features_in_)
            self.assertEqual(model.feature_name_, [f"Column_{i}" for i in range(len(names))])
            dense = valid_array.toarray() if hasattr(valid_array, "toarray") else valid_array
            train_dense = train_array.toarray() if hasattr(train_array, "toarray") else train_array
            procedures = sorted(train[R.PROC].unique())
            for actual, frame in ((train_dense, train), (dense, valid)):
                expected = np.asarray([[case_proc == proc for proc in procedures]
                                       for case_proc in frame[R.PROC]], dtype=float)
                np.testing.assert_array_equal(actual, expected)
            self.assertEqual([name.rsplit("_", 1)[-1] for name in names], sorted(train[R.PROC].unique()))
            # Compare the existing application path with named input and booster name checks.
            legacy = pipeline.predict(valid[[R.PROC]])
            named = pd.DataFrame(dense, columns=model.feature_name_)
            checked = model.booster_.predict(named, validate_features=True)
            np.testing.assert_allclose(legacy, checked, atol=0., rtol=0.)
            self.assertGreater(np.ptp(checked), 0.)


if __name__ == "__main__":
    unittest.main(verbosity=2)
