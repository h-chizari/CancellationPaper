"""Synthetic checks for Phase 25 statistical estimands and input validation."""
import importlib
import unittest

import numpy as np
import pandas as pd
from pandas.testing import assert_frame_equal

evaluation = importlib.import_module('25_evaluate_extended_sensitivity')
extended, stats = evaluation.extended, evaluation.stats


def fixture():
    rows = []
    for cohort, label in stats.COHORT_LABELS.items():
        for scenario in stats.SCENARIOS:
            for index, variation in enumerate((-2, 0, 2)):
                gap = 10*(label == 'independent') + 4*(scenario == 'overloaded') + variation
                for config in evaluation.CONFIGS:
                    failed_pair = (label, scenario, index, config) == ('independent', 'ordinary', 2, 'sequence_spt')
                    for policy in stats.evaluation.POLICIES:
                        fixed = policy == 'fixed'
                        failed = failed_pair and fixed
                        baseline = 100 + gap*fixed
                        changes = {'capacity_420': (3+variation if fixed else -2),
                                   'capacity_540': (-3 if fixed else -7)}
                        main = baseline + changes.get(config, 0)
                        standardised = baseline + ((1 if fixed else -2) if config == 'capacity_420' else 0)
                        metrics = {metric: main for metric in stats.METRICS}
                        metrics[evaluation.STANDARDISED] = standardised
                        if failed:
                            metrics = dict.fromkeys(metrics, np.nan)
                        rows.append(dict(cohort=cohort, scenario=scenario, list_id=f'{scenario}_{index}',
                                         configuration=config, policy=policy, pair_complete=not failed_pair,
                                         run_status='failed' if failed else 'success', **metrics,
                                         **dict.fromkeys(stats.evaluation.BUDGET, 120)))
    rows = pd.DataFrame(rows)
    migrations = rows[extended.LIST_KEY + ['configuration']].drop_duplicates().assign(
        capacity=480, adjusted_scenario='ordinary', predicted_load_ratio=.9)
    migrations['scenario_transition'] = migrations.scenario + ' -> ' + migrations.adjusted_scenario
    return rows, migrations


class ExtendedStatisticsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.migrations = fixture()
        cls.tables = evaluation.evaluate(cls.rows, cls.migrations, 59)

    def row(self, file, **conditions):
        frame = self.tables[file + '.csv']
        for field, value in conditions.items():
            frame = frame.loc[frame[field].eq(value)]
        self.assertEqual(len(frame), 1)
        return frame.iloc[0]

    def test_directions_and_common_bootstrap(self):
        keys = dict(cohort='reference', scenario='ordinary', configuration='capacity_420',
                    metric='total_actual_overtime')
        policy = self.row('paired_statistics', **keys)
        change = self.row('sensitivity_effects', **keys)
        fixed = self.row('absolute_operational_changes', **keys, policy='fixed')
        specific = self.row('absolute_operational_changes', **keys, policy='case_specific')
        self.assertEqual((policy.mean_difference, change.mean_difference), (5, 5))
        self.assertEqual((fixed.mean_difference, specific.mean_difference), (3, -2))
        self.assertEqual(change.mean_difference, fixed.mean_difference - specific.mean_difference)
        draws = np.random.default_rng(42).integers(0, 3, size=(10000, 3))
        expected = np.quantile(np.array([3, 5, 7])[draws].mean(axis=1), [.025, .975])
        np.testing.assert_array_equal([change.ci95_low, change.ci95_high], expected)
        np.testing.assert_array_equal([fixed.ci95_low, fixed.ci95_high], expected - 2)
        self.assertEqual((specific.ci95_low, specific.ci95_high), (-2, -2))
        self.assertEqual(policy.specific_win_rate, 1)

    def test_missing_attempt_rejected_failed_attempt_retained(self):
        for invalid in (self.rows.iloc[1:], self.rows.loc[self.rows.configuration.ne('capacity_540')]):
            with self.assertRaisesRegex(ValueError, 'Incomplete attempt grid|Unexpected values for configuration'):
                evaluation.evaluate(invalid, self.migrations, 59)
        row = self.row('paired_statistics', cohort='independent', scenario='ordinary',
                       configuration='baseline', metric='total_actual_overtime')
        self.assertEqual((row.n_pairs, row.n_excluded_lists, row.mean_difference), (2, 1, 9))
        details = self.tables['paired_list_differences.csv']
        group = details.loc[details.cohort.eq('P1_independent') & details.list_id.eq('ordinary_2')]
        self.assertEqual(len(group), 5)
        self.assertFalse(group.in_analysis_panel.any())
        self.assertEqual(group.pair_complete.sum(), 4)
        self.assertTrue(group.absolute_change_fixed_total_actual_overtime.isna().all())

    def test_equal_weights_with_unequal_panel_sizes(self):
        keys = dict(configuration='baseline', metric='total_actual_overtime', cohort='equal_cohort_average')
        pooled = self.row('cohort_comparison', **keys, effect='policy', scenario='equal_scenario_average')
        interaction = self.row('workload_interaction', **keys)
        self.assertEqual((pooled.reference_n_pairs, pooled.independent_n_pairs), (6, 5))
        self.assertEqual(pooled.mean_difference, (0+4+9+14)/4)
        self.assertEqual(interaction.mean_difference, (4+14)/2-(0+9)/2)

    def test_standardised_overtime_scope_and_calculation(self):
        room_rows, summary_rows = [], []
        for config, cap in [('baseline', 480), ('capacity_420', 420)]:
            key = dict(cohort='P1_expanded', scenario='ordinary', list_id='ordinary_001',
                       configuration=config, policy='fixed')
            for finish in (430, 500, 620):
                room_rows.append(dict(**key, actual_finish=finish, actual_overtime=max(finish-cap, 0),
                                      actual_overtime_480=max(finish-480, 0)))
            summary_rows.append(dict(**key, run_status='success', total_actual_overtime=160 if cap == 480 else 290,
                                     total_actual_overtime_480=160))
        room_frame, summary_frame = pd.DataFrame(room_rows), pd.DataFrame(summary_rows)
        evaluation.verify_overtime(summary_frame, room_frame)
        room_frame.loc[0, 'actual_overtime_480'] = 10
        with self.assertRaisesRegex(ValueError, '480-minute threshold'):
            evaluation.verify_overtime(summary_frame, room_frame)
        keys = dict(cohort='reference', scenario='ordinary', configuration='capacity_420',
                    metric=evaluation.STANDARDISED)
        self.assertEqual(self.row('standardised_overtime_statistics', **keys, effect='sensitivity').mean_difference, 3)
        self.assertEqual(set(self.tables['standardised_overtime_statistics.csv'].configuration),
                         {'baseline', 'capacity_420', 'capacity_540'})

    def test_archive_values_compared_while_solver_status_is_not_run(self):
        key = dict(cohort='P1_expanded', scenario='ordinary', list_id='ordinary_001',
                   configuration='baseline', policy='fixed')
        raw = dict(**key, schedule_source='milp', solver_status='optimal', solver_status_code=0,
                   mip_gap=0., dual_bound=10., solve_seconds=.1)
        archive = {
            extended.SUMMARY: pd.DataFrame([dict(**raw, total_actual_overtime=200.)]),
            extended.DIAGNOSTICS: pd.DataFrame([raw]),
            extended.CASES: pd.DataFrame([dict(**key, case_id='case_a', actual_end=500.)]),
            extended.ROOMS: pd.DataFrame([dict(**key, room_id=1, actual_finish=500.)]),
        }
        tables = {}
        for name, table in archive.items():
            baseline = table.rename(columns={field: f'archived_{field}' for field in extended.SOLVER_FIELDS})
            tables[name] = baseline.assign(schedule_source=extended.ARCHIVE_SOURCE, solver_status='not_run')
        evaluation.verify_archive_rows(tables, archive)
        tables[extended.SUMMARY].loc[0, 'total_actual_overtime'] += 1
        with self.assertRaisesRegex(AssertionError, 'Archived baseline'):
            evaluation.verify_archive_rows(tables, archive)

    def test_seed_and_rows_are_reproducible(self):
        shuffled = self.rows.sample(frac=1, random_state=17).reset_index(drop=True)
        repeat = evaluation.evaluate(shuffled, self.migrations, 59)
        for name, table in self.tables.items():
            assert_frame_equal(repeat[name], table)

    def test_successful_replay_needs_no_solve_or_failure_fields(self):
        rows = pd.DataFrame([dict(cohort='P1_expanded', scenario='ordinary', list_id='ordinary_001',
                                  configuration='sequence_spt', policy='fixed', run_status='success',
                                  schedule_source=extended.REPLAY_SOURCE, failure_stage=np.nan, failure_reason=np.nan,
                                  solver_status='not_run', solver_status_code=np.nan, mip_gap=np.nan,
                                  dual_bound=np.nan, solve_seconds=0.)])
        manifest = dict(execution_counts={extended.REPLAY_SOURCE: 1})
        evaluation.verify_solver_rows(rows, rows.copy(), manifest)


if __name__ == '__main__':
    unittest.main()
