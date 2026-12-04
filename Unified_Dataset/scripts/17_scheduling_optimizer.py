"""Assignment MILP for identical ORs; contiguous schedules in input order.
No patient data, sampling, prediction, duration cap or replay in this module.
Requires numpy and scipy>=1.9. Times are minutes.
"""
from dataclasses import dataclass
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint

@dataclass(frozen=True)
class Case:
    case_id: str
    planned_duration: float


def optimize_schedule(cases, n_rooms=3, capacity=480., turnover=20., time_limit=60.):
    """Use exactly min(N,K) rooms; all cases ready at zero, no planned gaps.
    Room sequence is input order, not an optimized decision. Return planned
    schedule and solver metadata. Reject nonoptimal solves for this pilot.
    """
    cases = list(cases)
    n, k = len(cases), n_rooms
    if not isinstance(k, int) or k < 1 or n < 1:
        raise ValueError('Require at least one case and one room')
    if not np.isfinite([capacity, turnover, time_limit]).all() or capacity <= 0 or turnover < 0 or time_limit <= 0:
        raise ValueError('Invalid scheduling parameters')
    ids = [c.case_id for c in cases]
    if any(not isinstance(i, str) or not i.strip() for i in ids) or len(set(ids)) != n:
        raise ValueError('Case IDs must be nonempty unique strings')
    d = np.asarray([c.planned_duration for c in cases], dtype=float)
    if not np.isfinite(d).all() or (d <= 0).any():
        raise ValueError('Durations must be finite and positive')
    # x[n,k], used[k], C[k], OT[k], IDLE[k], Cmax, Cmin
    x = np.arange(n*k).reshape(n,k)
    used, C, OT, IDLE = [np.arange(n*k+j*k,n*k+(j+1)*k) for j in range(4)]
    mx, mn = n*k+4*k, n*k+4*k+1
    size = mn+1
    obj = np.zeros(size); obj[OT]=1; obj[IDLE]=.25; obj[mx]=.6; obj[mn]=-.1
    upper = np.full(size, np.inf); upper[x.ravel()]=1; upper[used]=1
    integ = np.zeros(size); integ[x.ravel()]=1; integ[used]=1
    rows=[]; lows=[]; highs=[]
    def add(terms, lo=-np.inf, hi=np.inf):
        row=np.zeros(size)
        for idx,coef in terms: row[idx]+=coef
        rows.append(row); lows.append(lo); highs.append(hi)
    for i in range(n): add([(j,1) for j in x[i]],1,1)
    add([(j,1) for j in used],min(n,k),min(n,k))
    for r in range(k):
        add([(j,1) for j in x[:,r]]+[(used[r],-1)],0)
        add([(j,1) for j in x[:,r]]+[(used[r],-n)],hi=0)
        # Exact finish: sum(d_i + turnover) x_ir - turnover * used_r
        add([(C[r],1),(used[r],turnover)]+[(x[i,r],-d[i]-turnover) for i in range(n)],0,0)
        add([(OT[r],1),(IDLE[r],-1),(C[r],-1)],-capacity,-capacity)
        add([(mx,1),(C[r],-1)],0)
        add([(mn,1),(C[r],-1)],hi=0)
        if r: add([(used[r-1],1),(used[r],-1)],0) # symmetry only
    res=milp(obj,integrality=integ,bounds=Bounds(np.zeros(size),upper),
             constraints=LinearConstraint(np.asarray(rows),lows,highs),
             options={'time_limit':time_limit,'mip_rel_gap':0.0,'mip_feasibility_tolerance': 1e-9})
    if res.status != 0 or res.x is None:
        raise RuntimeError(f'MILP did not certify optimality: {res.message}')
    raw=res.x[x]; assignment=np.rint(raw).astype(int)
    if not np.allclose(raw,assignment,atol=1e-6,rtol=0) or not (assignment.sum(axis=1)==1).all():
        raise RuntimeError('Invalid assignment')
    schedule=[]; rooms=[]
    for r in range(k):
        indices=np.flatnonzero(assignment[:,r]); end=0.
        for slot,i in enumerate(indices,1):
            start=end+(turnover if slot>1 else 0.)
            end=start+d[i]
            schedule.append(dict(case_id=ids[i],room_id=r+1,sequence=slot,planned_start=float(start),planned_duration=float(d[i]),planned_end=float(end)))
        rooms.append(dict(room_id=r+1,n_cases=len(indices),finish=float(end),overtime=float(max(end-capacity,0)),unused_capacity=float(max(capacity-end,0))))
    finish=np.array([r['finish'] for r in rooms]); ot=np.maximum(finish-capacity,0); idle=np.maximum(capacity-finish,0)
    actual_obj=float(ot.sum()+.25*idle.sum()+.5*finish.max()+.1*(finish.max()-finish.min()))
    for calculated, solver in [(finish,res.x[C]),(ot,res.x[OT]),(idle,res.x[IDLE]),([finish.max(),finish.min()],[res.x[mx],res.x[mn]]),([actual_obj],[res.fun])]:
        if not np.allclose(calculated,solver,atol=1e-5,rtol=1e-8):
            raise RuntimeError('Reconstructed schedule disagrees with MILP')
    if sum(r['n_cases']>0 for r in rooms)!=min(n,k): raise RuntimeError('Room count mismatch')
    if not np.isclose(finish.sum(),d.sum()+turnover*(n-min(n,k)),atol=1e-5): raise RuntimeError('Workload mismatch')
    return dict(schedule=schedule,rooms=rooms,objective=actual_obj,makespan=float(finish.max()),load_gap=float(finish.max()-finish.min()),total_overtime=float(ot.sum()),total_unused_capacity=float(idle.sum()),solver='scipy.optimize.milp (HiGHS)',status='optimal',mip_gap=float(res.mip_gap),dual_bound=float(res.mip_dual_bound))
