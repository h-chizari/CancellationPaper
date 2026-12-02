"""Dataset v1: P1 procedure-only and P2 audited patient-enriched quantiles.
Default: retrospective P1 validation only. Test evaluation is opt-in.
Run in an authorized private workspace; case-level exports are restricted.
"""
import argparse
import json
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

PROC = 'PRIMARY_PROCEDURE_NM'
TARGET = 'OR_DURATION_MIN'
CAT = [PROC, 'PRIMARY_ANES_TYPE_NM', 'PATIENT_CLASS_GROUP', 'ASA_RATING', 'SEX']
NUM = ['AGE_YEARS', 'HEIGHT_CM', 'WEIGHT_KG', 'BMI']
FLAGS = ['HEIGHT_MISSING', 'WEIGHT_MISSING', 'BMI_MISSING']
CANDIDATES = CAT + NUM + FLAGS
DEPENDENCIES = {'BMI': {'HEIGHT_CM', 'WEIGHT_KG'},
                'HEIGHT_MISSING': {'HEIGHT_CM'}, 'WEIGHT_MISSING': {'WEIGHT_KG'},
                'BMI_MISSING': {'BMI'}}
PARAMS = dict(objective='quantile', n_estimators=100, learning_rate=0.05,
              num_leaves=31, random_state=42, verbosity=-1)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_data(path):
    df = pd.read_csv(path, dtype={'LOG_ID': str, 'MRN': str})
    required = ['LOG_ID', 'MRN', PROC, TARGET, 'SPLIT']
    require(set(required) <= set(df), 'Missing required columns: ' + str(set(required)-set(df)))
    require(df[required].notna().all().all(), 'Missing required values')
    require(df.LOG_ID.is_unique, 'Duplicate LOG_ID')
    require(df[['LOG_ID', 'MRN', PROC]].apply(lambda s: s.str.strip().ne('').all()).all(), 'Blank identifier/procedure')
    require(set(df.SPLIT) == {'train', 'validation', 'test'}, 'Invalid SPLIT labels')
    require(df.groupby('MRN').SPLIT.nunique().eq(1).all(), 'Patient overlap across partitions')
    require(np.isfinite(df[TARGET]).all() and df[TARGET].between(10,1440,inclusive='neither').all(), 'Invalid duration')
    return df


def approved_features(path):
    registry = pd.read_csv(path, dtype=str, keep_default_na=False)
    cols = {'field', 'strict_predictor_approved', 'evidence_reference', 'reviewer', 'review_date'}
    require(cols <= set(registry), 'Feature registry missing approval/evidence columns')
    require(registry.field.is_unique, 'Duplicate registry field')
    approval = registry.strict_predictor_approved.str.strip().str.lower()
    require(approval.isin(['true','false','']).all(), 'Approval must be True or False')
    rows = registry[approval.eq('true')]
    approved = set(rows.field)
    require(approved <= set(CANDIDATES), 'Non-candidate field approved: ' + str(approved-set(CANDIDATES)))
    for col in ['evidence_reference','reviewer','review_date']:
        require(rows[col].str.strip().ne('').all(), 'Approved fields need '+col)
    require(pd.to_datetime(rows.review_date, errors='coerce').notna().all(), 'Invalid review date')
    for field, deps in DEPENDENCIES.items():
        if field in approved:
            require(deps <= approved, f'{field} requires approval of {sorted(deps)}')
    return approved


def select_features(group, registry_path):
    if group == 'P1':
        return [PROC], 'retrospective_procedure_only'
    require(registry_path is not None, 'P2 requires --registry')
    approved = approved_features(registry_path)
    require(PROC in approved, 'P2 blocked: booking-time procedure not approved')
    features = [f for f in CANDIDATES if f in approved]
    require(len(features)>1, 'P2 blocked: no approved patient predictors')
    return features, 'registry_approved_not_independently_verified'


def build_preprocessor(features):
    cat = [f for f in features if f in CAT]
    num = [f for f in features if f in NUM]
    flags = [f for f in features if f in FLAGS]
    transformers = [('categorical', Pipeline([
        ('imputer', SimpleImputer(strategy='constant', fill_value='__MISSING__')),
        ('encoder', OneHotEncoder(handle_unknown='ignore', sparse_output=True))
    ]), cat)]
    if num:
        transformers.append(('numeric', Pipeline([
            ('imputer', SimpleImputer(strategy='median', keep_empty_features=True)),
            ('scaler', StandardScaler())]), num))
    if flags:
        transformers.append(('flags', 'passthrough', flags))
    return ColumnTransformer(transformers, remainder='drop', sparse_threshold=1.0)


def fit_models(train, features, jobs):
    models = {}
    for q in (0.5, 0.9):
        model = Pipeline([('preprocess', build_preprocessor(features)),
                          ('model', lgb.LGBMRegressor(alpha=q, n_jobs=jobs, **PARAMS))])
        model.fit(train[features], np.log1p(train[TARGET].to_numpy()))
        models[q] = model
    return models


def predict(models, cases, features):
    raw = [np.expm1(models[q].predict(cases[features])) for q in (0.5,0.9)]
    p50, p90_raw = raw
    require(np.isfinite(raw).all() and (np.asarray(raw)>0).all(), 'Invalid predictions')
    crossing = p90_raw < p50
    return pd.DataFrame({'LOG_ID': cases.LOG_ID.to_numpy(), 'P50': p50,
                         'P90': np.maximum(p50,p90_raw), 'P90_RAW': p90_raw,
                         'CROSSING': crossing})


def evaluate(cases, pred, train_procedures):
    require(np.array_equal(cases.LOG_ID.to_numpy(),pred.LOG_ID.to_numpy()), 'Case alignment failed')
    y = cases[TARGET].to_numpy()
    e = y-pred.P90.to_numpy()
    raw_e = y-pred.P90_RAW.to_numpy()
    return dict(n=len(y), p50_mae=np.abs(y-pred.P50.to_numpy()).mean(),
                p90_pinball=np.maximum(.9*e,-.1*e).mean(),
                p90_exceedance=(e>0).mean(), p90_coverage=(e<=0).mean(),
                crossing_n=int(pred.CROSSING.sum()), crossing_rate=pred.CROSSING.mean(),
                raw_p90_pinball=np.maximum(.9*raw_e,-.1*raw_e).mean(),
                raw_p90_exceedance=(raw_e>0).mean(),
                unseen_n=int((~cases[PROC].isin(train_procedures)).sum()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--feature-set', choices=['P1','P2'], default='P1')
    parser.add_argument('--registry', type=Path)
    parser.add_argument('--evaluate-test', action='store_true')
    parser.add_argument('--export-predictions', action='store_true', help='Restricted case-level CSV exports')
    parser.add_argument('--n-jobs', type=int, default=-1)
    args = parser.parse_args()
    features, status = select_features(args.feature_set, args.registry)
    df = load_data(args.data)
    require(set(features)<=set(df), 'Missing selected feature columns')
    train = df[df.SPLIT.eq('train')]
    val = df[df.SPLIT.eq('validation')]
    for f in features:
        if f in NUM:
            require(train[f].notna().any(), 'All-missing training feature: '+f)
            require(np.isfinite(df[f].dropna()).all(), 'Non-finite numeric feature: '+f)
        if f in FLAGS:
            require(df[f].isin([0,1]).all(), 'Invalid missingness flag: '+f)
    print(f'[{args.feature_set}] {status}; features={features}')
    print(f'Train: {len(train)} cases; Validation: {len(val)} cases')
    models = fit_models(train, features, args.n_jobs)
    args.output.mkdir(parents=True, exist_ok=True)
    splits = [('validation',val)]
    if args.evaluate_test:
        splits.append(('test',df[df.SPLIT.eq('test')]))
    rows = []
    for name, cases in splits:
        pred = predict(models,cases,features)
        rows.append(dict(model=args.feature_set,split=name,**evaluate(cases,pred,set(train[PROC]))))
        if args.export_predictions:
            pred[['LOG_ID','P50','P90']].to_csv(args.output/f'{name}_predictions_PRIVATE.csv',index=False)
    metrics = pd.DataFrame(rows)
    metrics.to_csv(args.output/'selected_metrics.csv',index=False)
    config = dict(model=args.feature_set, audit_status=status, features=features,
                  data_file=args.data.name, registry_file=str(args.registry) if args.registry else None,
                  train_n=len(train), validation_n=len(val), quantiles=[.5,.9],
                  target=TARGET, target_transform='log1p', parameters=PARAMS,
                  n_jobs=args.n_jobs, test_evaluated=args.evaluate_test,
                  encoded_feature_count=len(models[.5].named_steps['preprocess'].get_feature_names_out()),
                  crossing_rule='P90=max(P50,P90_RAW)', lightgbm_version=lgb.__version__)
    (args.output/'model_config.json').write_text(json.dumps(config,indent=2),encoding='utf-8')
    print(metrics.to_string(index=False))
    print('Saved aggregate metrics and model configuration to',args.output)


if __name__ == '__main__':
    main()
