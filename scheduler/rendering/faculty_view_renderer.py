from typing import List, Dict, Any
from scheduler.domain_models.canonical_ontology import InstitutionalEvent
from scheduler.rendering.rendering_cache import RenderingCache

class FacultyViewRenderer:
    """
    Renders 2D faculty-specific grid timetables from canonical solved EventInstances.
    """
    def __init__(self, periods_per_day: int, days_per_week: int, cache: RenderingCache = None):
        self.periods_per_day = periods_per_day
        self.days_per_week = days_per_week
        self.cache = cache or RenderingCache()

    def build_faculty_grid(
        self,
        faculty_id: str,
        solved_assignments: Dict[str, Dict[str, Any]],
        events_dict: Dict[str, InstitutionalEvent],
        instances_duration: Dict[str, int],
        rooms_names: Dict[str, str]
    ) -> List[List[str]]:
        """
        Builds a 2D text-based grid for a specific faculty member representing their teaching timeline.
        """
        cache_key = f"faculty_{faculty_id}_grid"
        cached = self.cache.get(cache_key)
        if cached:
            return cached

        grid = [["FREE" for _ in range(self.days_per_week)] for _ in range(self.periods_per_day)]

        for inst_id in sorted(solved_assignments.keys()):
            assign = solved_assignments[inst_id]
            start = assign["start_slot"]
            room_id = assign["room_id"]
            duration = instances_duration[inst_id]
            
            matching_event = None
            for e_id, e in events_dict.items():
                if e_id in inst_id:
                    matching_event = e
                    break
                    
            if not matching_event:
                continue

            # Check if this instructor is a projection target
            faculty_ids = {f.faculty_id for f in matching_event.projections.faculty_projections}
            if faculty_id not in faculty_ids:
                continue

            room_name = rooms_names.get(room_id, "TBD")
            cohorts_names = [c.name for c in matching_event.projections.section_projections]
            cohorts_str = " + ".join(cohorts_names)

            code = matching_event.identity.subject_code
            cell_content = f"{code} - {matching_event.subject_name} ({cohorts_str}) in {room_name}"

            for offset in range(duration):
                slot = start + offset
                day = slot // self.periods_per_day
                period = slot % self.periods_per_day
                if period < self.periods_per_day and day < self.days_per_week:
                    grid[period][day] = cell_content

        self.cache.set(cache_key, grid)
        return grid
