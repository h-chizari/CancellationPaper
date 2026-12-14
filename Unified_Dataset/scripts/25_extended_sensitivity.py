"""Run Phase 25 capacity and sequencing sensitivity on the frozen P1 validation lists."""
import argparse
from dataclasses import asdict, dataclass
import importlib
import json
import math
from pathlib import Path
import tempfile

import numpy as np
import pandas as pd
import scipy

phase = importlib.import_module('24_sensitivity_analysis')
require, sha = phase.require, phase.sha
KEY = phase.RUN_KEY
LIST_KEY = ['cohort', 'scenario', 'list_id']
CASE_KEY = [*KEY, 'case_id']
ROOM_KEY = [*KEY, 'room_id']
SUMMARY, CASES, ROOMS, DIAGNOSTICS = (
    'experiment_summary.csv', 'case_results_PRIVATE.csv', 'room_results.csv', 'solver_diagnostics.csv',
)
SOLVER_FIELDS = ['solver_status', 'solver_status_code', 'mip_gap', 'dual_bound', 'solve_seconds']
OVERTIME_480 = 'total_actual_overtime_480'
ARCHIVE_SOURCE = 'archived_baseline'
REPLAY_SOURCE = 'reused_optimised_assignment'
MILP_SOURCE = 'milp_solve'


@dataclass(frozen=True)
class Configuration(phase.Configuration):
    capacity: float = phase.CAPACITY
    sequencing: str = 'input_order'


CONFIGURATIONS = (
    Configuration('baseline'),
    Configuration('capacity_420', capacity=420.),
    Configuration('capacity_540', capacity=540.),
    Configuration('sequence_spt', sequencing='spt'),
    Configuration('sequence_lpt', sequencing='lpt'),
)
EXPERIMENTS = {
    'capacity': ['capacity_420', 'baseline', 'capacity_540'],
    'sequencing': ['baseline', 'sequence_spt', 'sequence_lpt'],
}


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def verified_manifest(folder):
    manifest = read_json(folder / 'manifest.json')
    for name, digest in manifest['outputs'].items():
        require(Path(name).name == name and sha(folder / name) == digest, f'Archive hash mismatch: {name}')
    return manifest


def load_archive(root, data, predictions, list_folders):
    experiment = root / 'experiment'
    manifest = verified_manifest(experiment)
    statistics = verified_manifest(root / 'statistics')
    preflight = read_json(root / 'preflight.json')
    require(statistics['source_manifest_sha256'] == sha(experiment / 'manifest.json')
            and statistics['source_summary_sha256'] == sha(experiment / SUMMARY), 'Broken Phase 24 statistics lineage')
    require(all(read_json(root / name)['status'] == 'passed' for name in
                ('preflight.json', 'integrity.json', 'statistics_integrity.json')), 'Phase 24 archive has not passed acceptance')
    require(all(manifest[field] == value for field, value in
                dict(model=phase.MODEL, split='validation', risk_lambda=phase.LAMBDA, rooms=phase.ROOMS,
                     capacity=phase.CAPACITY, design='OFAT', mode='full', patient_overlap=0,
                     n_attempted=3200, n_complete_pairs=1600, n_failed=0).items()), 'Unexpected Phase 24 archive protocol')
    require(manifest['configurations'] == [asdict(c) for c in phase.CONFIGURATIONS],
            'Unexpected Phase 24 configuration matrix')
    historical_code = preflight['working_tree_sha256']
    require(manifest['runner_sha256'] == historical_code['24_sensitivity_analysis']
            and all(historical_code[name] == digest for name, digest in manifest['module_sha256'].items()),
            'Phase 24 archived code records disagree')
    require(manifest['cohort_sha256'] == sha(data) and manifest['prediction_sha256'] == sha(predictions),
            'Current inputs differ from the Phase 24 archive')
    require({SUMMARY, CASES, ROOMS, DIAGNOSTICS} <= manifest['outputs'].keys(), 'Required archive table is not hashed')

    pool = phase.loader.load_pool(data, predictions).set_index('LOG_ID')
    inputs, frozen, patient_sets = {}, [], []
    for cohort, folder in zip(phase.COHORTS, list_folders, strict=True):
        lm, lists, outcomes = phase.experiments.load_inputs(data, predictions, folder)
        source = manifest['cohorts'][cohort]
        require(all(lm[field] == value for field, value in
                    dict(model=phase.MODEL, rooms=phase.ROOMS, capacity=phase.CAPACITY, turnover=phase.BASE_TURNOVER,
                         n_lists=50, n_cases=8).items()), f'Unexpected frozen list settings: {cohort}')
        require(source['case_list_manifest_sha256'] == sha(folder / 'manifest.json')
                and source['case_lists_sha256'] == lm['case_lists_sha256'], f'Archive list lineage mismatch: {cohort}')
        patients = set(pool.loc[lists.LOG_ID, 'MRN'])
        require(len(patients) == source['patients'] == len(lists) == 800, f'Patient reuse or missing patient: {cohort}')
        patient_sets.append(patients)
        inputs[cohort] = (lists, outcomes, {})
        frozen.append(lists.rename(columns={'LOG_ID': 'case_id'}).assign(
            cohort=cohort, observed_duration=lists.LOG_ID.map(outcomes)))
    require(patient_sets[0].isdisjoint(patient_sets[1]), 'Patient overlap between cohorts')
    reference = pd.concat(frozen, ignore_index=True)
    archive = {}
    for name in (SUMMARY, CASES, ROOMS, DIAGNOSTICS):
        rows = pd.read_csv(experiment / name, dtype={'case_id': str, 'list_id': str})
        require(len(rows) == manifest['rows'][name], f'Phase 24 source row count mismatch: {name}')
        archive[name] = rows.loc[rows.configuration.eq('baseline')].copy()
    assignments = verify_baseline(archive, reference)
    provenance = dict(experiment_manifest_sha256=sha(experiment / 'manifest.json'),
                      statistics_manifest_sha256=sha(root / 'statistics' / 'manifest.json'),
                      preflight_sha256=sha(root / 'preflight.json'), outputs=manifest['outputs'],
                      cohorts=manifest['cohorts'], code_sha256=historical_code,
                      base_git_commit=preflight['base_git_commit'],
                      dependency_versions={name: manifest[name] for name in
                                           ('numpy_version', 'scipy_version', 'pandas_version')})
    return inputs, reference, archive, assignments, provenance


def match_index(table, keys, expected, label):
    index = pd.MultiIndex.from_frame(table[keys])
    require(index.is_unique and len(index) == len(expected) and set(index) == set(expected),
            f'{label}: missing, extra or duplicate keys')


def equal_minutes(actual, expected, label):
    require(np.allclose(actual, expected, rtol=0, atol=1e-7), label)


def verify_baseline(archive, frozen):
    summary, cases, rooms, diagnostics = (archive[name] for name in (SUMMARY, CASES, ROOMS, DIAGNOSTICS))
    lists = list(frozen[LIST_KEY].drop_duplicates().itertuples(index=False, name=None))
    expected = {(*key, 'baseline', policy) for key in lists for policy in phase.POLICIES}
    require(len(expected) == 400, 'Expected 400 archived baseline runs')
    match_index(summary, KEY, expected, 'Phase 24 baseline summary')
    match_index(diagnostics, KEY, expected, 'Phase 24 baseline diagnostics')
    for table in (summary, cases, rooms, diagnostics):
        require(all(table[field].eq(value).all() for field, value in
                    dict(model=phase.MODEL, split='validation', risk_lambda=phase.LAMBDA, turnover=phase.BASE_TURNOVER,
                         balance_weight=phase.BASE_BALANCE, allocation_mode='optimised').items()),
                'Unexpected baseline row protocol')
    source = summary.set_index(KEY).sort_index()
    diagnostic = diagnostics.set_index(KEY).sort_index()
    require(source[diagnostic.columns].equals(diagnostic), 'Archived baseline diagnostics differ from summary')
    require(source.pair_complete.eq(True).all() and source.run_status.eq('success').all()
            and source.solver_status.eq('optimal').all() and source.solver_status_code.eq(0).all()
            and source.mip_gap.between(0, 1e-8).all() and np.isfinite(source.dual_bound).all(),
            'Archived baseline is not complete and optimal')
    require(np.isfinite(source[list(phase.ACTUAL_METRICS)].to_numpy()).all()
            and source[list(phase.ACTUAL_METRICS)].ge(0).all().all(), 'Invalid archived replay metric')

    expected_cases = {(*key, 'baseline', policy, case_id)
                      for *key, case_id in frozen[[*LIST_KEY, 'case_id']].itertuples(index=False, name=None)
                      for policy in phase.POLICIES}
    match_index(cases, CASE_KEY, expected_cases, 'Phase 24 baseline cases')
    match_index(rooms, ROOM_KEY, {(*key, room) for key in expected for room in range(1, phase.ROOMS + 1)},
                'Phase 24 baseline rooms')
    frozen_key = [*LIST_KEY, 'case_id']
    cases = cases.merge(frozen, on=frozen_key, validate='many_to_one')
    equal_minutes(cases[['p50', 'p90', 'actual_duration']], cases[['P50', 'P90', 'observed_duration']],
                  'Archived case predictions or observed durations differ from frozen inputs')
    case_buffer = phase.LAMBDA * (cases.P90 - cases.P50)
    average_buffer = case_buffer.groupby([cases[k] for k in KEY]).transform('mean')
    expected_buffer = case_buffer.where(cases.policy.eq('case_specific'), average_buffer)
    equal_minutes(cases.buffer, expected_buffer, 'Archived buffers differ from policy formula')
    equal_minutes(cases.planned_duration, cases.P50 + expected_buffer, 'Archived planned durations differ')

    ordered = cases.sort_values('sequence')
    groups = ordered.groupby(ROOM_KEY)
    require(set(groups.groups) == set(rooms[ROOM_KEY].itertuples(index=False, name=None))
            and ordered.sequence.eq(groups.cumcount() + 1).all()
            and groups.case_order.diff().dropna().gt(0).all(), 'Invalid archived room or input order')
    room_index = rooms.set_index(ROOM_KEY).sort_index()
    equal_minutes(room_index.n_cases, groups.size(), 'Archived room case counts differ')
    equal_minutes(room_index.planned_finish, groups.planned_duration.sum() + 20 * (groups.size() - 1),
                  'Archived finish differs from assigned workload')
    equal_minutes(room_index.actual_overtime, (room_index.actual_finish - phase.CAPACITY).clip(lower=0),
                  'Invalid archived actual overtime')
    grouped = cases.groupby(KEY)
    for field, expected_values in {
        'total_p50': grouped.p50.sum(), 'total_buffer': grouped.buffer.sum(),
        'total_planned_duration': grouped.planned_duration.sum(),
        'total_planned_workload': rooms.groupby(KEY).planned_finish.sum(),
        'total_actual_overtime': rooms.groupby(KEY).actual_overtime.sum(),
        'total_start_delay': grouped.start_delay.sum(), 'mean_actual_start': grouped.actual_start.mean(),
        'actual_makespan': rooms.groupby(KEY).actual_finish.max(),
    }.items():
        equal_minutes(source[field], expected_values, f'Archived baseline summary mismatch: {field}')
    paired = source[list(phase.BUDGET_FIELDS)].unstack('policy')
    equal_minutes(paired.xs('fixed', axis=1, level='policy'), paired.xs('case_specific', axis=1, level='policy'),
                  'Archived policy budgets or workload differ')
    return {(cohort, list_id, policy): tuple(tuple(room.case_id) for _, room in group.groupby('room_id', sort=True))
            for (cohort, list_id, policy), group in ordered.groupby(['cohort', 'list_id', 'policy'])}


def smoke_subset(inputs, reference, archive, limit):
    selected = (reference[LIST_KEY].drop_duplicates().sort_values(LIST_KEY)
                .groupby(['cohort', 'scenario']).head(limit))
    subset = {}
    for cohort, (lists, actual, assignments) in inputs.items():
        keep = selected.loc[selected.cohort.eq(cohort), 'list_id']
        subset[cohort] = (lists.loc[lists.list_id.isin(keep)], actual, assignments)
    return (subset, reference.merge(selected, on=LIST_KEY, validate='many_to_one'),
            {name: rows.merge(selected, on=LIST_KEY, validate='many_to_one') for name, rows in archive.items()})


def combine(archive, fresh, frozen):
    source_keys = ['cohort', 'list_id', 'policy']
    history = archive[DIAGNOSTICS][[*source_keys, *SOLVER_FIELDS]].rename(
        columns={field: f'archived_{field}' for field in SOLVER_FIELDS})
    combined = {}
    for name in (SUMMARY, CASES, ROOMS, DIAGNOSTICS):
        baseline = archive[name].assign(capacity=phase.CAPACITY, sequencing='input_order')
        combined[name] = pd.concat([baseline, fresh[name]], ignore_index=True)
    for name in (SUMMARY, DIAGNOSTICS):
        table = combined[name]
        table['schedule_source'] = table.schedule_source.replace({'milp': MILP_SOURCE})
        table.loc[table.configuration.eq('baseline'), 'schedule_source'] = ARCHIVE_SOURCE
        table = table.merge(history, on=source_keys, validate='many_to_one')
        solved = table.schedule_source.eq(MILP_SOURCE)
        table.loc[solved, [f'archived_{field}' for field in SOLVER_FIELDS]] = None
        table.loc[~solved, 'solver_status'] = 'not_run'
        table.loc[~solved, ['solver_status_code', 'mip_gap', 'dual_bound']] = None
        table.loc[~solved, 'solve_seconds'] = 0.
        table['solver_status_code'] = table.solver_status_code.astype('Int64')
        table['archived_solver_status_code'] = table.archived_solver_status_code.astype('Int64')
        combined[name] = table

    summary, cases, rooms = (combined[name] for name in (SUMMARY, CASES, ROOMS))
    frozen_key = [*LIST_KEY, 'case_id']
    priority = pd.concat([
        phase.order_cases(group, config.sequencing).assign(
            configuration=config.configuration, priority_rank=range(1, len(group) + 1))
        for _, group in frozen.groupby(LIST_KEY) for config in CONFIGURATIONS
    ])
    priority_key = [*frozen_key, 'configuration']
    combined[CASES] = cases.merge(priority[[*priority_key, 'case_order', 'priority_rank']], on=priority_key,
                                 how='left', validate='many_to_one')
    for table in combined.values():
        table['scenario_transition'] = table.scenario.str.cat(table.adjusted_scenario, sep=' -> ')
    for name in (CASES, ROOMS):
        combined[name] = combined[name].merge(summary[[*KEY, 'schedule_source']], on=KEY, validate='many_to_one')
    rooms = combined[ROOMS]
    rooms['actual_overtime_480'] = (rooms.actual_finish - phase.CAPACITY).clip(lower=0)
    overtime = rooms.groupby(KEY).actual_overtime_480.sum().rename(OVERTIME_480)
    summary = summary.join(overtime, on=KEY)
    combined[SUMMARY] = summary
    combined['configuration_summary.csv'] = phase.configuration_summary(
        summary, [name for name in asdict(CONFIGURATIONS[0]) if name != 'configuration'],
        metrics=(*phase.ACTUAL_METRICS, OVERTIME_480))
    migration = summary[['cohort', 'list_id', 'scenario', 'configuration', 'capacity',
                         'adjusted_scenario', 'scenario_transition', 'predicted_load_ratio']].drop_duplicates()
    require(not migration.duplicated([*LIST_KEY, 'configuration']).any(), 'Policy-specific scenario migration')
    combined['scenario_migrations.csv'] = migration
    return combined


def verify_run(tables, frozen, assignments):
    summary, cases, rooms, diagnostics = (tables[name] for name in (SUMMARY, CASES, ROOMS, DIAGNOSTICS))
    expected = {(*key, config.configuration, policy)
                for key in frozen[LIST_KEY].drop_duplicates().itertuples(index=False, name=None)
                for config in CONFIGURATIONS for policy in phase.POLICIES}
    match_index(summary, KEY, expected, 'Phase 25 summary')
    match_index(diagnostics, KEY, expected, 'Phase 25 diagnostics')
    for config in CONFIGURATIONS:
        runs = summary.loc[summary.configuration.eq(config.configuration)]
        expected_source = (ARCHIVE_SOURCE if config.configuration == 'baseline'
                           else REPLAY_SOURCE if config.sequencing != 'input_order' else MILP_SOURCE)
        require(runs.schedule_source.eq(expected_source).all() and runs.capacity.eq(config.capacity).all()
                and runs.sequencing.eq(config.sequencing).all() and runs.turnover.eq(config.turnover).all()
                and runs.balance_weight.eq(config.balance_weight).all()
                and runs.allocation_mode.eq(config.allocation_mode).all(), 'Incorrect Phase 25 execution configuration')
    success = summary.loc[summary.run_status.eq('success')]
    actual_keys = set(success[KEY].itertuples(index=False, name=None))
    case_ids = frozen.groupby(LIST_KEY).case_id.apply(tuple).to_dict()
    match_index(cases, CASE_KEY, {(*key, cid) for key in actual_keys for cid in case_ids[key[:3]]}, 'Phase 25 cases')
    match_index(rooms, ROOM_KEY, {(*key, rid) for key in actual_keys for rid in range(1, phase.ROOMS+1)},
                'Phase 25 rooms')
    require(cases.priority_rank.notna().all()
            and cases.sort_values('sequence').groupby(ROOM_KEY).priority_rank.diff().dropna().gt(0).all(),
            'Room sequence violates the common priority rule')
    sequence = cases.loc[cases.schedule_source.eq(REPLAY_SOURCE)]
    for (cohort, list_id, policy, _), group in sequence.groupby(['cohort', 'list_id', 'policy', 'configuration']):
        rooms_by_id = tuple(set(room.case_id) for _, room in group.groupby('room_id', sort=True))
        require(rooms_by_id == tuple(map(set, assignments[cohort, list_id, policy])),
                'Resequencing changed the policy-specific optimal assignment')
    sequenced_rooms = rooms.loc[rooms.schedule_source.eq(REPLAY_SOURCE)]
    baseline_rooms = rooms.loc[rooms.schedule_source.eq(ARCHIVE_SOURCE)]
    planned = sequenced_rooms.merge(baseline_rooms, on=[*LIST_KEY, 'policy', 'room_id'],
                                    suffixes=('', '_baseline'), validate='many_to_one')
    require(len(planned) == len(sequenced_rooms), 'Resequenced room lacks a matching baseline room')
    equal_minutes(planned.planned_finish, planned.planned_finish_baseline,
                  'Resequencing changed a planned room workload')
    replayed = summary.schedule_source.isin([ARCHIVE_SOURCE, REPLAY_SOURCE])
    require(summary.loc[replayed, 'solver_status'].eq('not_run').all()
            and summary.loc[replayed, ['mip_gap', 'dual_bound', 'solver_status_code']].isna().all().all(),
            'Archived or resequenced run incorrectly reports a new solve')
    equal_minutes(rooms.actual_overtime, (rooms.actual_finish - rooms.capacity).clip(lower=0),
                  'Replay overtime differs from configured capacity')
    paired = summary.set_index(KEY)[list(phase.BUDGET_FIELDS)].unstack('policy')
    equal_minutes(paired.xs('fixed', axis=1, level='policy'), paired.xs('case_specific', axis=1, level='policy'),
                  'Unmatched Phase 25 budgets or workload')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=phase.ROOT / 'data/processed/master_cohort_v1_with_split.csv')
    parser.add_argument('--predictions', type=Path, default=phase.ROOT /
                        'outputs/predictions/lightgbm_P1_scheduling/validation_predictions_PRIVATE.csv')
    parser.add_argument('--expanded-lists', type=Path, default=phase.SCHEDULING / 'case_lists/P1_expanded')
    parser.add_argument('--independent-lists', type=Path, default=phase.SCHEDULING / 'case_lists/P1_independent')
    parser.add_argument('--phase24', type=Path, default=phase.SCHEDULING / 'sensitivity')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--time-limit', type=float, default=60.)
    parser.add_argument('--smoke', action='store_true')
    parser.add_argument('--smoke-lists-per-scenario', type=int, default=1)
    parser.add_argument('--quiet', action='store_true')
    args = parser.parse_args()
    require(1 <= args.smoke_lists_per_scenario < 50, 'Smoke list count must be between 1 and 49')
    require(math.isfinite(args.time_limit) and args.time_limit > 0, 'Invalid time limit')
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.phase24.resolve()),
            'Use a new output directory outside the Phase 24 archive')
    inputs, frozen, archive, assignments, provenance = load_archive(
        args.phase24, args.data, args.predictions, (args.expanded_lists, args.independent_lists))
    if args.smoke:
        inputs, frozen, archive = smoke_subset(inputs, frozen, archive, args.smoke_lists_per_scenario)
    fresh = phase.run(inputs, time_limit=args.time_limit, progress=not args.quiet,
                      configurations=CONFIGURATIONS[1:], optimised_assignments=assignments)
    tables = combine(archive, fresh, frozen)
    verify_run(tables, frozen, assignments)
    summary = tables[SUMMARY]
    failures = int(summary.run_status.eq('failed').sum())
    execution_counts = {source: int(summary.schedule_source.eq(source).sum())
                        for source in (ARCHIVE_SOURCE, MILP_SOURCE, REPLAY_SOURCE)}
    if not args.smoke:
        require(execution_counts == {ARCHIVE_SOURCE: 400, MILP_SOURCE: 800, REPLAY_SOURCE: 800},
                'Incorrect full-run execution counts')
    code = {module.__name__: sha(module.__file__) for module in
            (phase, phase.opt, phase.replay, phase.buffers, phase.loader, phase.experiments, phase.stability,
             phase.stability.ev)}
    code[Path(__file__).stem] = sha(__file__)
    code_differences = {name: dict(archived=provenance['code_sha256'].get(name), current=digest)
                        for name, digest in code.items() if provenance['code_sha256'].get(name) != digest}
    manifest = dict(split='validation', model=phase.MODEL, risk_lambda=phase.LAMBDA, rooms=phase.ROOMS,
                    mode='smoke' if args.smoke else 'full', design='OFAT',
                    smoke_lists_per_scenario=args.smoke_lists_per_scenario if args.smoke else None,
                    configurations=[asdict(c) for c in CONFIGURATIONS], experiments=EXPERIMENTS,
                    time_limit=args.time_limit, phase24_archive=provenance,
                    cohort_sha256=sha(args.data), prediction_sha256=sha(args.predictions),
                    module_sha256=code, archive_code_differences=code_differences,
                    numpy_version=np.__version__, pandas_version=pd.__version__, scipy_version=scipy.__version__,
                    patient_overlap=0, execution_counts=execution_counts,
                    n_attempted=len(summary), n_failed=failures, n_complete_pairs=int(summary.pair_complete.sum()) // 2,
                    interpretation='exploratory', emphasis=dict(capacity=['total_actual_overtime'],
                        sequencing=['total_start_delay', 'mean_actual_start']),
                    descriptive_overtime_threshold=phase.CAPACITY)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp:
        stage = Path(tmp) / 'results'
        stage.mkdir()
        for name, table in tables.items():
            table.to_csv(stage / name, index=False)
        manifest['rows'] = {name: len(table) for name, table in tables.items()}
        manifest['outputs'] = {name: sha(stage / name) for name in tables}
        (stage / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
        require(not args.output.exists(), 'Output already exists')
        stage.rename(args.output)
    print(f'{len(summary)} records; {execution_counts}; {failures} failures; {args.output}')
    return int(failures > 0)


if __name__ == '__main__':
    raise SystemExit(main())
