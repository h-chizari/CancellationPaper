"""Run validation-only P1 scheduling sensitivity analyses on frozen case lists."""
import argparse
from dataclasses import asdict, dataclass
import importlib
import json
import math
from pathlib import Path
import tempfile
import time
from typing import ClassVar

import numpy as np
import pandas as pd
import scipy

experiments = importlib.import_module('21_scheduling_experiments')
stability = importlib.import_module('23_validate_lambda_stability')
opt, replay, buffers, loader = experiments.opt, experiments.replay, experiments.buff, experiments.loader
require, sha, close = experiments.require, experiments.sha, experiments.close

ROOT = Path(__file__).resolve().parents[1]
SCHEDULING = ROOT / 'outputs' / 'scheduling'
COHORTS = ('P1_expanded', 'P1_independent')
MODEL, LAMBDA = 'P1', 0.4
ROOMS, CAPACITY = 3, 480.
BASE_TURNOVER, BASE_BALANCE = 20., 0.1
POLICIES = tuple(stability.ev.POLICIES)
BUDGET_FIELDS = tuple(stability.ev.BUDGET)
ACTUAL_METRICS = (*stability.ev.METRICS, 'total_actual_unused_capacity')
PLAN_METRICS = ('planned_overtime', 'planned_unused_capacity', 'planned_makespan',
                'planned_load_gap', 'objective', 'mean_planned_start', 'mean_start_delay')
RUN_KEY = ['cohort', 'scenario', 'list_id', 'configuration', 'policy']
DETAIL_METADATA = [*RUN_KEY, 'turnover', 'balance_weight', 'allocation_mode', 'model', 'split', 'risk_lambda',
                   'baseline_predicted_workload', 'baseline_load_ratio', 'predicted_workload',
                   'predicted_load_ratio', 'adjusted_scenario', 'scenario_changed']


@dataclass(frozen=True)
class Configuration:
    configuration: str
    turnover: float = BASE_TURNOVER
    balance_weight: float = BASE_BALANCE
    allocation_mode: str = 'optimised'
    capacity: ClassVar[float] = CAPACITY
    sequencing: ClassVar[str] = 'input_order'


CONFIGURATIONS = (
    Configuration('baseline'),
    *(Configuration(f'turnover_{value}', turnover=value) for value in (0, 10, 30)),
    *(Configuration(f'balance_{value:g}', balance_weight=value) for value in (0., .25, .5)),
    Configuration('allocation_fixed', allocation_mode='fixed'),
)
EXPERIMENTS = {
    'turnover': ['turnover_0', 'turnover_10', 'baseline', 'turnover_30'],
    'balance': ['balance_0', 'baseline', 'balance_0.25', 'balance_0.5'],
    'allocation': ['baseline', 'allocation_fixed'],
}


def load_baseline_assignments(folder, lists):
    details = pd.read_csv(folder / 'case_results_PRIVATE.csv', dtype={'case_id': str, 'list_id': str})
    columns = ['room_id', 'sequence', 'case_id']
    zero = details.loc[details.risk_lambda.eq(0)]
    require(set(zero.policy) == set(POLICIES), 'Historical lambda-zero policies missing')
    require(len(zero) == len(lists) * len(POLICIES), 'Historical lambda-zero detail count mismatch')
    assignments = {}
    for list_id, group in lists.groupby('list_id'):
        archived = zero.loc[zero.list_id.eq(list_id)]
        policies = [archived.loc[archived.policy.eq(policy)].sort_values(columns) for policy in POLICIES]
        first, second = policies
        require(first[columns].reset_index(drop=True).equals(second[columns].reset_index(drop=True)),
                f'Historical lambda-zero assignment differs by policy: {list_id}')
        ordered = group.sort_values('case_order')
        ranks = {case: i for i, case in enumerate(ordered.LOG_ID)}
        p50 = dict(zip(ordered.LOG_ID, ordered.P50))
        for policy in policies:
            require(len(policy) == len(p50) and set(policy.case_id) == set(p50)
                    and np.allclose(policy.planned_duration, policy.case_id.map(p50), rtol=0, atol=1e-7)
                    and np.allclose(policy.buffer, 0, rtol=0, atol=1e-7),
                    f'Invalid historical lambda-zero durations or cases: {list_id}')
        require(set(first.room_id) == set(range(1, ROOMS + 1)), f'Invalid historical rooms: {list_id}')
        room_cases = []
        for _, room in first.groupby('room_id', sort=True):
            order = [ranks[case] for case in room.case_id]
            require(room.sequence.tolist() == list(range(1, len(room) + 1)) and order == sorted(order),
                    f'Invalid historical room order: {list_id}')
            room_cases.append(tuple(room.case_id))
        assignments[list_id] = tuple(room_cases)
    return assignments


def load_inputs(data, predictions, list_folders, archives):
    pool = loader.load_pool(data, predictions)
    sources, inputs, patients, list_manifests = {}, {}, {}, {}
    for cohort, folder, archive in zip(COHORTS, list_folders, archives):
        manifest, lists, outcomes = experiments.load_inputs(data, predictions, folder)
        list_manifests[cohort] = manifest
        require(all(manifest[key] == value for key, value in
                    dict(model=MODEL, rooms=ROOMS, capacity=CAPACITY, turnover=BASE_TURNOVER,
                         n_lists=50, n_cases=8).items()), f'Unexpected frozen configuration: {cohort}')
        _, _, history, patients[cohort], _ = stability.verify(archive, folder, pool, data, predictions)
        require('case_results_PRIVATE.csv' in history['outputs'], f'Unhashed historical assignments: {cohort}')
        if 'cohort_sha256' in manifest:
            require(manifest['cohort_sha256'] == history['cohort_sha256'], f'Cohort hash mismatch: {cohort}')
        assignments = load_baseline_assignments(archive, lists)
        inputs[cohort] = (lists, outcomes, assignments)
        sources[cohort] = dict(case_list_manifest_sha256=sha(folder / 'manifest.json'),
                               case_lists_sha256=manifest['case_lists_sha256'],
                               historical_manifest_sha256=sha(archive / 'manifest.json'),
                               historical_outputs=history['outputs'], patients=len(patients[cohort]))
    require(patients[COHORTS[0]].isdisjoint(patients[COHORTS[1]]), 'Patient overlap between cohorts')
    reference = sources[COHORTS[0]]
    require(any(item['case_lists_sha256'] == reference['case_lists_sha256']
                and item['manifest_sha256'] == reference['case_list_manifest_sha256']
                for item in list_manifests[COHORTS[1]].get('exclusion_sources', [])),
            'Independent cohort lacks expanded exclusion provenance')
    return inputs, sources


def predicted_load(total_p50, n_cases, turnover, *, capacity=CAPACITY):
    workload = total_p50 + turnover * (n_cases - ROOMS)
    ratio = workload / (ROOMS * capacity)
    if ratio < .8:
        scenario = 'below_ordinary'
    elif ratio <= 1:
        scenario = 'ordinary'
    elif ratio <= 1.2:
        scenario = 'overloaded'
    else:
        scenario = 'above_overloaded'
    return workload, ratio, scenario


def order_cases(group, sequencing):
    if sequencing == 'input_order':
        return group.sort_values('case_order')
    require(sequencing in ('spt', 'lpt'), f'Unknown sequencing rule: {sequencing}')
    return group.sort_values(['P50', 'case_order'], ascending=[sequencing == 'spt', True])


def run_policy(key, configuration, policy_rows, actual, assignment, time_limit, *, optimised_assignment=None):
    by_id = {row['case_id']: row for row in policy_rows}
    cases = {case_id: opt.Case(case_id, row['planned_duration']) for case_id, row in by_id.items()}
    settings = dict(capacity=configuration.capacity, turnover=configuration.turnover,
                    balance_weight=configuration.balance_weight)
    fixed = configuration.allocation_mode == 'fixed'
    source = 'historical_lambda_zero' if fixed else 'milp'
    require(not fixed or optimised_assignment is None, 'Conflicting assignment sources')
    if optimised_assignment is not None:
        rank = {case_id: i for i, case_id in enumerate(cases)}
        assigned = [case_id for room in optimised_assignment for case_id in room]
        require(len(optimised_assignment) == ROOMS and all(optimised_assignment)
                and len(assigned) == len(rank) and set(assigned) == set(rank), 'Invalid optimised assignment')
        assignment = [sorted(room, key=rank.__getitem__) for room in optimised_assignment]
        source = 'reused_optimised_assignment'
    uses_milp = source == 'milp'
    diagnostics = dict(**key, schedule_source=source,
                       run_status='success', solver_status='optimal' if uses_milp else 'not_run',
                       solver_status_code=0 if uses_milp else None, mip_gap=None, dual_bound=None,
                       solve_seconds=0., failure_stage=None, failure_reason=None)
    if not uses_milp:
        plan = opt.build_contiguous_plan([[cases[case_id] for case_id in room] for room in assignment],
                                         **settings)
    else:
        started = time.perf_counter()
        try:
            plan = opt.optimize_schedule(cases.values(), n_rooms=ROOMS, time_limit=time_limit, **settings)
        except RuntimeError as exc:
            diagnostics.update(run_status='failed', solver_status='failed',
                               solver_status_code=getattr(exc, 'status_code', None),
                               mip_gap=getattr(exc, 'mip_gap', None), dual_bound=getattr(exc, 'dual_bound', None),
                               solve_seconds=time.perf_counter() - started,
                               failure_stage='optimise', failure_reason=str(exc))
            return diagnostics, {}, [], []
        diagnostics.update(mip_gap=plan['mip_gap'], dual_bound=plan['dual_bound'],
                           solve_seconds=time.perf_counter() - started)
    try:
        result = replay.replay_schedule(plan, actual, capacity=configuration.capacity, turnover=configuration.turnover)
    except ValueError as exc:
        diagnostics.update(run_status='failed', failure_stage='replay', failure_reason=str(exc))
        return diagnostics, {}, [], []
    cases_out = [dict(**key, **row, **{field: by_id[row['case_id']][field]
                                      for field in ('p50', 'p90', 'buffer')}) for row in result['cases']]
    planned_rooms = {room['room_id']: room for room in plan['rooms']}
    rooms_out = [dict(**key, **row, planned_overtime=planned_rooms[row['room_id']]['overtime'],
                      planned_unused_capacity=planned_rooms[row['room_id']]['unused_capacity'])
                 for row in result['rooms']]
    metrics = dict(planned_overtime=plan['total_overtime'], planned_unused_capacity=plan['total_unused_capacity'],
                   planned_makespan=plan['makespan'], planned_load_gap=plan['load_gap'], objective=plan['objective'],
                   mean_planned_start=math.fsum(row['planned_start'] for row in cases_out) / len(cases_out),
                   mean_start_delay=result['total_start_delay'] / len(cases_out),
                   **{field: result[field] for field in ACTUAL_METRICS})
    return diagnostics, metrics, cases_out, rooms_out


def run(inputs, *, smoke_limit=None, time_limit=60., progress=True, configurations=CONFIGURATIONS,
        optimised_assignments=None):
    configurations = tuple(configurations)
    require(configurations and len({c.configuration for c in configurations}) == len(configurations),
            'Missing or duplicate configurations')
    config_fields = [name for name in asdict(configurations[0]) if name != 'configuration']
    summaries, case_results, room_results, diagnostics = [], [], [], []
    expected = set()
    for cohort, (lists, outcomes, assignments) in inputs.items():
        if smoke_limit is not None:
            first_lists = (lists[['scenario', 'list_id']].drop_duplicates().sort_values(['scenario', 'list_id'])
                           .groupby('scenario').head(smoke_limit))
            lists = lists.loc[lists.list_id.isin(first_lists.list_id)]
        for list_id, group in lists.groupby('list_id', sort=True):
            scenario = group.scenario.iloc[0]
            predictions = [buffers.Prediction(r.LOG_ID, r.P50, r.P90)
                           for r in group.sort_values('case_order').itertuples()]
            actual = {p.case_id: outcomes[p.case_id] for p in predictions}
            budgets = buffers.build_buffer_policies(predictions, LAMBDA)
            n_cases = len(predictions)
            baseline_load, baseline_ratio, _ = predicted_load(budgets['total_p50'], n_cases, BASE_TURNOVER)
            for config in configurations:
                load, ratio, current_scenario = predicted_load(budgets['total_p50'], n_cases, config.turnover,
                                                               capacity=config.capacity)
                order = order_cases(group, config.sequencing) if config.sequencing != 'input_order' else None
                common = dict(cohort=cohort, scenario=scenario, list_id=list_id, **asdict(config),
                              model=MODEL, split='validation', risk_lambda=LAMBDA,
                              baseline_predicted_workload=baseline_load, baseline_load_ratio=baseline_ratio,
                              predicted_workload=load, predicted_load_ratio=ratio, adjusted_scenario=current_scenario,
                              scenario_changed=current_scenario != scenario)
                budget = {field: budgets[field] for field in BUDGET_FIELDS if field != 'total_planned_workload'}
                budget['total_planned_workload'] = budgets['total_planned_duration'] + config.turnover * (n_cases - ROOMS)
                pair = []
                for policy in POLICIES:
                    key = dict(**common, policy=policy)
                    run_key = tuple(key[field] for field in RUN_KEY)
                    require(run_key not in expected, 'Duplicate run key')
                    expected.add(run_key)
                    rows = budgets[policy]
                    require([(r['case_id'], r['p50']) for r in rows] == [(p.case_id, p.p50) for p in predictions],
                            'Buffer policy changed case IDs or P50')
                    reused = None
                    if order is not None:
                        by_id = {row['case_id']: row for row in rows}
                        rows = [by_id[case_id] for case_id in order.LOG_ID]
                        if optimised_assignments is not None:
                            reused = optimised_assignments[(cohort, list_id, policy)]
                    diag, metrics, cases, rooms = run_policy(key, config, rows, actual, assignments.get(list_id),
                                                             time_limit, optimised_assignment=reused)
                    if diag['run_status'] == 'success':
                        require(len(cases) == n_cases and {r['case_id'] for r in cases} == set(actual)
                                and len(rooms) == ROOMS and {r['room_id'] for r in rooms} == set(range(1, ROOMS+1)),
                                'Incomplete or duplicate replay detail')
                        observed = (math.fsum(r['p50'] for r in cases), math.fsum(r['buffer'] for r in cases),
                                    math.fsum(r['planned_duration'] for r in cases),
                                    math.fsum(r['planned_finish'] for r in rooms))
                        require(all(close(value, budget[field]) for field, value in zip(BUDGET_FIELDS, observed)),
                                'Buffer pair budget or workload mismatch')
                    case_results.extend(cases)
                    room_results.extend(rooms)
                    diagnostics.append(diag)
                    pair.append(dict(**diag, n_cases=n_cases, **budget, **{field: metrics.get(field, np.nan)
                                                         for field in (*PLAN_METRICS, *ACTUAL_METRICS)}))
                complete = all(row['run_status'] == 'success' for row in pair)
                summaries.extend(dict(**row, pair_complete=complete) for row in pair)
            if progress:
                print(f'{cohort} / {list_id}: {len(summaries)} attempts', flush=True)
    summary = pd.DataFrame(summaries)
    diagnostic_table = pd.DataFrame(diagnostics)
    for table in (summary, diagnostic_table):
        table['solver_status_code'] = table['solver_status_code'].astype('Int64')
    require(set(summary[RUN_KEY].itertuples(index=False, name=None)) == expected
            and len(summary) == len(expected), 'Missing or duplicate runs')
    metadata = [*DETAIL_METADATA, *[name for name in config_fields if name not in DETAIL_METADATA]]
    case_columns = [*metadata, 'case_id', 'room_id', 'sequence',
                    'planned_start', 'planned_duration', 'planned_end', 'actual_start', 'actual_duration',
                    'actual_end', 'start_delay', 'p50', 'p90', 'buffer']
    room_columns = [*metadata, 'room_id', 'n_cases', 'planned_finish', 'actual_finish',
                    'actual_overtime', 'actual_unused_capacity', 'planned_overtime', 'planned_unused_capacity']
    return {
        'experiment_summary.csv': summary,
        'case_results_PRIVATE.csv': pd.DataFrame(case_results, columns=case_columns),
        'room_results.csv': pd.DataFrame(room_results, columns=room_columns),
        'configuration_summary.csv': configuration_summary(summary, config_fields),
        'solver_diagnostics.csv': diagnostic_table,
    }


def configuration_summary(summary, config_fields, *, metrics=ACTUAL_METRICS):
    checks = {
        'n_attempted': ('run_status', 'size'),
        'n_succeeded': ('run_status', lambda status: status.eq('success').sum()),
        'n_complete_pairs': ('pair_complete', 'sum'),
        'n_scenario_changed': ('scenario_changed', 'sum'),
        'mean_predicted_load_ratio': ('predicted_load_ratio', 'mean'),
    }
    group_keys = ['cohort', 'scenario', 'configuration', 'policy', *config_fields]
    counts = summary.groupby(group_keys).agg(**checks)
    counts['n_failed'] = counts.n_attempted - counts.n_succeeded
    means = (summary.loc[summary.pair_complete].groupby(group_keys)[list(metrics)]
             .mean().add_prefix('avg_'))
    return counts.join(means).reset_index()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=ROOT / 'data/processed/master_cohort_v1_with_split.csv')
    parser.add_argument('--predictions', type=Path, default=ROOT /
                        'outputs/predictions/lightgbm_P1_scheduling/validation_predictions_PRIVATE.csv')
    for cohort in COHORTS:
        label = cohort.removeprefix('P1_')
        parser.add_argument(f'--{label}-lists', type=Path, default=SCHEDULING / 'case_lists' / cohort)
        parser.add_argument(f'--{label}-archive', type=Path, default=SCHEDULING / label / 'P1_fine_grid')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--time-limit', type=float, default=60., help='Seconds allowed per MILP solve')
    parser.add_argument('--smoke', action='store_true', help='Use the first frozen lists in each cohort and scenario')
    parser.add_argument('--smoke-lists-per-scenario', type=int, default=1)
    parser.add_argument('--quiet', action='store_true')
    args = parser.parse_args()
    require(math.isfinite(args.time_limit) and args.time_limit > 0, 'Invalid time limit')
    require(1 <= args.smoke_lists_per_scenario < 50, 'Smoke list count must be between 1 and 49')
    require(not args.output.exists(), 'Output already exists; use a new directory')
    inputs, sources = load_inputs(args.data, args.predictions, (args.expanded_lists, args.independent_lists),
                                  (args.expanded_archive, args.independent_archive))
    smoke_limit = args.smoke_lists_per_scenario if args.smoke else None
    tables = run(inputs, smoke_limit=smoke_limit, time_limit=args.time_limit, progress=not args.quiet)
    summary = tables['experiment_summary.csv']
    failures = int(summary.run_status.eq('failed').sum())
    manifest = dict(split='validation', model=MODEL, risk_lambda=LAMBDA, rooms=ROOMS, capacity=CAPACITY,
                    mode='smoke' if args.smoke else 'full', smoke_lists_per_scenario=smoke_limit,
                    design='OFAT', experiments=EXPERIMENTS, configurations=[asdict(c) for c in CONFIGURATIONS],
                    cohorts=sources, patient_overlap=0, fixed_reference_lambda=0., time_limit=args.time_limit,
                    cohort_sha256=sha(args.data), prediction_sha256=sha(args.predictions),
                    numpy_version=np.__version__, scipy_version=scipy.__version__, pandas_version=pd.__version__,
                    module_sha256={m.__name__: sha(m.__file__) for m in
                                   (opt, replay, buffers, loader, experiments, stability, stability.ev)},
                    runner_sha256=sha(__file__), n_attempted=len(summary), n_failed=failures,
                    n_complete_pairs=int(summary.pair_complete.sum()) // len(POLICIES))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp:
        stage = Path(tmp) / 'results'
        stage.mkdir()
        for name, table in tables.items():
            table.to_csv(stage / name, index=False)
        manifest['rows'] = {name: len(table) for name, table in tables.items()}
        manifest['outputs'] = {name: sha(stage / name) for name in tables}
        (stage / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
        require(not args.output.exists(), 'Output already exists; use a new directory')
        stage.rename(args.output)
    print(f'{manifest["mode"]}: {len(summary)} attempts, {failures} failed; results in {args.output}')
    return int(failures > 0)


if __name__ == '__main__':
    raise SystemExit(main())
