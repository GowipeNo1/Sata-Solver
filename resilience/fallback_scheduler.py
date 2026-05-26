from ortools.sat.python import cp_model
from typing import Dict, List, Any, Tuple
from scheduler.domain_models.enums import SubjectType, SubjectPriority
from scheduler.domain_models.models import Section, Subject

class FallbackScheduler:
    """
    Schedules in degraded mode to generate partial or relaxed timetables.
    Supports:
    1. Selective Dropping: Drop low-priority courses (e.g., VALUE_ADDED) to guarantee core solves.
    2. Soft Optimization Fallback: Relax hard presence constraints and maximize weighted scheduling coverage.
    """
    def __init__(self, subjects_dict: Dict[str, Subject]):
        self.subjects_dict = subjects_dict

    def apply_selective_dropping(self, model: cp_model.CpModel, intervals: Dict[str, Dict[str, List[Dict[str, Any]]]], sections: List[Section]) -> int:
        """
        Forces all low-priority (SubjectType.VALUE_ADDED or non-CORE priority) courses to be dropped (presence == 0),
        while maintaining hard presence == 1 for all CORE subjects.
        Returns the number of dropped blocks.
        """
        print("[FALLBACK-SCHEDULER] Activating degraded selective-dropping mode...")
        dropped_count = 0
        core_count = 0

        # Create a fresh copy of constraints or add new bounds
        for sec in sections:
            for sub_id in sec.core_subject_ids:
                if sub_id not in intervals.get(sec.id, {}):
                    continue
                sub = self.subjects_dict[sub_id]
                blocks = intervals[sec.id][sub_id]

                # If the course is low-priority, force it to be empty/unscheduled to relieve congestion
                is_low_priority = (
                    sub.type == SubjectType.VALUE_ADDED or 
                    sub.priority == SubjectPriority.ELECTIVE or 
                    sub.priority == SubjectPriority.NONE
                )

                if is_low_priority:
                    for block in blocks:
                        model.Add(block["presence"] == 0)
                        dropped_count += 1
                else:
                    for block in blocks:
                        model.Add(block["presence"] == 1)
                        core_count += 1

        print(f"  [DEGRADED] Selective-dropping: locked {core_count} core blocks to present, dropped {dropped_count} low-priority blocks.")
        return dropped_count

    def apply_soft_coverage_maximization(
        self,
        model: cp_model.CpModel,
        intervals: Dict[str, Dict[str, List[Dict[str, Any]]]],
        sections: List[Section]
    ) -> Any:
        """
        Relaxes the hard presence constraint, making all subject blocks optional (presence in [0, 1]).
        Sets the solver's objective function to maximize the weighted sum of scheduled subjects:
        - CORE priority: weight 100
        - ELECTIVE priority: weight 10
        - VALUE_ADDED type: weight 1
        Returns the constructed objective expression.
        """
        print("[FALLBACK-SCHEDULER] Activating soft-coverage maximization fallback...")
        objective_terms = []

        for sec in sections:
            for sub_id in sec.core_subject_ids:
                if sub_id not in intervals.get(sec.id, {}):
                    continue
                sub = self.subjects_dict[sub_id]
                blocks = intervals[sec.id][sub_id]

                # Assign weights based on course priority
                if sub.priority == SubjectPriority.CORE:
                    weight = 100
                elif sub.priority == SubjectPriority.ELECTIVE:
                    weight = 10
                else:
                    weight = 1

                if sub.type == SubjectType.VALUE_ADDED:
                    weight = 1  # extra override

                for block in blocks:
                    # Maximizing presence * weight
                    objective_terms.append(block["presence"] * weight)

        coverage_objective = sum(objective_terms)
        model.Maximize(coverage_objective)
        print(f"  [RELAXED] Coverage optimization initialized with {len(objective_terms)} active decision blocks.")
        return coverage_objective
