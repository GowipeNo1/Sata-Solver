import os
from typing import List, Dict, Tuple, Any
from scheduler.rendering.timetable_grid_renderer import GridCell
from scheduler.rendering.occupancy_visualizer import OccupancyVisualizer
from scheduler.domain_models.models import AcademicCalendar

class HTMLExporter:
    """
    Renders gorgeous, self-contained responsive HTML dashboards
    using modern CSS grid layouts, soft interactive hover shadows, and glassmorphism.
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
        Generates a standalone, fully-designed HTML interactive dashboard.
        """
        days_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"][:self.calendar.days_per_week]
        
        # Build Grid Rows HTML
        rows_html = []
        for p_idx in range(self.calendar.periods_per_day):
            cols_html = [f"<div class='time-label'>Period {p_idx}</div>"]
            
            for d_idx in range(self.calendar.days_per_week):
                cell = grid[p_idx][d_idx]
                token = self.visualizer.get_color_token(cell)
                
                bg = token["bg"]
                border = token["border"]
                text = token["text"]
                badge = token.get("badge", "")
                
                badge_html = f"<span class='badge' style='background-color: {border};'>{badge}</span>" if badge else ""
                
                if cell.cell_type == "FREE":
                    card_content = "<div class='free-text'>FREE SLOT</div>"
                elif cell.cell_type == "COHORT":
                    shared = f"<div class='shared-list'>↔ Shared: {' + '.join(cell.shared_with)}</div>" if cell.shared_with else ""
                    room = f"<div class='room-tag'>Room: {cell.room}</div>" if cell.room else ""
                    card_content = f"<div class='subject-title'>{cell.subject_name}</div>{shared}{room}"
                elif cell.cell_type == "ELECTIVE":
                    inner_desc = " / ".join(cell.elective_subjects)
                    card_content = f"<div class='subject-title'>📚 {cell.subject_name}</div><div class='elective-list'>({inner_desc})</div>"
                else:
                    room = f"<div class='room-tag'>Room: {cell.room}</div>" if cell.room else ""
                    faculty = f"<div class='faculty-tag'>{', '.join(cell.faculties)}</div>" if cell.faculties else ""
                    card_content = f"<div class='subject-title'>{cell.subject_name}</div>{faculty}{room}"

                cell_html = f"""
                <div class="cell-card" style="background-color: {bg}; border-left: 5px solid {border}; color: {text};">
                    {badge_html}
                    {card_content}
                </div>
                """
                cols_html.append(cell_html)
                
            rows_html.append(f"<div class='grid-row'>{''.join(cols_html)}</div>")

        headers_html = ["<div class='header-label'>Time</div>"] + [f"<div class='header-label'>{day}</div>" for day in days_names]
        headers_row = f"<div class='grid-row header-row'>{''.join(headers_html)}</div>"

        html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&display=swap" rel="stylesheet">
    <style>
        * {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }}
        body {{
            font-family: 'Outfit', sans-serif;
            background-color: #f0f4f8;
            color: #2d3748;
            padding: 40px;
        }}
        .container {{
            max-width: 1400px;
            margin: 0 auto;
            background: rgba(255, 255, 255, 0.8);
            backdrop-filter: blur(10px);
            border-radius: 24px;
            padding: 40px;
            box-shadow: 0 20px 40px rgba(0, 0, 0, 0.05);
            border: 1px solid rgba(255, 255, 255, 0.4);
        }}
        header {{
            margin-bottom: 30px;
            border-bottom: 2px solid #e2e8f0;
            padding-bottom: 20px;
        }}
        h1 {{
            font-size: 2.2rem;
            color: #1a365d;
            font-weight: 800;
            letter-spacing: -1px;
            text-transform: uppercase;
        }}
        .subtitle {{
            font-size: 1.1rem;
            color: #4a5568;
            font-weight: 400;
            margin-top: 4px;
        }}
        .grid-container {{
            display: flex;
            flex-direction: column;
            gap: 12px;
        }}
        .grid-row {{
            display: grid;
            grid-template-columns: 100px repeat({len(days_names)}, 1fr);
            gap: 12px;
            align-items: stretch;
        }}
        .header-row {{
            margin-bottom: 8px;
        }}
        .header-label {{
            font-weight: 600;
            text-align: center;
            color: #1a365d;
            font-size: 0.95rem;
            padding: 8px;
            background: #e2e8f0;
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
        }}
        .time-label {{
            font-weight: 600;
            color: #4a5568;
            display: flex;
            align-items: center;
            justify-content: center;
            background: #edf2f7;
            border-radius: 8px;
            font-size: 0.85rem;
        }}
        .cell-card {{
            border-radius: 12px;
            padding: 16px;
            min-height: 100px;
            position: relative;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.02);
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
            display: flex;
            flex-direction: column;
            justify-content: center;
            border: 1px solid rgba(0, 0, 0, 0.03);
        }}
        .cell-card:hover {{
            transform: translateY(-4px) scale(1.02);
            box-shadow: 0 12px 20px rgba(0, 0, 0, 0.08);
            z-index: 10;
        }}
        .badge {{
            position: absolute;
            top: 8px;
            right: 8px;
            font-size: 0.6rem;
            font-weight: 800;
            color: white;
            padding: 2px 6px;
            border-radius: 4px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}
        .subject-title {{
            font-weight: 600;
            font-size: 0.95rem;
            margin-bottom: 4px;
            line-height: 1.2;
        }}
        .shared-list {{
            font-size: 0.72rem;
            font-weight: 600;
            opacity: 0.95;
            margin-top: 2px;
        }}
        .elective-list {{
            font-size: 0.75rem;
            opacity: 0.85;
            margin-top: 2px;
        }}
        .room-tag {{
            font-size: 0.75rem;
            opacity: 0.9;
            margin-top: auto;
            font-weight: 600;
        }}
        .faculty-tag {{
            font-size: 0.75rem;
            opacity: 0.8;
            margin-top: 2px;
        }}
        .free-text {{
            text-align: center;
            font-size: 0.8rem;
            font-weight: 600;
            letter-spacing: 0.5px;
            opacity: 0.35;
        }}
        .legend-banner {{
            margin-top: 40px;
            padding: 20px;
            background: white;
            border-radius: 16px;
            display: flex;
            gap: 20px;
            flex-wrap: wrap;
            justify-content: center;
            border: 1px solid #e2e8f0;
        }}
        .legend-item {{
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 0.85rem;
            font-weight: 600;
        }}
        .legend-color {{
            width: 14px;
            height: 14px;
            border-radius: 4px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>{title}</h1>
            <div class="subtitle">{subtitle}</div>
        </header>
        <div class="grid-container">
            {headers_row}
            {''.join(rows_html)}
        </div>
        <div class="legend-banner">
            <div class="legend-item"><div class="legend-color" style="background-color: #e0f7fa; border: 1px solid #00acc1;"></div>Shared Cohort Class (↔)</div>
            <div class="legend-item"><div class="legend-color" style="background-color: #fff3e0; border: 1px solid #fb8c00;"></div>Elective Placeholder Block (📚)</div>
            <div class="legend-item"><div class="legend-color" style="background-color: #e6fffa; border: 1px solid #319795;"></div>Standard Class (Low Utilization)</div>
            <div class="legend-item"><div class="legend-color" style="background-color: #ebf8ff; border: 1px solid #3182ce;"></div>Standard Class (Optimal Util)</div>
            <div class="legend-item"><div class="legend-color" style="background-color: #fff5f5; border: 1px solid #e53e3e;"></div>Standard Class (Near Capacity)</div>
        </div>
    </div>
</body>
</html>
"""
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html_content)
