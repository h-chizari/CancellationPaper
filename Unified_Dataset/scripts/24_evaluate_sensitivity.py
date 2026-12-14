"""Evaluate Phase 24 scheduling results with paired, stratified bootstrap intervals."""
import argparse
from dataclasses import asdict, dataclass
import importlib
import json
from pathlib import Path
import tempfile

import numpy as np
import pandas as pd

sensitivity = importlib.import_module('24_sensitivity_analysis')
evaluation = sensitivity.stability.ev
require, sha = evaluation.require, evaluation.sha
METRICS = evaluation.METRICS
COHORT_LABELS = dict(zip(sensitivity.COHORTS, ('reference', 'independent')))
SCENARIOS = ('ordinary', 'overloaded')
CONFIGS = tuple(config.configuration for config in sensitivity.CONFIGURATIONS)
KEY = sensitivity.RUN_KEY[:-1]
SEED, N_BOOT = 42, 10_000
TIE_TOLERANCE = 1e-8
POLICY_DIRECTION = 'fixed_buffer minus case_specific_buffer'
SENSITIVITY_DIRECTION = 'current_policy_difference minus baseline_policy_difference'
WORKLOAD_DIRECTION = 'overloaded_policy_difference minus ordinary_policy_difference'
ABSOLUTE_DIRECTION = 'current_metric minus baseline_metric'
CI_METHOD = 'pointwise 95% percentile bootstrap CI for mean; stratified by cohort and original scenario'
COMMON_PANEL = 'lists with complete policy pairs in every configuration'
AVAILABLE = 'lists with complete policy pairs in the current configuration'


def load(folder):
    path = folder / 'experiment_summary.csv'
    manifest = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
    require(sha(path) == manifest['outputs'][path.name], 'Summary hash mismatch')
    require(manifest['split'] == 'validation' and manifest['model'] == sensitivity.MODEL
            and manifest['risk_lambda'] == sensitivity.LAMBDA and manifest['design'] == 'OFAT',
            'Unexpected source protocol')
    require(manifest['configurations'] == [asdict(c) for c in sensitivity.CONFIGURATIONS],
            'Unexpected configuration matrix')
    rows = pd.read_csv(path, dtype={'list_id': str})
    require(len(rows) == manifest['n_attempted'] == manifest['rows'][path.name], 'Attempt count mismatch')
    require(rows.split.eq('validation').all() and rows.model.eq(sensitivity.MODEL).all()
            and rows.risk_lambda.eq(sensitivity.LAMBDA).all(), 'Unexpected split, model or risk lambda')
    require(rows.run_status.eq('failed').sum() == manifest['n_failed'], 'Failure count mismatch')
    require(manifest['mode'] in ('smoke', 'full'), 'Unexpected source run mode')
    per_stratum = manifest['smoke_lists_per_scenario'] if manifest['mode'] == 'smoke' else 50
    require(type(per_stratum) is int and 1 <= per_stratum <= 50, 'Invalid source stratum size')
    counts = rows.groupby(['cohort', 'scenario']).list_id.nunique()
    require(len(counts) == len(COHORT_LABELS) * len(SCENARIOS) and counts.eq(per_stratum).all(),
            'Source stratum size mismatch')
    expected_pairs = manifest['n_complete_pairs']
    return rows, expected_pairs


def paired_metrics(rows, *, configurations=CONFIGS, metrics=METRICS):
    require(rows[sensitivity.RUN_KEY].notna().all().all()
            and not rows.duplicated(sensitivity.RUN_KEY).any(), 'Missing or duplicate run key')
    for column, expected in [('cohort', COHORT_LABELS), ('scenario', SCENARIOS),
                             ('configuration', configurations), ('policy', evaluation.POLICIES)]:
        require(set(rows[column]) == set(expected), f'Unexpected values for {column}')
    require(rows.groupby(['cohort', 'list_id']).scenario.nunique().eq(1).all(), 'List scenario mismatch')
    require(rows.groupby(['cohort', 'scenario']).ngroups == len(COHORT_LABELS) * len(SCENARIOS),
            'Missing cohort and scenario stratum')
    require(rows.groupby(['cohort', 'scenario', 'list_id']).size().eq(len(configurations) * 2).all(),
            'Incomplete attempt grid')
    require(rows.run_status.isin(['success', 'failed']).all(), 'Invalid run status')
    success = rows.run_status.eq('success')
    metrics = list(metrics)
    require(np.isfinite(rows.loc[success, metrics].to_numpy()).all()
            and (rows.loc[success, metrics] >= 0).all().all(), 'Invalid successful run metrics')
    wide = rows.pivot(index=KEY, columns='policy', values=[*metrics, *evaluation.BUDGET])
    for metric in evaluation.BUDGET:
        budget = wide[metric].to_numpy()
        require(np.isfinite(budget).all() and (budget >= 0).all()
                and np.allclose(budget[:, 0], budget[:, 1], rtol=1e-9, atol=1e-6),
                f'Invalid or unmatched policy budget: {metric}')
    complete = success.groupby([rows[column] for column in KEY]).all()
    require(np.array_equal(rows.pair_complete.to_numpy(), complete.reindex(rows.set_index(KEY).index).to_numpy()),
            'Pair status mismatch')
    differences = evaluation.policy_differences(wide)
    for metric in metrics:
        if metric not in differences:
            differences[metric] = wide[metric]['fixed'] - wide[metric]['case_specific']
    differences.loc[~complete] = np.nan
    return differences, wide, complete


@dataclass(frozen=True)
class Estimate:
    n_pairs: int
    n_expected_lists: int
    mean_difference: float
    replicates: np.ndarray


def estimate(values, expected, draws):
    return Estimate(len(values), expected, values.mean() if len(values) else np.nan,
                    evaluation.bootstrap_means(values, draws) if len(values) >= 2 else np.full(N_BOOT, np.nan))


def combine(left, right, weights):
    return Estimate(left.n_pairs + right.n_pairs, left.n_expected_lists + right.n_expected_lists,
                    weights[0] * left.mean_difference + weights[1] * right.mean_difference,
                    weights[0] * left.replicates + weights[1] * right.replicates)


def report(estimate, direction, sample):
    ci_available = bool(np.isfinite(estimate.replicates).all())
    low, high = evaluation.percentile_ci95(estimate.replicates) if ci_available else (np.nan, np.nan)
    return dict(n_pairs=estimate.n_pairs, n_expected_lists=estimate.n_expected_lists,
                n_excluded_lists=estimate.n_expected_lists-estimate.n_pairs,
                mean_difference=estimate.mean_difference, ci95_low=low, ci95_high=high,
                ci_available=ci_available, unit='minutes', difference_direction=direction,
                sample_definition=sample, ci_method=CI_METHOD, bootstrap_draws=N_BOOT, seed=SEED)


def distribution(values):
    specific = int((values > TIE_TOLERANCE).sum())
    fixed = int((values < -TIE_TOLERANCE).sum())
    n = len(values)
    return dict(median_difference=np.median(values) if n else np.nan,
                specific_wins=specific, fixed_wins=fixed, ties=n-specific-fixed,
                specific_win_rate=specific/n if n else np.nan, fixed_win_rate=fixed/n if n else np.nan,
                tie_rate=(n-specific-fixed)/n if n else np.nan, tie_tolerance_minutes=TIE_TOLERANCE)


def evaluate(rows, expected_pairs=None, *, configurations=CONFIGS, metrics=METRICS,
             common_policy_panel=False, absolute_changes=False):
    differences, wide, complete = paired_metrics(rows, configurations=configurations, metrics=metrics)
    if expected_pairs is not None:
        require(complete.sum() == expected_pairs, 'Complete pair count mismatch')
    rng = np.random.default_rng(SEED)
    estimates, means, paired, effects, list_differences, absolute = {}, [], [], [], [], []
    policy_panel = COMMON_PANEL if common_policy_panel else AVAILABLE
    for cohort, label in COHORT_LABELS.items():
        for scenario in SCENARIOS:
            policy = differences.xs((cohort, scenario), level=['cohort', 'scenario']).sort_index()
            expected = policy.index.get_level_values('list_id').nunique()
            usable = policy[metrics[0]].unstack('configuration').notna()
            common_ids = usable.index[usable.all(axis=1)]
            baseline = policy.xs('baseline', level='configuration').loc[common_ids]
            # Reuse the same list draws across configurations with the same panel.
            draws_by_list = {}
            raw_stratum = wide.xs((cohort, scenario), level=['cohort', 'scenario'])
            raw_baseline = raw_stratum.xs('baseline', level='configuration').loc[common_ids]
            for configuration in configurations:
                current = policy.xs(configuration, level='configuration')
                available = current.dropna()
                panel = current.loc[common_ids]
                changes = panel - baseline
                raw = raw_stratum.xs(configuration, level='configuration')
                policy_frame = panel if common_policy_panel else available
                frames = [current.add_prefix('policy_difference_'), changes.add_prefix('sensitivity_effect_')]
                analysis = [('policy', policy_frame, paired, POLICY_DIRECTION, policy_panel),
                            ('sensitivity', changes, effects, SENSITIVITY_DIRECTION, COMMON_PANEL)]
                if absolute_changes:
                    raw_change = raw.loc[common_ids] - raw_baseline
                    for buffer_policy in evaluation.POLICIES:
                        change = raw_change.xs(buffer_policy, axis=1, level='policy')[list(metrics)]
                        frames.append(change.add_prefix(f'absolute_change_{buffer_policy}_'))
                        analysis.append((f'absolute_{buffer_policy}', change, absolute, ABSOLUTE_DIRECTION, COMMON_PANEL))
                detail = pd.concat(frames, axis=1).reset_index()
                detail = detail.assign(cohort=cohort, scenario=scenario, configuration=configuration,
                                       pair_complete=detail.list_id.isin(available.index),
                                       in_sensitivity_panel=detail.list_id.isin(common_ids),
                                       unit='minutes', policy_difference_direction=POLICY_DIRECTION,
                                       sensitivity_difference_direction=SENSITIVITY_DIRECTION)
                list_differences.append(detail[[*KEY, *[col for col in detail if col not in KEY]]])
                identity = dict(cohort=label, scenario=scenario, configuration=configuration)
                for metric in metrics:
                    for buffer_policy in evaluation.POLICIES:
                        values = raw.loc[policy_frame.index, (metric, buffer_policy)]
                        means.append(dict(**identity, policy=buffer_policy, metric=metric, unit='minutes',
                                          n_pairs=len(values), n_expected_lists=expected, mean=values.mean(),
                                          median=values.median(), sd=values.std()))
                for effect, frame, output, direction, sample in analysis:
                    ids = tuple(frame.index)
                    if len(ids) >= 2 and ids not in draws_by_list:
                        draws_by_list[ids] = rng.integers(0, len(ids), size=(N_BOOT, len(ids)))
                    for metric in metrics:
                        values = frame[metric].to_numpy()
                        stat = estimate(values, expected, draws_by_list.get(ids))
                        estimates[(effect, label, scenario, configuration, metric)] = stat
                        extra = distribution(values) if effect == 'policy' else dict(
                            baseline_configuration='baseline', median_difference=np.median(values) if len(values) else np.nan)
                        if effect.startswith('absolute_'):
                            extra['policy'] = effect.removeprefix('absolute_')
                        output.append(dict(**identity, metric=metric, **extra, **report(stat, direction, sample)))
    workload, cohorts = summarize_strata(estimates, configurations=configurations, metrics=metrics,
                                         policy_panel=policy_panel, absolute_changes=absolute_changes)
    tables = {
        'policy_summary.csv': pd.DataFrame(means),
        'paired_statistics.csv': pd.DataFrame(paired),
        'sensitivity_effects.csv': pd.DataFrame(effects),
        'workload_interaction.csv': pd.DataFrame(workload),
        'cohort_comparison.csv': pd.DataFrame(cohorts),
        'paired_list_differences.csv': pd.concat(list_differences, ignore_index=True),
    }
    if absolute_changes:
        tables['absolute_operational_changes.csv'] = pd.DataFrame(absolute)
    return tables


def summarize_strata(estimates, *, configurations=CONFIGS, metrics=METRICS, policy_panel=AVAILABLE,
                     absolute_changes=False):
    workload, cohorts = [], []
    effects = [('policy', POLICY_DIRECTION, policy_panel), ('sensitivity', SENSITIVITY_DIRECTION, COMMON_PANEL)]
    if absolute_changes:
        effects.extend((f'absolute_{policy}', ABSOLUTE_DIRECTION, COMMON_PANEL) for policy in evaluation.POLICIES)
    for configuration in configurations:
        for metric in metrics:
            for effect, direction, sample in effects:
                by_cohort = {}
                for label in COHORT_LABELS.values():
                    ordinary, overloaded = (estimates[(effect, label, scenario, configuration, metric)]
                                            for scenario in SCENARIOS)
                    by_cohort[label] = dict(ordinary=ordinary, overloaded=overloaded,
                                            equal_scenario_average=combine(ordinary, overloaded, (.5, .5)))
                reference, independent = by_cohort.values()
                by_cohort['equal_cohort_average'] = {
                    scope: combine(reference[scope], independent[scope], (.5, .5)) for scope in reference
                }
                for label, scopes in by_cohort.items():
                    for scope, stat in scopes.items():
                        cohorts.append(dict(cohort=label, scenario=scope, effect=effect, configuration=configuration,
                                            metric=metric, reference_n_pairs=reference[scope].n_pairs,
                                            independent_n_pairs=independent[scope].n_pairs,
                                            **report(stat, direction, sample)))
                    if effect == 'policy':
                        ordinary, overloaded = scopes['ordinary'], scopes['overloaded']
                        interaction = combine(overloaded, ordinary, (1., -1.))
                        workload.append(dict(cohort=label, configuration=configuration, metric=metric,
                                             n_ordinary_pairs=ordinary.n_pairs, n_overloaded_pairs=overloaded.n_pairs,
                                             ordinary_mean_difference=ordinary.mean_difference,
                                             overloaded_mean_difference=overloaded.mean_difference,
                                             **report(interaction, WORKLOAD_DIRECTION, sample)))
    return workload, cohorts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True, help='Phase 24 experiment output directory')
    parser.add_argument('--output', type=Path, required=True, help='New statistics output directory')
    args = parser.parse_args()
    require(not args.output.exists(), 'Output exists; choose a new directory')
    rows, expected_pairs = load(args.input)
    tables = evaluate(rows, expected_pairs)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp:
        stage = Path(tmp) / 'statistics'
        stage.mkdir()
        for name, table in tables.items():
            table.to_csv(stage / name, index=False)
        manifest = dict(status='exploratory_validation_only', seed=SEED, bootstrap_draws=N_BOOT,
                        ci_method=CI_METHOD, cohort_labels=COHORT_LABELS,
                        policy_direction=POLICY_DIRECTION, sensitivity_direction=SENSITIVITY_DIRECTION,
                        workload_direction=WORKLOAD_DIRECTION, sensitivity_sample=COMMON_PANEL,
                        aggregate_weights='equal cohorts; equal scenarios for overall rows',
                        interpretation='A CI including zero does not establish equivalence. Workload associations are not causal.',
                        source_manifest_sha256=sha(args.input / 'manifest.json'),
                        source_summary_sha256=sha(args.input / 'experiment_summary.csv'),
                        outputs={name: sha(stage / name) for name in tables})
        (stage / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
        require(not args.output.exists(), 'Output exists; choose a new directory')
        stage.rename(args.output)
    print(f'{len(rows)} attempts, {expected_pairs} complete policy pairs; exploratory validation statistics')


if __name__ == '__main__':
    main()
