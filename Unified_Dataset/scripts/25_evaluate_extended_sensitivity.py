"""Evaluate the Phase 25 sensitivity experiment on the frozen validation lists."""
import argparse
from dataclasses import asdict
import importlib
import json
from pathlib import Path
import tempfile

import numpy as np
import pandas as pd

extended = importlib.import_module('25_extended_sensitivity')
stats = importlib.import_module('24_evaluate_sensitivity')
phase = extended.phase
require, sha = extended.require, extended.sha
KEY = extended.KEY
CONFIGS = tuple(config.configuration for config in extended.CONFIGURATIONS)
STANDARDISED = extended.OVERTIME_480
METRICS = (*stats.METRICS, STANDARDISED)
TABLES = (extended.SUMMARY, extended.CASES, extended.ROOMS, extended.DIAGNOSTICS,
          'configuration_summary.csv', 'scenario_migrations.csv')


def verify_archive_rows(tables, archive):
    for name, key in ((extended.SUMMARY, KEY), (extended.DIAGNOSTICS, KEY),
                      (extended.CASES, extended.CASE_KEY), (extended.ROOMS, extended.ROOM_KEY)):
        old = archive[name].set_index(key).sort_index()
        baseline = tables[name].loc[tables[name].configuration.eq('baseline')].set_index(key).sort_index()
        require(baseline.index.equals(old.index), f'Unexpected archived baseline keys: {name}')
        require(baseline.schedule_source.eq(extended.ARCHIVE_SOURCE).all(), f'Incorrect baseline execution source: {name}')
        expected = old
        if name in (extended.SUMMARY, extended.DIAGNOSTICS):
            expected = old.drop(columns='schedule_source').rename(
                columns={field: f'archived_{field}' for field in extended.SOLVER_FIELDS})
        pd.testing.assert_frame_equal(baseline[expected.columns], expected, check_dtype=False,
                                      check_exact=False, rtol=0, atol=1e-8, obj=f'Archived baseline {name}')


def verify_solver_rows(rows, diagnostics, manifest):
    keys = [*KEY, 'schedule_source', 'run_status', 'failure_stage', 'failure_reason', *extended.SOLVER_FIELDS]
    left, right = (table[keys].set_index(KEY).sort_index() for table in (rows, diagnostics))
    pd.testing.assert_frame_equal(left, right, check_dtype=False, obj='Run diagnostics')
    counts = rows.schedule_source.value_counts().to_dict()
    require(counts == manifest['execution_counts'], 'Execution source counts differ from manifest')
    solved = rows.schedule_source.eq(extended.MILP_SOURCE)
    success = rows.run_status.eq('success')
    quality = rows.loc[solved & success]
    require(quality.solver_status.eq('optimal').all() and quality.solver_status_code.eq(0).all()
            and quality.mip_gap.between(0, 1e-8).all() and np.isfinite(quality.dual_bound).all()
            and np.isfinite(quality.solve_seconds).all() and quality.solve_seconds.gt(0).all(),
            'Successful MILP row lacks certified diagnostics')
    require(rows.loc[~solved, 'solve_seconds'].eq(0).all(), 'Non-MILP run reports solve time')
    require(rows.loc[~success, 'failure_reason'].astype('string').fillna('').str.strip().ne('').all()
            and rows.loc[~success, 'failure_stage'].isin(['optimise', 'replay']).all(), 'Missing failed-run diagnostic')
    require(rows.loc[~solved & ~success, 'failure_stage'].eq('replay').all(), 'Non-MILP run reports a solve failure')


def verify_overtime(rows, rooms):
    extended.equal_minutes(rooms.actual_overtime_480, (rooms.actual_finish - 480).clip(lower=0),
                           'Invalid room overtime at the 480-minute threshold')
    for field, room_field in [('total_actual_overtime', 'actual_overtime'), (STANDARDISED, 'actual_overtime_480')]:
        totals = rooms.groupby(KEY)[room_field].sum()
        actual = rows.loc[rows.run_status.eq('success')].set_index(KEY)[field].sort_index()
        require(actual.index.equals(totals.index), f'Incorrect room/run linkage for {field}')
        extended.equal_minutes(actual, totals, f'Incorrect aggregate {field}')
    baseline = rows.loc[rows.configuration.eq('baseline')]
    extended.equal_minutes(baseline[STANDARDISED], baseline.total_actual_overtime, 'Baseline overtime differs at 480')


def verify_migrations(rows, migrations):
    fields = [*extended.LIST_KEY, 'configuration', 'capacity', 'adjusted_scenario', 'scenario_transition',
              'predicted_load_ratio']
    expected = rows[fields].drop_duplicates()
    require(not expected.duplicated([*extended.LIST_KEY, 'configuration']).any(), 'Policy-specific workload migration')
    key = [*extended.LIST_KEY, 'configuration']
    pd.testing.assert_frame_equal(expected.set_index(key).sort_index(), migrations[fields].set_index(key).sort_index(),
                                  check_dtype=False, obj='Workload migrations')
    load = rows.total_p50 + rows.turnover * (rows.n_cases - phase.ROOMS)
    ratio = load / (phase.ROOMS * rows.capacity)
    bands = np.select([ratio < .8, ratio <= 1., ratio <= 1.2],
                      ['below_ordinary', 'ordinary', 'overloaded'], default='above_overloaded')
    extended.equal_minutes(rows.predicted_workload, load, 'Incorrect predicted workload')
    extended.equal_minutes(rows.predicted_load_ratio, ratio, 'Incorrect adjusted load ratio')
    require(rows.adjusted_scenario.eq(bands).all() and
            rows.scenario_transition.eq(rows.scenario + ' -> ' + rows.adjusted_scenario).all()
            and rows.scenario_changed.eq(rows.scenario.ne(rows.adjusted_scenario)).all(), 'Incorrect migration labels')


def load(folder, archive_root, data, predictions, list_folders):
    manifest = extended.verified_manifest(folder)
    require(set(manifest['outputs']) == set(TABLES) and set(manifest['rows']) == set(TABLES),
            'Unexpected Phase 25 output inventory')
    require(all(manifest[field] == value for field, value in
                dict(split='validation', model=phase.MODEL, risk_lambda=phase.LAMBDA, rooms=phase.ROOMS,
                     design='OFAT', interpretation='exploratory', patient_overlap=0,
                     descriptive_overtime_threshold=480.).items()), 'Unexpected Phase 25 protocol')
    require(manifest['configurations'] == [asdict(c) for c in extended.CONFIGURATIONS]
            and manifest['experiments'] == extended.EXPERIMENTS, 'Unexpected five-configuration matrix')
    require(manifest['cohort_sha256'] == sha(data) and manifest['prediction_sha256'] == sha(predictions),
            'Phase 25 input hash mismatch')

    inputs, frozen, archive, assignments, provenance = extended.load_archive(archive_root, data, predictions, list_folders)
    require(provenance == manifest['phase24_archive'], 'Phase 25 archived baseline provenance differs')
    require(manifest['mode'] in ('smoke', 'full'), 'Unknown Phase 25 source mode')
    limit = manifest['smoke_lists_per_scenario']
    if manifest['mode'] == 'smoke':
        require(type(limit) is int and 1 <= limit < 50, 'Invalid Phase 25 smoke sample size')
        _, frozen, archive = extended.smoke_subset(inputs, frozen, archive, limit)
    else:
        require(limit is None, 'Unexpected smoke sample size for full experiment')

    tables = {}
    for name in TABLES:
        table = pd.read_csv(folder / name, dtype={'list_id': str, 'case_id': str})
        require(len(table) == manifest['rows'][name], f'Phase 25 row count mismatch: {name}')
        tables[name] = table
    rows = tables[extended.SUMMARY]
    require(len(rows) == manifest['n_attempted'] and rows.run_status.eq('failed').sum() == manifest['n_failed'],
            'Phase 25 attempt or failure count mismatch')
    require(rows.model.eq(phase.MODEL).all() and rows.split.eq('validation').all()
            and rows.risk_lambda.eq(phase.LAMBDA).all(), 'Unexpected model, split or risk lambda in experiment rows')
    extended.verify_run(tables, frozen, assignments)
    verify_archive_rows(tables, archive)
    verify_solver_rows(rows, tables[extended.DIAGNOSTICS], manifest)
    verify_overtime(rows, tables[extended.ROOMS])
    migrations = tables['scenario_migrations.csv']
    verify_migrations(rows, migrations)
    return rows, migrations, manifest


def migration_summary(lists):
    pooled = lists.assign(cohort='equal_cohort_average')
    by_cohort = pd.concat([lists.assign(cohort=lists.cohort.map(stats.COHORT_LABELS)), pooled], ignore_index=True)
    keys = ['cohort', 'scenario', 'configuration', 'capacity']
    summary = (by_cohort.assign(scenario_changed=by_cohort.scenario.ne(by_cohort.adjusted_scenario))
               .groupby([*keys, 'adjusted_scenario', 'scenario_transition', 'scenario_changed'])
               .agg(n_lists=('list_id', 'size'), mean_predicted_load_ratio=('predicted_load_ratio', 'mean')).reset_index())
    summary['n_original_scenario_lists'] = summary.groupby(keys).n_lists.transform('sum')
    summary['share_of_original_scenario'] = summary.n_lists / summary.n_original_scenario_lists
    return summary


def evaluate(rows, migrations, expected_pairs):
    tables = stats.evaluate(rows, expected_pairs, configurations=CONFIGS, metrics=METRICS,
                            common_policy_panel=True, absolute_changes=True)
    overtime = []
    capacity = extended.EXPERIMENTS['capacity']
    for name, effect in [('paired_statistics.csv', 'policy'), ('sensitivity_effects.csv', 'sensitivity'),
                         ('absolute_operational_changes.csv', 'absolute')]:
        table = tables[name]
        overtime.append(table.loc[table.metric.eq(STANDARDISED) & table.configuration.isin(capacity)].assign(effect=effect))
    aggregate = tables['cohort_comparison.csv']
    aggregate = aggregate.loc[aggregate.scenario.eq('equal_scenario_average') | aggregate.cohort.eq('equal_cohort_average')]
    standardised = aggregate.loc[aggregate.metric.eq(STANDARDISED) & aggregate.configuration.isin(capacity)].copy()
    standardised['policy'] = standardised.effect.str.extract(r'^absolute_(.+)$', expand=False)
    standardised['effect'] = standardised.effect.str.replace(r'^absolute_.+$', 'absolute', regex=True)
    overtime.append(standardised)
    tables['standardised_overtime_statistics.csv'] = pd.concat(overtime, ignore_index=True).assign(
        overtime_threshold_minutes=480, interpretation='descriptive_supplement')
    for name, table in tables.items():
        if 'metric' in table and name != 'standardised_overtime_statistics.csv':
            tables[name] = table.loc[table.metric.ne(STANDARDISED)].reset_index(drop=True)
    detail = tables['paired_list_differences.csv']
    supplemental_columns = [column for column in detail if column.endswith(STANDARDISED)]
    detail.loc[~detail.configuration.isin(capacity), supplemental_columns] = np.nan
    detail['in_analysis_panel'] = detail.in_sensitivity_panel
    detail['absolute_change_direction'] = stats.ABSOLUTE_DIRECTION
    tables['workload_migration_summary.csv'] = migration_summary(migrations)
    return tables


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True, help='Phase 25 experiment output directory')
    parser.add_argument('--output', type=Path, required=True, help='New statistics output directory')
    parser.add_argument('--phase24', type=Path, default=phase.SCHEDULING / 'sensitivity')
    parser.add_argument('--data', type=Path, default=phase.ROOT / 'data/processed/master_cohort_v1_with_split.csv')
    parser.add_argument('--predictions', type=Path, default=phase.ROOT /
                        'outputs/predictions/lightgbm_P1_scheduling/validation_predictions_PRIVATE.csv')
    parser.add_argument('--expanded-lists', type=Path, default=phase.SCHEDULING / 'case_lists/P1_expanded')
    parser.add_argument('--independent-lists', type=Path, default=phase.SCHEDULING / 'case_lists/P1_independent')
    args = parser.parse_args()
    require(not args.output.exists() and not any(args.output.resolve().is_relative_to(folder.resolve())
                for folder in (args.input, args.phase24)), 'Use a new output directory outside both input archives')
    rows, migrations, source = load(args.input, args.phase24, args.data, args.predictions,
                                    (args.expanded_lists, args.independent_lists))
    tables = evaluate(rows, migrations, source['n_complete_pairs'])
    manifest = dict(status='exploratory_validation_only', mode=source['mode'], configurations=list(CONFIGS),
                    seed=stats.SEED, bootstrap_draws=stats.N_BOOT, ci_method=stats.CI_METHOD,
                    fixed_minus_case_specific=stats.POLICY_DIRECTION, sensitivity_direction=stats.SENSITIVITY_DIRECTION,
                    absolute_direction=stats.ABSOLUTE_DIRECTION, workload_direction=stats.WORKLOAD_DIRECTION,
                    sample_definition=stats.COMMON_PANEL, aggregate_weights='equal cohorts and original scenarios',
                    standardised_overtime=dict(threshold_minutes=480, configurations=extended.EXPERIMENTS['capacity'],
                                              interpretation='descriptive_supplement'),
                    source_manifest_sha256=sha(args.input / 'manifest.json'), source_outputs=source['outputs'],
                    phase24_archive=source['phase24_archive'], cohort_sha256=source['cohort_sha256'],
                    prediction_sha256=source['prediction_sha256'],
                    module_sha256={Path(file).stem: sha(file) for file in
                                   (__file__, stats.__file__, stats.evaluation.__file__, extended.__file__)})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp:
        stage = Path(tmp) / 'statistics'
        stage.mkdir()
        for name, table in tables.items():
            table.to_csv(stage / name, index=False)
        manifest['rows'] = {name: len(table) for name, table in tables.items()}
        manifest['outputs'] = {name: sha(stage / name) for name in tables}
        (stage / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
        require(not args.output.exists(), 'Statistics output already exists')
        stage.rename(args.output)
    panel = tables['paired_list_differences.csv']
    print(f'{len(rows)} attempts; {source["n_complete_pairs"]} complete pairs; '
          f'{int(panel.in_analysis_panel.sum()) // len(CONFIGS)} complete-panel lists; {args.output}')


if __name__ == '__main__':
    main()
