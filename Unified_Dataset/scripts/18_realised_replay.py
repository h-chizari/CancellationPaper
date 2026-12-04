"""Replay a frozen planned schedule using observed durations, in minutes.
No early starts, reassignment, resequencing, or use of outcomes in planning.
"""
import math
from collections.abc import Mapping


def replay_schedule(plan, actual_durations, *, capacity=480., turnover=20.):
    """Accept optimize_schedule output and {case_id: observed duration}.
    Capacity and turnover must match the original planning configuration.
    Returns case-level and room-level results without mutating the plan.
    """
    capacity, turnover = float(capacity), float(turnover)
    if not math.isfinite(capacity) or capacity <= 0 or not math.isfinite(turnover) or turnover < 0:
        raise ValueError('Invalid capacity or turnover')
    if not isinstance(actual_durations, Mapping):
        raise ValueError('Actual durations must be a case-ID mapping')
    rows = list(plan['schedule'])
    room_ids = [r['room_id'] for r in plan['rooms']]
    ids = [r['case_id'] for r in rows]
    if not ids or len(set(ids)) != len(ids) or not room_ids or len(set(room_ids)) != len(room_ids):
        raise ValueError('Invalid case or room IDs')
    if set(ids) != set(actual_durations):
        raise ValueError('Actual duration IDs must exactly match scheduled IDs')
    actual = {i: float(actual_durations[i]) for i in ids}
    if any(not math.isfinite(v) or v <= 0 for v in actual.values()):
        raise ValueError('Actual durations must be finite and positive')
    if any(r['room_id'] not in room_ids for r in rows):
        raise ValueError('Unknown room')
    cases, rooms = [], []
    close = lambda a,b: math.isclose(a,b,rel_tol=0,abs_tol=1e-6)
    for room in plan['rooms']:
        rid = room['room_id']
        seq = sorted((r for r in rows if r['room_id']==rid), key=lambda r:r['sequence'])
        planned_end = actual_end = 0.
        for j,r in enumerate(seq,1):
            s,d,e = (float(r[k]) for k in ('planned_start','planned_duration','planned_end'))
            gap = turnover if j>1 else 0.
            if r['sequence'] != j or not all(map(math.isfinite,(s,d,e))) or s<0 or d<=0 or not close(s+d,e) or not close(s,planned_end+gap):
                raise ValueError('Invalid contiguous planned schedule')
            start = max(s,actual_end+gap)
            duration = actual[r['case_id']]
            actual_end = start+duration
            planned_end = e
            cases.append(dict(r, actual_start=start, actual_duration=duration, actual_end=actual_end, start_delay=start-s))
        if len(seq)!=room['n_cases'] or not close(planned_end,float(room['finish'])) or not close(max(planned_end-capacity,0),float(room['overtime'])) or not close(max(capacity-planned_end,0),float(room['unused_capacity'])):
            raise ValueError('Plan room summary or capacity mismatch')
        rooms.append(dict(room_id=rid,n_cases=len(seq),planned_finish=planned_end,actual_finish=actual_end,actual_overtime=max(actual_end-capacity,0),actual_unused_capacity=max(capacity-actual_end,0)))
    return dict(cases=cases,rooms=rooms,total_start_delay=sum(r['start_delay'] for r in cases),mean_actual_start=sum(r['actual_start'] for r in cases)/len(cases),total_actual_overtime=sum(r['actual_overtime'] for r in rooms),actual_makespan=max(r['actual_finish'] for r in rooms),total_actual_unused_capacity=sum(r['actual_unused_capacity'] for r in rooms))
