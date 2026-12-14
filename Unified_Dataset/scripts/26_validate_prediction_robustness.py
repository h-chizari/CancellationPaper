"""Synthetic checks, with optional read-only historical regression on frozen inputs."""

import argparse
import csv
import importlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

import numpy as np
import pandas as pd


R = importlib.import_module("26_prediction_robustness")
ID, MRN, SPLIT, PROC, TARGET = R.ID, R.PATIENT, R.SPLIT, R.PROC, R.TARGET
FIELDS = [ID, MRN, SPLIT, PROC, TARGET, *R.BODY, *R.FLAGS]


def row(case, patient, partition, procedure, duration, complete=True):
    # Test rows can be structurally valid with an unusable outcome.
    limit = duration != "sealed" and duration <= 720
    return dict(zip(FIELDS, (case, patient, partition, procedure, duration,
                            "165" if complete else "", "76", "27.9",
                            int(complete), int(limit)), strict=True))


def fixtures():
    master = [
        row("01", "tr1", "train", "A", 30),
        row("02", "tr1", "train", "A", 50),
        row("03", "tr2", "train", "B", 90, False),
        row("04", "tr3", "train", "D", 800),
        row("05", "va1", "validation", "A", 50),
        row("06", "va1", "validation", "C", 60),
        row("07", "va2", "validation", "B", 100, False),
        row("08", "va3", "validation", "D", 810),
        row("09", "va3", "validation", "A", 720),
        row("NO_TEST_ACCESS", "sealed_person", "test", "sealed", "sealed"),
    ]
    return {
        "master": master,
        "complete_case": [r for r in master if r[R.FLAGS[0]]],
        "duration_720": [r for r in master if r[R.FLAGS[1]] or r[SPLIT] == "test"],
    }


def write_panel(path, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def read_fixture(directory, cohorts=None):
    panels = {}
    for panel, rows in (fixtures() if cohorts is None else cohorts).items():
        path = directory / f"{panel}.csv"
        write_panel(path, rows)
        panels[panel] = R.read_panel(path)
    return panels


def fake_models():
    return {.5: Mock(predict=lambda x: np.full(len(x), np.log1p(50.))),
            .9: Mock(predict=lambda x: np.full(len(x), np.log1p(40.)))}


class RobustnessTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.panels = read_fixture(self.directory)
        self.train = self.panels["master"].frame("train")
        self.cases = self.panels["master"].frame("validation")

    def test_frozen_membership_and_retained_values(self):
        R.validate_subsets(self.panels)
        with self.subTest("incorrect inclusion"):
            changed = fixtures()
            changed["duration_720"].remove(changed["master"][8])
            with self.assertRaisesRegex(ValueError, "selection rule"):
                R.validate_subsets(read_fixture(self.directory, changed))
        with self.subTest("case field altered"):
            changed = fixtures()
            changed["complete_case"][0] = dict(changed["complete_case"][0], **{PROC: "altered"})
            with self.assertRaisesRegex(ValueError, "fields differ"):
                R.validate_subsets(read_fixture(self.directory, changed))
        with self.subTest("case patient altered"):
            changed = fixtures()
            changed["complete_case"][0] = dict(changed["complete_case"][0], **{MRN: "altered"})
            with self.assertRaisesRegex(ValueError, "patient/split"):
                R.validate_subsets(read_fixture(self.directory, changed))

    def test_missing_duplicate_and_conflicting_frozen_keys(self):
        master = fixtures()["master"]
        path = self.directory / "invalid.csv"
        for changed, message in (
            (master + [master[0]], "Duplicate"),
            ([dict(master[0], **{ID: ""}), *master[1:]], "Missing"),
            ([dict(master[0], **{SPLIT: "validation"}), *master[1:]], "Patient split"),
        ):
            write_panel(path, changed)
            with self.assertRaisesRegex(ValueError, message):
                R.read_panel(path)

    def test_frozen_hash_accepts_only_proven_line_endings(self):
        path = self.directory / "sample.csv"
        lf = b"a,b\n1,2\n"
        git_eol = subprocess.CompletedProcess([], 0, "i/lf    w/crlf  attr/   \tsample.csv\n")
        with patch.object(R, "git", return_value=git_eol):
            path.write_bytes(lf.replace(b"\n", b"\r\n"))
            record = R.frozen_hash(self.directory, path, R.sha(lf))
            self.assertEqual(record["verification"], "verified_crlf_to_lf")
            self.assertNotEqual(record["raw_sha256"], record["lf_sha256"])
            path.write_bytes(b"a,b\r\n1,2\n")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                R.frozen_hash(self.directory, path, R.sha(lf))
            path.write_bytes(b"x,b\r\n1,2\r\n")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                R.frozen_hash(self.directory, path, R.sha(lf))
        git_eol.stdout = "i/lf w/lf attr/\tsample.csv"
        with patch.object(R, "git", return_value=git_eol):
            path.write_bytes(lf.replace(b"\n", b"\r\n"))
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                R.frozen_hash(self.directory, path, R.sha(lf))
            path.write_bytes(lf)
            self.assertEqual(R.frozen_hash(self.directory, path, R.sha(lf))["verification"], "exact_bytes")

    def test_p0_fallback_uses_train_only_and_locked_threshold(self):
        pred = R.p0_predictions(self.train, self.cases)
        unknown = pred.loc[pred[PROC].eq("C")].iloc[0]
        self.assertTrue(unknown.FALLBACK)
        self.assertEqual(unknown.TRAIN_N, 0)
        self.assertEqual(unknown.P50, 70.)
        self.assertAlmostEqual(unknown.P90, 587.)
        self.assertFalse(pred.loc[pred[PROC].eq("B"), "FALLBACK"].item())
        self.assertEqual(pred.loc[pred[PROC].eq("B"), "P90"].item(), 90.)

    def test_p1_unknown_is_encoded_all_zero(self):
        encoder = R.P1.build_preprocessor([PROC])
        encoder.fit(self.train[[PROC]])
        encoded = encoder.transform(pd.DataFrame({PROC: ["C", "A"]}))
        matrix = encoded.toarray() if hasattr(encoded, "toarray") else encoded
        np.testing.assert_array_equal(matrix.sum(axis=1), [0., 1.])

    def test_synthetic_lightgbm_fit_uses_locked_configuration(self):
        train = self.panels["complete_case"].frame("train")
        models = R.fit_subset_p1("complete_case", train)
        self.assertEqual(set(models), {.5, .9})
        for quantile, pipeline in models.items():
            parameters = pipeline.named_steps["model"].get_params()
            self.assertEqual({key: parameters[key] for key in R.PARAMS}, R.PARAMS)
            self.assertEqual((parameters["alpha"], parameters["n_jobs"]), (quantile, R.JOBS))
        pred = R.P1.predict(models, self.cases, [PROC])
        metrics, _ = R.evaluate(self.cases, pred, train[PROC].value_counts(), "P1")
        self.assertEqual(metrics["n"], len(self.cases))
        self.assertEqual(metrics["adjusted_crossing_n"], 0)

    def test_p1_raw_crossing_and_no_explicit_fallback(self):
        pred = R.P1.predict(fake_models(), self.cases, [PROC])
        metrics, private = R.evaluate(self.cases, pred, self.train[PROC].value_counts(), "P1")
        self.assertEqual(metrics["raw_crossing_rate"], 1.)
        self.assertEqual(metrics["adjusted_crossing_rate"], 0.)
        self.assertEqual(metrics["unseen_n"], 1)
        self.assertIsNone(metrics["fallback_n"])
        self.assertTrue(private.FALLBACK.eq("not_applicable").all())
        np.testing.assert_allclose(private.P90_RAW, 40.)
        np.testing.assert_allclose(private.P90, 50.)
        with self.assertRaisesRegex(ValueError, "correction mismatch"):
            R.evaluate(self.cases, pred.assign(CROSSING=False), self.train[PROC].value_counts(), "P1")

    def test_official_scoring_and_coverage_tie(self):
        cases = self.cases.iloc[:3].reset_index(drop=True)
        pred = pd.DataFrame({ID: cases[ID], "P50": [40., 45., 80.], "P90": [50., 80., 90.],
                             "P90_RAW": [50., 80., 90.], "CROSSING": False})
        metrics, _ = R.evaluate(cases, pred.iloc[::-1], self.train[PROC].value_counts(), "P1")
        for field, expected in dict(p50_mae=15., p90_pinball=11/3, p90_exceedance=1/3,
                                    p90_coverage=2/3, mean_width_minutes=55/3,
                                    median_width_minutes=10., calibration_gap_pp=100*(1/3-.1)).items():
            self.assertAlmostEqual(metrics[field], expected, msg=field)

    def test_archive_zero_requires_matching_metrics_and_missing_raw_values(self):
        pred = pd.DataFrame({ID: self.cases[ID], "P50": 45., "P90": 70.})
        scores = dict(n=5, p50_mae=1., p90_pinball=2., p90_exceedance=.2, p90_coverage=.8, unseen_n=1)
        evidence = dict(**scores, model="P1", crossing_n=0, crossing_rate=0.,
                        raw_p90_pinball=2., raw_p90_exceedance=.2)
        R.archive_zero_check(evidence, scores)
        for change in (dict(n=4), dict(crossing_n=1), dict(raw_p90_pinball=1.), dict(model="P0")):
            with self.assertRaises(ValueError):
                R.archive_zero_check({**evidence, **change}, scores)
        archive = R.VerifiedArchive(pred)
        cases = self.cases.iloc[:2]
        metrics, private = R.evaluate(cases, archive.for_panel(cases), self.train[PROC].value_counts(),
                                      "P1", crossing_source=R.INFERRED_ZERO)
        self.assertEqual(metrics["raw_crossing_rate"], 0.)
        self.assertEqual(metrics["raw_crossing_source"], R.INFERRED_ZERO)
        self.assertTrue(private.P90_RAW.isna().all())
        with self.assertRaisesRegex(ValueError, "Unverified"):
            archive.for_panel(cases.assign(**{ID: ["other", "missing"]}))
        with self.assertRaisesRegex(ValueError, "cannot be replaced"):
            R.evaluate(cases, archive.for_panel(cases).assign(P90_RAW=70.), self.train[PROC].value_counts(),
                       "P1", crossing_source=R.INFERRED_ZERO)

    def test_alignment_rejects_bad_keys_and_patient_conflicts(self):
        pred = pd.DataFrame({ID: self.cases[ID], MRN: self.cases[MRN], "P50": 10., "P90": 20.})
        for malformed, message in (
            (pd.concat([pred, pred.iloc[:1]]), "duplicate"),
            (pred.assign(**{ID: [None, *pred[ID].iloc[1:]]}), "Missing"),
            (pred.iloc[1:], "case set"),
            (pred.assign(**{MRN: "incorrect"}), "patient key"),
        ):
            with self.assertRaisesRegex(ValueError, message):
                R.align(self.cases, malformed)
        self.assertEqual(R.validate_panel_identity(self.cases, self.cases[::-1])[ID].tolist(),
                         self.cases[ID].tolist())
        with self.assertRaisesRegex(ValueError, "outcome conflict"):
            R.validate_panel_identity(self.cases, self.cases.assign(**{TARGET: 100}))

    def test_final_test_and_master_p1_fitting_are_blocked(self):
        self.assertIn("NO_TEST_ACCESS", self.panels["master"].keys)
        self.assertNotIn("NO_TEST_ACCESS", self.panels["master"].rows)
        with self.assertRaisesRegex(ValueError, "Only train and validation"):
            self.panels["master"].frame("test")
        with self.assertRaisesRegex(ValueError, "Unexpected input partition"):
            R.p0_predictions(self.train.assign(**{SPLIT: "test"}), self.cases)
        with self.assertRaisesRegex(ValueError, "Unexpected input partition"):
            R.p0_predictions(self.train, self.cases.assign(**{SPLIT: "test"}))
        with self.assertRaisesRegex(ValueError, "Master P1"):
            R.fit_subset_p1("master", self.train)
        with self.assertRaisesRegex(ValueError, "Unexpected input partition"):
            R.fit_subset_p1("complete_case", self.train.assign(**{SPLIT: "test"}))

    def test_ten_units_no_threshold_grid_or_hyperparameter_search(self):
        frames = {panel: {split: data.frame(split) for split in ("train", "validation")}
                  for panel, data in self.panels.items()}
        legacy = R.P0.metrics(self.cases, R.p0_predictions(self.train, self.cases))
        archive = R.VerifiedArchive(pd.DataFrame({ID: self.cases[ID], "P50": 40., "P90": 80.}))
        with patch.object(R.P0, "main", side_effect=AssertionError("legacy threshold search")), \
             patch.object(R.P1, "main", side_effect=AssertionError("legacy CLI")), \
             patch.object(R.P1, "fit_models", return_value=fake_models()) as p1_fit, \
             patch.object(R.P0, "predict", wraps=R.P0.predict) as p0_predict:
            scores, support, details = R.run_units(frames, archive, legacy)
        self.assertEqual(p1_fit.call_count, 2)
        for call, panel in zip(p1_fit.call_args_list, R.PANELS[1:], strict=True):
            train, features, jobs = call.args
            self.assertEqual(train[ID].tolist(), frames[panel]["train"][ID].tolist())
            self.assertEqual((features, jobs), ([PROC], 4))
        self.assertEqual([call.args[-1] for call in p0_predict.call_args_list], [1, 1, 1])
        self.assertEqual(len(scores), 10)
        self.assertEqual(len({r["unit_id"] for r in scores}), 10)
        for score in scores:
            records = details.loc[details.unit_id.eq(score["unit_id"])]
            self.assertEqual(records[ID].tolist(), frames[score["validation_panel"]]["validation"][ID].tolist())
        self.assertNotIn("NO_TEST_ACCESS", set(details[ID]))
        self.assertEqual(len(R.contrasts_plan()), 15)
        self.assertTrue(all(r["cluster_sampling_panel"] == "master" for r in R.contrasts_plan()
                            if r["effect"].startswith("evaluation_subset")))
        self.check_output_writing(frames, scores, support, details)

    def check_output_writing(self, frames, scores, support, details):
        output = self.directory / "run"
        private = output / "private"
        R.write_results(output, private, frames, scores, support, details, {})
        manifest = json.loads((output / "manifest.json").read_text())
        self.assertEqual(manifest["units"], 10)
        self.assertEqual(len(manifest["outputs"]), 5)
        for name, digest in manifest["outputs"].items():
            payload = (output / name).read_bytes()
            self.assertEqual(R.sha(payload), digest)
            if not name.startswith("private/"):
                self.assertNotIn(ID.encode(), payload)
                self.assertNotIn(MRN.encode(), payload)
                self.assertNotIn(b"va1", payload)
        private_frame = pd.read_csv(private / "predictions_PRIVATE.csv")
        self.assertEqual(set(private_frame.columns), {"unit_id", *R.PRIVATE_COLUMNS})
        self.assertNotIn(MRN, private_frame)
        self.assertNotIn(TARGET, private_frame)
        self.assertNotIn(PROC, private_frame)
        if R.os.name == "posix":
            self.assertEqual(private.stat().st_mode & 0o777, 0o700)
        with self.assertRaises(FileExistsError):
            R.write_results(output, private, frames, scores, support, details, {})

    def test_git_ignored_private_destinations_and_output_scope(self):
        base = R.ROOT / "outputs/predictions/robustness"
        run = base / f"development-probe-{uuid4().hex}"
        actual, private = R.output_paths(R.ROOT, run)
        self.assertEqual(actual, run)
        self.assertEqual(private, run / "private")
        self.assertFalse(run.exists())
        with self.assertRaisesRegex(ValueError, "direct child"):
            R.output_paths(R.ROOT, R.ROOT / "reports/invalid")
        with patch.object(R, "git", return_value=subprocess.CompletedProcess([], 1)):
            with self.assertRaisesRegex(ValueError, "not Git-ignored"):
                R.output_paths(R.ROOT, run)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-frozen", action="store_true",
                        help="Also verify actual frozen inputs and reconstruct only historical Master P0")
    args = parser.parse_args()
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(RobustnessTests)
    )
    if not result.wasSuccessful():
        raise SystemExit(1)
    if args.verify_frozen:
        frames, _, historical, _ = R.preflight(R.ROOT)
        R.check_master_p0(frames["master"]["train"], frames["master"]["validation"], historical)
        print("Frozen data and archived P1 verified; Master P0 historical validation regression passed.")


if __name__ == "__main__":
    main()
