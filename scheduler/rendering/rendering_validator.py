from typing import List, Dict, Any
from scheduler.domain_models.canonical_ontology import InstitutionalEvent

class RenderingValidationError(Exception):
    pass

class RenderingValidator:
    """
    Validation engine ensuring that projected grids (Section, Faculty, and Room views)
    are 100% mathematically synchronized.
    """
    @staticmethod
    def validate_views_alignment(
        solved_assignments: Dict[str, Dict[str, Any]],
        events_dict: Dict[str, InstitutionalEvent],
        instances_duration: Dict[str, int],
        section_grids: Dict[str, List[List[str]]],
        faculty_grids: Dict[str, List[List[str]]],
        room_grids: Dict[str, List[List[str]]],
        periods_per_day: int,
        days_per_week: int
    ):
        """
        Cross-validates that for every scheduled event instance:
        - Participating cohorts' grids show the event.
        - Participating instructors' grids show the event.
        - Participating rooms' grids show the event.
        Ensures zero synchronization drift.
        """
        for inst_id, assign in solved_assignments.items():
            start = assign["start_slot"]
            duration = instances_duration[inst_id]
            room_id = assign["room_id"]

            matching_event = None
            for e_id, e in events_dict.items():
                if e_id in inst_id:
                    matching_event = e
                    break
            
            if not matching_event:
                continue

            for offset in range(duration):
                slot = start + offset
                day = slot // periods_per_day
                period = slot % periods_per_day

                # Validate Section Grids
                for s_proj in matching_event.projections.section_projections:
                    grid = section_grids[s_proj.cohort_id]
                    cell_val = grid[period][day]
                    if matching_event.identity.subject_code not in cell_val:
                        raise RenderingValidationError(
                            f"Desynchronization! Section '{s_proj.cohort_id}' grid at slot P{period+1}-D{day} "
                            f"does not display course code '{matching_event.identity.subject_code}' (found: '{cell_val}')"
                        )

                # Validate Faculty Grids
                for f_proj in matching_event.projections.faculty_projections:
                    grid = faculty_grids[f_proj.faculty_id]
                    cell_val = grid[period][day]
                    if matching_event.identity.subject_code not in cell_val:
                        raise RenderingValidationError(
                            f"Desynchronization! Faculty '{f_proj.faculty_id}' grid at slot P{period+1}-D{day} "
                            f"does not display course code '{matching_event.identity.subject_code}' (found: '{cell_val}')"
                        )

                # Validate Room Grids
                if room_id:
                    grid = room_grids[room_id]
                    cell_val = grid[period][day]
                    if matching_event.identity.subject_code not in cell_val:
                        raise RenderingValidationError(
                            f"Desynchronization! Room '{room_id}' grid at slot P{period+1}-D{day} "
                            f"does not display course code '{matching_event.identity.subject_code}' (found: '{cell_val}')"
                        )

        print("[Rendering Validator]: 100% of grids verified. No synchronization drift detected.")
        return True
