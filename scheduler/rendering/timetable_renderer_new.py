"""
TimetableRenderer  —  Pure presentation layer.
Formats read-only projections into standalone, print-friendly HTML timetables.
No mutations, no occupancy logic, no solver state.
"""
from typing import Dict, List, Any, Optional
from scheduler.rendering.projection_builders import ViewCellDTO

# ──────────────────────────────────────────────────────────────────────────────
# Constants
# ──────────────────────────────────────────────────────────────────────────────
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
PERIODS_PER_DAY = 8

# Period labels (period index 0-7 → human label)
PERIOD_LABELS = [
    "08:00 – 09:00",
    "09:00 – 10:00",
    "10:00 – 11:00",
    "11:00 – 12:00",
    "12:00 – 01:00",  # Lunch
    "01:00 – 02:00",
    "02:00 – 03:00",
    "03:00 – 04:00",
]
LUNCH_PERIOD = 4   # period index that is the lunch break

# Subject-type colour palette (background, text)
_PALETTE = [
    ("#4F46E5", "#EEF2FF"),  # indigo
    ("#0891B2", "#ECFEFF"),  # cyan
    ("#059669", "#ECFDF5"),  # emerald
    ("#D97706", "#FFFBEB"),  # amber
    ("#DB2777", "#FDF2F8"),  # pink
    ("#7C3AED", "#F5F3FF"),  # violet
    ("#DC2626", "#FEF2F2"),  # red
    ("#2563EB", "#EFF6FF"),  # blue
    ("#65A30D", "#F7FEE7"),  # lime
    ("#9333EA", "#FAF5FF"),  # purple
    ("#F59E0B", "#FFFBEB"),  # yellow
    ("#06B6D4", "#ECFEFF"),  # sky
]
LAB_COLOUR   = ("#1E293B", "#F0FDF4")
FREE_COLOUR  = ("#F8FAFC", "#94A3B8")
LUNCH_COLOUR = ("#F1F5F9", "#64748B")


# ──────────────────────────────────────────────────────────────────────────────
# CSS (embedded in every file → zero external deps)
# ──────────────────────────────────────────────────────────────────────────────
_CSS = """
:root {
    --bg: #F8FAFC;
    --surface: #FFFFFF;
    --border: #E2E8F0;
    --text: #1E293B;
    --subtext: #64748B;
    --header-bg: #1E293B;
    --header-text: #F8FAFC;
    --lunch-bg: #F1F5F9;
    --free-bg: #F8FAFC;
    --radius: 8px;
    --shadow: 0 1px 3px rgba(0,0,0,.08), 0 1px 2px rgba(0,0,0,.05);
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
    font-family: 'Inter', system-ui, -apple-system, sans-serif;
    background: var(--bg);
    color: var(--text);
    padding: 24px 32px;
}
h1.page-title {
    font-size: 1.5rem;
    font-weight: 700;
    letter-spacing: -.02em;
    margin-bottom: 4px;
}
.subtitle {
    font-size: .875rem;
    color: var(--subtext);
    margin-bottom: 24px;
}
.badge {
    display: inline-block;
    font-size: .7rem;
    font-weight: 600;
    letter-spacing: .04em;
    text-transform: uppercase;
    padding: 2px 8px;
    border-radius: 999px;
    background: #E0E7FF;
    color: #4F46E5;
    margin-bottom: 16px;
}

/* ── Grid ── */
.tt-wrap { overflow-x: auto; border-radius: var(--radius); box-shadow: var(--shadow); }
table.tt {
    width: 100%;
    border-collapse: collapse;
    background: var(--surface);
    border-radius: var(--radius);
    overflow: hidden;
}
table.tt th, table.tt td {
    border: 1px solid var(--border);
    padding: 0;
    vertical-align: top;
}
table.tt thead th {
    background: var(--header-bg);
    color: var(--header-text);
    text-align: center;
    font-size: .75rem;
    font-weight: 600;
    letter-spacing: .04em;
    text-transform: uppercase;
    padding: 8px 6px;
}
table.tt thead th.day-header {
    width: 70px;
    min-width: 70px;
}
table.tt thead th.break-header, table.tt thead th.lunch-header {
    width: 35px;
    min-width: 35px;
    background: #475569;
}
table.tt tbody td.day-label {
    background: #BDD7EE;
    color: #1E293B;
    text-align: center;
    font-weight: 700;
    font-size: .78rem;
    vertical-align: middle;
    padding: 12px 6px;
    width: 70px;
    min-width: 70px;
    text-transform: uppercase;
}
table.tt tbody td.cell-break, table.tt tbody td.cell-lunch-v {
    background: #F1F5F9;
    color: #475569;
    font-weight: 700;
    font-size: .72rem;
    letter-spacing: .1em;
    text-align: center;
    vertical-align: middle;
    width: 35px;
    min-width: 35px;
    padding: 12px 4px;
    line-height: 1.4;
    text-transform: uppercase;
}
table.tt tbody td {
    min-width: 90px;
    vertical-align: middle;
}

/* ── Cell ── */
.cell {
    display: flex;
    flex-direction: column;
    padding: 4px;
    gap: 3px;
    height: 100%;
    justify-content: center;
}
.cell-free {
    background: var(--free-bg);
    min-height: 68px;
    display: flex;
    align-items: center;
    justify-content: center;
    color: #CBD5E1;
    font-size: .65rem;
    font-weight: 600;
    letter-spacing: .05em;
    height: 100%;
}
.cell-event {
    border-radius: 6px;
    padding: 5px 6px;
    min-height: 60px;
    display: flex;
    flex-direction: column;
    gap: 2px;
}
.ev-code {
    font-size: .68rem;
    font-weight: 700;
    letter-spacing: .04em;
    text-transform: uppercase;
    opacity: .9;
}
.ev-name {
    font-size: .72rem;
    font-weight: 600;
    line-height: 1.1;
    margin-top: 1px;
}
.ev-meta {
    font-size: .65rem;
    opacity: .8;
    margin-top: 2px;
    padding-top: 2px;
    border-top: 1px solid rgba(255,255,255,0.15);
    line-height: 1.2;
}
.ev-meta span { display: block; }
.badge-lab {
    display: inline-block;
    font-size: .6rem;
    font-weight: 700;
    letter-spacing: .06em;
    text-transform: uppercase;
    padding: 1px 6px;
    border-radius: 4px;
    background: rgba(255,255,255,.3);
    margin-bottom: 2px;
    align-self: flex-start;
}
.conflict-ring {
    outline: 2px solid #EF4444;
    outline-offset: -2px;
}

/* ── Legend ── */
.legend {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin-top: 20px;
}
.legend-item {
    display: flex;
    align-items: center;
    gap: 6px;
    font-size: .75rem;
    color: var(--subtext);
}
.legend-swatch {
    width: 12px; height: 12px;
    border-radius: 3px;
    flex-shrink: 0;
}

/* ── Back link ── */
.back-link {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: .8rem;
    color: var(--subtext);
    text-decoration: none;
    margin-bottom: 20px;
    padding: 6px 12px;
    border: 1px solid var(--border);
    border-radius: 6px;
    background: var(--surface);
    transition: border-color .15s, color .15s;
}
.back-link:hover { border-color: #94A3B8; color: var(--text); }

.print-btn {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: .8rem;
    font-weight: 600;
    color: #FFFFFF;
    text-decoration: none;
    margin-bottom: 20px;
    padding: 6px 12px;
    border: none;
    border-radius: 6px;
    background: #4F46E5;
    cursor: pointer;
    transition: background .15s;
    margin-left: 10px;
}
.print-btn:hover { background: #4338CA; }

/* ── Print ── */
@media print {
    body { padding: 8px; }
    .back-link, .legend, .print-btn { display: none; }
    table.tt { font-size: .68rem; }
    .cell-event { min-height: 48px; }
}
@media (max-width: 700px) {
    body { padding: 10px; }
}
"""

_GOOGLE_FONT = '<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">'


# ──────────────────────────────────────────────────────────────────────────────
# Colour assignment
# ──────────────────────────────────────────────────────────────────────────────
def _assign_colours(projection: Dict[int, List[ViewCellDTO]]):
    """Returns a dict: course_code -> (bg, text)."""
    seen: Dict[str, tuple] = {}
    palette_idx = 0
    for cells in projection.values():
        for cell in cells:
            key = cell.course_code
            if key not in seen:
                if cell.is_elective:
                    seen[key] = LAB_COLOUR
                else:
                    seen[key] = _PALETTE[palette_idx % len(_PALETTE)]
                    palette_idx += 1
    return seen


# ──────────────────────────────────────────────────────────────────────────────
# Core HTML builder
# ──────────────────────────────────────────────────────────────────────────────
def _render_cell_td(day_cells: List[ViewCellDTO], colours: Dict[str, tuple]) -> str:
    if not day_cells:
        return "      <td><div class='cell-free'>FREE</div></td>"

    td_parts = ["      <td><div class='cell'>"]
    for cell in day_cells:
        bg, fg = colours.get(cell.course_code, ("#4F46E5", "#EEF2FF"))
        conflict_cls = " conflict-ring" if cell.has_conflict else ""
        lab_badge = "<span class='badge-lab'>LAB</span>" if cell.is_elective else ""
        fac_str = ", ".join(f for f in cell.faculties if f and not any(
            p in str(f).upper() for p in ("TBD", "NF-", "TBD_")))
        room_str = (cell.room_id or "").replace("_Y4", "")
        
        # Format the course name with truncating
        ev_name = cell.course_name
        if len(ev_name) > 36:
            ev_name = ev_name[:36] + "…"
            
        td_parts.append(
            f"  <div class='cell-event{conflict_cls}' style='background:{bg};color:{fg}'>"
            f"{lab_badge}"
            f"<div class='ev-code'>{cell.course_code}</div>"
            f"<div class='ev-name'>{ev_name}</div>"
            f"<div class='ev-meta'>"
            f"<span>👤 {fac_str or 'TBD'}</span>"
            f"<span>🏫 {room_str or '—'}</span>"
            f"</div></div>"
        )
    td_parts.append("</div></td>")
    return "\n".join(td_parts)


def _build_grid(
    projection: Dict[int, List[ViewCellDTO]],
    colours: Dict[str, tuple],
    periods_per_day: int = PERIODS_PER_DAY,
    days: List[str] = DAYS,
) -> str:
    """Builds the 10-column landscape <table> HTML grid from a slot-keyed projection."""
    num_days = len(days)

    # 1. Build a lookup: (day_idx, period_idx) -> list[ViewCellDTO]
    cell_map: Dict[tuple, List[ViewCellDTO]] = {}
    for slot, cells in projection.items():
        day_idx = slot // periods_per_day
        period_idx = slot % periods_per_day
        if 0 <= day_idx < num_days and 0 <= period_idx < periods_per_day:
            key = (day_idx, period_idx)
            cell_map.setdefault(key, [])
            cell_map[key].extend(cells)

    # 2. Timing and period header labels
    TIMINGS = ["8:00-8:50", "8:50-9:40", "9:40-10:00",
               "10:00-10:50", "10:50-11:40", "11:40-12:30",
               "12:30-1:15", "1:15-2:00", "2:00-2:45"]

    lines = []
    lines.append("<table class='tt'>")
    lines.append("  <thead>")
    lines.append("    <tr>")
    lines.append("      <th rowspan='2' class='day-header'>Day</th>")
    for t in TIMINGS:
        if t == "9:40-10:00":
            lines.append("      <th class='break-header'>9:40-10:00</th>")
        elif t == "11:40-12:30":
            lines.append("      <th class='lunch-header'>11:40-12:30</th>")
        else:
            lines.append(f"      <th>{t}</th>")
    lines.append("    </tr>")
    lines.append("    <tr>")
    lines.append("      <th>P1</th>")
    lines.append("      <th>P2</th>")
    lines.append("      <th class='break-header'>BREAK</th>")
    lines.append("      <th>P3</th>")
    lines.append("      <th>P4</th>")
    lines.append("      <th class='lunch-header'>LUNCH</th>")
    lines.append("      <th>P5</th>")
    lines.append("      <th>P6</th>")
    lines.append("      <th>P7</th>")
    lines.append("    </tr>")
    lines.append("  </thead>")
    lines.append("  <tbody>")

    DAY_SHORT = ["MON", "TUE", "WED", "THU", "FRI"]

    for d in range(num_days):
        lines.append("    <tr>")
        day_lbl = DAY_SHORT[d] if d < len(DAY_SHORT) else days[d][:3].upper()
        lines.append(f"      <td class='day-label'>{day_lbl}</td>")

        # P1 & P2
        for pi in (0, 1):
            day_cells = cell_map.get((d, pi), [])
            lines.append(_render_cell_td(day_cells, colours))

        # BREAK (spans all 5 days)
        if d == 0:
            lines.append("      <td rowspan='5' class='cell-break'>B<br>R<br>E<br>A<br>K</td>")

        # P3 & P4
        for pi in (2, 3):
            day_cells = cell_map.get((d, pi), [])
            lines.append(_render_cell_td(day_cells, colours))

        # LUNCH (spans all 5 days)
        if d == 0:
            lines.append("      <td rowspan='5' class='cell-lunch-v'>L<br>U<br>N<br>C<br>H</td>")

        # P5, P6, P7 (corresponding to solver indices 5, 6, 7 in the 8-period setup)
        for pi in (5, 6, 7):
            day_cells = cell_map.get((d, pi), [])
            lines.append(_render_cell_td(day_cells, colours))

        lines.append("    </tr>")

    lines.append("  </tbody>")
    lines.append("</table>")
    return "\n".join(lines)


def _build_legend(colours: Dict[str, tuple]) -> str:
    items = []
    for code, (bg, fg) in colours.items():
        items.append(
            f"<span class='legend-item'>"
            f"<span class='legend-swatch' style='background:{bg}'></span>"
            f"{code}</span>"
        )
    return f"<div class='legend'>{''.join(items)}</div>"


# ──────────────────────────────────────────────────────────────────────────────
# Public renderer class
# ──────────────────────────────────────────────────────────────────────────────
class TimetableRenderer:
    """
    Pure presentation-layer renderer.
    Formats read-only projections into target formats.
    NEVER mutates occupancy, events, solver state, or projections.
    """

    @staticmethod
    def validate_projection_before_render(projection: Dict[int, List[ViewCellDTO]]) -> None:
        for slot, cells in projection.items():
            seen_events = set()
            for cell in cells:
                if not cell.event_id or not cell.course_code or not cell.course_name:
                    raise ValueError(
                        f"Rendering Rejected: Incomplete projection DTO at slot {slot}. "
                        f"Fields 'event_id', 'course_code', and 'course_name' are required."
                    )
                if cell.event_id in seen_events:
                    raise ValueError(
                        f"Rendering Rejected: Duplicated event '{cell.event_id}' "
                        f"rendered at timeslot {slot}."
                    )
                seen_events.add(cell.event_id)

    @classmethod
    def render_html(
        cls,
        projection: Dict[int, List[ViewCellDTO]],
        title: str = "Timetable",
        subtitle: str = "",
        badge: str = "",
        back_link: str = "",
        periods_per_day: int = PERIODS_PER_DAY,
        days: List[str] = DAYS,
    ) -> str:
        """Renders a standalone, print-friendly, full-page HTML timetable."""
        cls.validate_projection_before_render(projection)
        colours = _assign_colours(projection)
        grid = _build_grid(projection, colours, periods_per_day, days)
        legend = _build_legend(colours)
        back_html = (
            f"<a class='back-link' href='{back_link}'>← Back to Index</a>"
            if back_link else ""
        )
        print_html = (
            "<button onclick='window.print()' class='print-btn'>🖨️ Print / Save as PDF</button>"
            if back_link else ""
        )
        badge_html = f"<div class='badge'>{badge}</div>" if badge else ""
        subtitle_html = f"<p class='subtitle'>{subtitle}</p>" if subtitle else ""

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
{_GOOGLE_FONT}
<style>{_CSS}</style>
</head>
<body>
<div style="display: flex; align-items: center;">
  {back_html}
  {print_html}
</div>
{badge_html}
<h1 class="page-title">{title}</h1>
{subtitle_html}
<div class="tt-wrap">
{grid}
</div>
{legend}
</body>
</html>"""

    @classmethod
    def render_excel(cls, projection: Dict[int, List[ViewCellDTO]]) -> str:
        """Formats projections to CSV."""
        cls.validate_projection_before_render(projection)
        rows = ["Day,Period,CourseCode,CourseName,Room,Faculty,IsLab,Conflict"]
        for slot in sorted(projection.keys()):
            day_idx = slot // PERIODS_PER_DAY
            period_idx = (slot % PERIODS_PER_DAY) + 1
            day_name = DAYS[day_idx] if day_idx < len(DAYS) else str(day_idx)
            for cell in projection[slot]:
                fac = "; ".join(cell.faculties)
                rows.append(
                    f'{day_name},{period_idx},{cell.course_code},'
                    f'"{cell.course_name}",{(cell.room_id or "").replace("_Y4", "")},'
                    f'"{fac}",{"YES" if cell.is_elective else "NO"},'
                    f'{"YES" if cell.has_conflict else "NO"}'
                )
        return "\n".join(rows)

    @classmethod
    def render_pdf(
        cls,
        projection: Dict[int, List[ViewCellDTO]],
        output_path: Optional[str] = None,
        title: str = "Timetable",
        subtitle: str = "",
        badge: str = ""
    ) -> Optional[str]:
        """
        Renders a single-page landscape PDF timetable matching the SRM Vadapalani
        official format exactly but with premium light mode styling matching the web editor:
          - 7 teaching periods per day
          - BREAK between P2 and P3  (9:40-10:00)
          - LUNCH between P4 and P5  (11:40-12:30)
          - Curriculum table below with faculty highlighted red if TBD
          - Signature footer row
        Returns mock PDF text when output_path is None (unit-test mode).
        """
        cls.validate_projection_before_render(projection)

        if output_path is None:
            lines = ["%PDF-1.4", "%%DocumentResources: Fonts",
                     "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj"]
            for slot in sorted(projection.keys()):
                day_idx    = slot // PERIODS_PER_DAY
                period_idx = (slot % PERIODS_PER_DAY) + 1
                for cell in projection[slot]:
                    lines.append(
                        f'PageDraw: Day={day_idx+1} Period={period_idx} '
                        f'Text="[{cell.course_code}] {cell.course_name} '
                        f'Room={cell.room_id or "None"}"'
                    )
            lines.append("%%EOF")
            return "\n".join(lines)

        # ── imports ──────────────────────────────────────────────────────────
        from reportlab.lib.pagesizes import letter, landscape
        from reportlab.platypus import (SimpleDocTemplate, Paragraph,
                                        Spacer, Table, TableStyle)
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
        import re

        # ── page geometry ────────────────────────────────────────────────────
        # Landscape Letter = 792 × 612 pt
        MARGIN  = 28
        PAGE_W  = 792.0
        AVAIL_W = PAGE_W - 2 * MARGIN          # 736 pt

        doc = SimpleDocTemplate(
            output_path,
            pagesize=landscape(letter),
            leftMargin=MARGIN, rightMargin=MARGIN,
            topMargin=MARGIN,  bottomMargin=MARGIN,
        )
        styles  = getSampleStyleSheet()
        story   = []

        # ── collect subjects ─────────────────────────────────────────────────
        subjects: dict = {}
        for slot, cells in projection.items():
            for cell in cells:
                cd = cell.course_code
                if cd not in subjects:
                    subjects[cd] = {
                        "name": cell.course_name,
                        "faculties": list(cell.faculties),
                        "periods": 0,
                    }
                subjects[cd]["periods"] += 1

        n_sub = len(subjects)

        # ── dynamic sizing to guarantee single-page fit ───────────────────────
        # Available height ≈ 612 - 56 = 556 pt
        if n_sub > 13:
            sRH, sFS, sLH = 9.5,  5.0, 6.5
            gRH, gFS, gLH = 24,   5.0, 6.5
            sp = (2, 3, 3, 2)
        elif n_sub > 10:
            sRH, sFS, sLH = 11.0, 5.5, 7.0
            gRH, gFS, gLH = 26,   5.5, 7.0
            sp = (2, 4, 4, 3)
        elif n_sub > 7:
            sRH, sFS, sLH = 12.5, 6.5, 8.0
            gRH, gFS, gLH = 30,   6.0, 7.5
            sp = (3, 5, 5, 4)
        else:
            sRH, sFS, sLH = 14.0, 7.5, 9.5
            gRH, gFS, gLH = 34,   6.5, 8.0
            sp = (4, 6, 6, 5)

        sp_a, sp_b, sp_c, sp_d = sp

        # ── paragraph style factory ──────────────────────────────────────────
        def PS(name, font="Helvetica", size=7, bold=False, align=0, color="#0F172A", lead=None):
            fn = "Helvetica-Bold" if bold else font
            return ParagraphStyle(
                name, parent=styles["Normal"],
                fontName=fn, fontSize=size,
                alignment=align,
                textColor=colors.HexColor(color),
                leading=lead or size * 1.3,
            )

        # shared styles
        stHdr1  = PS("H1",  bold=True,  size=10.5, align=1, lead=13)
        stHdr2  = PS("H2",  bold=True,  size=8.5,  align=1, lead=11)
        stMetaN = PS("MN",  size=7,     lead=9)
        stMetaB = PS("MB",  bold=True,  size=7,    lead=9)
        stColH  = PS("CH",  bold=True,  size=6.5,  align=1, color="#FFFFFF", lead=8)
        stDayH  = PS("DH",  bold=True,  size=7.5,  align=1, color="#1E293B", lead=9)
        stBrk   = PS("BK",  bold=True,  size=6.5,  align=1, color="#475569", lead=8)
        stFree  = PS("FR",  size=6.0,   align=1,   color="#94A3B8")
        stSHdr  = PS("SH",  bold=True,  size=7,    align=1, color="#FFFFFF")
        stSCC   = PS("SCC", size=sFS,   align=1,   lead=sLH)
        stSCL   = PS("SCL", size=sFS,   align=0,   lead=sLH)
        stSRed  = PS("SR",  size=sFS,   align=0,   color="#DC2626", lead=sLH)
        stFoot  = PS("FT",  size=7)
        stSig   = PS("SG",  bold=True,  size=7,    align=1)

        # Card text styles
        stCardTitle = PS("CT", bold=True, size=gFS + 0.3, align=0, lead=(gFS + 0.3) * 1.1)
        stCardName  = PS("CN", size=gFS - 0.5, align=0, lead=(gFS - 0.5) * 1.1)
        stCardMeta  = PS("CM", size=gFS - 0.7, align=0, lead=(gFS - 0.7) * 1.1)

        # ── colours ──────────────────────────────────────────────────────────
        cHdrBg = colors.HexColor("#1E293B")   # grid/table headers (dark slate)
        cDayBg = colors.HexColor("#F1F5F9")   # day column (light slate)
        cBrkBg = colors.HexColor("#F8FAFC")   # break/lunch columns (very light slate)
        cBDR   = colors.HexColor("#E2E8F0")   # thin grid borders (light slate)
        cDRK   = colors.HexColor("#475569")   # outer borders/lines

        def P(txt, st=stColH): return Paragraph(txt, st)

        # ── Class card style mapping (Light Mode Web Editor style) ────────────
        def get_card_styles(cell: ViewCellDTO) -> tuple[str, str, str, str]:
            if cell.has_conflict:
                return "#FEF2F2", "#EF4444", "#991B1B", "#FCA5A5"  # Conflict
                
            code_upper = cell.course_code.upper()
            name_lower = cell.course_name.lower()
            
            keywords = [
                "library", "seminar", "project", "placement", "career", "guidance",
                "connect", "reasoning", "skill", "ethics", "art", "nss", "ncc", "yoga",
            ]
            if any(kw in name_lower or kw.upper() in code_upper for kw in keywords):
                return "#F0FDF4", "#10B981", "#065F46", "#A7F3D0"  # Namesake/Yoga
            if code_upper.endswith("J") or "joint" in name_lower or "j-" in name_lower:
                return "#FAF5FF", "#8B5CF6", "#581C87", "#E9D5FF"  # Joint
            if cell.is_elective or code_upper.endswith("P") or "lab" in name_lower or "practice" in name_lower:
                return "#F8FAFC", "#64748B", "#0F172A", "#E2E8F0"  # Lab
                
            return "#EEF2FF", "#6366F1", "#312E81", "#C7D2FE"  # Theory

        def build_cell_card(day_cells: List[ViewCellDTO], card_w: float) -> Table:
            if len(day_cells) == 1:
                cell = day_cells[0]
                bg, accent, text, border = get_card_styles(cell)
                
                fac_str = ", ".join(f for f in cell.faculties if f and not any(
                    p in str(f).upper() for p in ("TBD", "NF-", "TBD_")))
                if not fac_str:
                    fac_str = "TBD"
                room_str = (cell.room_id or "").replace("_Y4", "")
                if not room_str:
                    room_str = "—"
                    
                ev_name = cell.course_name
                if len(ev_name) > 36:
                    ev_name = ev_name[:34] + "…"
                    
                title_text = cell.course_code
                if cell.has_conflict:
                    title_text = f"⚠ {title_text} [CONFLICT]"
                    
                title_p = Paragraph(f"<font color='{text}'><b>{title_text}</b></font>", stCardTitle)
                name_p = Paragraph(f"<font color='{text}'>{ev_name}</font>", stCardName)
                meta_p = Paragraph(f"<font color='{accent}'>👤 {fac_str} | 🏫 {room_str}</font>", stCardMeta)
                
                card_content = [[title_p], [name_p], [meta_p]]
            else:
                first_cell = day_cells[0]
                bg, accent, text, border = get_card_styles(first_cell)
                
                codes = ", ".join(c.course_code for c in day_cells)
                fac_list = []
                for c in day_cells:
                    for f in c.faculties:
                        if f and not any(p in str(f).upper() for p in ("TBD", "NF-", "TBD_")):
                            if f not in fac_list:
                                fac_list.append(f)
                fac_str = ", ".join(fac_list) if fac_list else "TBD"
                
                rooms = set()
                for c in day_cells:
                    if c.room_id:
                        rooms.add(c.room_id.replace("_Y4", ""))
                room_str = ", ".join(sorted(list(rooms))) if rooms else "—"
                
                names = " / ".join(c.course_name[:15] + "…" if len(c.course_name) > 15 else c.course_name for c in day_cells)
                
                title_p = Paragraph(f"<font color='{text}'><b>{codes}</b></font>", stCardTitle)
                name_p = Paragraph(f"<font color='{text}'>{names}</font>", stCardName)
                meta_p = Paragraph(f"<font color='{accent}'>👤 {fac_str} | 🏫 {room_str}</font>", stCardMeta)
                
                card_content = [[title_p], [name_p], [meta_p]]
                
            card_table = Table(card_content, colWidths=[card_w])
            card_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor(bg)),
                ('LINEBEFORE', (0, 0), (0, -1), 3.0, colors.HexColor(accent)),
                ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor(border)),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING', (0, 0), (-1, -1), 2),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
                ('LEFTPADDING', (0, 0), (-1, -1), 4),
                ('RIGHTPADDING', (0, 0), (-1, -1), 2),
            ]))
            return card_table

        # ════════════════════════════════════════════════════════════════════
        # 1. TITLE BLOCK
        # ════════════════════════════════════════════════════════════════════
        story.append(P("<b>SRM INSTITUTE OF SCIENCE AND TECHNOLOGY, VADAPALANI CAMPUS</b>", stHdr1))
        story.append(P("<b>TIME TABLE</b>", stHdr2))
        story.append(Spacer(1, sp_a))

        # ════════════════════════════════════════════════════════════════════
        # 2. METADATA ROWS
        # ════════════════════════════════════════════════════════════════════
        is_sec = badge == "Section Timetable"

        if is_sec:
            year_map = {"I Year": ("I", "2025-2029"), "II Year": ("III", "2024-2028"),
                        "III Year": ("V", "2023-2027"), "IV Year": ("VII", "2022-2026")}
            sem_l, bat_l = "I", "2025-2029"
            for k, v in year_map.items():
                if k in title:
                    sem_l, bat_l = v
                    break
            prog_map = {"AIML": "CSE AI", "BDA": "CSE BDA", "CSBS": "CSBS",
                        "CS": "CSE", "AI": "CSE AI"}
            prog = next((v for k, v in prog_map.items() if k in title.upper()), "CSE")
            sm = re.search(r"Section\s+([A-Z])", title)
            sec = sm.group(1) if sm else "A"
            r1c1 = (f"<b>Computer Science and Engineering (ETech)</b>"
                    f"&nbsp;&nbsp;CLASS &amp; SEC:&nbsp;{prog} {sec}")
        else:
            sem_l, bat_l = "ODD", "2025-2026"
            r1c1 = f"<b>{title}</b>"

        meta = [
            [P(r1c1, stMetaN),
             P(f"<b>SEM:</b> {sem_l}", stMetaB),
             P(f"<b>BATCH:</b> {bat_l}", stMetaB)],
            [P("<b>AC YEAR:</b> 2025-2026", stMetaN),
             P("<b>VERSION:</b> 01", stMetaB),
             P("<b>EFFECTIVE:</b> 2ND SEPTEMBER 2025", stMetaB)],
        ]
        mT = Table(meta, colWidths=[AVAIL_W * 0.55, AVAIL_W * 0.2, AVAIL_W * 0.25])
        mT.setStyle(TableStyle([
            ("LINEABOVE",    (0, 0), (-1, 0), 1.0, cDRK),
            ("LINEBELOW",    (0, 1), (-1, 1), 1.0, cDRK),
            ("TOPPADDING",   (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING",(0, 0), (-1, -1), 2),
            ("LEFTPADDING",  (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("VALIGN",       (0, 0), (-1, -1), "MIDDLE"),
        ]))
        story.append(mT)
        story.append(Spacer(1, sp_b))

        # ════════════════════════════════════════════════════════════════════
        # 3. TIMETABLE GRID
        # ════════════════════════════════════════════════════════════════════
        DAY_W = 36; BRK_W = 36; LUN_W = 36
        PW    = (AVAIL_W - DAY_W - BRK_W - LUN_W) / 7
        g_cw  = [DAY_W, PW, PW, BRK_W, PW, PW, LUN_W, PW, PW, PW]

        T = ["8:00-8:50", "8:50-9:40", "9:40-10:00",
             "10:00-10:50", "10:50-11:40", "11:40-12:30",
             "12:30-1:15", "1:15-2:00", "2:00-2:45"]

        row0 = [P("", stColH)] + [P(f"<b>{t}</b>", stColH) for t in T]
        row1 = [
            P("",                 stColH),
            P("<b>1</b>",         stColH),
            P("<b>2</b>",         stColH),
            P("<b>B R E A K</b>", stBrk),
            P("<b>3</b>",         stColH),
            P("<b>4</b>",         stColH),
            P("<b>L U N C H</b>", stBrk),
            P("<b>5</b>",         stColH),
            P("<b>6</b>",         stColH),
            P("<b>7</b>",         stColH),
        ]

        COL_MAP = {0: 1, 1: 2, 2: 4, 3: 5, 5: 7, 6: 8, 7: 9}

        n_days = len(DAYS)
        ppd    = PERIODS_PER_DAY

        cell_map: dict = {}
        for slot, cells in projection.items():
            di = slot // ppd
            pi = slot % ppd
            if 0 <= di < n_days and 0 <= pi < ppd:
                cell_map.setdefault((di, pi), []).extend(cells)

        DAY_LABELS = ["MON", "TUE", "WED", "THU", "FRI"]
        gRows = [row0, row1]

        for d in range(n_days):
            row = [P(f"<b>{DAY_LABELS[d]}</b>", stDayH)] + [""] * 9

            if d == 0:
                row[3] = P("<b>B<br/>R<br/>E<br/>A<br/>K</b>", stBrk)
                row[6] = P("<b>L<br/>U<br/>N<br/>C<br/>H</b>", stBrk)

            for pi in range(ppd):
                ci = COL_MAP.get(pi)
                if ci is None:
                    continue
                day_cells = cell_map.get((d, pi), [])
                if not day_cells:
                    row[ci] = Paragraph("<font color='#94A3B8'>FREE</font>", stFree)
                else:
                    row[ci] = build_cell_card(day_cells, PW - 6)

            gRows.append(row)

        gStyle = TableStyle([
            ("SPAN",          (0, 0),  (0, 1)),   # DAY col header spans 2 rows
            ("SPAN",          (3, 2),  (3, 6)),   # BREAK spans all day rows
            ("SPAN",          (6, 2),  (6, 6)),   # LUNCH spans all day rows
            ("BACKGROUND",    (0, 0),  (-1, 1),   cHdrBg),  # timing+period header rows (slate)
            ("BACKGROUND",    (0, 2),  (0, 6),    cDayBg),  # DAY column (light grey)
            ("BACKGROUND",    (3, 0),  (3, 6),    cBrkBg),  # BREAK column
            ("BACKGROUND",    (6, 0),  (6, 6),    cBrkBg),  # LUNCH column
            ("GRID",          (0, 0),  (-1, -1),  0.5, cBDR),
            ("BOX",           (0, 0),  (-1, -1),  1.0, cDRK),
            ("ALIGN",         (0, 0),  (-1, -1),  "CENTER"),
            ("VALIGN",        (0, 0),  (-1, -1),  "MIDDLE"),
            ("TOPPADDING",    (0, 0),  (-1, -1),  2),
            ("BOTTOMPADDING", (0, 0),  (-1, -1),  2),
            ("LEFTPADDING",   (0, 0),  (-1, -1),  2),
            ("RIGHTPADDING",  (0, 0),  (-1, -1),  2),
        ])
        g_rh = [14, 12] + [gRH] * 5
        gT = Table(gRows, colWidths=g_cw, rowHeights=g_rh)
        gT.setStyle(gStyle)
        story.append(gT)
        story.append(Spacer(1, sp_c))

        # ════════════════════════════════════════════════════════════════════
        # 4. CURRICULUM TABLE
        # ════════════════════════════════════════════════════════════════════
        def mnemonic(name: str) -> str:
            words = [w for w in re.split(r"[^a-zA-Z]", name) if w]
            return words[0].upper()[:6] if words else name[:6].upper()

        def dept(code: str, facs: list) -> str:
            cu = code.upper()
            for f in facs:
                if isinstance(f, str) and f.upper().startswith("TBD_"):
                    p = f.split("_")
                    if len(p) > 1 and p[1] not in ("FACULTY", "DEPT", ""):
                        return p[1]
            if any(cu.startswith(x) for x in ("26CSE","21CSC","21CSS","21CSE","26AI","21CSE")):
                return "CSE ET"
            if any(cu.startswith(x) for x in ("26CYB","21CYB","26BTB","21CHM","26CHM")):
                return "CHEMISTRY"
            if any(cu.startswith(x) for x in ("26PYB","21PYB","26PHY","21PHY","26GNN")):
                return "PHYSICS"
            if any(cu.startswith(x) for x in ("26MAB","21MAB","26MAT","21MAT")):
                return "MATHS"
            if any(cu.startswith(x) for x in ("21PDM","26PDM")):
                return "CDC"
            if any(cu.startswith(x) for x in ("21LEM","26LEM","26LCA","21LCA")):
                return "EFL"
            return "CSE ET"

        def fac_para(facs: list):
            real = [f for f in facs if f and not any(
                p in str(f).upper() for p in ("TBD", "NF-", "TBD_"))]
            txt = ", ".join(real)
            return (P(txt, stSCL) if txt else P("TBD", stSRed))

        # column widths: NO | MNEMONICS | SUB CODE | SUBJECT NAME | FACULTY | HOURS | DEPT
        sW = [22, 58, 72, 0, 170, 46, 78]
        sW[3] = AVAIL_W - sum(sW)

        sHdr = [
            P("<b>NO.</b>",          stSHdr),
            P("<b>MNEMONICS</b>",    stSHdr),
            P("<b>SUB CODE</b>",     stSHdr),
            P("<b>SUBJECT NAME</b>", stSHdr),
            P("<b>FACULTY</b>",      stSHdr),
            P("<b>No. of Hours</b>", stSHdr),
            P("<b>Handling Dept</b>",stSHdr),
        ]
        sData = [sHdr]

        for i, cd in enumerate(sorted(subjects.keys())):
            info = subjects[cd]
            sData.append([
                P(str(i + 1),                    stSCC),
                P(mnemonic(info["name"]),         stSCC),
                P(cd,                             stSCC),
                P(info["name"],                   stSCL),
                fac_para(info["faculties"]),
                P(str(info["periods"]),            stSCC),
                P(dept(cd, info["faculties"]),     stSCC),
            ])

        sRH = [13] + [sRH] * len(subjects)
        sT  = Table(sData, colWidths=sW, rowHeights=sRH)
        sT.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, 0), cHdrBg),  # dark slate header
            ("GRID",          (0, 0), (-1, -1), 0.5, cBDR),
            ("BOX",           (0, 0), (-1, -1), 1.0, cDRK),
            ("ALIGN",         (0, 0), (-1, -1), "CENTER"),
            ("ALIGN",         (3, 1), (4, -1),  "LEFT"),
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING",    (0, 0), (-1, -1), 1.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
            ("LEFTPADDING",   (0, 0), (-1, -1), 3),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 3),
        ]))
        story.append(sT)
        story.append(Spacer(1, sp_d))

        # ════════════════════════════════════════════════════════════════════
        # 5. FOOTER — room + class in-charge + counsellor
        # ════════════════════════════════════════════════════════════════════
        rm = re.search(r"(?:Home classroom|Room):\s*([\w\-]+)", subtitle)
        home_room = rm.group(1) if rm else "N/A"

        fData = [
            [P(f"<b>Room:</b> {home_room}", stFoot), "", ""],
            [P("<b>Class In-charge:</b> TBD", stFoot), "",
             P("<b>Class Counsellor:</b> TBD", stFoot)],
        ]
        fT = Table(fData, colWidths=[AVAIL_W / 3] * 3)
        fT.setStyle(TableStyle([
            ("TOPPADDING",    (0, 0), (-1, -1), 1),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
            ("LEFTPADDING",   (0, 0), (-1, -1), 0),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 0),
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ]))
        story.append(fT)
        story.append(Spacer(1, 4))

        # ════════════════════════════════════════════════════════════════════
        # 6. SIGNATURE ROW
        # ════════════════════════════════════════════════════════════════════
        sigData = [[
            P("<b>Table Coordinator</b>",                        stSig),
            P("<b>HOD/ CSE(ETECH)</b>",                         stSig),
            P("<b>Vice-Principal [Academics &amp; Placements]</b>", stSig),
            P("<b>Dean [FE]</b>",                               stSig),
        ]]
        sigT = Table(sigData, colWidths=[AVAIL_W / 4] * 4)
        sigT.setStyle(TableStyle([
            ("ALIGN",         (0, 0), (-1, -1), "CENTER"),
            ("TOPPADDING",    (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ("LEFTPADDING",   (0, 0), (-1, -1), 0),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 0),
            ("LINEABOVE",     (0, 0), (-1, 0),  0.5, cDRK),
        ]))
        story.append(sigT)

        doc.build(story)
        return None

    @classmethod
    def render_dashboard_dto(cls, projection: Dict[int, List[ViewCellDTO]]) -> Dict[str, Any]:
        """Formats projections into dashboard-ready DTOs."""
        cls.validate_projection_before_render(projection)
        return {
            "view_status": "PROJECTIONS_STABLE",
            "total_active_periods": len(projection),
            "grid_data": {
                slot: [
                    {
                        "event_id": cell.event_id,
                        "course_code": cell.course_code,
                        "course_name": cell.course_name,
                        "room_assigned": cell.room_id or "",
                        "instructors": cell.faculties,
                        "cohorts": cell.cohorts,
                        "is_elective": cell.is_elective,
                        "conflict": cell.has_conflict,
                        "conflict_details": cell.conflict_details,
                    }
                    for cell in cells
                ]
                for slot, cells in projection.items()
            },
        }
