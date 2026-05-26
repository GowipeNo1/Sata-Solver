from typing import List, Dict, Any
from scheduler.domain_models.canonical_ontology import InstitutionalEvent
from scheduler.rendering.rendering_cache import RenderingCache
from scheduler.rendering.section_view_renderer import SectionViewRenderer
from scheduler.rendering.faculty_view_renderer import FacultyViewRenderer
from scheduler.rendering.room_view_renderer import RoomViewRenderer
from scheduler.rendering.rendering_validator import RenderingValidator

class EventProjectionRenderer:
    """
    Main coordinator for constructing, caching, and validating multi-view projection grids.
    """
    def __init__(self, periods_per_day: int, days_per_week: int):
        self.periods_per_day = periods_per_day
        self.days_per_week = days_per_week
        self.cache = RenderingCache()
        
        self.section_renderer = SectionViewRenderer(periods_per_day, days_per_week, self.cache)
        self.faculty_renderer = FacultyViewRenderer(periods_per_day, days_per_week, self.cache)
        self.room_renderer = RoomViewRenderer(periods_per_day, days_per_week, self.cache)

    def generate_all_views(
        self,
        solved_assignments: Dict[str, Dict[str, Any]],
        events_dict: Dict[str, InstitutionalEvent],
        instances_duration: Dict[str, int],
        cohort_ids: List[str],
        faculty_ids: List[str],
        room_ids: List[str],
        rooms_names: Dict[str, str]
    ) -> Dict[str, Any]:
        """
        Builds section grids, faculty grids, and room grids on the fly,
        and runs cross-validation checks to ensure alignment.
        """
        # 1. Project Cohorts
        section_grids = {}
        for cid in cohort_ids:
            section_grids[cid] = self.section_renderer.build_cohort_grid(
                cohort_id=cid,
                solved_assignments=solved_assignments,
                events_dict=events_dict,
                instances_duration=instances_duration,
                rooms_names=rooms_names
            )

        # 2. Project Faculty
        faculty_grids = {}
        for fid in faculty_ids:
            faculty_grids[fid] = self.faculty_renderer.build_faculty_grid(
                faculty_id=fid,
                solved_assignments=solved_assignments,
                events_dict=events_dict,
                instances_duration=instances_duration,
                rooms_names=rooms_names
            )

        # 3. Project Rooms
        room_grids = {}
        for rid in room_ids:
            room_grids[rid] = self.room_renderer.build_room_grid(
                room_id=rid,
                solved_assignments=solved_assignments,
                events_dict=events_dict,
                instances_duration=instances_duration
            )

        # 4. Cross-Validate views alignment
        RenderingValidator.validate_views_alignment(
            solved_assignments=solved_assignments,
            events_dict=events_dict,
            instances_duration=instances_duration,
            section_grids=section_grids,
            faculty_grids=faculty_grids,
            room_grids=room_grids,
            periods_per_day=self.periods_per_day,
            days_per_week=self.days_per_week
        )

        return {
            "section_grids": section_grids,
            "faculty_grids": faculty_grids,
            "room_grids": room_grids
        }
