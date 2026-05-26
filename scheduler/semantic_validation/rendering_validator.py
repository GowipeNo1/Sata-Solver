from typing import List, Dict, Any
from scheduler.domain_models.canonical_ontology import InstitutionalEvent

class RenderingValidationError(Exception):
    pass

class RenderingValidator:
    """
    Validation engine ensuring that projected grids match solver outputs.
    """
    @staticmethod
    def validate_rendering_alignment(
        solved_assignments: Dict[str, Dict[str, Any]],
        events_dict: Dict[str, InstitutionalEvent],
        instances_duration: Dict[str, int],
        section_grids: Dict[str, List[List[str]]],
        periods_per_day: int
    ) -> float:
        """
        Calculates and returns a rendering consistency score (0.0 to 1.0).
        """
        if not solved_assignments:
            return 1.0
            
        success_count = 0
        total_checks = 0

        # Track scheduled slots for cohorts from solved assignments
        # key: (cohort_id, slot) -> set of scheduled subject codes
        solved_cohort_slots = {}

        for inst_id, assign in solved_assignments.items():
            start = assign["start_slot"]
            duration = instances_duration.get(inst_id, assign["end_slot"] - start)

            matching_event = None
            for e_id, e in events_dict.items():
                if e_id in inst_id:
                    matching_event = e
                    break
            
            if not matching_event:
                continue

            subject_code = matching_event.identity.subject_code

            for offset in range(duration):
                slot = start + offset
                day = slot // periods_per_day
                period = slot % periods_per_day

                for s_proj in matching_event.projections.section_projections:
                    cohort_id = s_proj.cohort_id
                    
                    # Track for phantom checks
                    if cohort_id not in solved_cohort_slots:
                        solved_cohort_slots[cohort_id] = {}
                    if slot not in solved_cohort_slots[cohort_id]:
                        solved_cohort_slots[cohort_id][slot] = set()
                    solved_cohort_slots[cohort_id][slot].add(subject_code)

                    # Verify that the event is actually rendered in this grid cell
                    total_checks += 1
                    grid = section_grids.get(cohort_id)
                    if not grid:
                        continue
                        
                    if period < len(grid) and day < len(grid[0]):
                        cell_val = grid[period][day]
                        if subject_code in cell_val:
                            success_count += 1

        # Phantom Grid Cell Detection: Scan all grids to ensure there are no unassigned class rendering cells
        phantom_cells = 0
        grid_cells_checked = 0
        
        for cohort_id, grid in section_grids.items():
            for period_idx, row in enumerate(grid):
                for day_idx, cell_val in enumerate(row):
                    if not cell_val or cell_val == "FREE":
                        continue
                        
                    slot = day_idx * periods_per_day + period_idx
                    grid_cells_checked += 1
                    
                    # For every subject code found in this cell, verify it corresponds to a solved assignment
                    for e_id, event in events_dict.items():
                        subj_code = event.identity.subject_code
                        if subj_code in cell_val:
                            # This subject is rendered in this cell, check if it was scheduled
                            is_scheduled = (
                                cohort_id in solved_cohort_slots and
                                slot in solved_cohort_slots[cohort_id] and
                                subj_code in solved_cohort_slots[cohort_id][slot]
                            )
                            if not is_scheduled:
                                phantom_cells += 1

        if total_checks == 0:
            return 1.0
            
        # rendering consistency is affected by both missing cells and phantom cells
        base_score = success_count / total_checks
        if grid_cells_checked > 0:
            phantom_penalty = phantom_cells / grid_cells_checked
            score = base_score - phantom_penalty
        else:
            score = base_score
            
        return max(0.0, min(1.0, score))

