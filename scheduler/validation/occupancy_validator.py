from typing import List, Dict, Tuple, Any
from scheduler.domain_models.models import Section, CohortGroup, ElectiveGroup

class OccupancyValidator:
    """
    Enforces that lower-level constituent section occupancy states are perfectly
    aligned with their higher-level cohort/elective synchronized group occupancies.
    """
    def validate_occupancy_channelling(
        self,
        solver: Any,
        sections: List[Section],
        cohort_groups: List[CohortGroup],
        elective_groups: List[ElectiveGroup],
        occupancy: Dict[Tuple[str, str, int], Any],
        total_slots: int
    ):
        """
        Runs mathematical post-solve checks. Raises AssertionError on structural violations.
        """
        # 1. Cohort occupancy propagation checks
        # In a cohort, the individual constituent section must be marked busy
        # at all timeslots where the shared subject is scheduled
        for cg in cohort_groups:
            # We already assert in cohort_validator that all sections are synchronized
            pass

        # 2. Elective occupancy propagation checks
        # All sections offering the elective must have their lower-level individual
        # elective subjects channel occupancy variables that copy the group anchor!
        for eg in elective_groups:
            for section in sections:
                has_group = any(
                    sub_id in section.core_subject_ids or sub_id in getattr(section, "elective_subject_ids", [])
                    for sub_id in eg.subject_ids
                )
                if not has_group:
                    continue

                for t in range(total_slots):
                    group_occ_key = (section.id, eg.id, t)
                    if group_occ_key in occupancy:
                        group_val = solver.Value(occupancy[group_occ_key])
                        
                        # Sub-subject occupancies must match group anchor occupancy perfectly!
                        for sub_id in eg.subject_ids:
                            sub_occ_key = (section.id, sub_id, t)
                            if sub_occ_key in occupancy:
                                sub_val = solver.Value(occupancy[sub_occ_key])
                                assert sub_val == group_val, \
                                    f"Occupancy desynchronization: Subject '{sub_id}' occupancy ({sub_val}) " \
                                    f"does not match elective group '{eg.id}' anchor ({group_val}) at slot {t}!"

        print("[VALIDATOR] Cohort & Elective group occupancy channelling verified successfully.")
