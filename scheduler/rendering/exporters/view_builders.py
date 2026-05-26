from typing import List, Dict, Tuple, Any
from scheduler.rendering.timetable_grid_renderer import GridCell, TimetableGridRenderer
from scheduler.rendering.occupancy_visualizer import OccupancyVisualizer
from scheduler.rendering.exporters.pdf_exporter import PDFExporter
from scheduler.rendering.exporters.excel_exporter import ExcelExporter
from scheduler.rendering.exporters.html_exporter import HTMLExporter
from scheduler.domain_models.models import AcademicCalendar, Section, Faculty, CohortGroup

class ViewBuildersAndExporters:
    """
    Coordinates building and exporting specialized views of the timetable:
    - Section-wise grids.
    - Faculty-wise grids.
    - Cohort-wise grids.
    Supports PDF, Excel, and HTML output targets.
    """
    def __init__(
        self,
        calendar: AcademicCalendar,
        sections: List[Section],
        faculties: List[Faculty],
        cohort_groups: List[CohortGroup],
        grid_renderer: TimetableGridRenderer,
        visualizer: OccupancyVisualizer
    ):
        self.calendar = calendar
        self.sections = sections
        self.faculties = faculties
        self.cohort_groups = cohort_groups
        self.grid_renderer = grid_renderer
        self.visualizer = visualizer

        self.pdf_exporter = PDFExporter(calendar, visualizer)
        self.excel_exporter = ExcelExporter(calendar, visualizer)
        self.html_exporter = HTMLExporter(calendar, visualizer)

    def export_all_section_timetables(
        self,
        solver: Any,
        occupancy: Dict[Tuple[str, str, int], Any],
        rooms_vars: Dict[Tuple[str, str, int, str], Any],
        intervals: Dict[str, Dict[str, List[Dict[str, Any]]]],
        output_dir: str,
        fmt: str = "pdf"
    ) -> List[str]:
        """
        Generates individual section timetables across all sections and saves them
        in the requested format ('pdf', 'xlsx', or 'html').
        """
        os.makedirs(output_dir, exist_ok=True)
        paths = []

        for sec in self.sections:
            grid = self.grid_renderer.build_section_grid(solver, sec.id, occupancy, rooms_vars, intervals)
            self.visualizer.apply_occupancy_metrics(grid, sec.id)

            filename = f"{sec.id}_Timetable.{fmt if fmt != 'xlsx' else 'xlsx'}"
            filepath = os.path.join(output_dir, filename)
            
            title = f"Timetable for Section {sec.name}"
            subtitle = f"Section ID: {sec.id} | Strength: {sec.student_count} Students"

            if fmt == "pdf":
                self.pdf_exporter.export_timetable(filepath, title, subtitle, grid)
            elif fmt == "xlsx":
                self.excel_exporter.export_timetable(filepath, title, subtitle, grid)
            elif fmt == "html":
                self.html_exporter.export_timetable(filepath, title, subtitle, grid)

            paths.append(filepath)

        return paths

    def export_all_faculty_timetables(
        self,
        solver: Any,
        occupancy: Dict[Tuple[str, str, int], Any],
        rooms_vars: Dict[Tuple[str, str, int, str], Any],
        intervals: Dict[str, Dict[str, List[Dict[str, Any]]]],
        output_dir: str,
        fmt: str = "pdf"
    ) -> List[str]:
        """
        Extracts and builds faculty-wise schedule grids by scanning all sections' grids,
        consolidating teaching assignments, and exports them in the selected format.
        """
        os.makedirs(output_dir, exist_ok=True)
        paths = []

        # 1. Build all section grids first to extract faculty info
        section_grids = {}
        for sec in self.sections:
            grid = self.grid_renderer.build_section_grid(solver, sec.id, occupancy, rooms_vars, intervals)
            self.visualizer.apply_occupancy_metrics(grid, sec.id)
            section_grids[sec.id] = grid

        # 2. For each faculty, build a dedicated grid
        for fac in self.faculties:
            fac_grid = []
            for p_idx in range(self.calendar.periods_per_day):
                row = []
                for d_idx in range(self.calendar.days_per_week):
                    # Find active classes taught by this faculty in this timeslot
                    active_cells = []
                    for sec_id, s_grid in section_grids.items():
                        c = s_grid[p_idx][d_idx]
                        if c.cell_type != "FREE" and fac.id in c.faculties:
                            active_cells.append((sec_id, c))

                    if not active_cells:
                        row.append(GridCell(cell_type="FREE"))
                    else:
                        # Faculty teaching one or more sections (e.g. shared cohort or joint class)
                        # We merge them into a single representation for the faculty's calendar view
                        sample_sec_id, sample_cell = active_cells[0]
                        sec_list = [item[0] for item in active_cells]
                        
                        row.append(GridCell(
                            cell_type=sample_cell.cell_type,
                            subject_code=sample_cell.subject_code,
                            subject_name=sample_cell.subject_name,
                            faculties=[fac.id],
                            room=sample_cell.room,
                            is_shared=len(sec_list) > 1 or sample_cell.is_shared,
                            shared_with=[s for s in sec_list if s != sample_sec_id] + sample_cell.shared_with,
                            is_elective=sample_cell.is_elective,
                            elective_subjects=sample_cell.elective_subjects,
                            occupancy_rate=sample_cell.occupancy_rate,
                            subject_id=sample_cell.subject_id,
                            room_id=sample_cell.room_id
                        ))
                fac_grid.append(row)

            filename = f"Faculty_{fac.id}_Schedule.{fmt if fmt != 'xlsx' else 'xlsx'}"
            filepath = os.path.join(output_dir, filename)

            title = f"Teaching Schedule - {fac.name}"
            subtitle = f"Faculty ID: {fac.id} | Department: {fac.department}"

            if fmt == "pdf":
                self.pdf_exporter.export_timetable(filepath, title, subtitle, fac_grid)
            elif fmt == "xlsx":
                self.excel_exporter.export_timetable(filepath, title, subtitle, fac_grid)
            elif fmt == "html":
                self.html_exporter.export_timetable(filepath, title, subtitle, fac_grid)

            paths.append(filepath)

        return paths

    def export_all_cohort_timetables(
        self,
        solver: Any,
        occupancy: Dict[Tuple[str, str, int], Any],
        rooms_vars: Dict[Tuple[str, str, int, str], Any],
        intervals: Dict[str, Dict[str, List[Dict[str, Any]]]],
        output_dir: str,
        fmt: str = "pdf"
    ) -> List[str]:
        """
        Extracts and builds cohort-wise schedule grids and exports them.
        """
        os.makedirs(output_dir, exist_ok=True)
        paths = []

        # 1. Build all section grids first
        section_grids = {}
        for sec in self.sections:
            grid = self.grid_renderer.build_section_grid(solver, sec.id, occupancy, rooms_vars, intervals)
            self.visualizer.apply_occupancy_metrics(grid, sec.id)
            section_grids[sec.id] = grid

        # 2. Build grid for each cohort group
        for cg in self.cohort_groups:
            cohort_grid = []
            for p_idx in range(self.calendar.periods_per_day):
                row = []
                for d_idx in range(self.calendar.days_per_week):
                    # Check if there's a shared cohort class scheduled for this cohort
                    cohort_cell = None
                    for sec_id in cg.section_ids:
                        if sec_id in section_grids:
                            c = section_grids[sec_id][p_idx][d_idx]
                            if c.cell_type == "COHORT":
                                cohort_cell = c
                                break
                    
                    if cohort_cell:
                        row.append(cohort_cell)
                    else:
                        row.append(GridCell(cell_type="FREE"))
                cohort_grid.append(row)

            filename = f"Cohort_{cg.id}_Schedule.{fmt if fmt != 'xlsx' else 'xlsx'}"
            filepath = os.path.join(output_dir, filename)

            title = f"Cohort Schedule - {cg.name}"
            subtitle = f"Cohort Group ID: {cg.id} | Sections: {', '.join(cg.section_ids)}"

            if fmt == "pdf":
                self.pdf_exporter.export_timetable(filepath, title, subtitle, cohort_grid)
            elif fmt == "xlsx":
                self.excel_exporter.export_timetable(filepath, title, subtitle, cohort_grid)
            elif fmt == "html":
                self.html_exporter.export_timetable(filepath, title, subtitle, cohort_grid)

            paths.append(filepath)

        return paths
import os
