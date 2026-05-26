from ortools.sat.python import cp_model
from typing import Dict, List, Tuple, Any
from scheduler.domain_models.models import Section, TimeSlot

def apply_symmetry_breaking(
    model: cp_model.CpModel,
    booleans: Dict[Tuple[str, str, int], cp_model.IntVar],
    sections: List[Section],
    time_slots: List[TimeSlot],
    intervals: Dict[str, Dict[str, List[Dict[str, Any]]]] = None
):
    """
    Performance Optimization:
    Reduces the CP-SAT search space by breaking structural symmetries:
    1. Enforces strictly increasing start slot indices for identical lectures of the same subject.
       This breaks the N! permutations of identical sessions.
    2. Limits density to at most 2 lectures of the same subject per day.
    """
    # 1. Lexicographical Start Ordering
    if intervals:
        for section in sections:
            all_subjects = section.core_subject_ids + getattr(section, "elective_subject_ids", [])
            for sub_id in all_subjects:
                if section.id in intervals and sub_id in intervals[section.id]:
                    blocks = intervals[section.id][sub_id]
                    if len(blocks) > 1:
                        for i in range(len(blocks) - 1):
                            # Order strictly: start_i < start_{i+1}
                            # Conditionally enforced on both sessions being present (safely handles optional blocks)
                            model.Add(blocks[i]["start"] < blocks[i + 1]["start"]).OnlyEnforceIf([
                                blocks[i]["presence"],
                                blocks[i + 1]["presence"]
                            ])

    # 2. Daily subject density constraint (breaks clustering)
    days = sorted(list(set(ts.day for ts in time_slots)))
    for section in sections:
        all_subjects = section.core_subject_ids + getattr(section, "elective_subject_ids", [])
        for sub_id in all_subjects:
            for day in days:
                day_vars = []
                for ts in time_slots:
                    if ts.day == day and (section.id, sub_id, ts.id) in booleans:
                        day_vars.append(booleans[(section.id, sub_id, ts.id)])
                if day_vars:
                    model.Add(sum(day_vars) <= 2)
