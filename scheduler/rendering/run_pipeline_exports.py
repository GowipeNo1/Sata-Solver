import os
import sys
from ortools.sat.python import cp_model

# Ensure parent directory is in python path to import scheduler
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from scheduler.domain_models.enums import SubjectType, SubjectPriority, RoomType
from scheduler.domain_models.models import (
    Subject, Faculty, Room, Section, TimeSlot, AcademicCalendar,
    CohortGroup, SharedTeachingBlock, ElectiveGroup
)
from scheduler.variable_generation.manager import VariableGenerationManager
from scheduler.constraints.faculty_constraints import apply_faculty_daily_load
from scheduler.constraints.room_constraints import apply_room_capacity_and_overlap

# Import refactored rendering engine components
from scheduler.rendering.timetable_grid_renderer import TimetableGridRenderer
from scheduler.rendering.occupancy_visualizer import OccupancyVisualizer
from scheduler.rendering.rendering_validator import RenderingValidator
from scheduler.rendering.exporters.view_builders import ViewBuildersAndExporters

def run_timetable_generation_pipeline():
    print("=" * 80)
    print("   === INSTITUTIONAL TIMETABLE GENERATION & RENDERING ENGINE PIPELINE ===")
    print("=" * 80 + "\n")

    # 1. Generate Integrated Stress Testing Universe (3 days, 4 periods = 12 slots)
    slots = []
    slot_id = 0
    for day in range(3):
        for period in range(4):
            slots.append(TimeSlot(id=slot_id, day=day, period=period, energy_score=0.0))
            slot_id += 1
            
    calendar = AcademicCalendar(
        id="CAL-PIPELINE",
        name="Integrated Production Calendar",
        days_per_week=3,
        periods_per_day=4,
        time_slots=slots
    )

    # Core & Shared Cohort Subject
    shared_sub = Subject(
        id="26CSE1001J", code="26CSE1001J", name="Programming for Problem Solving",
        type=SubjectType.THEORY, weekly_hours=2, contiguous_required=1,
        faculty_ids=["FAC-SMITH"]
    )

    # Elective Group Courses: French, German, Japanese
    french = Subject(
        id="FR101", code="FR101", name="French",
        type=SubjectType.THEORY, weekly_hours=2, contiguous_required=1,
        faculty_ids=["FAC-FR"]
    )
    german = Subject(
        id="GER101", code="GER101", name="German",
        type=SubjectType.THEORY, weekly_hours=2, contiguous_required=1,
        faculty_ids=["FAC-GER"]
    )
    japanese = Subject(
        id="JAP101", code="JAP101", name="Japanese",
        type=SubjectType.THEORY, weekly_hours=2, contiguous_required=1,
        faculty_ids=["FAC-JAP"]
    )
    subjects = [shared_sub, french, german, japanese]

    # Faculty members
    dr_smith = Faculty(
        id="FAC-SMITH", name="Dr. Smith", department="Math", max_daily_load=3, max_weekly_load=6
    )
    fac_fr = Faculty(
        id="FAC-FR", name="Prof. French", department="Languages", max_daily_load=3, max_weekly_load=6
    )
    fac_ger = Faculty(
        id="FAC-GER", name="Prof. German", department="Languages", max_daily_load=3, max_weekly_load=6
    )
    fac_jap = Faculty(
        id="FAC-JAP", name="Prof. Japanese", department="Languages", max_daily_load=3, max_weekly_load=6
    )
    faculties = [dr_smith, fac_fr, fac_ger, fac_jap]

    # Rooms
    cohort_room = Room(
        id="ROOM-COHORT", name="Cohort Lecture Hall", type=RoomType.LECTURE_HALL, capacity=80, building="Main"
    )
    room_fr = Room(
        id="ROOM-FR", name="French Annex Room", type=RoomType.LECTURE_HALL, capacity=40, building="Main"
    )
    room_ger = Room(
        id="ROOM-GER", name="German Seminar Room", type=RoomType.LECTURE_HALL, capacity=40, building="Main"
    )
    room_jap = Room(
        id="ROOM-JAP", name="Japanese Cultural Lab", type=RoomType.LECTURE_HALL, capacity=40, building="Main"
    )
    rooms = [cohort_room, room_fr, room_ger, room_jap]

    # Sections
    sec_bda = Section(
        id="B.Tech-BDA", name="B.Tech-BDA", student_count=30,
        core_subject_ids=["26CSE1001J"], elective_subject_ids=["FR101", "GER101", "JAP101"]
    )
    sec_cc = Section(
        id="Cloud-Computing", name="Cloud Computing", student_count=30,
        core_subject_ids=["26CSE1001J"], elective_subject_ids=[]
    )
    sections = [sec_bda, sec_cc]

    # Cohort Group
    cg = CohortGroup(
        id="CG-BDA-CC", name="Cohort BDA + CC",
        section_ids=["B.Tech-BDA", "Cloud-Computing"]
    )
    cohort_groups = [cg]

    # Shared Teaching Block
    sb = SharedTeachingBlock(
        id="SB-26CSE1001J",
        cohort_group_id=cg.id,
        subject_id="26CSE1001J",
        faculty_ids=["FAC-SMITH"],
        weekly_hours=2,
        contiguous_required=1,
        allowed_room_ids={"ROOM-COHORT"}
    )
    shared_blocks = [sb]

    # Elective Group
    eg = ElectiveGroup(
        id="LANG_GROUP_1", name="Language Elective Block",
        subject_ids=["FR101", "GER101", "JAP101"], weekly_hours=2, contiguous_required=1
    )
    elective_groups = [eg]

    # 2. Build CP-SAT Model & Generate Variables
    print("[1/5] Initializing CP-SAT variable generators...")
    model = cp_model.CpModel()
    manager = VariableGenerationManager(
        model=model, calendar=calendar, sections=sections, subjects=subjects,
        faculties=faculties, rooms=rooms, cohort_groups=cohort_groups,
        shared_blocks=shared_blocks, elective_groups=elective_groups
    )
    registry = manager.generate_all_variables()

    intervals = registry["intervals"]
    occupancy = registry["occupancy"]
    rooms_vars = registry["rooms"]

    # Gather elective subject IDs
    elective_subjects = set()
    for eg in elective_groups:
        for sub_id in eg.subject_ids:
            elective_subjects.add(sub_id)

    # 3. Apply Hard Institutional Scheduling Constraints
    print("[2/5] Injecting institutional hard constraints...")
    
    # Faculty overlaps
    for fac in faculties:
        fac_intervals = []
        for sec in sections:
            for sub_id in sec.core_subject_ids:
                if any(sb.subject_id == sub_id for sb in shared_blocks):
                    continue
                if sub_id in elective_subjects:
                    continue
                sub = {s.id: s for s in subjects}[sub_id]
                if fac.id in sub.faculty_ids:
                    for block in intervals[sec.id][sub_id]:
                        fac_intervals.append(block["interval"])
            
            for sub_id in getattr(sec, "elective_subject_ids", []):
                if sub_id in intervals[sec.id]:
                    sub = {s.id: s for s in subjects}[sub_id]
                    if fac.id in sub.faculty_ids:
                        for block in intervals[sec.id][sub_id]:
                            fac_intervals.append(block["interval"])
                            
        for sb in shared_blocks:
            if fac.id in sb.faculty_ids:
                for block in registry["shared_intervals"][sb.id]:
                    fac_intervals.append(block["interval"])
                            
        if fac_intervals:
            model.AddNoOverlap(fac_intervals)

    apply_faculty_daily_load(model, occupancy, faculties, sections, calendar.time_slots, calendar.periods_per_day, {s.id: s for s in subjects})
    apply_room_capacity_and_overlap(model, rooms_vars, intervals, rooms, sections, calendar.time_slots, {s.id: s for s in subjects})

    # Solve the system
    print("[3/5] Invoking Google OR-Tools CP-SAT engine...")
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10.0
    status = solver.Solve(model)

    print(f"      Solver Status: {solver.StatusName(status)}")

    if status not in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
        print("[ERROR] Timetable generation failed: system is structurally infeasible.")
        sys.exit(1)

    print("[SUCCESS] Found mathematically optimal schedule.")

    # 4. Perform Rendering Layout Validation
    print("[4/5] Running visual grid layout consistency validation...")
    grid_renderer = TimetableGridRenderer(calendar, subjects, cohort_groups, elective_groups, shared_blocks)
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
        elective_groups=elective_groups,
        rooms=rooms,
        occupancy=occupancy,
        solver=solver,
        calendar_slots_count=len(calendar.time_slots),
        periods_per_day=calendar.periods_per_day,
        days_per_week=calendar.days_per_week
    )

    # 5. Export Schedules (PDF, Excel, HTML)
    print("[5/5] Generating professional visual exports...")
    exporters = ViewBuildersAndExporters(calendar, sections, faculties, cohort_groups, grid_renderer, visualizer)
    
    export_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../exports"))
    os.makedirs(export_dir, exist_ok=True)

    print(f"      Target Directory: {export_dir}")

    # Export formats
    formats = ["pdf", "xlsx", "html"]
    
    for fmt in formats:
        print(f"      Rendering all '{fmt.upper()}' timetables...")
        # Sections
        exporters.export_all_section_timetables(solver, occupancy, rooms_vars, intervals, os.path.join(export_dir, f"sections/{fmt}"), fmt)
        # Faculties
        exporters.export_all_faculty_timetables(solver, occupancy, rooms_vars, intervals, os.path.join(export_dir, f"faculties/{fmt}"), fmt)
        # Cohorts
        exporters.export_all_cohort_timetables(solver, occupancy, rooms_vars, intervals, os.path.join(export_dir, f"cohorts/{fmt}"), fmt)

    print("\n" + "=" * 80)
    print(" [SUCCESS] PIPELINE RUN COMPLETED. ALL TIMETABLES GENERATED & RENDERED!")
    print("=" * 80 + "\n")

if __name__ == "__main__":
    run_timetable_generation_pipeline()
