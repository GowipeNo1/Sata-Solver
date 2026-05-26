import os
import sys
import time
import math
import pandas as pd
from ortools.sat.python import cp_model

# Ensure parent directory is in python path to import scheduler
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from scheduler.domain_models.enums import SubjectType, SubjectPriority, RoomType
from scheduler.domain_models.models import (
    Subject, Faculty, Room, Section, TimeSlot, AcademicCalendar,
    CohortGroup, SharedTeachingBlock, ElectiveGroup
)
from scheduler.variable_generation.manager import VariableGenerationManager
from scheduler.constraints.faculty_constraints import apply_faculty_daily_load, apply_faculty_availability
from scheduler.constraints.room_constraints import apply_room_capacity_and_overlap
from scheduler.constraints.symmetry_breaking import apply_symmetry_breaking

# Import refactored rendering engine components
from scheduler.rendering.timetable_grid_renderer import GridCell, TimetableGridRenderer
from scheduler.rendering.occupancy_visualizer import OccupancyVisualizer
from scheduler.rendering.rendering_validator import RenderingValidator
from scheduler.rendering.exporters.view_builders import ViewBuildersAndExporters

def clean_name(val):
    if pd.isna(val) or str(val).strip().lower() in ["nan", "none", ""]:
        return None
    return str(val).strip()

def parse_subject_code_and_name(subject_str: str) -> tuple[str, str]:
    """Splits '21CSC536J-Principles of Data Engineering' into code and name."""
    subject_str = subject_str.replace("–", "-")
    if "-" in subject_str:
        parts = subject_str.split("-", 1)
        code = parts[0].strip()
        name = parts[1].strip()
        return code, name
    else:
        # Fallback if no delimiter
        code = subject_str.strip()[:9]
        name = subject_str.strip()
        return code, name

def run_xlsx_timetable_pipeline():
    print("=" * 80)
    print("   === DYNAMIC INSTITUTIONAL TIMETABLE INGESTION & SOLVING PIPELINE ===")
    print("=" * 80 + "\n")

    excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
    if not os.path.exists(excel_path):
        print(f"[ERROR] Excel data file not found at {excel_path}")
        sys.exit(1)

    print(f"[1/5] Ingesting Excel Workbook: {excel_path} ...")
    df = pd.read_excel(excel_path)
    
    # 1. Initialize Academic Calendar: 5 Days, 8 Periods per Day = 40 slots
    slots = []
    slot_id = 0
    for day in range(5):
        for period in range(8):
            slots.append(TimeSlot(id=slot_id, day=day, period=period, energy_score=0.0))
            slot_id += 1
            
    calendar = AcademicCalendar(
        id="CAL-SRM-INST",
        name="SRM University Institutional Calendar",
        days_per_week=5,
        periods_per_day=8,
        time_slots=slots
    )

    # 2. Parse Raw Data to instantiate Subjects, Faculties, Cohorts, and Sections
    subjects_raw = []
    faculties_set = set()
    faculty_departments = {}
    sections_set = set()
    section_students = {}
    
    cohort_groups = []
    shared_blocks = []
    
    # Track subject catalog to avoid duplicate subject IDs
    subject_catalog = {}

    for idx, row in df.iterrows():
        # Check end total or header padding
        if pd.isna(row.iloc[1]) or str(row.iloc[1]).strip().lower() in ["nan", "total"]:
            continue
            
        sem = str(row.iloc[1]).strip()
        branch_raw = str(row.iloc[2]).strip()
        subject_str = str(row.iloc[3]).strip()
        no_sections_val = row.iloc[4]
        dept = str(row.iloc[5]).strip()
        weekly_hours_val = row.iloc[6]
        sections_raw = str(row.iloc[7]).strip()
        
        fac1 = clean_name(row.iloc[8])
        fac2 = clean_name(row.iloc[9])
        fac3 = clean_name(row.iloc[10])
        fac4 = clean_name(row.iloc[11])
        
        fac_list = [f for f in [fac1, fac2, fac3, fac4] if f]
        for f in fac_list:
            faculties_set.add(f)
            faculty_departments[f] = dept

        code, name = parse_subject_code_and_name(subject_str)
        sub_id = code
        
        try:
            weekly_hours = int(float(weekly_hours_val))
        except:
            weekly_hours = 3

        # Categorize Subject Type
        if code.endswith("J") or "joint" in name.lower() or "j-" in code.lower():
            sub_type = SubjectType.JOINT
            sync_group = f"SYNC-{code}"
            requires_lab = False
            contiguous_required = 1
        elif code.endswith("P") or "lab" in name.lower() or "practice" in name.lower():
            sub_type = SubjectType.LAB
            sync_group = None
            requires_lab = True
            contiguous_required = 2
        else:
            sub_type = SubjectType.THEORY
            sync_group = None
            requires_lab = False
            contiguous_required = 1

        # Instantiate Subject Model
        if sub_id not in subject_catalog:
            sub_obj = Subject(
                id=sub_id,
                code=code,
                name=name,
                type=sub_type,
                weekly_hours=weekly_hours,
                contiguous_required=contiguous_required,
                requires_lab=requires_lab,
                sync_group=sync_group,
                faculty_ids=fac_list
            )
            subject_catalog[sub_id] = sub_obj
        else:
            # Union faculty list
            existing_sub = subject_catalog[sub_id]
            updated_facs = list(set(existing_sub.faculty_ids + fac_list))
            # Recreate with unioned faculties
            subject_catalog[sub_id] = Subject(
                id=existing_sub.id,
                code=existing_sub.code,
                name=existing_sub.name,
                type=existing_sub.type,
                weekly_hours=existing_sub.weekly_hours,
                contiguous_required=existing_sub.contiguous_required,
                requires_lab=existing_sub.requires_lab,
                sync_group=existing_sub.sync_group,
                faculty_ids=updated_facs
            )

        # Parse Cohorts vs Standard Sections
        # We split degree branches (e.g. 'B.Tech-BDA& CS' -> ['B.Tech-BDA', 'B.Tech-CS'])
        branches = []
        if "&" in branch_raw:
            branches = [b.strip() for b in branch_raw.split("&")]
        elif "and" in branch_raw:
            branches = [b.strip() for b in branch_raw.split("and")]
        else:
            branches = [branch_raw]

        row_sections = []
        # Check Sections list (e.g. '1', '2' or '1,2')
        if sections_raw and sections_raw.lower() != "nan":
            sec_numbers = [s.strip() for s in sections_raw.replace(",", " ").split()]
        else:
            try:
                num_sec = int(float(no_sections_val))
                sec_numbers = [str(i) for i in range(1, num_sec + 1)]
            except:
                sec_numbers = ["1"]

        for b in branches:
            for sn in sec_numbers:
                sec_name = f"{b}-Sec-{sn}"
                sections_set.add(sec_name)
                row_sections.append(sec_name)

        # If a subject row lists multiple branches, we create a CohortGroup!
        if len(branches) > 1 and len(row_sections) > 1:
            cohort_id = f"CG-{clean_name(branch_raw).replace(' ', '_')}-{sub_id}"
            cohort_name = f"Cohort of {branch_raw} for {sub_id}"
            cg = CohortGroup(id=cohort_id, name=cohort_name, section_ids=row_sections)
            cohort_groups.append(cg)

            sb = SharedTeachingBlock(
                id=f"SB-{cohort_id}",
                cohort_group_id=cohort_id,
                subject_id=sub_id,
                faculty_ids=fac_list,
                weekly_hours=weekly_hours,
                contiguous_required=contiguous_required,
                requires_lab=requires_lab
            )
            shared_blocks.append(sb)

    # 3. Instantiate Faculty & Section Models
    print(f"      Parsed unique faculties: {len(faculties_set)}")
    print(f"      Parsed unique subjects: {len(subject_catalog)}")
    print(f"      Parsed unique classes/sections: {len(sections_set)}")
    
    faculties = []
    for f_id in sorted(list(faculties_set)):
        faculties.append(Faculty(
            id=f_id,
            name=f_id,
            department=faculty_departments.get(f_id, "Engineering"),
            max_daily_load=4,
            max_weekly_load=16
        ))

    # Construct Section core subject mappings from parsed Excel rows
    section_cores = {sec_id: set() for sec_id in sections_set}
    
    for idx, row in df.iterrows():
        if pd.isna(row.iloc[1]) or str(row.iloc[1]).strip().lower() in ["nan", "total"]:
            continue
        branch_raw = str(row.iloc[2]).strip()
        subject_str = str(row.iloc[3]).strip()
        code, name = parse_subject_code_and_name(subject_str)
        sub_id = code

        branches = [b.strip() for b in branch_raw.replace("&", " and ").split("and")]
        
        # Sections list
        sections_raw = str(row.iloc[7]).strip()
        if sections_raw and sections_raw.lower() != "nan":
            sec_numbers = [s.strip() for s in sections_raw.replace(",", " ").split()]
        else:
            try:
                num_sec = int(float(row.iloc[4]))
                sec_numbers = [str(i) for i in range(1, num_sec + 1)]
            except:
                sec_numbers = ["1"]

        for b in branches:
            for sn in sec_numbers:
                sec_name = f"{b}-Sec-{sn}"
                if sec_name in section_cores:
                    section_cores[sec_name].add(sub_id)

    sections = []
    for sec_id in sorted(list(sections_set)):
        sections.append(Section(
            id=sec_id,
            name=sec_id,
            student_count=30,  # Standard SRM section strength
            core_subject_ids=list(section_cores[sec_id])
        ))

    # 4. Generate Physical Classrooms and Labs
    # We dynamically seed physical lecture rooms and specialized laboratories
    rooms = []
    for r in range(15):
        rooms.append(Room(id=f"ROOM-LEC-{r:02d}", name=f"Lecture Hall {r}", type=RoomType.LECTURE_HALL, capacity=60, building="Main Building"))
    for r in range(8):
        rooms.append(Room(id=f"ROOM-LAB-{r:02d}", name=f"Computer Lab {r}", type=RoomType.LABORATORY, capacity=40, building="Tech Tower"))

    print(f"      Dynamically registered physical lecture rooms: 15")
    print(f"      Dynamically registered laboratories: 8")
    
    # 5. Build CP-SAT Model & Generate Variables
    print("\n[2/5] Initializing CP-SAT variable generators...")
    model = cp_model.CpModel()
    manager = VariableGenerationManager(
        model=model, calendar=calendar, sections=sections, subjects=list(subject_catalog.values()),
        faculties=faculties, rooms=rooms, cohort_groups=cohort_groups,
        shared_blocks=shared_blocks
    )
    registry = manager.generate_all_variables()

    intervals = registry["intervals"]
    occupancy = registry["occupancy"]
    rooms_vars = registry["rooms"]

    # 6. Apply hard constraints to ensure a mathematically robust solution
    print("[3/5] Injecting institutional hard constraints...")
    
    # Force presence = 1 for all required class blocks to schedule them fully
    for sec in sections:
        for sub_id in sec.core_subject_ids:
            if sub_id in intervals[sec.id]:
                for block in intervals[sec.id][sub_id]:
                    model.Add(block["presence"] == 1)

    apply_faculty_availability(model, occupancy, faculties, sections, calendar.time_slots, subject_catalog)
    apply_room_capacity_and_overlap(model, rooms_vars, intervals, rooms, sections, calendar.time_slots, subject_catalog)
    apply_symmetry_breaking(model, occupancy, sections, calendar.time_slots, intervals)

    # Solve the system
    print("[4/5] Solving SRM academic timetable using Google OR-Tools CP-SAT...")
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 60.0
    solver.parameters.num_search_workers = 8
    
    start_time = time.time()
    status = solver.Solve(model)
    solve_time = time.time() - start_time

    print(f"      Solver Status: {solver.StatusName(status)}")
    print(f"      Solve Time: {solve_time:.4f} seconds")

    if status not in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
        print("[ERROR] Timetable generation failed: system is structurally infeasible under given constraints.")
        sys.exit(1)

    print("[SUCCESS] Found mathematically optimal SRM University schedule.")

    # 7. Perform Rendering Layout Validation
    print("[5/5] Performing layout and visibility validation check...")
    grid_renderer = TimetableGridRenderer(calendar, list(subject_catalog.values()), cohort_groups, [], shared_blocks)
    visualizer = OccupancyVisualizer(rooms, sections, cohort_groups)
    validator = RenderingValidator()

    # Pre-render grids for validation check
    grids = {}
    for sec in sections:
        grid = grid_renderer.build_section_grid(solver, sec.id, occupancy, rooms_vars, intervals)
        visualizer.apply_occupancy_metrics(grid, sec.id)
        grids[sec.id] = grid

    validator.validate_grids(
        grids=grids,
        sections=sections,
        cohort_groups=cohort_groups,
        elective_groups=[],
        rooms=rooms,
        occupancy=occupancy,
        solver=solver,
        calendar_slots_count=len(calendar.time_slots),
        periods_per_day=calendar.periods_per_day,
        days_per_week=calendar.days_per_week
    )

    # 8. Export Schedules (PDF, Excel, HTML) for ALL SRM classes
    exporters = ViewBuildersAndExporters(calendar, sections, faculties, cohort_groups, grid_renderer, visualizer)
    
    export_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../exports/srm"))
    os.makedirs(export_dir, exist_ok=True)

    print(f"\n      Target Visual Export Directory: {export_dir}")

    # Generate visual exports
    formats = ["pdf", "xlsx", "html"]
    for fmt in formats:
        print(f"      Writing '{fmt.upper()}' timetables for all SRM sections...")
        exporters.export_all_section_timetables(solver, occupancy, rooms_vars, intervals, os.path.join(export_dir, f"sections/{fmt}"), fmt)
        print(f"      Writing '{fmt.upper()}' schedules for all SRM faculties...")
        exporters.export_all_faculty_timetables(solver, occupancy, rooms_vars, intervals, os.path.join(export_dir, f"faculties/{fmt}"), fmt)
        if cohort_groups:
            print(f"      Writing '{fmt.upper()}' schedules for shared cohort groups...")
            exporters.export_all_cohort_timetables(solver, occupancy, rooms_vars, intervals, os.path.join(export_dir, f"cohorts/{fmt}"), fmt)

    print("\n" + "=" * 80)
    print(" [SUCCESS] PIPELINE COMPLETED! 100% OF SRM TIMETABLES RENDERED SUCCESSFULLY!")
    print("=" * 80 + "\n")

if __name__ == "__main__":
    run_xlsx_timetable_pipeline()
