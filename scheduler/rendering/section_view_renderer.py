from typing import List, Dict, Any
from scheduler.domain_models.canonical_ontology import InstitutionalEvent
from scheduler.rendering.rendering_cache import RenderingCache

class SectionViewRenderer:
    """
    Renders 2D section/cohort-specific grid timetables from canonical solved EventInstances.
    """
    def __init__(self, periods_per_day: int, days_per_week: int, cache: RenderingCache = None):
        self.periods_per_day = periods_per_day
        self.days_per_week = days_per_week
        self.cache = cache or RenderingCache()

    def build_cohort_grid(
        self,
        cohort_id: str,
        solved_assignments: Dict[str, Dict[str, Any]],  # inst_id -> {"start_slot": int, "end_slot": int, "room_id": str}
        events_dict: Dict[str, InstitutionalEvent],
        instances_duration: Dict[str, int],
        rooms_names: Dict[str, str]
    ) -> List[List[str]]:
        """
        Builds a 2D text-based grid for a specific cohort representing the timetable.
        """
        cache_key = f"cohort_{cohort_id}_grid"
        cached = self.cache.get(cache_key)
        if cached:
            return cached

        # Initialize grid
        grid = [["FREE" for _ in range(self.days_per_week)] for _ in range(self.periods_per_day)]

        # Map solved instances
        for inst_id in sorted(solved_assignments.keys()):
            assign = solved_assignments[inst_id]
            start = assign["start_slot"]
            room_id = assign["room_id"]
            duration = instances_duration[inst_id]
            
            # Extract event
            matching_event = None
            for e_id, e in events_dict.items():
                if e_id in inst_id:
                    matching_event = e
                    break
                    
            if not matching_event:
                continue

            # Check if this cohort is a projection target
            cohort_ids = {c.cohort_id for c in matching_event.projections.section_projections}
            if cohort_id not in cohort_ids:
                continue

            # Generate labels
            room_name = rooms_names.get(room_id, "TBD")
            fac_names = [f.name for f in matching_event.projections.faculty_projections]
            facs_str = " & ".join(fac_names)

            # Format cell content
            is_shared = len(cohort_ids) > 1
            code = matching_event.identity.subject_code
            if is_shared:
                other_cohorts = sorted(list(cohort_ids))
                cohorts_label = " + ".join(other_cohorts)
                cell_content = f"{code} - {matching_event.subject_name} (Shared: {cohorts_label}) in {room_name}"
            else:
                cell_content = f"{code} - {matching_event.subject_name} ({facs_str}) in {room_name}"

            # Populate slots spanned by the duration
            for offset in range(duration):
                slot = start + offset
                day = slot // self.periods_per_day
                period = slot % self.periods_per_day
                if period < self.periods_per_day and day < self.days_per_week:
                    grid[period][day] = cell_content

        self.cache.set(cache_key, grid)
        return grid
