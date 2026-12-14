"""Acceptance checks for Phase 24 using a stratified smoke run and independent oracles."""
import argparse
import hashlib
import importlib
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np
import pandas as pd

phase = importlib.import_module('24_sensitivity_analysis')
stats = importlib.import_module('24_evaluate_sensitivity')
optimizer_tests = importlib.import_module('16_validate_room_finish')
require = phase.require
KEY = phase.RUN_KEY
CASE_KEY = [*KEY, 'case_id']
ROOM_KEY = [*KEY, 'room_id']
ATOL = 1e-8
MATRIX = {
    'baseline': (20, .1, 'optimised'),
    'turnover_0': (0, .1, 'optimised'),
    'turnover_10': (10, .1, 'optimised'),
    'turnover_30': (30, .1, 'optimised'),
    'balance_0': (20, 0, 'optimised'),
    'balance_0.25': (20, .25, 'optimised'),
    'balance_0.5': (20, .5, 'optimised'),
    'allocation_fixed': (20, .1, 'fixed'),
}
SMOKE_FILES = ('experiment_summary.csv', 'case_results_PRIVATE.csv', 'room_results.csv',
               'configuration_summary.csv', 'solver_diagnostics.csv')
STAT_FILES = ('policy_summary.csv', 'paired_statistics.csv', 'sensitivity_effects.csv',
              'workload_interaction.csv', 'cohort_comparison.csv', 'paired_list_differences.csv')


class Report:
    def __init__(self, path):
        self.path = path
        self.results = []

    def check(self, name, function, *, ready=True):
        if not ready:
            status, detail, result = 'BLOCKED', 'A prerequisite failed. See its log or check above.', None
        else:
            try:
                detail = function()
                status, result = 'PASS', True
            except Exception as exc:
                status, detail, result = 'FAIL', f'{type(exc).__name__}: {exc}', None
        self.results.append((name, status, str(detail or '')))
        print(f'{status} {name}', flush=True)
        return result

    def write(self):
        passed = sum(status == 'PASS' for _, status, _ in self.results)
        ready = passed == len(self.results)
        lines = ['# Phase 24 acceptance report', '',
                 f'**{"PASS" if ready else "FAIL"}** · {passed}/{len(self.results)} checks passed.',
                 '', f'Numerical comparisons use an absolute tolerance of {ATOL:g} minutes or units '
                 'unless specified. The smoke sample is the first sorted lists within each frozen cohort and scenario.',
                 '', '| Check | Result | Evidence |', '|---|---|---|']
        for name, status, detail in self.results:
            detail = ' '.join(detail.split()).replace('|', '\\|')
            lines.append(f'| {name} | {status} | {detail} |')
        lines.extend(['', 'Full experiment readiness is based on these checks. Only smoke and regression '
                      'runs were executed by this validator.', ''])
        (self.path / 'validation_report.md').write_text('\n'.join(lines), encoding='utf-8')
        return 0 if ready else 1


def run_cli(output, script, *args, log=None):
    name = log or Path(script).stem
    path = output / f'{name}.log'
    command = [sys.executable, '-B', str(Path(__file__).with_name(script)), *map(str, args)]
    result = subprocess.run(command, capture_output=True, encoding='utf-8', errors='replace')
    path.write_text(result.stdout + result.stderr, encoding='utf-8')
    require(result.returncode == 0, f'Exit code {result.returncode}. See {path.name}')
    return f'Exit 0. See [{path.name}]({path.name}).'


def read_tables(folder, filenames):
    manifest = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
    require(set(manifest['outputs']) == set(filenames), f'Unexpected output inventory in {folder.name}')
    tables = {}
    for name in filenames:
        path = folder / name
        require(hashlib.sha256(path.read_bytes()).hexdigest() == manifest['outputs'][name],
                f'Output SHA-256 mismatch: {name}')
        tables[name] = pd.read_csv(path, dtype={'case_id': str, 'list_id': str})
        if 'rows' in manifest:
            require(len(tables[name]) == manifest['rows'][name], f'Manifest row count mismatch: {name}')
    return tables, manifest


def compare(actual, expected):
    np.testing.assert_allclose(actual, expected, rtol=0, atol=ATOL, equal_nan=False)
    return float(np.max(np.abs(np.asarray(actual) - np.asarray(expected))))


def aligned(current, reference, key):
    require(not current.duplicated(key).any() and not reference.duplicated(key).any(), 'Duplicate comparison key')
    current = current.set_index(key).sort_index()
    reference = reference.set_index(key).sort_index()
    require(current.index.equals(reference.index), 'Comparison keys do not match')
    return current, reference


def check_baseline(summary, cases, rooms, archives):
    compared = {}
    exact = [('room_id', 'sequence'), (), ()]
    fields = [
        ['planned_start', 'planned_duration', 'planned_end', 'actual_start', 'actual_duration', 'actual_end', 'start_delay'],
        [*stats.METRICS, *phase.BUDGET_FIELDS, 'planned_overtime', 'planned_unused_capacity', 'planned_makespan',
         'objective', 'mip_gap', 'dual_bound', 'total_actual_unused_capacity', 'mean_planned_start', 'mean_start_delay'],
        ['planned_finish', 'actual_finish', 'planned_overtime', 'planned_unused_capacity',
         'actual_overtime', 'actual_unused_capacity'],
    ]
    for cohort, archive in zip(phase.COHORTS, archives):
        selections = [
            (cases, 'case_results_PRIVATE.csv', ['case_id']),
            (summary, 'experiment_summary.csv', []),
            (rooms, 'room_results.csv', ['room_id']),
        ]
        differences = []
        for (table, name, extra), exact_fields, numeric_fields in zip(selections, exact, fields):
            current = table.loc[table.cohort.eq(cohort) & table.configuration.eq('baseline')]
            saved = pd.read_csv(archive / name, dtype={'case_id': str, 'list_id': str})
            saved = saved.loc[saved.risk_lambda.eq(.4) & saved.list_id.isin(current.list_id)]
            a, b = aligned(current, saved, ['scenario', 'list_id', 'policy', *extra])
            for field in exact_fields:
                require(a[field].eq(b[field]).all(), f'{cohort}: baseline {field} differs')
            differences.append(compare(a[numeric_fields], b[numeric_fields]))
        compared[cohort] = max(differences)
    return 'Exact baseline room and sequence. Max numeric differences ' + ', '.join(
        f'{cohort} {delta:.3g}' for cohort, delta in compared.items()) + '.'


def check_configuration(summary, lists, limit, manifest):
    expected = []
    for cohort, frozen in lists.items():
        sampled = (frozen[['scenario', 'list_id']].drop_duplicates().sort_values(['scenario', 'list_id'])
                   .groupby('scenario').head(limit))
        for scenario, list_id in sampled.itertuples(index=False):
            expected.extend((cohort, scenario, list_id, config, policy) for config in MATRIX for policy in phase.POLICIES)
    actual = list(summary[KEY].itertuples(index=False, name=None))
    require(sorted(actual) == sorted(expected), 'Unexpected, missing or duplicate OFAT runs')
    configs = summary[['configuration', 'turnover', 'balance_weight', 'allocation_mode']].drop_duplicates()
    require(len(configs) == len(MATRIX) and
            {row[0]: row[1:] for row in configs.itertuples(index=False, name=None)} == MATRIX,
            'Incorrect OFAT settings')
    require(manifest['mode'] == 'smoke' and manifest['smoke_lists_per_scenario'] == limit
            and manifest['n_attempted'] == len(expected), 'Smoke manifest count or mode mismatch')
    return f'{len(expected)} unique runs across {len(MATRIX)} configurations. Shared baseline executed once per list and policy.'


def check_output(summary, cases, rooms, diagnostics, config_summary, tables):
    a, b = aligned(summary, diagnostics, KEY)
    pd.testing.assert_frame_equal(a[b.columns], b, check_dtype=False)
    require(not cases.duplicated(CASE_KEY).any() and not rooms.duplicated(ROOM_KEY).any(), 'Duplicate detail key')
    for details, count in [(cases, 8), (rooms, 3)]:
        grouped = details.groupby(KEY).size()
        require(grouped.index.equals(a.index) and grouped.eq(count).all(), 'Invalid detail coverage')
    require(len(config_summary) == len(MATRIX) * len(phase.COHORTS) * len(stats.SCENARIOS) * len(phase.POLICIES),
            'Configuration summary coverage mismatch')
    require(config_summary.n_attempted.sum() == len(summary) and config_summary.n_failed.eq(0).all()
            and config_summary.n_complete_pairs.eq(config_summary.n_attempted).all(), 'Incomplete configuration summary')
    n = len(MATRIX)
    require([len(tables[name]) for name in STAT_FILES] ==
            [n*2*2*2*4, n*2*2*4, n*2*2*4, n*3*4, n*3*3*2*4, len(summary)//2], 'Statistics coverage mismatch')
    return f'{len(summary)} summaries and diagnostics, {len(cases)} case rows, {len(rooms)} room rows and six statistical tables.'


def check_solver(summary, manifest):
    require(summary.run_status.eq('success').all() and summary.pair_complete.all()
            and summary.failure_reason.isna().all() and summary.failure_stage.isna().all()
            and manifest['n_failed'] == 0 and manifest['n_complete_pairs'] == len(summary)//2, 'Failed or incomplete runs')
    fixed = summary.loc[summary.allocation_mode.eq('fixed')]
    optimal = summary.loc[summary.allocation_mode.eq('optimised')]
    require(optimal.solver_status.eq('optimal').all() and optimal.solver_status_code.eq(0).all()
            and optimal.mip_gap.between(0, 1e-8).all() and np.isfinite(optimal.dual_bound).all()
            and np.isfinite(optimal.solve_seconds).all() and optimal.solve_seconds.gt(0).all(), 'Invalid MILP diagnostics')
    require(fixed.solver_status.eq('not_run').all() and fixed.schedule_source.eq('historical_lambda_zero').all()
            and fixed[['solver_status_code', 'mip_gap', 'dual_bound']].isna().all().all()
            and fixed.solve_seconds.eq(0).all(), 'Fixed allocation reports a solve')
    return f'{len(optimal)} certified optimal solves, max MIP gap {optimal.mip_gap.max():.3g}. {len(fixed)} fixed replays.'


def check_fixed(cases, archives, field):
    n = 0
    for cohort, archive in zip(phase.COHORTS, archives):
        rows = cases.loc[cases.cohort.eq(cohort) & cases.configuration.eq('allocation_fixed')]
        saved = pd.read_csv(archive / 'case_results_PRIVATE.csv', dtype={'case_id': str, 'list_id': str})
        saved = saved.loc[saved.risk_lambda.eq(0) & saved.list_id.isin(rows.list_id)]
        key = ['scenario', 'list_id', 'case_id']
        a, b = aligned(rows, saved, [*key, 'policy'])
        require(a[field].eq(b[field]).all() and a.reset_index().groupby(key)[field].nunique().eq(1).all(),
                f'{cohort}: {field} differs from the archive or between buffer policies')
        n += len(a)
    return f'{n} fixed-policy case rows match the shared λ=0 archive for {field}.'


def check_timing(cases, rooms, summary, *, actual):
    planned_or_actual = 'actual' if actual else 'planned'
    finishes = []
    maximum = 0.
    for _, group in cases.sort_values('sequence').groupby(ROOM_KEY):
        require(group.sequence.tolist() == list(range(1, len(group)+1)), 'Invalid room sequence')
        end = 0.
        for row in group.itertuples():
            gap = row.turnover if row.sequence > 1 else 0.
            start = max(row.planned_start, end + gap) if actual else end + gap
            duration = row.actual_duration if actual else row.planned_duration
            end = start + duration
            expected = [start, end]
            observed = [getattr(row, f'{planned_or_actual}_start'), getattr(row, f'{planned_or_actual}_end')]
            if actual:
                expected.append(start - row.planned_start)
                observed.append(row.start_delay)
            maximum = max(maximum, compare(observed, expected))
        finishes.append({**{key: group[key].iloc[0] for key in ROOM_KEY}, 'finish': end})
    a, b = aligned(rooms, pd.DataFrame(finishes), ROOM_KEY)
    maximum = max(maximum, compare(a[f'{planned_or_actual}_finish'], b.finish))
    maximum = max(maximum, compare(a[f'{planned_or_actual}_overtime'], (b.finish - 480).clip(lower=0)))
    maximum = max(maximum, compare(a[f'{planned_or_actual}_unused_capacity'], (480 - b.finish).clip(lower=0)))
    if actual:
        metrics = cases.groupby(KEY).agg(total_start_delay=('start_delay', 'sum'),
                                         mean_actual_start=('actual_start', 'mean'))
        metrics['total_actual_overtime'] = rooms.groupby(KEY).actual_overtime.sum()
        metrics['actual_makespan'] = rooms.groupby(KEY).actual_finish.max()
        maximum = max(maximum, compare(summary.set_index(KEY).loc[metrics.index, stats.METRICS], metrics[stats.METRICS]))
    return f'{len(cases)} {planned_or_actual} case timings and {len(rooms)} room finishes checked. Max delta {maximum:.3g} min.'


def check_balance(summary, cases, rooms):
    a = summary.set_index(KEY).sort_index()
    finishes = rooms.pivot(index=KEY, columns='room_id', values='planned_finish').loc[a.index]
    expected = ((finishes-480).clip(lower=0).sum(axis=1) + .25*(480-finishes).clip(lower=0).sum(axis=1)
                + .5*finishes.max(axis=1) + a.balance_weight*(finishes.max(axis=1)-finishes.min(axis=1)))
    max_objective_error = compare(a.objective, expected)
    subset = cases.loc[cases.configuration.str.startswith('balance_') | cases.configuration.eq('baseline')]
    for key, group in subset.groupby(KEY):
        durations = group.planned_duration.tolist()
        weight = a.at[key, 'balance_weight']
        optimum = optimizer_tests.brute(durations, 3, balance_weight=weight)
        max_objective_error = max(max_objective_error, compare(a.at[key, 'objective'], optimum))
    return f'{len(a)} reconstructed objectives and {subset.groupby(KEY).ngroups} enumerated optima. Max delta {max_objective_error:.3g}.'


def check_budget(summary, cases, rooms, *, workload):
    runs = summary.set_index(KEY).sort_index()
    grouped = cases.groupby(KEY)
    if workload:
        finish = rooms.groupby(KEY).planned_finish.sum()
        expected = grouped.planned_duration.sum() + 5*runs.turnover
        delta = max(compare(finish, expected), compare(runs.total_planned_workload, expected))
        compare(finish.xs('fixed', level='policy'), finish.xs('case_specific', level='policy'))
        p50_load = grouped.p50.sum() + 5*runs.turnover
        compare(runs.predicted_workload, p50_load)
        compare(runs.predicted_load_ratio, p50_load/1440)
        compare(runs.baseline_predicted_workload, grouped.p50.sum()+100)
        compare(runs.baseline_load_ratio, (grouped.p50.sum()+100)/1440)
        labels = pd.cut(p50_load/1440, [-np.inf, .8, 1., 1.2, np.inf],
                        labels=['below_ordinary', 'ordinary', 'overloaded', 'above_overloaded'])
        labels = labels.astype(object).mask(p50_load/1440 == .8, 'ordinary')
        original = runs.index.get_level_values('scenario')
        require(runs.adjusted_scenario.eq(labels).all() and runs.scenario_changed.eq(labels.ne(original)).all()
                and not runs.loc[runs.turnover.eq(20), 'scenario_changed'].any(), 'Incorrect scenario migration')
    else:
        budget = grouped.buffer.sum()
        expected_by_case = .4*(cases.p90-cases.p50)
        expected = expected_by_case.groupby([cases[key] for key in KEY]).transform('mean')
        expected = expected.where(cases.policy.eq('fixed'), expected_by_case)
        delta = max(compare(cases.buffer, expected), compare(cases.planned_duration, cases.p50+expected),
                    compare(runs.total_buffer, budget))
        compare(budget.xs('fixed', level='policy'), budget.xs('case_specific', level='policy'))
    label = 'workloads and scenario migrations' if workload else 'case buffers and matched budgets'
    return f'{len(summary)//2} pairs checked for {label}. Max delta {delta:.3g} min.'


def check_case_membership(cases, lists):
    reference = pd.concat([table.assign(cohort=cohort) for cohort, table in lists.items()]).rename(
        columns={'LOG_ID': 'case_id', 'P50': 'frozen_p50', 'P90': 'frozen_p90'})
    keys = ['cohort', 'list_id', 'scenario', 'case_id']
    merged = cases.merge(reference[[*keys, 'frozen_p50', 'frozen_p90']], on=keys, how='left', validate='many_to_one')
    require(merged.frozen_p50.notna().all() and merged.groupby(KEY).case_id.nunique().eq(8).all(),
            'Smoke changed a frozen list or original scenario')
    compare(merged[['p50', 'p90']], merged[['frozen_p50', 'frozen_p90']])
    return f'{len(cases)} rows match the frozen cases, predictions and original scenarios.'


def check_source(data, predictions, list_folders, archives, cases, lists, manifest):
    membership = pd.read_csv(data, usecols=['LOG_ID', 'SPLIT'], dtype=str)
    validation_ids = set(membership.loc[membership.SPLIT.eq('validation'), 'LOG_ID'])
    require(set(cases.case_id) <= validation_ids and cases.split.eq('validation').all()
            and manifest['split'] == 'validation', 'A nonvalidation case or split was used')
    require(set(pd.read_csv(predictions, usecols=['LOG_ID'], dtype=str).LOG_ID) == validation_ids,
            'Prediction IDs do not match the validation split')
    require(phase.sha(data) == manifest['cohort_sha256'] and phase.sha(predictions) == manifest['prediction_sha256'],
            'Smoke data or prediction hash mismatch')
    for cohort, folder, archive in zip(phase.COHORTS, list_folders, archives):
        source = manifest['cohorts'][cohort]
        require(source['case_list_manifest_sha256'] == phase.sha(folder/'manifest.json')
                and source['case_lists_sha256'] == phase.sha(folder/'case_lists_PRIVATE.csv')
                and source['historical_manifest_sha256'] == phase.sha(archive/'manifest.json')
                and all(phase.sha(archive/name) == digest for name, digest in source['historical_outputs'].items())
                and set(lists[cohort].LOG_ID) <= validation_ids, f'{cohort}: smoke provenance mismatch')
    actual = pd.read_csv(data, usecols=['LOG_ID', 'SPLIT', 'OR_DURATION_MIN'], dtype={'LOG_ID': str})
    actual = actual.loc[actual.SPLIT.eq('validation')].set_index('LOG_ID').OR_DURATION_MIN
    compare(cases.actual_duration, cases.case_id.map(actual))
    return 'Input, frozen list and historical output SHA-256 hashes verified. All predictions and replay outcomes use validation IDs.'


def check_patients(data, predictions, lists):
    patients = phase.loader.load_pool(data, predictions).set_index('LOG_ID').MRN
    sets = [patients.loc[table.LOG_ID] for table in lists.values()]
    require(all(len(ids) == 800 and ids.is_unique for ids in sets), 'Patient reuse or cohort size mismatch')
    require(set(sets[0]).isdisjoint(sets[1]), 'Patient overlap between cohorts')
    return '800 unique patients per frozen cohort, 0 overlap across all 200 frozen lists.'


def check_statistics(summary, tables, *, sensitivity_effect):
    details = tables['paired_list_differences.csv']
    pairs = summary.pivot(index=KEY[:-1], columns='policy', values=stats.METRICS)
    differences = pairs.xs('fixed', axis=1, level='policy') - pairs.xs('case_specific', axis=1, level='policy')
    detail, differences = aligned(details, differences.reset_index(), KEY[:-1])
    if sensitivity_effect:
        baseline = differences.xs('baseline', level='configuration')
        differences = differences - baseline.reindex(differences.index.droplevel('configuration')).set_axis(differences.index)
    prefix = 'sensitivity_effect_' if sensitivity_effect else 'policy_difference_'
    compare(detail[[prefix+metric for metric in stats.METRICS]], differences[stats.METRICS])
    require(detail.pair_complete.all() and detail.in_sensitivity_panel.all(), 'Smoke pair is missing from the statistics panel')
    estimates = tables['sensitivity_effects.csv' if sensitivity_effect else 'paired_statistics.csv']
    rng = np.random.default_rng(42)
    maximum = 0.
    for (cohort, scenario), stratum in differences.groupby(level=['cohort', 'scenario']):
        size = len(stratum) // len(MATRIX)
        draws = rng.integers(0, size, size=(10000, size))
        for configuration in MATRIX:
            current = stratum.xs(configuration, level='configuration').sort_index()
            for metric in stats.METRICS:
                values = current[metric].to_numpy()
                observed = estimates.loc[estimates.cohort.eq(stats.COHORT_LABELS[cohort])
                                         & estimates.scenario.eq(scenario) & estimates.configuration.eq(configuration)
                                         & estimates.metric.eq(metric)]
                require(len(observed) == 1, 'Missing or duplicate statistical estimate')
                row = observed.iloc[0]
                require(row.n_pairs == size and row.bootstrap_draws == 10000 and row.seed == 42 and row.ci_available,
                        'Incorrect statistical denominator or bootstrap settings')
                lo, hi = np.quantile(values[draws].mean(axis=1), [.025, .975])
                maximum = max(maximum, compare([row.mean_difference, row.median_difference, row.ci95_low, row.ci95_high],
                                               [values.mean(), np.median(values), lo, hi]))
                if not sensitivity_effect:
                    wins = (values > 1e-8).sum()
                    losses = (values < -1e-8).sum()
                    compare([row.specific_win_rate, row.fixed_win_rate, row.tie_rate],
                            [wins/size, losses/size, (size-wins-losses)/size])
    return f'{len(details)} list-level rows and {len(estimates)} estimates checked. Max mean, median or CI delta {maximum:.3g} min.'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='New acceptance report and smoke output directory')
    parser.add_argument('--lists-per-scenario', type=int, default=2, help='Frozen lists per cohort and scenario, 2–49')
    args = parser.parse_args()
    require(2 <= args.lists_per_scenario < 50, 'Smoke needs 2–49 lists per scenario for bootstrap intervals')
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    report = Report(output)
    smoke, stat_output = output/'smoke', output/'statistics'
    data = phase.ROOT/'data/processed/master_cohort_v1_with_split.csv'
    predictions = phase.ROOT/'outputs/predictions/lightgbm_P1_scheduling/validation_predictions_PRIVATE.csv'
    list_folders = [phase.SCHEDULING/'case_lists'/cohort for cohort in phase.COHORTS]
    archives = [phase.SCHEDULING/cohort.removeprefix('P1_')/'P1_fine_grid' for cohort in phase.COHORTS]
    for number, script in [('16', 'room_finish'), ('18', 'realised_replay'),
                           ('19', 'buffer_policies'), ('20', 'case_lists')]:
        flags = [] if number == '20' else ['--output', output/'regression']
        report.check(f'Regression {number}', lambda: run_cli(output, f'{number}_validate_{script}.py', *flags))
    report.check('Regression 22 and synthetic statistics', lambda: run_cli(
        output, '24_validate_sensitivity_statistics.py', '-v'))
    report.check('Smoke execution', lambda: run_cli(output, '24_sensitivity_analysis.py', '--smoke',
                 '--smoke-lists-per-scenario', args.lists_per_scenario, '--quiet', '--output', smoke))
    report.check('Statistics execution', lambda: run_cli(output, '24_evaluate_sensitivity.py',
                 '--input', smoke, '--output', stat_output), ready=(smoke/'manifest.json').is_file())
    verified = {}

    def load_outputs():
        verified['smoke'], verified['manifest'] = read_tables(smoke, SMOKE_FILES)
        verified['stats'], verified['stat_manifest'] = read_tables(stat_output, STAT_FILES)
        require(phase.sha(smoke/'manifest.json') == verified['stat_manifest']['source_manifest_sha256']
                and phase.sha(smoke/'experiment_summary.csv') == verified['stat_manifest']['source_summary_sha256'],
                'Statistics manifest does not match smoke inputs')
        return 'Both output inventories and all table hashes match their manifests.'

    if report.check('Artifact integrity', load_outputs, ready=all((p/'manifest.json').is_file()
                                                                    for p in (smoke, stat_output))):
        summary, cases, rooms, configurations, diagnostics = (verified['smoke'][name] for name in SMOKE_FILES)
        manifest, tables = verified['manifest'], verified['stats']
        lists = {cohort: pd.read_csv(folder/'case_lists_PRIVATE.csv', dtype={'LOG_ID': str, 'list_id': str})
                 for cohort, folder in zip(phase.COHORTS, list_folders)}
        checks = [
            ('Baseline Reproduction', lambda: check_baseline(summary, cases, rooms, archives)),
            ('Turnover Consistency', lambda: check_timing(cases, rooms, summary, actual=True)),
            ('Balance Weight Validation', lambda: check_balance(summary, cases, rooms)),
            ('Fixed Assignment', lambda: check_fixed(cases, archives, 'room_id')),
            ('Fixed Sequence', lambda: check_fixed(cases, archives, 'sequence')),
            ('Planned Start Reconstruction', lambda: check_timing(cases, rooms, summary, actual=False)),
            ('Matched Buffer Budget', lambda: check_budget(summary, cases, rooms, workload=False)),
            ('Matched Workload and scenario migration', lambda: check_budget(summary, cases, rooms, workload=True)),
            ('Cohort Integrity', lambda: check_case_membership(cases, lists)),
            ('Patient Overlap', lambda: check_patients(data, predictions, lists)),
            ('Configuration Completeness', lambda: check_configuration(summary, lists, args.lists_per_scenario, manifest)),
            ('Paired Statistics', lambda: check_statistics(summary, tables, sensitivity_effect=False)),
            ('Sensitivity Effect', lambda: check_statistics(summary, tables, sensitivity_effect=True)),
            ('Validation-only and source provenance', lambda: check_source(
                data, predictions, list_folders, archives, cases, lists, manifest)),
            ('Output Completeness', lambda: check_output(summary, cases, rooms, diagnostics, configurations, tables)),
            ('Solver Status', lambda: check_solver(summary, manifest)),
        ]
        for name, function in checks:
            report.check(name, function)
    else:
        report.check('Smoke acceptance checks', lambda: None, ready=False)
    return report.write()


if __name__ == '__main__':
    raise SystemExit(main())
