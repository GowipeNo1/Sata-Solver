from typing import List, Dict, Tuple, Any
from scheduler.domain_models.models import Room, Section, CohortGroup
from scheduler.rendering.timetable_grid_renderer import GridCell

class OccupancyVisualizer:
    """
    Analyzes classroom and faculty utilization rates to attach occupancy metrics
    and premium styling tokens to individual GridCells.
    """
    def __init__(
        self,
        rooms: List[Room],
        sections: List[Section],
        cohort_groups: List[CohortGroup] = None
    ):
        self.rooms_dict = {r.id: r for r in rooms}
        self.sections_dict = {s.id: s for s in sections}
        self.cohort_groups = cohort_groups or []

        # Precompute cohort total student counts
        self.cohort_student_counts = {}
        for cg in self.cohort_groups:
            total_students = sum(
                self.sections_dict[sec_id].student_count 
                for sec_id in cg.section_ids 
                if sec_id in self.sections_dict
            )
            self.cohort_student_counts[cg.id] = total_students

    def apply_occupancy_metrics(self, grid: List[List[GridCell]], section_id: str) -> None:
        """
        Iterates over a 2D GridCell matrix, calculating precise student-to-capacity occupancy rates,
        and annotates cells with styling properties.
        """
        for row in grid:
            for cell in row:
                if cell.cell_type == "FREE":
                    cell.occupancy_rate = 0.0
                    continue

                if cell.room_id and cell.room_id in self.rooms_dict:
                    room = self.rooms_dict[cell.room_id]

                    if cell.cell_type == "COHORT":
                        # Lookup student count for the entire cohort
                        cohort_group = None
                        for cg in self.cohort_groups:
                            if section_id in cg.section_ids:
                                cohort_group = cg
                                break
                        if cohort_group:
                            students = self.cohort_student_counts.get(cohort_group.id, 0)
                        else:
                            students = self.sections_dict[section_id].student_count
                    else:
                        students = self.sections_dict[section_id].student_count

                    cell.occupancy_rate = round(students / room.capacity, 2)
                else:
                    # No room assigned yet or room not found
                    cell.occupancy_rate = 0.0

    def get_color_token(self, cell: GridCell) -> Dict[str, str]:
        """
        Returns harmonized HSL/HEX styling parameters based on cell type and occupancy rate.
        Supports enterprise-grade theme tokens.
        """
        if cell.cell_type == "FREE":
            return {"bg": "#f7fafc", "border": "#cbd5e0", "text": "#718096"}
        
        if cell.cell_type == "COHORT":
            return {"bg": "#e0f7fa", "border": "#00acc1", "text": "#006064", "badge": "COHORT"}

        if cell.cell_type == "ELECTIVE":
            return {"bg": "#fff3e0", "border": "#fb8c00", "text": "#e65100", "badge": "ELECTIVE"}

        # Standard class coloring based on occupancy rate
        rate = cell.occupancy_rate
        if rate == 0.0:
            return {"bg": "#edf2f7", "border": "#a0aec0", "text": "#2d3748"}
        elif rate <= 0.5:
            # Low occupancy - Green theme
            return {"bg": "#e6fffa", "border": "#319795", "text": "#234e52"}
        elif rate <= 0.85:
            # Optimal - Soft Blue/Teal theme
            return {"bg": "#ebf8ff", "border": "#3182ce", "text": "#2b6cb0"}
        else:
            # Near Capacity - Warm Warning theme
            return {"bg": "#fff5f5", "border": "#e53e3e", "text": "#9b2c2c"}
