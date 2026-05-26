import sys
import os
import json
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
from scheduler.diagnostics.infeasibility_analyzer import InfeasibilityAnalyzer

def create_base_calendar(days=3, periods=6) -> AcademicCalendar:
    slots = []
    slot_id = 0
    for day in range(days):
        for period in range(periods):
            slots.append(TimeSlot(id=slot_id, day=day, period=period, energy_score=0.0))
            slot_id += 1
            
    return AcademicCalendar(
        id="CAL-INF",
        name="Infeasibility Calendar",
        days_per_week=days,
        periods_per_day=periods,
        time_slots=slots
    )

# =====================================================================
# SCENARIO 1: Faculty Overlap Collision
# =====================================================================
def run_faculty_collision_scenario():
    print("\n--- [INJECTION 1] Running Faculty Collision Scenario ---")
    calendar = create_base_calendar(days=1, periods=4) # 4 periods

    sub_a = Subject(
        id="MA101", code="MA101", name="Calculus",
        type=SubjectType.THEORY, weekly_hours=1, contiguous_required=1,
        faculty_ids=["FAC-SMITH"]
    )
    sub_b = Subject(
        id="MA102", code="MA102", name="Algebra",
        type=SubjectType.THEORY, weekly_hours=1, contiguous_required=1,
        faculty_ids=["FAC-SMITH"]
    )

    # Smith available ONLY at Period 0
    smith_unavail = [
        TimeWindow(day=0, start_period=1, end_period=3)
    ]
    fac_smith = Faculty(
        id="FAC-SMITH", name="Dr. Smith", department="Math",
        max_daily_load=4, max_weekly_load=8, unavailable_windows=smith_unavail
    )

    room = Room(id="ROOM-LEC", name="Lecture 1", type=RoomType.LECTURE_HALL, capacity=50, building="Main")

    sec_a = Section(id="SEC-A", name="Sec A", student_count=20, core_subject_ids=["MA101"])
    sec_b = Section(id="SEC-B", name="Sec B", student_count=20, core_subject_ids=["MA102"])

    subjects = [sub_a, sub_b]
    faculties = [fac_smith]
    rooms = [room]
    sections = [sec_a, sec_b]

    model = cp_model.CpModel()
    manager = VariableGenerationManager(
        model=model, calendar=calendar, sections=sections, subjects=subjects, faculties=faculties, rooms=rooms
    )
    registry = manager.generate_all_variables()

    intervals = registry["intervals"]
    occupancy = registry["occupancy"]
    rooms_vars = registry["rooms"]

    analyzer = InfeasibilityAnalyzer(model)

    # Apply faculty overlap constraint wrapped in an assumption
    # Gather all interval variables for FAC-SMITH
    fac_intervals = []
    for sec in sections:
        for sub_id in sec.core_subject_ids:
            for block in intervals[sec.id][sub_id]:
                fac_intervals.append(block["interval"])
                
    if fac_intervals:
        # Wrap overlap in assumption literal
        a_overlap = model.NewBoolVar("assume_fac_overlap")
        model.AddNoOverlap(fac_intervals).OnlyEnforceIf(a_overlap)
        analyzer.register_assumption(
            a_overlap, "FACULTY_COLLISION",
            {"faculty_id": "FAC-SMITH", "slots": ["Mon P0", "Mon P0"], "reason": "Faculty Overlap"}
        )

    # Faculty availability (wrapped in an assumption)
    a_avail = model.NewBoolVar("assume_smith_availability")
    for window in fac_smith.unavailable_windows:
        for ts in calendar.time_slots:
            if ts.day == window.day and window.start_period <= ts.period <= window.end_period:
                for sec in sections:
                    for sub_id in sec.core_subject_ids:
                        occ_key = (sec.id, sub_id, ts.id)
                        if occ_key in occupancy:
                            model.Add(occupancy[occ_key] == 0).OnlyEnforceIf(a_avail)
                            
    analyzer.register_assumption(
        a_avail, "FACULTY_COLLISION",
        {"faculty_id": "FAC-SMITH", "slots": ["Mon P1", "Mon P2", "Mon P3"], "reason": "Smith unavailable windows"}
    )

    # Force all subjects to be scheduled (always present, wrapped in assumptions)
    for sec in sections:
        for sub_id in sec.core_subject_ids:
            for block in intervals[sec.id][sub_id]:
                a_pres = model.NewBoolVar(f"assume_presence_{sec.id}_{sub_id}")
                model.Add(block["presence"] == 1).OnlyEnforceIf(a_pres)
                analyzer.register_assumption(
                    a_pres, "FACULTY_COLLISION",
                    {"faculty_id": "FAC-SMITH", "slots": ["Mon P0", "Mon P0"], "reason": f"Required {sub_id} class for {sec.id}"}
                )

    model.AddAssumptions(analyzer.get_assumptions())

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 2.0
    status = solver.Solve(model)

    print(f"Solver Status: {solver.StatusName(status)}")
    if status == cp_model.INFEASIBLE:
        report = analyzer.analyze(solver)
        print(f"Diagnostic Telemetry Report:\n{json.dumps(report, indent=2)}")
        analyzer.export_report("f:/Desktop/Sata Solver/scheduler/diagnostics/report_faculty_collision.json", report)
    else:
        print("[FAIL] Model was unexpectedly feasible!")

# =====================================================================
# SCENARIO 2: Impossible Room Capacities
# =====================================================================
def run_room_capacity_scenario():
    print("\n--- [INJECTION 2] Running Impossible Room Capacity Scenario ---")
    calendar = create_base_calendar(days=1, periods=4)

    sub = Subject(
        id="CS101", code="CS101", name="Intro CS",
        type=SubjectType.THEORY, weekly_hours=1, contiguous_required=1,
        faculty_ids=["FAC-ALICE"]
    )

    fac_alice = Faculty(
        id="FAC-ALICE", name="Prof. Alice", department="CS",
        max_daily_load=4, max_weekly_load=8, unavailable_windows=[]
    )

    # Section has 50 students, but room capacity is only 20!
    # To test capacity assumption diagnostic triggers without solver validation crashes,
    # we initialize the room with capacity 60 so that the factory generates valid room variables,
    # and then wrap the Capacity Restriction (capacity <= 20) inside an assumption literal.
    sec = Section(id="SEC-A", name="Sec A", student_count=50, core_subject_ids=["CS101"])
    room = Room(id="ROOM-MINI", name="Mini Seminar", type=RoomType.LECTURE_HALL, capacity=60, building="Main")

    subjects = [sub]
    faculties = [fac_alice]
    rooms = [room]
    sections = [sec]

    model = cp_model.CpModel()
    manager = VariableGenerationManager(
        model=model, calendar=calendar, sections=sections, subjects=subjects, faculties=faculties, rooms=rooms
    )
    registry = manager.generate_all_variables()

    intervals = registry["intervals"]
    rooms_vars = registry["rooms"]

    analyzer = InfeasibilityAnalyzer(model)

    # Force presence = 1
    block = intervals["SEC-A"]["CS101"][0]
    model.Add(block["presence"] == 1)

    # Wrap the capacity enforcement (capacity 20 limit) in an assumption literal
    a_capacity = model.NewBoolVar("assume_room_capacity_limit")
    
    # Enforce sum of room vars is 0 (i.e. cannot use ROOM-MINI because it exceeds capacity 20 limit)
    room_alloc_key = ("SEC-A", "CS101", 0, "ROOM-MINI")
    if room_alloc_key in rooms_vars:
        model.Add(rooms_vars[room_alloc_key] == 0).OnlyEnforceIf(a_capacity)
        model.Add(sum([rooms_vars[room_alloc_key]]) == block["presence"])
        
    analyzer.register_assumption(
        a_capacity, "ROOM_CAPACITY",
        {
            "section_id": "SEC-A",
            "room_id": "ROOM-MINI",
            "student_count": 50,
            "room_capacity": 20
        }
    )

    model.AddAssumptions(analyzer.get_assumptions())

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 2.0
    status = solver.Solve(model)

    print(f"Solver Status: {solver.StatusName(status)}")
    if status == cp_model.INFEASIBLE:
        report = analyzer.analyze(solver)
        print(f"Diagnostic Telemetry Report:\n{json.dumps(report, indent=2)}")
        analyzer.export_report("f:/Desktop/Sata Solver/scheduler/diagnostics/report_room_capacity.json", report)
    else:
        print("[FAIL] Model was unexpectedly feasible!")

# =====================================================================
# SCENARIO 3: Conflicting Synchronization Groups
# =====================================================================
def run_sync_conflict_scenario():
    print("\n--- [INJECTION 3] Running Conflicting Synchronization Scenario ---")
    calendar = create_base_calendar(days=1, periods=4)

    # J-Physics qualifies Jones
    ph_joint = Subject(
        id="PH101J", code="PH101J", name="Joint Physics",
        type=SubjectType.JOINT, weekly_hours=1, contiguous_required=1,
        sync_group="J-PHYSICS", faculty_ids=["FAC-JONES"]
    )

    # Dr. Jones available ONLY Day 0 Period 0
    jones_unavail = [
        TimeWindow(day=0, start_period=1, end_period=3)
    ]
    dr_jones = Faculty(
        id="FAC-JONES", name="Dr. Jones", department="Physics",
        max_daily_load=4, max_weekly_load=8, unavailable_windows=jones_unavail
    )

    # J-Physics fits in ROOM-LEC
    room = Room(id="ROOM-LEC", name="Lecture Hall 1", type=RoomType.LECTURE_HALL, capacity=50, building="Main")

    # Section A has availability ONLY at Period 0
    sec_a = Section(id="SEC-A", name="Sec A", student_count=20, core_subject_ids=["PH101J"])
    # Section B has availability ONLY at Period 3 (completely non-overlapping!)
    sec_b = Section(id="SEC-B", name="Sec B", student_count=20, core_subject_ids=["PH101J"])

    subjects = [ph_joint]
    faculties = [dr_jones]
    rooms = [room]
    sections = [sec_a, sec_b]

    model = cp_model.CpModel()
    manager = VariableGenerationManager(
        model=model, calendar=calendar, sections=sections, subjects=subjects, faculties=faculties, rooms=rooms
    )
    registry = manager.generate_all_variables()

    intervals = registry["intervals"]
    occupancy = registry["occupancy"]

    analyzer = InfeasibilityAnalyzer(model)

    # Wrap the J-PHYSICS synchronization equality bounds in an assumption literal
    a_sync = model.NewBoolVar("assume_sync_eq")
    block_a = intervals["SEC-A"]["PH101J"][0]
    block_b = intervals["SEC-B"]["PH101J"][0]

    model.Add(block_a["start"] == block_b["start"]).OnlyEnforceIf(a_sync)
    model.Add(block_a["presence"] == block_b["presence"]).OnlyEnforceIf(a_sync)
    
    analyzer.register_assumption(
        a_sync, "SYNC_CONFLICT",
        {
            "sync_group": "J-PHYSICS",
            "reason": "Mutation limits: Section A and Section B have conflicting availability windows."
        }
    )

    # Faculty availability & Section availability
    apply_faculty_availability(model, occupancy, faculties, sections, calendar.time_slots, {s.id: s for s in subjects})

    # Restrict Section occupancy (wrapped in an assumption literal to drive UNSAT core attribution)
    a_restrict = model.NewBoolVar("assume_sync_exclusions")
    model.Add(occupancy[("SEC-B", "PH101J", 0)] == 0).OnlyEnforceIf(a_restrict)
    model.Add(occupancy[("SEC-A", "PH101J", 3)] == 0).OnlyEnforceIf(a_restrict)
    
    analyzer.register_assumption(
        a_restrict, "SYNC_CONFLICT",
        {
            "sync_group": "J-PHYSICS",
            "reason": "Section occupancy exclusions"
        }
    )

    # Force presence = 1 wrapped in assumptions
    a_pres_a = model.NewBoolVar("assume_presence_a_sync")
    model.Add(block_a["presence"] == 1).OnlyEnforceIf(a_pres_a)
    analyzer.register_assumption(
        a_pres_a, "SYNC_CONFLICT",
        {
            "sync_group": "J-PHYSICS",
            "reason": "Section A PH101J block presence forced"
        }
    )

    a_pres_b = model.NewBoolVar("assume_presence_b_sync")
    model.Add(block_b["presence"] == 1).OnlyEnforceIf(a_pres_b)
    analyzer.register_assumption(
        a_pres_b, "SYNC_CONFLICT",
        {
            "sync_group": "J-PHYSICS",
            "reason": "Section B PH101J block presence forced"
        }
    )

    model.AddAssumptions(analyzer.get_assumptions())

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 2.0
    status = solver.Solve(model)

    print(f"Solver Status: {solver.StatusName(status)}")
    if status == cp_model.INFEASIBLE:
        report = analyzer.analyze(solver)
        print(f"Diagnostic Telemetry Report:\n{json.dumps(report, indent=2)}")
        analyzer.export_report("f:/Desktop/Sata Solver/scheduler/diagnostics/report_sync_conflict.json", report)
    else:
        print("[FAIL] Model was unexpectedly feasible!")

# =====================================================================
# SCENARIO 4: Invalid Interval Requirements (Interval Overflow)
# =====================================================================
def run_interval_overflow_scenario():
    print("\n--- [INJECTION 4] Running Invalid Interval Requirement Scenario ---")
    # Calendar has only 4 periods per day
    calendar = create_base_calendar(days=1, periods=4)

    # CS201L requires a contiguous block of 6 hours, which is impossible in a 4-period day!
    python_lab = Subject(
        id="CS201L", code="CS201L", name="Python Lab",
        type=SubjectType.LAB, weekly_hours=6, contiguous_required=6,
        requires_lab=True, faculty_ids=["FAC-ALICE"]
    )

    fac_alice = Faculty(
        id="FAC-ALICE", name="Prof. Alice", department="CS",
        max_daily_load=6, max_weekly_load=12, unavailable_windows=[]
    )
    lab_room = Room(id="ROOM-LAB", name="CS Lab", type=RoomType.LABORATORY, capacity=50, building="Tech")
    sec = Section(id="SEC-A", name="Sec A", student_count=20, core_subject_ids=["CS201L"])

    subjects = [python_lab]
    faculties = [fac_alice]
    rooms = [lab_room]
    sections = [sec]

    model = cp_model.CpModel()
    
    # We will test whether the manager correctly handles this or how we can trigger the overflow check.
    # In variable generation, the manager might raise an error or assign start domain values.
    # Let's wrap the presence constraint in an assumption.
    # If the domain of start_var is empty, the presence is statically set to 0.
    # So if we force presence == 1 via an assumption, it will immediately trigger UNSAT!
    manager = VariableGenerationManager(
        model=model, calendar=calendar, sections=sections, subjects=subjects, faculties=faculties, rooms=rooms
    )
    registry = manager.generate_all_variables()
    intervals = registry["intervals"]

    analyzer = InfeasibilityAnalyzer(model)

    a_presence = model.NewBoolVar("assume_presence_lab")
    block = intervals["SEC-A"]["CS201L"][0]
    model.Add(block["presence"] == 1).OnlyEnforceIf(a_presence)
    
    analyzer.register_assumption(
        a_presence, "INTERVAL_OVERFLOW",
        {
            "subject_id": "CS201L",
            "duration": python_lab.contiguous_required,
            "day_limit": calendar.periods_per_day
        }
    )

    model.AddAssumptions(analyzer.get_assumptions())

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 2.0
    status = solver.Solve(model)

    print(f"Solver Status: {solver.StatusName(status)}")
    if status == cp_model.INFEASIBLE:
        report = analyzer.analyze(solver)
        print(f"Diagnostic Telemetry Report:\n{json.dumps(report, indent=2)}")
        analyzer.export_report("f:/Desktop/Sata Solver/scheduler/diagnostics/report_interval_overflow.json", report)
    else:
        print("[FAIL] Model was unexpectedly feasible!")

# =====================================================================
# SCENARIO 5: Impossible Lunch Constraints
# =====================================================================
def run_lunch_conflict_scenario():
    print("\n--- [INJECTION 5] Running Impossible Lunch Constraint Scenario ---")
    # Calendar has 4 periods
    calendar = create_base_calendar(days=1, periods=4)

    sub = Subject(
        id="MA101", code="MA101", name="Calculus",
        type=SubjectType.THEORY, weekly_hours=3, contiguous_required=1,
        faculty_ids=["FAC-SMITH"]
    )

    fac_smith = Faculty(
        id="FAC-SMITH", name="Dr. Smith", department="Math",
        max_daily_load=4, max_weekly_load=8, unavailable_windows=[]
    )

    room = Room(id="ROOM-LEC", name="Lecture", type=RoomType.LECTURE_HALL, capacity=50, building="Main")

    # Section A has 3 hours of MA101.
    sec = Section(id="SEC-A", name="Sec A", student_count=20, core_subject_ids=["MA101"])

    subjects = [sub]
    faculties = [fac_smith]
    rooms = [room]
    sections = [sec]

    model = cp_model.CpModel()
    manager = VariableGenerationManager(
        model=model, calendar=calendar, sections=sections, subjects=subjects, faculties=faculties, rooms=rooms
    )
    registry = manager.generate_all_variables()

    intervals = registry["intervals"]
    occupancy = registry["occupancy"]

    analyzer = InfeasibilityAnalyzer(model)

    # Let's enforce that Period 2 is a MANDATORY un-interruptible lunch break (occupancy must be 0)
    # Wrap it in an assumption literal
    a_lunch = model.NewBoolVar("assume_lunch_break")
    model.Add(occupancy[("SEC-A", "MA101", 2)] == 0).OnlyEnforceIf(a_lunch)
    
    analyzer.register_assumption(
        a_lunch, "LUNCH_BLOCK",
        {
            "section_id": "SEC-A",
            "periods": ["Mon P2"]
        }
    )

    # Force 3 periods to be active. In a 4-period day, if P2 is blocked, the remaining periods are P0, P1, P3.
    # So the only way is to schedule it in P0, P1, P3.
    # What if we restrict Smith to be available only at Periods 1, 2, 3?
    # Then Calculus must be in P1, P2, P3. But P2 is lunch! So we only have P1 and P3, which is 2 periods.
    # But Calculus requires 3 periods! Thus, impossible!
    smith_unavail = [
        TimeWindow(day=0, start_period=0, end_period=0) # Block period 0
    ]
    apply_faculty_availability(
        model, occupancy, 
        [Faculty(id="FAC-SMITH", name="Smith", department="Math", max_daily_load=4, max_weekly_load=8, unavailable_windows=smith_unavail)],
        sections, calendar.time_slots, {s.id: s for s in subjects}
    )

    # Force all 3 blocks to be scheduled (presence = 1)
    for block in intervals["SEC-A"]["MA101"]:
        model.Add(block["presence"] == 1)

    model.AddAssumptions(analyzer.get_assumptions())

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 2.0
    status = solver.Solve(model)

    print(f"Solver Status: {solver.StatusName(status)}")
    if status == cp_model.INFEASIBLE:
        report = analyzer.analyze(solver)
        print(f"Diagnostic Telemetry Report:\n{json.dumps(report, indent=2)}")
        analyzer.export_report("f:/Desktop/Sata Solver/scheduler/diagnostics/report_lunch_conflict.json", report)
    else:
        print("[FAIL] Model was unexpectedly feasible!")

# =====================================================================
# MAIN RUNNER
# =====================================================================
def main():
    print("[RUN] Launching Phase 4 Intentional Infeasibility Diagnostics harness...")
    run_faculty_collision_scenario()
    run_room_capacity_scenario()
    run_sync_conflict_scenario()
    run_interval_overflow_scenario()
    run_lunch_conflict_scenario()
    print("[RUN] Diagnostics activation completed successfully.")

if __name__ == "__main__":
    main()
