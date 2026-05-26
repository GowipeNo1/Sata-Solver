import sys
import os
import json
import time
from typing import List, Tuple, Dict, Any
from ortools.sat.python import cp_model

# Ensure parent directory is in python path to import scheduler
sys.path.insert(0, os.path.abspath("f:/Desktop/Sata Solver"))

from scheduler.domain_models.enums import SubjectType, SubjectPriority, RoomType
from scheduler.domain_models.models import (
    Subject, Faculty, Room, Section, TimeSlot, AcademicCalendar, TimeWindow
)
from scheduler.variable_generation.manager import VariableGenerationManager
from scheduler.constraints.faculty_constraints import (
    apply_faculty_no_overlap, apply_faculty_availability, apply_faculty_daily_load
)
from scheduler.constraints.room_constraints import apply_room_capacity_and_overlap
from scheduler.constraints.symmetry_breaking import apply_symmetry_breaking
from scheduler.diagnostics.benchmark_profiler import BenchmarkProfiler
from scheduler.optimization.solver_engine import configure_hardened_parameters

# =====================================================================
# DETERMINISTIC DATASET SYNTHESIS GENERATORS
# =====================================================================

def create_shared_calendar(days=3, periods=6) -> AcademicCalendar:
    slots = []
    slot_id = 0
    for day in range(days):
        for period in range(periods):
            slots.append(TimeSlot(id=slot_id, day=day, period=period, energy_score=0.0))
            slot_id += 1
    return AcademicCalendar(
        id="CAL-BENCH", name="Bench Calendar", days_per_week=days, periods_per_day=periods, time_slots=slots
    )

def generate_stage_a() -> Tuple[List[Subject], List[Faculty], List[Room], List[Section], AcademicCalendar]:
    """Stage A: Micro-Scale - 1 Section, 1 Room, 5 Subjects (5 hours total)"""
    calendar = create_shared_calendar(days=3, periods=6)
    
    subjects = []
    for i in range(5):
        subjects.append(Subject(
            id=f"SUB-A{i}", code=f"SUB-A{i}", name=f"Subject A{i}",
            type=SubjectType.THEORY, weekly_hours=1, contiguous_required=1,
            faculty_ids=["FAC-SMITH"]
        ))
        
    dr_smith = Faculty(
        id="FAC-SMITH", name="Dr. Smith", department="Math",
        max_daily_load=4, max_weekly_load=12, unavailable_windows=[]
    )
    
    room = Room(id="ROOM-LEC1", name="Lecture 1", type=RoomType.LECTURE_HALL, capacity=50, building="Main")
    
    sec = Section(
        id="SEC-A", name="Section A", student_count=30, core_subject_ids=[s.id for s in subjects]
    )
    
    return subjects, [dr_smith], [room], [sec], calendar

def generate_stage_b() -> Tuple[List[Subject], List[Faculty], List[Room], List[Section], AcademicCalendar]:
    """Stage B: Mid-Scale - 4 Sections, 3 Rooms, 20 Subjects (including Labs & J-sync groups)"""
    calendar = create_shared_calendar(days=3, periods=6)
    
    faculties = [
        Faculty(id="FAC-SMITH", name="Dr. Smith", department="Math", max_daily_load=4, max_weekly_load=12, unavailable_windows=[]),
        Faculty(id="FAC-JONES", name="Dr. Jones", department="Physics", max_daily_load=4, max_weekly_load=12, unavailable_windows=[]),
        Faculty(id="FAC-ALICE", name="Prof. Alice", department="CS", max_daily_load=4, max_weekly_load=12, unavailable_windows=[]),
        Faculty(id="FAC-BOB", name="Prof. Bob", department="EE", max_daily_load=4, max_weekly_load=12, unavailable_windows=[])
    ]
    
    rooms = [
        Room(id="ROOM-LEC1", name="Lecture 1", type=RoomType.LECTURE_HALL, capacity=40, building="Main"),
        Room(id="ROOM-LEC2", name="Lecture 2", type=RoomType.LECTURE_HALL, capacity=40, building="Main"),
        Room(id="ROOM-LAB1", name="Lab 1", type=RoomType.LABORATORY, capacity=40, building="Tech")
    ]

    subjects = []
    # 2 Joint Sync groups (J-MATH, J-PHYSICS)
    subjects.append(Subject(
        id="SUB-JMATH", code="SUB-JMATH", name="Joint Math",
        type=SubjectType.JOINT, weekly_hours=2, contiguous_required=1,
        sync_group="J-MATH", faculty_ids=["FAC-SMITH"]
    ))
    subjects.append(Subject(
        id="SUB-JPHYS", code="SUB-JPHYS", name="Joint Physics",
        type=SubjectType.JOINT, weekly_hours=2, contiguous_required=1,
        sync_group="J-PHYSICS", faculty_ids=["FAC-JONES"]
    ))
    
    # 1 Lab
    subjects.append(Subject(
        id="SUB-CSLAB", code="SUB-CSLAB", name="CS Lab",
        type=SubjectType.LAB, weekly_hours=2, contiguous_required=2,
        requires_lab=True, faculty_ids=["FAC-ALICE"]
    ))

    # Standard Theory courses to make up 20 subject requirements across 4 sections
    for i in range(17):
        subjects.append(Subject(
            id=f"SUB-TH{i}", code=f"SUB-TH{i}", name=f"Theory {i}",
            type=SubjectType.THEORY, weekly_hours=1, contiguous_required=1,
            faculty_ids=["FAC-BOB"]
        ))

    sections = [
        Section(id="SEC-A", name="Sec A", student_count=30, core_subject_ids=["SUB-JMATH", "SUB-JPHYS", "SUB-CSLAB", "SUB-TH0", "SUB-TH1"]),
        Section(id="SEC-B", name="Sec B", student_count=30, core_subject_ids=["SUB-JMATH", "SUB-JPHYS", "SUB-TH2", "SUB-TH3", "SUB-TH4"]),
        Section(id="SEC-C", name="Sec C", student_count=30, core_subject_ids=["SUB-TH5", "SUB-TH6", "SUB-TH7", "SUB-TH8", "SUB-TH9"]),
        Section(id="SEC-D", name="Sec D", student_count=30, core_subject_ids=["SUB-TH10", "SUB-TH11", "SUB-TH12", "SUB-TH13", "SUB-TH14"])
    ]
    
    return subjects, faculties, rooms, sections, calendar

def generate_stage_c() -> Tuple[List[Subject], List[Faculty], List[Room], List[Section], AcademicCalendar]:
    """Stage C: Institutional Scale - 15 Sections, 10 Rooms, 120 Subject sessions (100+)"""
    calendar = create_shared_calendar(days=3, periods=6)
    
    faculties = []
    for f in range(15):
        faculties.append(Faculty(
            id=f"FAC-{f}", name=f"Faculty {f}", department="Engineering",
            max_daily_load=4, max_weekly_load=16, unavailable_windows=[]
        ))
        
    rooms = []
    for r in range(8):
        rooms.append(Room(
            id=f"ROOM-LEC{r}", name=f"Lecture Hall {r}", type=RoomType.LECTURE_HALL, capacity=40, building="Main"
        ))
    for r in range(2):
        rooms.append(Room(
            id=f"ROOM-LAB{r}", name=f"Laboratory {r}", type=RoomType.LABORATORY, capacity=40, building="Tech"
        ))

    subjects = []
    # Programmatically synthesize J-sync groups, labs, and theory courses
    subjects.append(Subject(
        id="SUB-JSYNC1", code="SUB-JSYNC1", name="Joint Core 1",
        type=SubjectType.JOINT, weekly_hours=2, contiguous_required=1,
        sync_group="J-CORE1", faculty_ids=["FAC-0"]
    ))
    subjects.append(Subject(
        id="SUB-JSYNC2", code="SUB-JSYNC2", name="Joint Core 2",
        type=SubjectType.JOINT, weekly_hours=2, contiguous_required=1,
        sync_group="J-CORE2", faculty_ids=["FAC-1"]
    ))
    
    subjects.append(Subject(
        id="SUB-LAB1", code="SUB-LAB1", name="Engineering Lab 1",
        type=SubjectType.LAB, weekly_hours=2, contiguous_required=2,
        requires_lab=True, faculty_ids=["FAC-2"]
    ))
    subjects.append(Subject(
        id="SUB-LAB2", code="SUB-LAB2", name="Engineering Lab 2",
        type=SubjectType.LAB, weekly_hours=2, contiguous_required=2,
        requires_lab=True, faculty_ids=["FAC-3"]
    ))

    # Create 100+ standard theory requirements
    for i in range(100):
        qualified_fac = f"FAC-{i % 15}"
        subjects.append(Subject(
            id=f"SUB-TH{i}", code=f"SUB-TH{i}", name=f"Institutional Theory {i}",
            type=SubjectType.THEORY, weekly_hours=1, contiguous_required=1,
            faculty_ids=[qualified_fac]
        ))

    sections = []
    for s in range(15):
        # Assign 8 core subjects programmatically to each section (yielding 120 total requirements!)
        sub_list = ["SUB-JSYNC1", "SUB-JSYNC2"]
        if s % 2 == 0:
            sub_list.append("SUB-LAB1")
        else:
            sub_list.append("SUB-LAB2")
            
        for idx in range(5):
            sub_idx = (s * 5 + idx) % 100
            sub_list.append(f"SUB-TH{sub_idx}")
            
        sections.append(Section(
            id=f"SEC-{s}", name=f"Section {s}", student_count=30, core_subject_ids=sub_list
        ))

    return subjects, faculties, rooms, sections, calendar

# =====================================================================
# BENCHMARK EXECUTION HARNESS
# =====================================================================

def execute_benchmark_run(stage_name: str, dataset_generator: Any, time_limit: float) -> Dict[str, Any]:
    print(f"\n=======================================================")
    print(f"Executing Scalability Benchmark: {stage_name}")
    print(f"=======================================================")
    
    subjects, faculties, rooms, sections, calendar = dataset_generator()
    subjects_dict = {s.id: s for s in subjects}

    model = cp_model.CpModel()
    
    start_gen = time.perf_counter()
    manager = VariableGenerationManager(
        model=model, calendar=calendar, sections=sections, subjects=subjects, faculties=faculties, rooms=rooms
    )
    registry = manager.generate_all_variables()
    gen_time = time.perf_counter() - start_gen
    print(f"  [GENERATION] Variables synthesized in {gen_time:.4f}s")

    intervals = registry["intervals"]
    occupancy = registry["occupancy"]
    rooms_vars = registry["rooms"]

    # Apply core constraints
    # 1. Faculty overlaps
    for fac in faculties:
        fac_intervals = []
        added_keys = set()
        for sec in sections:
            for sub_id in sec.core_subject_ids:
                sub = subjects_dict[sub_id]
                if fac.id in sub.faculty_ids:
                    blocks = intervals[sec.id][sub_id]
                    for block_idx, block in enumerate(blocks):
                        key = (sub.sync_group or sub.id, block_idx)
                        if key not in added_keys:
                            added_keys.add(key)
                            fac_intervals.append(block["interval"])
        if fac_intervals:
            model.AddNoOverlap(fac_intervals)

    # 2. Faculty availability
    apply_faculty_availability(model, occupancy, faculties, sections, calendar.time_slots, subjects_dict)

    # 3. Faculty daily load limits
    apply_faculty_daily_load(model, occupancy, faculties, sections, calendar.time_slots, calendar.periods_per_day, subjects_dict)

    # 4. Room collisions
    apply_room_capacity_and_overlap(model, rooms_vars, intervals, rooms, sections, calendar.time_slots, subjects_dict)

    # 4.5. Symmetry Breaking
    apply_symmetry_breaking(model, occupancy, sections, calendar.time_slots, intervals)

    # 5. Force presence = 1
    for sec in sections:
        for sub_id in sec.core_subject_ids:
            for block in intervals[sec.id][sub_id]:
                model.Add(block["presence"] == 1)

    solver = cp_model.CpSolver()
    configure_hardened_parameters(solver.parameters)
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.log_search_progress = False

    start_solve = time.perf_counter()
    status = solver.Solve(model)
    solve_time = time.perf_counter() - start_solve

    print(f"  [SOLVER] Status: {solver.StatusName(status)} | Wall Time: {solve_time:.4f}s")

    # Invoke Profiler to programmatically extract search-space variables
    profiler = BenchmarkProfiler(solver)
    profile_metrics = profiler.profile(solve_time)

    # Return unified benchmark telemetry payload
    return {
        "stage": stage_name,
        "generation_time_sec": gen_time,
        "variables_count": len(model.Proto().variables),
        "constraints_count": len(model.Proto().constraints),
        "telemetry": profile_metrics
    }

def main():
    print("[RUN] Launching deterministic scalability and performance benchmarking suite...")
    
    stages = [
        {"name": "Stage A (Micro-Scale)", "generator": generate_stage_a, "limit": 5.0},
        {"name": "Stage B (Mid-Scale)", "generator": generate_stage_b, "limit": 10.0},
        {"name": "Stage C (Institutional)", "generator": generate_stage_c, "limit": 15.0}
    ]

    results = []
    for stage in stages:
        res = execute_benchmark_run(stage["name"], stage["generator"], stage["limit"])
        results.append(res)

    # Compile final scalability comparative analysis table
    print("\n\n=========================================================================================")
    print("INSTITUTIONAL SCHEDULER SCALABILITY BENCHMARKING REPORT")
    print("=========================================================================================")
    print(f"{'Benchmark Stage':<25} | {'Variables':<9} | {'Assertions':<10} | {'Wall Time':<9} | {'Det Time':<8} | {'Branches':<8} | {'Conflicts':<9} | {'Prop Rate/s':<11}")
    print("-" * 105)
    
    for r in results:
        t = r["telemetry"]
        wall_str = f"{t['wall_time']:.4f}s"
        det_str = f"{t['deterministic_time']:.2f}"
        prop_str = f"{t['propagation_rate_per_sec']:.0f}"
        
        print(f"{r['stage']:<25} | {r['variables_count']:<9} | {r['constraints_count']:<10} | {wall_str:<9} | {det_str:<8} | {t['branches_explored']:<8} | {t['conflicts_encountered']:<9} | {prop_str:<11}")
        
    print("=========================================================================================\n")

    # Export structured scalability analytics to local JSON file
    filepath = "f:/Desktop/Sata Solver/scheduler/diagnostics/report_scalability_benchmark.json"
    with open(filepath, 'w') as f:
        json.dump(results, f, indent=4)
    print(f"[BENCHMARK] Scalability analytics successfully exported to {filepath}")

if __name__ == "__main__":
    main()
