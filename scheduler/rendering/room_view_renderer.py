from typing import List, Dict, Any
from scheduler.domain_models.canonical_ontology import InstitutionalEvent
from scheduler.rendering.rendering_cache import RenderingCache

class RoomViewRenderer:
    """
    Renders 2D room-specific grid timetables from canonical solved EventInstances.
    """
    def __init__(self, periods_per_day: int, days_per_week: int, cache: RenderingCache = None):
        self.periods_per_day = periods_per_day
        self.days_per_week = days_per_week
        self.cache = cache or RenderingCache()

    def build_room_grid(
        self,
        room_id: str,
        solved_assignments: Dict[str, Dict[str, Any]],
        events_dict: Dict[str, InstitutionalEvent],
        instances_duration: Dict[str, int]
    ) -> List[List[str]]:
        """
        Builds a 2D text-based grid for a specific room showing scheduled classes.
        """
        cache_key = f"room_{room_id}_grid"
        cached = self.cache.get(cache_key)
        if cached:
            return cached

        grid = [["FREE" for _ in range(self.days_per_week)] for _ in range(self.periods_per_day)]

        for inst_id in sorted(solved_assignments.keys()):
            assign = solved_assignments[inst_id]
            start = assign["start_slot"]
            assigned_room = assign["room_id"]
            duration = instances_duration[inst_id]
            
            if assigned_room != room_id:
                continue

            matching_event = None
            for e_id, e in events_dict.items():
                if e_id in inst_id:
                    matching_event = e
                    break
                    
            if not matching_event:
                continue

            fac_names = [f.name for f in matching_event.projections.faculty_projections]
            facs_str = " & ".join(fac_names)
            cohorts_names = [c.name for c in matching_event.projections.section_projections]
            cohorts_str = " + ".join(cohorts_names)

            code = matching_event.identity.subject_code
            cell_content = f"{code} - {matching_event.subject_name} ({facs_str}) with {cohorts_str}"

            for offset in range(duration):
                slot = start + offset
                day = slot // self.periods_per_day
                period = slot % self.periods_per_day
                if period < self.periods_per_day and day < self.days_per_week:
                    grid[period][day] = cell_content

        self.cache.set(cache_key, grid)
        return grid
