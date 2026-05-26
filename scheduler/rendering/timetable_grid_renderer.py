from typing import List, Dict, Tuple, Any, Optional
from scheduler.domain_models.models import Section, Subject, AcademicCalendar, CohortGroup, ElectiveGroup, SharedTeachingBlock
from scheduler.rendering.cohort_renderer import CohortRenderer
from scheduler.rendering.elective_renderer import ElectiveRenderer
from scheduler.rendering.shared_interval_renderer import SharedIntervalRenderer

class GridCell:
    """
    Represents a rich, structured single timetable cell.
    Supports detailed properties for shared cohort sessions, elective placeholders,
    standard classes, and occupancy metrics.
    """
    def __init__(
        self,
        cell_type: str = "FREE",  # "FREE", "STANDARD", "COHORT", "ELECTIVE"
        subject_code: str = "",
        subject_name: str = "",
        faculties: List[str] = None,
        room: str = "",
        is_shared: bool = False,
        shared_with: List[str] = None,
        is_elective: bool = False,
        elective_subjects: List[str] = None,
        occupancy_rate: float = 0.0,
        subject_id: str = "",
        room_id: str = ""
    ):
        self.cell_type = cell_type
        self.subject_code = subject_code
        self.subject_name = subject_name
        self.faculties = faculties or []
        self.room = room
        self.is_shared = is_shared
        self.shared_with = shared_with or []
        self.is_elective = is_elective
        self.elective_subjects = elective_subjects or []
        self.occupancy_rate = occupancy_rate
        self.subject_id = subject_id
        self.room_id = room_id

    def __str__(self) -> str:
        """
        Maintains backward compatibility with simple string-based grid structures
        while providing standard formatted visual outputs.
        """
        if self.cell_type == "FREE":
            return "FREE"
        elif self.cell_type == "COHORT":
            sharing_tag = f" [Shared with {' + '.join(self.shared_with)}]" if self.shared_with else ""
            room_suffix = f" in {self.room}" if self.room else ""
            return f"{self.subject_name}{sharing_tag}{room_suffix}"
        elif self.cell_type == "ELECTIVE":
            inner_desc = " / ".join(self.elective_subjects)
            return f"{self.subject_name} ({inner_desc})"
        else:
            room_suffix = f" ({self.room})" if self.room else ""
            return f"{self.subject_name}{room_suffix}"


class TimetableGridRenderer:
    """
    Main coordinator for constructing the rich multidimensional timetable grids
    for sections, faculty, and cohort views.
    """
    def __init__(
        self,
        calendar: AcademicCalendar,
        subjects: List[Subject],
        cohort_groups: List[CohortGroup] = None,
        elective_groups: List[ElectiveGroup] = None,
        shared_blocks: List[SharedTeachingBlock] = None
    ):
        self.calendar = calendar
        self.subjects = subjects
        self.subjects_dict = {sub.id: sub for sub in subjects}
        self.cohort_groups = cohort_groups or []
        self.elective_groups = elective_groups or []
        self.shared_blocks = shared_blocks or []

        self.cohort_renderer = CohortRenderer(self.cohort_groups, self.shared_blocks)
        self.elective_renderer = ElectiveRenderer(self.elective_groups)
        self.shared_interval_renderer = SharedIntervalRenderer()

    def build_section_grid(
        self,
        solver: Any,
        section_id: str,
        occupancy: Dict[Tuple[str, str, int], Any],
        rooms_vars: Dict[Tuple[str, str, int, str], Any],
        intervals: Dict[str, Dict[str, List[Dict[str, Any]]]]
    ) -> List[List[GridCell]]:
        """
        Builds a 2D matrix of shape (periods_per_day, days_per_week) containing
        GridCell objects for a specific section.
        """
        grid = []
        for period in range(self.calendar.periods_per_day):
            row = []
            for day in range(self.calendar.days_per_week):
                ts_match = [ts for ts in self.calendar.time_slots if ts.day == day and ts.period == period]
                if not ts_match:
                    row.append(GridCell(cell_type="FREE"))
                    continue
                ts_id = ts_match[0].id

                # 1. Check for active Elective Placeholder Block
                elective_cell = self.elective_renderer.render_elective_cell(
                    solver, section_id, ts_id, occupancy, rooms_vars, intervals
                )
                if elective_cell:
                    row.append(elective_cell)
                    continue

                # 2. Check for active Shared Cohort Teaching Block
                cohort_cell = self.cohort_renderer.render_cohort_cell(
                    solver, section_id, ts_id, occupancy, rooms_vars, intervals, self.subjects_dict
                )
                if cohort_cell:
                    row.append(cohort_cell)
                    continue

                # 3. Check for standard or joint class
                standard_cell = self.shared_interval_renderer.render_standard_cell(
                    solver, section_id, ts_id, occupancy, rooms_vars, intervals, self.subjects_dict
                )
                if standard_cell:
                    row.append(standard_cell)
                else:
                    row.append(GridCell(cell_type="FREE"))
            grid.append(row)
        return grid
