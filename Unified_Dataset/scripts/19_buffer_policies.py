"""Matched total buffer budgets for P50/P90 predictions, in minutes.
No realised durations, sampling, optimisation or test-set access.
"""
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class Prediction:
    case_id: str
    p50: float
    p90: float


def build_buffer_policies(predictions, risk_lambda=0.5):
    """Return two ordered case lists with identical total planned duration.
    Reject crossing quantiles; upstream model must apply its crossing rule.
    Fixed buffer is constant within a list, not across lists.
    """
    predictions = list(predictions)
    risk_lambda = float(risk_lambda)
    if not predictions or not math.isfinite(risk_lambda) or not 0 <= risk_lambda <= 1:
        raise ValueError('Require nonempty predictions and lambda in [0, 1]')
    ids = [p.case_id for p in predictions]
    if any(not isinstance(i, str) or not i.strip() for i in ids) or len(set(ids)) != len(ids):
        raise ValueError('Case IDs must be nonempty unique strings')
    values = [(float(p.p50), float(p.p90)) for p in predictions]
    if any(not math.isfinite(a) or not math.isfinite(b) or a <= 0 or b < a for a,b in values):
        raise ValueError('Require finite 0 < P50 <= P90')
    specific = [risk_lambda*(b-a) for a,b in values]
    budget = math.fsum(specific)
    fixed = budget / len(ids)
    policies = {}
    for name, buffers in [('fixed', [fixed]*len(ids)), ('case_specific', specific)]:
        rows = [dict(case_id=i,p50=a,p90=b,buffer=v,planned_duration=a+v)
                for i,(a,b),v in zip(ids,values,buffers)]
        if any(not math.isfinite(r['planned_duration']) for r in rows):
            raise ValueError('Nonfinite planned duration')
        policies[name] = rows
    base = math.fsum(a for a,b in values)
    for rows in policies.values():
        if not math.isclose(math.fsum(r['buffer'] for r in rows),budget,rel_tol=1e-12,abs_tol=1e-8) or not math.isclose(math.fsum(r['planned_duration'] for r in rows),base+budget,rel_tol=1e-12,abs_tol=1e-8):
            raise RuntimeError('Matched budget invariant failed')
    return dict(risk_lambda=risk_lambda,n_cases=len(ids),total_p50=base,total_buffer=budget,total_planned_duration=base+budget,**policies)
