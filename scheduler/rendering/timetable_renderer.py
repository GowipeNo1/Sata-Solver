import os
from typing import List, Dict, Tuple, Any
from scheduler.domain_models.models import Section, Subject, AcademicCalendar, CohortGroup, ElectiveGroup, SharedTeachingBlock
from scheduler.rendering.timetable_grid_renderer import GridCell, TimetableGridRenderer
from scheduler.rendering.occupancy_visualizer import OccupancyVisualizer

class TimetableRenderer:
    """
    Main coordinator for formatting, exporting, and rendering section-specific
    timetables supporting shared cohort groups and synchronized elective blocks.
    Delegates to the refactored modular rendering modules under the hood.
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
        self.cohort_groups = cohort_groups or []
        self.elective_groups = elective_groups or []
        self.shared_blocks = shared_blocks or []
        
        self.grid_renderer = TimetableGridRenderer(
            calendar=self.calendar,
            subjects=self.subjects,
            cohort_groups=self.cohort_groups,
            elective_groups=self.elective_groups,
            shared_blocks=self.shared_blocks
        )

    def render_section_grid(
        self,
        solver: Any,
        section_id: str,
        occupancy: Dict[Tuple[str, str, int], Any],
        rooms_vars: Dict[Tuple[str, str, int, str], Any],
        intervals: Dict[str, Dict[str, List[Dict[str, Any]]]]
    ) -> List[List[str]]:
        """
        Generates a 2D matrix of shape (periods_per_day, days_per_week) containing
        the beautifully formatted class description string for each slot.
        """
        grid_cells = self.grid_renderer.build_section_grid(
            solver=solver,
            section_id=section_id,
            occupancy=occupancy,
            rooms_vars=rooms_vars,
            intervals=intervals
        )
        # Symmetrical map to list of strings
        return [[str(cell) for cell in row] for row in grid_cells]

    def render_rich_section_grid(
        self,
        solver: Any,
        section_id: str,
        occupancy: Dict[Tuple[str, str, int], Any],
        rooms_vars: Dict[Tuple[str, str, int, str], Any],
        intervals: Dict[str, Dict[str, List[Dict[str, Any]]]]
    ) -> List[List[GridCell]]:
        """
        New premium API: returns GridCell objects with rich metadata.
        """
        return self.grid_renderer.build_section_grid(
            solver=solver,
            section_id=section_id,
            occupancy=occupancy,
            rooms_vars=rooms_vars,
            intervals=intervals
        )

    def export_text_timetable(
        self,
        solver: Any,
        section: Section,
        occupancy: Dict[Tuple[str, str, int], Any],
        rooms_vars: Dict[Tuple[str, str, int, str], Any],
        intervals: Dict[str, Dict[str, List[Dict[str, Any]]]]
    ) -> str:
        """
        Renders an ASCII text-based grid visualization of the section timetable.
        """
        grid = self.render_section_grid(solver, section.id, occupancy, rooms_vars, intervals)
        days_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"][:self.calendar.days_per_week]
        
        output = []
        output.append("=" * 130)
        output.append(f" TIMETABLE FOR SECTION: {section.name} ({section.id})")
        output.append("=" * 130)
        
        col_width = 35
        header = f"{'Period':<8} | " + " | ".join(f"{day:<{col_width}}" for day in days_names)
        output.append(header)
        output.append("-" * 130)
        
        for period in range(self.calendar.periods_per_day):
            row_cells = [grid[period][day] for day in range(self.calendar.days_per_week)]
            row_str = f"P{period:<7} | " + " | ".join(f"{cell:<{col_width}}" for cell in row_cells)
            output.append(row_str)
            
        return "\n".join(output)
