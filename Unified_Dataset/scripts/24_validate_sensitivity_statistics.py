"""Synthetic tests for Phase 24 statistics and Phase 22 grid compatibility."""
import importlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from dataclasses import asdict

import numpy as np
import pandas as pd
from pandas.testing import assert_frame_equal

stats = importlib.import_module('24_evaluate_sensitivity')
ev = stats.evaluation


def experiments():
    rows = []
    for cohort, label in stats.COHORT_LABELS.items():
        for scenario in stats.SCENARIOS:
            for index, variation in enumerate((-2, 0, 2)):
                offset = 10 * (label == 'independent') + 4 * (scenario == 'overloaded')
                for config in stats.CONFIGS:
                    delta = variation + offset + 3 * (config == 'turnover_0')
                    failed_pair = (label, scenario, index, config) == ('independent', 'ordinary', 2, 'baseline')
                    for policy in ev.POLICIES:
                        failed = failed_pair and policy == 'fixed'
                        metrics = {metric: np.nan if failed else 100 + delta * factor * (policy == 'fixed')
                                   for factor, metric in enumerate(ev.METRICS, 1)}
                        rows.append(dict(cohort=cohort, scenario=scenario, list_id=f'{scenario}_{index}',
                                         configuration=config, policy=policy, pair_complete=not failed_pair,
                                         run_status='failed' if failed else 'success', split='validation', model='P1',
                                         risk_lambda=.4, **metrics, **{budget: 120 for budget in ev.BUDGET}))
    return pd.DataFrame(rows)


class SensitivityStatistics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = experiments()
        cls.tables = stats.evaluate(cls.rows)

    def row(self, name, **conditions):
        frame = self.tables[name + '.csv']
        for field, value in conditions.items():
            frame = frame.loc[frame[field].eq(value)]
        self.assertEqual(len(frame), 1)
        return frame.iloc[0]

    def test_policy_difference_and_win_rates(self):
        row = self.row('paired_statistics', cohort='reference', scenario='ordinary',
                       configuration='baseline', metric='total_actual_overtime')
        self.assertEqual((row.mean_difference, row.median_difference, row.n_pairs), (0, 0, 3))
        self.assertEqual((row.specific_wins, row.fixed_wins, row.ties), (1, 1, 1))
        self.assertEqual((row.specific_win_rate, row.fixed_win_rate, row.tie_rate), (1/3, 1/3, 1/3))
        self.assertEqual((row.ci95_low, row.ci95_high), (-2, 2))

    def test_sensitivity_pairs_lists_before_resampling(self):
        row = self.row('sensitivity_effects', cohort='reference', scenario='ordinary',
                       configuration='turnover_0', metric='actual_makespan')
        self.assertEqual((row.mean_difference, row.ci95_low, row.ci95_high), (12, 12, 12))
        row = self.row('sensitivity_effects', cohort='independent', scenario='ordinary',
                       configuration='turnover_0', metric='total_actual_overtime')
        self.assertEqual((row.n_pairs, row.n_excluded_lists, row.mean_difference), (2, 1, 3))
        detail = self.row('paired_list_differences', cohort='P1_independent', scenario='ordinary',
                          list_id='ordinary_2', configuration='turnover_0')
        self.assertTrue(detail.pair_complete)
        self.assertFalse(detail.in_sensitivity_panel)
        self.assertTrue(np.isnan(detail.sensitivity_effect_total_actual_overtime))

    def test_workload_difference_and_cohort_weights(self):
        row = self.row('workload_interaction', cohort='equal_cohort_average', configuration='baseline',
                       metric='total_actual_overtime')
        self.assertEqual((row.ordinary_mean_difference, row.overloaded_mean_difference, row.mean_difference),
                         (4.5, 9, 4.5))
        self.assertEqual((row.n_ordinary_pairs, row.n_overloaded_pairs), (5, 6))
        self.assertLess(row.ci95_low, row.mean_difference)
        self.assertGreater(row.ci95_high, row.mean_difference)
        row = self.row('cohort_comparison', cohort='equal_cohort_average', scenario='equal_scenario_average',
                       effect='policy', configuration='baseline', metric='total_actual_overtime')
        self.assertEqual((row.mean_difference, row.reference_n_pairs, row.independent_n_pairs), (6.75, 6, 5))

    def test_seed_is_reproducible_and_preserves_row_identity(self):
        shuffled = self.rows.sample(frac=1, random_state=91).reset_index(drop=True)
        for name, table in stats.evaluate(shuffled).items():
            assert_frame_equal(table, self.tables[name])

    def test_insufficient_stratum_keeps_estimate_and_omits_ci(self):
        rows = self.rows.loc[~self.rows.list_id.str.endswith(('_1', '_2'))]
        output = stats.evaluate(rows)['paired_statistics.csv']
        self.assertTrue(output.n_pairs.le(1).all())
        self.assertTrue(output[['ci95_low', 'ci95_high']].isna().all().all())
        self.assertTrue(output.loc[output.n_pairs.eq(1), 'mean_difference'].notna().all())

    def test_incomplete_grid_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Incomplete attempt grid'):
            stats.evaluate(self.rows.iloc[1:])

    def test_cli_writes_tables_and_rejects_modified_input(self):
        with tempfile.TemporaryDirectory() as directory:
            source, output = (Path(directory) / name for name in ('source', 'output'))
            source.mkdir()
            path = source / 'experiment_summary.csv'
            self.rows.to_csv(path, index=False)
            manifest = dict(split='validation', model='P1', risk_lambda=.4, design='OFAT', mode='smoke',
                            smoke_lists_per_scenario=3, configurations=[asdict(c) for c in stats.sensitivity.CONFIGURATIONS],
                            n_attempted=len(self.rows), n_failed=1, n_complete_pairs=len(self.rows)//2-1,
                            rows={path.name: len(self.rows)}, outputs={path.name: ev.sha(path)})
            (source / 'manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
            cmd = [sys.executable, '-B', stats.__file__, '--input', str(source), '--output', str(output)]
            subprocess.run(cmd, capture_output=True, text=True, check=True)
            self.assertEqual({file.name for file in output.iterdir()}, {'manifest.json', *self.tables})
            self.rows.iloc[1:].to_csv(path, index=False)
            with self.assertRaisesRegex(ValueError, 'Summary hash mismatch'):
                stats.load(source)

    def test_phase22_still_requires_full_lambda_grid(self):
        original = pd.DataFrame([
            dict(scenario=scenario, list_id=f'{scenario}_{i}', risk_lambda=lam, policy=policy, n_cases=8,
                 split='validation', model='P1', solver_status='optimal', mip_gap=0.,
                 **{metric: 100 + (lam > 0 and policy == 'fixed') for metric in ev.METRICS},
                 **{budget: 120 for budget in ev.BUDGET})
            for scenario in stats.SCENARIOS for i in range(2) for lam in (0., .4) for policy in ev.POLICIES
        ])
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            path = folder / 'experiment_summary.csv'
            for rows in [original, original.iloc[1:]]:
                rows.to_csv(path, index=False)
                manifest = dict(split='validation', model='P1', n_runs=len(rows), n_cases=8,
                                lambdas=[0., .4], outputs={path.name: ev.sha(path)})
                (folder / 'manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
                if len(rows) == len(original):
                    data, wide, _ = ev.load(folder)
                    _, _, paired, _ = ev.evaluate(data, wide)
                    self.assertTrue(paired.loc[paired.risk_lambda.eq(.4), 'mean_difference'].eq(1).all())
                else:
                    with self.assertRaisesRegex(ValueError, 'Incomplete grid'):
                        ev.load(folder)


if __name__ == '__main__':
    unittest.main()
