"""Phase 25 acceptance checks and unit tests for the extended sensitivity workflow."""
import argparse
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import asdict
import importlib
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

extended = importlib.import_module('25_extended_sensitivity')
phase = extended.phase
evaluation = importlib.import_module('25_evaluate_extended_sensitivity')
legacy = importlib.import_module('24_validate_sensitivity')
require = phase.require
KEY, LIST_KEY, ROOM_KEY = extended.KEY, extended.LIST_KEY, extended.ROOM_KEY
COHORTS = {'P1_expanded': 'reference', 'P1_independent': 'independent'}
SCENARIOS = ('ordinary', 'overloaded')
CAPACITY = dict(baseline=480, capacity_420=420, capacity_540=540, sequence_spt=480, sequence_lpt=480)
POLICIES = ('fixed', 'case_specific')
STAT_FILES = (*legacy.STAT_FILES, 'absolute_operational_changes.csv', 'standardised_overtime_statistics.csv',
              'workload_migration_summary.csv')


def frozen_list():
    return pd.DataFrame({
        'list_id': ['ordinary_001'] * 4,
        'scenario': ['ordinary'] * 4,
        'case_order': [3, 1, 4, 2],
        'LOG_ID': ['tie_second', 'tie_first', 'long', 'short'],
        'P50': [140., 140., 280., 80.],
        'P90': [160., 600., 300., 120.],
    })


class ExtendedSensitivity(unittest.TestCase):
    def test_legacy_configuration_serialisation(self):
        self.assertEqual(asdict(phase.CONFIGURATIONS[0]), dict(
            configuration='baseline', turnover=20., balance_weight=.1, allocation_mode='optimised'))
        self.assertEqual(asdict(extended.CONFIGURATIONS[1])['capacity'], 420.)
        self.assertEqual(asdict(extended.CONFIGURATIONS[3])['sequencing'], 'spt')

    def test_p50_sort_uses_original_order_for_ties(self):
        rows = frozen_list()
        self.assertEqual(phase.order_cases(rows, 'input_order').LOG_ID.tolist(),
                         ['tie_first', 'short', 'tie_second', 'long'])
        self.assertEqual(phase.order_cases(rows, 'spt').LOG_ID.tolist(),
                         ['short', 'tie_first', 'tie_second', 'long'])
        self.assertEqual(phase.order_cases(rows, 'lpt').LOG_ID.tolist(),
                         ['long', 'tie_first', 'tie_second', 'short'])

    def test_capacity_uses_one_value_for_optimise_and_replay(self):
        rows = [dict(case_id=case, planned_duration=100., p50=100., p90=100., buffer=0.) for case in 'abc']
        observed = dict(a=510., b=400., c=400.)

        def solve(cases, n_rooms, time_limit, **settings):
            plan = phase.opt.build_contiguous_plan([[case] for case in cases], **settings)
            return dict(**plan, mip_gap=0., dual_bound=plan['objective'])

        for config, expected_overtime in zip(extended.CONFIGURATIONS[:3], (30., 90., 0.)):
            with self.subTest(capacity=config.capacity), patch.object(
                phase.opt, 'optimize_schedule', side_effect=solve,
            ) as milp, patch.object(
                phase.replay, 'replay_schedule', wraps=phase.replay.replay_schedule,
            ) as replay:
                diag, metrics, _, rooms = phase.run_policy({}, config, rows, observed, None, 60.)
                self.assertEqual(diag['solver_status'], 'optimal')
                self.assertEqual(milp.call_args.kwargs['capacity'], config.capacity)
                self.assertEqual(replay.call_args.kwargs['capacity'], config.capacity)
                self.assertEqual(metrics['total_actual_overtime'], expected_overtime)
                self.assertEqual(sum(max(room['actual_finish'] - 480, 0) for room in rooms), 30.)

    def test_resequencing_reuses_each_policys_rooms_without_milp(self):
        cohort, lid = 'P1_expanded', 'ordinary_001'
        frozen = frozen_list()
        inputs = {cohort: (frozen, dict.fromkeys(frozen.LOG_ID, 120.), {})}
        assignments = {
            (cohort, lid, 'fixed'): (('tie_second', 'tie_first'), ('short',), ('long',)),
            (cohort, lid, 'case_specific'): (('long', 'tie_first'), ('short',), ('tie_second',)),
        }
        with patch.object(phase.opt, 'optimize_schedule', side_effect=AssertionError('unexpected MILP')) as milp:
            output = phase.run(inputs, configurations=extended.CONFIGURATIONS[3:],
                               optimised_assignments=assignments, progress=False)
        milp.assert_not_called()
        summary, cases = (output[name] for name in (extended.SUMMARY, extended.CASES))
        self.assertTrue(summary.solver_status.eq('not_run').all())
        self.assertTrue(summary.schedule_source.eq(extended.REPLAY_SOURCE).all())
        self.assertTrue(summary.mip_gap.isna().all())
        self.assertEqual(summary.total_buffer.nunique(), 1)
        self.assertEqual(summary.total_planned_workload.nunique(), 1)
        for (config, policy, room), group in cases.groupby(['configuration', 'policy', 'room_id']):
            ordered = group.sort_values('sequence')
            self.assertEqual(set(ordered.case_id), set(assignments[cohort, lid, policy][room-1]))
            expected = phase.order_cases(frozen, config.removeprefix('sequence_'))
            self.assertEqual(ordered.case_id.tolist(), expected.LOG_ID[expected.LOG_ID.isin(group.case_id)].tolist())
            self.assertAlmostEqual(ordered.planned_start.iloc[0], 0.)
            if len(ordered) > 1:
                self.assertAlmostEqual(ordered.planned_start.iloc[1], ordered.planned_end.iloc[0]+20)

    def test_load_ratio_changes_without_changing_predicted_minutes(self):
        self.assertEqual(phase.predicted_load(1268., 8, 20., capacity=480.), (1368., .95, 'ordinary'))
        for capacity, scenario in ((420., 'overloaded'), (540., 'ordinary')):
            minutes, ratio, label = phase.predicted_load(1268., 8, 20., capacity=capacity)
            self.assertEqual((minutes, label), (1368., scenario))
            self.assertAlmostEqual(ratio, 1368/(3*capacity))

    def test_archive_rejects_modified_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            table = folder / extended.SUMMARY
            table.write_text('original', encoding='utf-8')
            manifest = dict(outputs={table.name: phase.sha(table)})
            (folder / 'manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
            self.assertEqual(extended.verified_manifest(folder), manifest)
            table.write_text('modified', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'Archive hash mismatch'):
                extended.verified_manifest(folder)


def compare(actual, expected):
    """Return the maximum absolute error, requiring matching missingness."""
    actual, expected = np.asarray(actual, dtype=float), np.asarray(expected, dtype=float)
    np.testing.assert_allclose(actual, expected, atol=legacy.ATOL, rtol=0, equal_nan=True)
    finite = np.isfinite(expected)
    return float(np.max(np.abs(actual[finite] - expected[finite]), initial=0.))


def run_smoke(output, trace):
    """Observe real solver and replay calls without changing the production runner."""
    calls = []
    optimise, replay, run_policy = phase.opt.optimize_schedule, phase.replay.replay_schedule, phase.run_policy
    current = None

    def observed_policy(key, *args, **kwargs):
        nonlocal current
        current = {field: key[field] for field in KEY}
        try:
            return run_policy(key, *args, **kwargs)
        finally:
            current = None

    def observed_optimise(*args, capacity, **kwargs):
        calls.append(dict(**current, operation='MILP', capacity=capacity))
        return optimise(*args, capacity=capacity, **kwargs)

    def observed_replay(*args, capacity, **kwargs):
        calls.append(dict(**current, operation='Replay', capacity=capacity))
        return replay(*args, capacity=capacity, **kwargs)

    argv = [extended.__file__, '--smoke', '--smoke-lists-per-scenario', '2', '--output', str(output/'smoke')]
    with (output/'phase25_smoke.log').open('w', encoding='utf-8') as log, redirect_stdout(log), redirect_stderr(log):
        try:
            with patch.object(sys, 'argv', argv), patch.object(phase, 'run_policy', observed_policy), \
                 patch.object(phase.opt, 'optimize_schedule', observed_optimise), \
                 patch.object(phase.replay, 'replay_schedule', observed_replay):
                status = extended.main()
        finally:
            trace.extend(calls)
            pd.DataFrame(calls, columns=[*KEY, 'operation', 'capacity']).to_csv(output/'execution_trace.csv', index=False)
    require(status == 0, f'Smoke exit code {status}. See phase25_smoke.log')
    return 'Production smoke runner exited 0. Actual calls are listed in execution_trace.csv.'


def verify_trace(summary, trace):
    expected = {(tuple(getattr(r, field) for field in KEY), operation, CAPACITY[r.configuration])
                for r in summary.itertuples() if r.configuration != 'baseline'
                for operation in (('MILP', 'Replay') if r.configuration.startswith('capacity_') else ('Replay',))}
    actual = {(tuple(call[field] for field in KEY), call['operation'], call['capacity']) for call in trace}
    require(len(actual) == len(trace) == 96 and actual == expected, 'Unexpected capacity, duplicate or missing call')
    return '32 observed MILP calls at 420/540, 64 replay calls at 420/480/540, zero new MILP calls for sequencing or archive.'


def verify_panel(tables, manifest):
    summary, diagnostics = (tables[name] for name in (extended.SUMMARY, extended.DIAGNOSTICS))
    selected = tuple(summary.groupby(['cohort', 'scenario']).list_id.nunique())
    require(selected == (2, 2, 2, 2), 'Smoke did not use two lists in every original stratum')
    require(tuple(len(tables[name]) for name in
                  (extended.SUMMARY, extended.CASES, extended.ROOMS, extended.DIAGNOSTICS,
                   'configuration_summary.csv', 'scenario_migrations.csv')) == (80, 640, 240, 80, 40, 40),
            'Unexpected Smoke output row counts')
    require(manifest['mode'] == 'smoke' and manifest['smoke_lists_per_scenario'] == 2
            and manifest['n_complete_pairs'] == 40 and manifest['n_failed'] == 0
            and summary.pair_complete.all() and summary.run_status.eq('success').all(), 'Incomplete Smoke run')
    counts = dict(archived_baseline=16, milp_solve=32, reused_optimised_assignment=32)
    require(counts == manifest['execution_counts'] == summary.schedule_source.value_counts().to_dict(),
            'Incorrect execution source counts')
    evaluation.verify_solver_rows(summary, diagnostics, manifest)
    solver = summary.loc[summary.schedule_source.eq('milp_solve')]
    archived = summary.loc[summary.schedule_source.eq('archived_baseline')]
    require(archived.archived_solver_status.eq('optimal').all() and archived.archived_mip_gap.between(0, 1e-8).all(),
            'Archived optimum is missing or invalid')
    return f'80 runs, 40 complete pairs, 640 case rows, 240 room rows. Max new MIP gap {solver.mip_gap.max():.3g}.'


def band(ratio):
    if ratio < .8:
        return 'below_ordinary'
    if ratio <= 1:
        return 'ordinary'
    if ratio <= 1.2:
        return 'overloaded'
    return 'above_overloaded'


def verify_source_and_capacity(summary, reference, data, predictions):
    membership = pd.read_csv(data, usecols=['LOG_ID', 'MRN', 'SPLIT'], dtype=str)
    validation = membership.loc[membership.SPLIT.eq('validation')].set_index('LOG_ID')
    predicted = pd.read_csv(predictions, dtype={'LOG_ID': str}).set_index('LOG_ID')
    require(predicted.index.is_unique and set(predicted.index) == set(validation.index), 'Prediction split mismatch')
    require(reference.case_id.is_unique and len(reference) == 1600, 'Invalid frozen case membership')
    patients = validation.loc[reference.case_id, 'MRN']
    require(patients.nunique() == 1600 and patients.notna().all(), 'Patient reuse across or within validation cohorts')
    require(reference.groupby('cohort').size().to_dict() == dict.fromkeys(COHORTS, 800)
            and reference.groupby(['cohort', 'scenario']).list_id.nunique().eq(50).all(),
            'Unexpected cohort or scenario size')
    compare(reference[['P50', 'P90']], predicted.loc[reference.case_id, ['P50', 'P90']])
    load = reference.groupby(LIST_KEY).P50.apply(lambda values: math.fsum(values)+100)
    require(len(load) == 200 and [band(n/1440) for n in load] == list(load.index.get_level_values('scenario')),
            'Frozen workload label mismatch')
    migrations = {capacity: sum(band(n/(3*capacity)) != key[1] for key, n in load.items())
                  for capacity in (420, 480, 540)}
    require(migrations == {420: 135, 480: 0, 540: 116}, f'Wrong full-panel workload migrations: {migrations}')
    expected = load.reindex(summary.set_index(LIST_KEY).index).to_numpy()
    maximum = max(compare(summary.predicted_workload, expected),
                  compare(summary.predicted_load_ratio, expected / (3*summary.capacity)),
                  compare(summary.baseline_load_ratio, expected/1440))
    adjusted = [band(n/(3*capacity)) for n, capacity in zip(expected, summary.capacity)]
    require(summary.adjusted_scenario.eq(adjusted).all()
            and summary.scenario_changed.eq(summary.scenario.ne(adjusted)).all()
            and summary.scenario_transition.eq(summary.scenario + ' -> ' + summary.adjusted_scenario).all(),
            'Incorrect adjusted label, original label, or transition')
    return f'200 validation lists, 1,600 mutually exclusive patients. Migrations 135 / 0 / 116. Max load error {maximum:.3g}.'


def verify_schedule(tables, reference, assignments):
    summary, cases, rooms = (tables[name] for name in (extended.SUMMARY, extended.CASES, extended.ROOMS))
    keys = [*LIST_KEY, 'case_id']
    actual = cases.merge(reference, on=keys, validate='many_to_one', suffixes=('', '_ref'))
    require(len(actual) == len(cases) and not actual.duplicated(extended.CASE_KEY).any()
            and actual.groupby(KEY).size().eq(8).all(), 'Changed or incomplete case membership')
    maximum = max(compare(actual[['p50', 'p90', 'actual_duration']], actual[['P50', 'P90', 'observed_duration']]),
                  compare(actual.case_order, actual.case_order_ref))
    expected_priority = {}
    for key, group in reference.groupby(LIST_KEY):
        members = list(group.itertuples())
        for config in CAPACITY:
            order = sorted(members, key=lambda r: (r.P50, r.case_order) if config == 'sequence_spt'
                           else (-r.P50, r.case_order) if config == 'sequence_lpt' else (r.case_order,))
            expected_priority.update({(*key, config, r.case_id): i for i, r in enumerate(order, 1)})
    priority = [expected_priority[(*key, config, cid)] for *key, config, cid in
                actual[[*LIST_KEY, 'configuration', 'case_id']].itertuples(index=False, name=None)]
    require(actual.priority_rank.eq(priority).all(), 'Priority is not a shared stable P50/case_order ranking')
    buffer = .4 * (actual.P90 - actual.P50)
    expected_buffer = buffer.where(actual.policy.eq('case_specific'),
                                   buffer.groupby([actual[k] for k in KEY]).transform('mean'))
    maximum = max(maximum, compare(actual.buffer, expected_buffer),
                  compare(actual.planned_duration, actual.P50 + expected_buffer))
    room_records, case_records = [], []
    for key, group in actual.sort_values('sequence').groupby(ROOM_KEY):
        _, _, lid, config, policy, rid = key
        require(group.sequence.tolist() == list(range(1, len(group)+1))
                and group.priority_rank.is_monotonic_increasing, 'Wrong within-room sequence')
        if config.startswith('sequence_'):
            require(set(group.case_id) == set(assignments[(key[0], lid, policy)][rid-1]),
                    'Resequencing changed that policy\'s archived assignment')
        planned = observed = 0.
        for slot, row in enumerate(group.itertuples()):
            gap = 20 if slot else 0
            start = planned + gap
            realised = max(start, observed + gap)
            planned, observed = start + row.planned_duration, realised + row.observed_duration
            maximum = max(maximum, compare([row.planned_start, row.planned_end, row.actual_start,
                                            row.actual_end, row.start_delay],
                                           [start, planned, realised, observed, realised-start]))
            case_records.append(dict(zip(KEY, key[:-1]), planned_start=start, actual_start=realised,
                                     start_delay=realised-start, planned_duration=row.planned_duration,
                                     p50=row.P50, buffer=row.buffer))
        cap = CAPACITY[config]
        room_records.append(dict(zip(ROOM_KEY, key), n_cases=len(group), planned_finish=planned, actual_finish=observed,
                                 planned_overtime=max(planned-cap, 0.), planned_unused_capacity=max(cap-planned, 0.),
                                 actual_overtime=max(observed-cap, 0.), actual_unused_capacity=max(cap-observed, 0.),
                                 actual_overtime_480=max(observed-480, 0.)))
    expected_rooms = pd.DataFrame(room_records)
    a, b = legacy.aligned(rooms, expected_rooms, ROOM_KEY)
    maximum = max(maximum, compare(a[b.columns], b))
    case_groups = pd.DataFrame(case_records).groupby(KEY)
    room_groups = expected_rooms.groupby(KEY)
    expected = pd.DataFrame(dict(total_p50=case_groups.p50.sum(), total_buffer=case_groups.buffer.sum(),
                                 total_planned_duration=case_groups.planned_duration.sum(),
                                 total_planned_workload=room_groups.planned_finish.sum(),
                                 planned_overtime=room_groups.planned_overtime.sum(),
                                 planned_unused_capacity=room_groups.planned_unused_capacity.sum(),
                                 planned_makespan=room_groups.planned_finish.max(),
                                 planned_load_gap=room_groups.planned_finish.max()-room_groups.planned_finish.min(),
                                 total_actual_overtime=room_groups.actual_overtime.sum(),
                                 total_actual_unused_capacity=room_groups.actual_unused_capacity.sum(),
                                 total_actual_overtime_480=room_groups.actual_overtime_480.sum(),
                                 actual_makespan=room_groups.actual_finish.max(),
                                 total_start_delay=case_groups.start_delay.sum(), mean_start_delay=case_groups.start_delay.mean(),
                                 mean_planned_start=case_groups.planned_start.mean(),
                                 mean_actual_start=case_groups.actual_start.mean()))
    expected['objective'] = (expected.planned_overtime + .25*expected.planned_unused_capacity
                             + .5*expected.planned_makespan + .1*expected.planned_load_gap)
    a, b = legacy.aligned(summary, expected.reset_index(), KEY)
    maximum = max(maximum, compare(a[b.columns], b))
    for configuration in ('sequence_spt', 'sequence_lpt'):
        maximum = max(maximum, compare(a.xs(configuration, level='configuration').objective,
                                       a.xs('baseline', level='configuration').objective),
                      compare(rooms.set_index(ROOM_KEY).sort_index().xs(configuration, level='configuration').planned_finish,
                              rooms.set_index(ROOM_KEY).sort_index().xs('baseline', level='configuration').planned_finish))
    budget = a[list(phase.BUDGET_FIELDS)].unstack(['configuration', 'policy'])
    maximum = max(maximum, compare(budget, np.repeat(budget.iloc[:, ::10].to_numpy(), 10, axis=1)))
    return f'Independent timing, objective, priority, room membership and budget checks. Max error {maximum:.3g} min or objective units.'


def statistical_oracle(summary):
    """Compute list deltas and replicate means directly from experiment rows."""
    metrics = evaluation.METRICS
    rng = np.random.default_rng(42)
    samples, means, detail = {}, {}, []
    for cohort, label in COHORTS.items():
        for scenario in SCENARIOS:
            current = summary.loc[summary.cohort.eq(cohort) & summary.scenario.eq(scenario)]
            ids = sorted(current.list_id.unique())
            panel = [list_id for list_id in ids if current.loc[current.list_id.eq(list_id), 'run_status'].eq('success').all()]
            n = len(panel)
            draws = rng.integers(0, n, size=(10000, n)) if n >= 2 else None
            wide = current.set_index(['list_id', 'configuration', 'policy'])[list(metrics)]
            baseline = {policy: wide.xs(('baseline', policy), level=['configuration', 'policy'])
                        for policy in POLICIES}
            for config in CAPACITY:
                values = {policy: wide.xs((config, policy), level=['configuration', 'policy'])
                          for policy in POLICIES}
                differences = values['fixed'] - values['case_specific']
                changes = {policy: values[policy].loc[panel] - baseline[policy].loc[panel] for policy in POLICIES}
                contrasts = {'policy': differences.loc[panel], 'sensitivity': changes['fixed']-changes['case_specific'],
                             **{f'absolute_{policy}': changes[policy] for policy in POLICIES}}
                available = current.loc[current.configuration.eq(config)].groupby('list_id').run_status.apply(
                    lambda status: status.eq('success').all())
                pair = differences.where(available, axis=0).add_prefix('policy_difference_')
                records = pd.concat([pair, contrasts['sensitivity'].add_prefix('sensitivity_effect_'),
                                     *(changes[p].add_prefix(f'absolute_change_{p}_') for p in POLICIES)], axis=1)
                if config.startswith('sequence_'):
                    records.loc[:, records.columns.str.endswith(evaluation.STANDARDISED)] = np.nan
                detail.append(records.reset_index().assign(cohort=cohort, scenario=scenario, configuration=config,
                                                           pair_complete=available.reindex(records.index).to_numpy(),
                                                           in_analysis_panel=records.index.isin(panel)))
                for metric in metrics:
                    for effect, frame in contrasts.items():
                        values_array = frame[metric].to_numpy()
                        replicates = values_array[draws].mean(axis=1) if draws is not None else np.full(10000, np.nan)
                        samples[label, scenario, config, metric, effect] = (values_array, replicates, len(ids))
                    for policy in POLICIES:
                        values_array = values[policy].loc[panel, metric]
                        means[label, scenario, config, metric, policy] = (
                            values_array.mean(), values_array.median(), values_array.std(), n, len(ids))
    return samples, means, pd.concat(detail, ignore_index=True)


def verify_statistics(summary, tables):
    samples, means, detail = statistical_oracle(summary)
    actual, expected = legacy.aligned(tables['paired_list_differences.csv'], detail, KEY[:-1])
    flags = ['pair_complete', 'in_analysis_panel']
    require(actual[flags].equals(expected[flags]) and actual.in_sensitivity_panel.eq(actual.in_analysis_panel).all(),
            'Published pair and common-panel flags differ from experiment rows')
    columns = expected.columns.difference(flags)
    maximum = compare(actual[columns], expected[columns])
    counts = {'policy_summary.csv': 160, 'paired_statistics.csv': 80, 'sensitivity_effects.csv': 80,
              'absolute_operational_changes.csv': 160, 'workload_interaction.csv': 60,
              'cohort_comparison.csv': 720, 'standardised_overtime_statistics.csv': 108}
    directions = dict(policy='fixed_buffer minus case_specific_buffer',
                      sensitivity='current_policy_difference minus baseline_policy_difference',
                      workload='overloaded_policy_difference minus ordinary_policy_difference')
    expected_directions = {**directions,
                           **dict.fromkeys(('absolute_fixed', 'absolute_case_specific'),
                                           'current_metric minus baseline_metric')}
    for name, count in counts.items():
        table = tables[name]
        require(len(table) == count, f'Wrong statistical output count: {name}')
        identity = ['cohort', 'configuration', 'metric']
        identity += [field for field in ('scenario', 'policy', 'effect') if field in table.columns]
        require(not table.duplicated(identity).any(), f'Duplicate statistical result: {name}')
        for row in table.itertuples():
            if name == 'policy_summary.csv':
                expected_mean = means[row.cohort, row.scenario, row.configuration, row.metric, row.policy]
                observed_mean = (row.mean, row.median, row.sd, row.n_pairs, row.n_expected_lists)
                maximum = max(maximum, compare(observed_mean, expected_mean))
                continue
            effect = {'paired_statistics.csv': 'policy', 'sensitivity_effects.csv': 'sensitivity',
                      'absolute_operational_changes.csv': 'absolute', 'workload_interaction.csv': 'workload'}.get(name)
            if effect is None:
                effect = row.effect
            if effect == 'absolute':
                effect = f'absolute_{row.policy}'
            require(row.unit == 'minutes' and row.difference_direction == expected_directions[effect]
                    and row.bootstrap_draws == 10000 and row.seed == 42, 'Inconsistent statistic direction or bootstrap metadata')
            cohorts = tuple(COHORTS.values()) if row.cohort == 'equal_cohort_average' else (row.cohort,)
            scope = getattr(row, 'scenario', None)
            scenarios = SCENARIOS if effect == 'workload' or scope == 'equal_scenario_average' else (scope,)
            parts, weights = [], []
            for cohort in cohorts:
                for scenario in scenarios:
                    parts.append(samples[cohort, scenario, row.configuration, row.metric,
                                         'policy' if effect == 'workload' else effect])
                    weights.append((1 if scenario == 'overloaded' else -1) / len(cohorts) if effect == 'workload'
                                   else 1/(len(cohorts)*len(scenarios)))
            mean = sum(weight*(values.mean() if len(values) else np.nan)
                       for weight, (values, _, _) in zip(weights, parts))
            boot = sum(weight*replicates for weight, (_, replicates, _) in zip(weights, parts))
            available = bool(np.isfinite(boot).all())
            lo, hi = np.quantile(boot, [.025, .975]) if available else (np.nan, np.nan)
            n = sum(len(values) for values, _, _ in parts)
            expected_n = sum(size for _, _, size in parts)
            require(row.ci_available == available and row.n_pairs == n and row.n_expected_lists == expected_n
                    and row.n_excluded_lists == expected_n-n, 'Incorrect CI availability or sample count')
            maximum = max(maximum, compare([row.mean_difference, row.ci95_low, row.ci95_high], [mean, lo, hi]))
            if len(parts) == 1 and hasattr(row, 'median_difference'):
                values = parts[0][0]
                maximum = max(maximum, compare(row.median_difference, np.median(values) if n else np.nan))
                if effect == 'policy':
                    wins = int((values > 1e-8).sum())
                    losses = int((values < -1e-8).sum())
                    ties = n-wins-losses
                    require((row.specific_wins, row.fixed_wins, row.ties) == (wins, losses, ties),
                            'Incorrect policy win counts')
                    rates = tuple(count/n if n else np.nan for count in (wins, losses, ties))
                    maximum = max(maximum, compare([row.specific_win_rate, row.fixed_win_rate, row.tie_rate], rates))
    return maximum


def verify_single_list(summary, migrations):
    selected = (summary[LIST_KEY].drop_duplicates().sort_values(LIST_KEY).groupby(['cohort', 'scenario']).head(1))
    small = summary.merge(selected, on=LIST_KEY, validate='many_to_one')
    smaller_migrations = migrations.merge(selected, on=LIST_KEY, validate='many_to_one')
    tables = evaluation.evaluate(small, smaller_migrations, expected_pairs=20)
    for name in ('paired_statistics.csv', 'sensitivity_effects.csv', 'absolute_operational_changes.csv',
                 'workload_interaction.csv', 'cohort_comparison.csv', 'standardised_overtime_statistics.csv'):
        frame = tables[name]
        require(not frame.ci_available.any() and frame[['ci95_low', 'ci95_high']].isna().all().all()
                and frame.mean_difference.notna().all(), f'Incorrect one-list interval handling: {name}')
    maximum = verify_statistics(small, tables)
    return f'One list per stratum retains means and leaves every CI blank. Independent max error {maximum:.3g} min.'


def history_snapshot(root):
    return {path.relative_to(root).as_posix(): phase.sha(path)
            for folder in ('sensitivity', 'phase24_acceptance', 'case_lists', 'expanded', 'independent',
                           'pilot', 'stability', 'validation', 'validation_precision')
            for path in (root/folder).rglob('*') if path.is_file()}


def verify_history(root, before, output):
    after = history_snapshot(root)
    differences = sorted(key for key in set(before) | set(after) if before.get(key) != after.get(key))
    (output/'history_integrity.json').write_text(json.dumps(dict(files=len(before), changed=differences, sha256=before),
                                                            indent=2), encoding='utf-8')
    require(not differences, f'Historical files changed: {differences}')
    archived = extended.verified_manifest(root/'sensitivity'/'statistics')
    reproduced = extended.verified_manifest(output/'phase24_statistics_regression')
    require(len(archived['outputs']) == 6 and archived['outputs'] == reproduced['outputs'],
            'Phase 24 CSV hashes differ from archive')
    return f'{len(before)} historical files unchanged. All six Phase 24 statistics CSV hashes match exactly.'


def write_acceptance(report):
    counts = {s: sum(status == s for _, status, _ in report.results) for s in ('PASS', 'FAIL', 'BLOCKED')}
    ready = counts['FAIL'] + counts['BLOCKED'] == 0
    lines = ['# Phase 25 system acceptance', '', f'**{"PASS" if ready else "FAIL"}**',
             '', f'Checks passed: {counts["PASS"]}. Failed: {counts["FAIL"]}. Blocked: {counts["BLOCKED"]}.',
             '', 'The smoke run uses two frozen lists per cohort and original scenario. Its confidence intervals'
             ' check the implementation on small strata. No full scheduling experiment was run.',
             '', '| Check | Result | Evidence |', '|---|---|---|']
    for name, status, detail in report.results:
        detail = ' '.join(detail.split()).replace('|', '\\|')
        lines.append(f'| {name} | {status} | {detail} |')
    lines += ['', '- [Smoke experiment](smoke/manifest.json) and [run diagnostics](smoke/solver_diagnostics.csv)',
              '- [Observed solver and replay calls](execution_trace.csv)',
              '- [Smoke statistics](statistics/manifest.json) and [cohort results](statistics/cohort_comparison.csv)',
              '- [Historical integrity](history_integrity.json) and [Phase 24 statistics regression](phase24_statistics_regression/manifest.json)',
              '', 'Full-run commands. Run after all critical acceptance checks pass.',
              '', '```powershell',
              'python -B Unified_Dataset/scripts/25_extended_sensitivity.py --output Unified_Dataset/outputs/scheduling/extended_sensitivity',
              'python -B Unified_Dataset/scripts/25_evaluate_extended_sensitivity.py --input Unified_Dataset/outputs/scheduling/extended_sensitivity --output Unified_Dataset/outputs/scheduling/extended_sensitivity_statistics',
              '```', '']
    (report.path/'validation_report.md').write_text('\n'.join(lines), encoding='utf-8')
    (report.path/'acceptance_status.json').write_text(json.dumps(dict(passed=ready, counts=counts, checks=report.results),
                                                                 indent=2), encoding='utf-8')
    return int(not ready)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='New system acceptance directory')
    parser.add_argument('--unit', action='store_true', help='Run configuration and provenance unit tests only')
    args = parser.parse_args()
    if args.unit or args.output is None:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(ExtendedSensitivity)
        return int(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
    output = args.output.resolve()
    archive_root = phase.SCHEDULING/'sensitivity'
    require(not output.exists() and not output.is_relative_to(archive_root), 'Use a new directory outside the archive')
    before = history_snapshot(phase.SCHEDULING)
    output.mkdir(parents=True, exist_ok=False)
    report = legacy.Report(output)
    for number, script in [('16', 'room_finish'), ('18', 'realised_replay'),
                           ('19', 'buffer_policies'), ('20', 'case_lists')]:
        flags = [] if number == '20' else ['--output', output/'regression']
        report.check(f'Phase {number} regression', lambda: legacy.run_cli(output, f'{number}_validate_{script}.py', *flags))
    report.check('Phase 24 system regression', lambda: legacy.run_cli(
        output, '24_validate_sensitivity.py', '--output', output/'phase24_regression'))
    report.check('Phase 24 historical statistics regression', lambda: legacy.run_cli(
        output, '24_evaluate_sensitivity.py', '--input', archive_root/'experiment',
        '--output', output/'phase24_statistics_regression'))
    report.check('Phase 25 scheduling unit tests', lambda: legacy.run_cli(
        output, Path(__file__).name, '--unit', log='phase25_unit'))
    report.check('Phase 25 statistics unit tests', lambda: legacy.run_cli(
        output, '25_validate_extended_statistics.py', '-v'))
    trace = []
    smoke_ok = report.check('Phase 25 system smoke', lambda: run_smoke(output, trace))
    stats_ok = report.check('Phase 25 statistical smoke', lambda: legacy.run_cli(
        output, '25_evaluate_extended_sensitivity.py', '--input', output/'smoke',
        '--output', output/'statistics'), ready=smoke_ok)
    data = phase.ROOT/'data/processed/master_cohort_v1_with_split.csv'
    predictions = phase.ROOT/'outputs/predictions/lightgbm_P1_scheduling/validation_predictions_PRIVATE.csv'
    list_folders = tuple(phase.SCHEDULING/'case_lists'/cohort for cohort in COHORTS)
    state = {}

    def load_checks():
        _, reference, archive, assignments, _ = extended.load_archive(archive_root, data, predictions, list_folders)
        source, manifest = legacy.read_tables(output/'smoke', evaluation.TABLES)
        statistics, stats_manifest = legacy.read_tables(output/'statistics', STAT_FILES)
        require(stats_manifest['source_manifest_sha256'] == phase.sha(output/'smoke'/'manifest.json')
                and stats_manifest['source_outputs'] == manifest['outputs'], 'Broken smoke statistics lineage')
        require(len(archive[extended.SUMMARY]) == 400, 'Expected 400 certified archived baselines')
        state.update(reference=reference, assignments=assignments, source=source, manifest=manifest, statistics=statistics)
        return 'Four hundred archived baseline records authenticated. All smoke table hashes and linked manifests match.'

    loaded = report.check('Artifact and archive integrity', load_checks, ready=smoke_ok and stats_ok)
    if loaded:
        source, manifest, reference = state['source'], state['manifest'], state['reference']
        summary, statistics = source[extended.SUMMARY], state['statistics']
        report.check('Smoke configuration, execution counts and diagnostics', lambda: verify_panel(source, manifest))
        report.check('Observed MILP and Replay capacity calls', lambda: verify_trace(summary, trace))
        report.check('Patient, prediction and workload migration checks', lambda: verify_source_and_capacity(
            summary, reference, data, predictions))
        report.check('Independent case, room, assignment and budget checks', lambda: verify_schedule(
            source, reference, state['assignments']))

        def statistics_check():
            maximum = verify_statistics(summary, statistics)
            require(statistics['cohort_comparison.csv'].ci_available.all(), 'Smoke with two lists has missing intervals')
            return f'All six estimands, scope, paired rows and stratified percentile CIs. Max error {maximum:.3g} min.'

        report.check('Independent statistics and two-list confidence intervals', statistics_check)
        report.check('One-list confidence interval handling', lambda: verify_single_list(
            summary, source['scenario_migrations.csv']))
    else:
        report.check('Independent Smoke validation', lambda: None, ready=False)
    report.check('Historical outputs and manifest preservation', lambda: verify_history(phase.SCHEDULING, before, output))
    return write_acceptance(report)


if __name__ == '__main__':
    raise SystemExit(main())
