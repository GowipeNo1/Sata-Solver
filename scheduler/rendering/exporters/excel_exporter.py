import os
from typing import List, Dict, Tuple, Any
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from scheduler.rendering.timetable_grid_renderer import GridCell
from scheduler.rendering.occupancy_visualizer import OccupancyVisualizer
from scheduler.domain_models.models import AcademicCalendar

class ExcelExporter:
    """
    Exports clean, highly structured, and beautifully styled spreadsheets
    using openpyxl with harmonized cell-filling occupancy themes.
    """
    def __init__(self, calendar: AcademicCalendar, visualizer: OccupancyVisualizer):
        self.calendar = calendar
        self.visualizer = visualizer

    def export_timetable(
        self,
        output_path: str,
        title: str,
        subtitle: str,
        grid: List[List[GridCell]]
    ) -> None:
        """
        Generates a standalone Excel spreadsheet file for a single timetable grid layout.
        """
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Schedule"
        ws.views.sheetView[0].showGridLines = True

        # Styles
        title_font = Font(name="Segoe UI", size=16, bold=True, color="1A365D")
        sub_font = Font(name="Segoe UI", size=10, italic=True, color="4A5568")
        header_font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="1A365D", end_color="1A365D", fill_type="solid")
        
        cell_font = Font(name="Segoe UI", size=9, bold=True)
        free_font = Font(name="Segoe UI", size=9, italic=True, color="A0AEC0")
        
        align_center = Alignment(horizontal="center", vertical="center", wrap_text=True)
        
        thin_side = Side(border_style="thin", color="CBD5E0")
        thin_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

        # 1. Header Information
        ws.merge_cells("A1:H1")
        ws["A1"] = title.upper()
        ws["A1"].font = title_font
        ws["A1"].alignment = Alignment(horizontal="left", vertical="center")
        ws.row_dimensions[1].height = 30

        ws.merge_cells("A2:H2")
        ws["A2"] = subtitle
        ws["A2"].font = sub_font
        ws["A2"].alignment = Alignment(horizontal="left", vertical="center")
        ws.row_dimensions[2].height = 18

        # Spacer row
        ws.row_dimensions[3].height = 10

        # 2. Add Table Headers
        days_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"][:self.calendar.days_per_week]
        headers = ["Period"] + days_names
        
        ws.row_dimensions[4].height = 24
        for col_idx, h in enumerate(headers, 1):
            cell = ws.cell(row=4, column=col_idx, value=h)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = align_center
            cell.border = thin_border

        # 3. Add Timetable Grid Cells
        for p_idx in range(self.calendar.periods_per_day):
            row_num = p_idx + 5
            ws.row_dimensions[row_num].height = 45
            
            # Period Label
            cell_p = ws.cell(row=row_num, column=1, value=f"P{p_idx}")
            cell_p.font = Font(name="Segoe UI", size=10, bold=True, color="1A365D")
            cell_p.alignment = align_center
            cell_p.fill = PatternFill(start_color="EDF2F7", end_color="EDF2F7", fill_type="solid")
            cell_p.border = thin_border

            for d_idx in range(self.calendar.days_per_week):
                cell_data = grid[p_idx][d_idx]
                col_num = d_idx + 2
                
                # Fetch color token (stripping the # symbol for openpyxl hex)
                token = self.visualizer.get_color_token(cell_data)
                bg_hex = token["bg"].lstrip("#")
                border_hex = token["border"].lstrip("#")
                text_hex = token["text"].lstrip("#")

                # Set values
                if cell_data.cell_type == "FREE":
                    value = "FREE"
                elif cell_data.cell_type == "COHORT":
                    shared = f"\n[Shared with {' + '.join(cell_data.shared_with)}]" if cell_data.shared_with else ""
                    room = f"\nin {cell_data.room}" if cell_data.room else ""
                    value = f"{cell_data.subject_name}{shared}{room}"
                elif cell_data.cell_type == "ELECTIVE":
                    inner_desc = " / ".join(cell_data.elective_subjects)
                    value = f"{cell_data.subject_name}\n({inner_desc})"
                else:
                    room = f"\n({cell_data.room})" if cell_data.room else ""
                    fac = f"\n{', '.join(cell_data.faculties)}" if cell_data.faculties else ""
                    value = f"{cell_data.subject_name}{fac}{room}"

                c = ws.cell(row=row_num, column=col_num, value=value)
                c.alignment = align_center
                c.border = thin_border
                c.fill = PatternFill(start_color=bg_hex, end_color=bg_hex, fill_type="solid")
                
                if cell_data.cell_type == "FREE":
                    c.font = free_font
                else:
                    c.font = Font(name="Segoe UI", size=9, bold=True, color=text_hex)

        # 4. Set Fixed Auto Widths for readable layout
        ws.column_dimensions['A'].width = 12
        for col_idx in range(2, self.calendar.days_per_week + 2):
            col_letter = get_column_letter(col_idx)
            ws.column_dimensions[col_letter].width = 24

        wb.save(output_path)
