import os
from typing import List, Dict, Tuple, Any
from reportlab.lib.pagesizes import letter, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from scheduler.rendering.timetable_grid_renderer import GridCell
from scheduler.rendering.occupancy_visualizer import OccupancyVisualizer
from scheduler.domain_models.models import AcademicCalendar, Section, Faculty, CohortGroup

class PDFExporter:
    """
    Renders high-fidelity, vector-based institutional PDF schedules using ReportLab.
    Applies custom HSL visual tokens for standard classes, cohorts, and electives.
    """
    def __init__(self, calendar: AcademicCalendar, visualizer: OccupancyVisualizer):
        self.calendar = calendar
        self.visualizer = visualizer
        self.styles = getSampleStyleSheet()
        
        # Define rich typography styles
        self.title_style = ParagraphStyle(
            'DocTitle',
            parent=self.styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=16,
            leading=20,
            textColor=colors.HexColor('#1a365d'),
            alignment=1  # Centered
        )
        self.subtitle_style = ParagraphStyle(
            'DocSubTitle',
            parent=self.styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=11,
            leading=14,
            textColor=colors.HexColor('#4a5568'),
            alignment=1  # Centered
        )
        self.cell_title_style = ParagraphStyle(
            'CellTitle',
            parent=self.styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=8,
            leading=9,
            textColor=colors.HexColor('#2d3748'),
            alignment=1
        )
        self.cell_sub_style = ParagraphStyle(
            'CellSub',
            parent=self.styles['Normal'],
            fontName='Helvetica',
            fontSize=7,
            leading=8,
            textColor=colors.HexColor('#4a5568'),
            alignment=1
        )

    def export_timetable(
        self,
        output_path: str,
        title: str,
        subtitle: str,
        grid: List[List[GridCell]]
    ) -> None:
        """
        Generates a standalone PDF file for a single timetable grid layout.
        """
        doc = SimpleDocTemplate(
            output_path,
            pagesize=landscape(letter),
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )

        elements = []
        
        # 1. Header Banner
        elements.append(Paragraph(title.upper(), self.title_style))
        elements.append(Spacer(1, 4))
        elements.append(Paragraph(subtitle, self.subtitle_style))
        elements.append(Spacer(1, 12))

        # 2. Build Grid Data Structure
        days_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"][:self.calendar.days_per_week]
        header_row = ["Period"] + days_names
        
        table_data = [header_row]
        bg_colors = []  # List of tuples: (col, row, hex_color)

        for p_idx in range(self.calendar.periods_per_day):
            row = [f"P{p_idx}"]
            for d_idx in range(self.calendar.days_per_week):
                cell = grid[p_idx][d_idx]
                
                # Fetch visual color token
                token = self.visualizer.get_color_token(cell)
                bg_colors.append((d_idx + 1, p_idx + 1, token["bg"]))

                # Format paragraph cell
                if cell.cell_type == "FREE":
                    p_text = f"<b>FREE</b>"
                elif cell.cell_type == "COHORT":
                    shared_tag = f"<br/><font size='6' color='#006064'>↔ Shared: {' + '.join(cell.shared_with)}</font>" if cell.shared_with else ""
                    room_suffix = f"<br/><font size='7' color='#006064'>in {cell.room}</font>" if cell.room else ""
                    p_text = f"<b>{cell.subject_name}</b>{shared_tag}{room_suffix}"
                elif cell.cell_type == "ELECTIVE":
                    inner_desc = " / ".join(cell.elective_subjects)
                    p_text = f"<b>📚 {cell.subject_name}</b><br/><font size='6' color='#e65100'>({inner_desc})</font>"
                else:
                    room_suffix = f"<br/><font size='7' color='#2b6cb0'>({cell.room})</font>" if cell.room else ""
                    faculty_suffix = f"<br/><font size='6.5' color='#4a5568'>{', '.join(cell.faculties)}</font>" if cell.faculties else ""
                    p_text = f"<b>{cell.subject_name}</b>{faculty_suffix}{room_suffix}"

                row.append(Paragraph(p_text, self.cell_title_style if cell.cell_type != "FREE" else self.cell_sub_style))
            table_data.append(row)

        # 3. Setup Table Styling
        col_widths = [50] + [110] * self.calendar.days_per_week
        t = Table(table_data, colWidths=col_widths)
        
        t_style = [
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a365d')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('TOPPADDING', (0, 0), (-1, 0), 8),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e0')),
            ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#a0aec0')),
        ]

        # Apply specific cell backgrounds
        for col, row_idx, hex_c in bg_colors:
            t_style.append(('BACKGROUND', (col, row_idx), (col, row_idx), colors.HexColor(hex_c)))

        t.setStyle(TableStyle(t_style))
        elements.append(t)
        elements.append(Spacer(1, 16))

        # 4. Generate Legend Banner
        legend_data = [[
            Paragraph("<b>LEGEND:</b>", self.cell_title_style),
            Paragraph("<font color='#006064'>■</font> Shared Cohort Session (↔)", self.cell_sub_style),
            Paragraph("<font color='#e65100'>■</font> Elective Placeholder Block (📚)", self.cell_sub_style),
            Paragraph("<font color='#234e52'>■</font> Standard Class (Low Utilization)", self.cell_sub_style),
            Paragraph("<font color='#2b6cb0'>■</font> Standard Class (Optimal Util)", self.cell_sub_style),
            Paragraph("<font color='#9b2c2c'>■</font> Standard Class (High Util)", self.cell_sub_style),
        ]]
        legend_table = Table(legend_data)
        legend_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f7fafc')),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#edf2f7')),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e0')),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        elements.append(legend_table)

        doc.build(elements)
