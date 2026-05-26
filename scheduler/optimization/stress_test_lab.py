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
from scheduler.diagnostics.lab_auditor import LabContinuityAuditor, ContinuityViolationError

def generate_lab_stress_universe(force_tight_alignment=False) -> Tuple[
    List[Subject], List[Faculty], List[Room], List[Section], AcademicCalendar
]:
    """
    Generates a highly-constrained Lab Stress-Testing Universe.
    - 3 Days, 6 Periods per day = 18 total timeslots
    - 4-hour Python Lab (CS201L) -> contiguous = 4 hours
    - 3-hour Hardware Lab (EE201L) -> contiguous = 3 hours
    - Standard Theory class (MA201T) -> 2 hours
    """
    
    # 1. 3 Days, 6 Periods per Day
    slots = []
    slot_id = 0
    for day in range(3):
        for period in range(6):
            slots.append(TimeSlot(id=slot_id, day=day, period=period, energy_score=0.0))
            slot_id += 1
            
    calendar = AcademicCalendar(
        id="CAL-LAB-STRESS",
        name="Lab Stress Calendar",
        days_per_week=3,
        periods_per_day=6,
        time_slots=slots
    )

    # 2. Subjects
    python_lab = Subject(
        id="CS201L", code="CS201L", name="Advanced Python Lab",
        type=SubjectType.LAB, weekly_hours=4, contiguous_required=4,
        requires_lab=True, faculty_ids=["FAC-ALICE"]
    )
    
    hardware_lab = Subject(
        id="EE201L", code="EE201L", name="Hardware Lab",
        type=SubjectType.LAB, weekly_hours=3, contiguous_required=3,
        requires_lab=True, faculty_ids=["FAC-JONES"]
    )
    
    math_theory = Subject(
        id="MA201T", code="MA201T", name="Discrete Math",
        type=SubjectType.THEORY, weekly_hours=2, contiguous_required=1,
        requires_lab=False, faculty_ids=["FAC-SMITH"]
    )
    
    subjects = [python_lab, hardware_lab, math_theory]

    # 3. Faculty & Availability Pressures
    alice_unavail = []
    if force_tight_alignment:
        # PUSHING TO BOUNDARY: Block periods 0 and 1 of all days for Alice.
        # This forces the 4-hour contiguous lab (CS201L) to align EXACTLY within P2-P5 (Periods 2, 3, 4, 5).
        # This tests that the lab can end exactly at the final period of the day without spilling over,
        # and proves that starts at P3, P4, P5 are rejected by domain pruning since a 4-hour lab starting there would spill!
        alice_unavail = [
            TimeWindow(day=d, start_period=0, end_period=1) for d in range(3)
        ]

    prof_alice = Faculty(
        id="FAC-ALICE", name="Prof. Alice", department="Computer Science",
        max_daily_load=4, max_weekly_load=8, unavailable_windows=alice_unavail
    )
    
    dr_jones = Faculty(
        id="FAC-JONES", name="Dr. Jones", department="Electrical Eng",
        max_daily_load=3, max_weekly_load=6, unavailable_windows=[]
    )
    
    dr_smith = Faculty(
        id="FAC-SMITH", name="Dr. Smith", department="Mathematics",
        max_daily_load=4, max_weekly_load=8, unavailable_windows=[]
    )
    
    faculties = [prof_alice, dr_jones, dr_smith]

    # 4. Rooms (Capacity 50)
    lab_room = Room(
        id="ROOM-LAB", name="Advanced Systems Lab", type=RoomType.LABORATORY, capacity=50, building="Tech"
    )
    lec_room = Room(
        id="ROOM-LEC", name="Lecture Hall 1", type=RoomType.LECTURE_HALL, capacity=50, building="Main"
    )
    rooms = [lab_room, lec_room]

    # 5. Sections
    sec_a = Section(
        id="SEC-A", name="Section A CS", student_count=30, core_subject_ids=["CS201L", "MA201T"]
    )
    sec_b = Section(
        id="SEC-B", name="Section B EE", student_count=30, core_subject_ids=["EE201L", "MA201T"]
    )
    sections = [sec_a, sec_b]

    return subjects, faculties, rooms, sections, calendar

def run_feasible_lab_stress(force_tight_alignment=False):
    """Runs a feasible optimization stress scenario and validates continuity."""
    subjects, faculties, rooms, sections, calendar = generate_lab_stress_universe(force_tight_alignment)
    subjects_dict = {s.id: s for s in subjects}

    model = cp_model.CpModel()
    manager = VariableGenerationManager(
        model=model, calendar=calendar, sections=sections, subjects=subjects, faculties=faculties, rooms=rooms
    )
    registry = manager.generate_all_variables()

    intervals = registry["intervals"]
    occupancy = registry["occupancy"]
    rooms_vars = registry["rooms"]

    # 1. Apply Faculty overlaps
    for fac in faculties:
        fac_intervals = []
        for sec in sections:
            for sub_id in sec.core_subject_ids:
                sub = subjects_dict[sub_id]
                if fac.id in sub.faculty_ids:
                    blocks = intervals[sec.id][sub_id]
                    for block in blocks:
                        fac_intervals.append(block["interval"])
        if fac_intervals:
            model.AddNoOverlap(fac_intervals)

    # 2. Faculty availability
    apply_faculty_availability(model, occupancy, faculties, sections, calendar.time_slots, subjects_dict)

    # 3. Faculty daily load limit
    apply_faculty_daily_load(model, occupancy, faculties, sections, calendar.time_slots, calendar.periods_per_day, subjects_dict)

    # 4. Room collisions
    apply_room_capacity_and_overlap(model, rooms_vars, intervals, rooms, sections, calendar.time_slots, subjects_dict)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10.0
    status = solver.Solve(model)

    print(f"\n--- Lab Continuity Stress Scenario (Tight Alignment: {force_tight_alignment}) ---")
    print(f"Solver Status: {solver.StatusName(status)}")

    if status in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
        print("[SUCCESS] Feasible lab continuity scenario solved successfully!")
        
        # Display schedules
        for sec in sections:
            print(f"\n--- Timetable for {sec.id} ---")
            print_timetable(solver, sec.id, subjects_dict, occupancy, calendar)

        # Run post-solve Auditor checks
        auditor = LabContinuityAuditor(solver, sections, subjects_dict, calendar, intervals, occupancy)
        try:
            summary = auditor.audit()
            print("[PASS] Lab Continuity Audit completed successfully! No violations found.")
            print(f"Audit Summary:\n{json.dumps(summary, indent=2)}")
        except ContinuityViolationError as e:
            print(f"[FAIL] Continuity violation detected! details: {e}")
            sys.exit(1)
    else:
        print("[FAIL] Model is unexpectedly infeasible!")
        sys.exit(1)

def run_negative_auditor_validation():
    """Manually constructs a mock desynchronized solver state to test auditor intercept capability."""
    print("\n--- Running Negative Auditor Verification (Validation Intercept Testing) ---")
    subjects, faculties, rooms, sections, calendar = generate_lab_stress_universe(force_tight_alignment=False)
    subjects_dict = {s.id: s for s in subjects}

    # Create dummy mock variables that emulate solver values
    # Section A has CS201L (4-hour Lab)
    # We will simulate a split block where:
    # block start = 4 (period 4 of Day 0). Day 0 has 6 periods (0 to 5).
    # Since duration = 4, end = 8 (period 2 of Day 1).
    # This is a cross-day spillover!
    mock_intervals = {
        "SEC-A": {
            "CS201L": [
                {
                    "start": 4,
                    "end": 8,
                    "presence": 1,
                    "duration": 4
                }
            ]
        },
        "SEC-B": {
            "EE201L": [
                {
                    "start": 0,
                    "end": 3,
                    "presence": 1,
                    "duration": 3
                }
            ]
        }
    }

    # Simulate an occupancy grid corresponding to this mock state
    mock_occupancy = {}
    
    # Grid for Section B (perfectly contiguous, slots 0, 1, 2)
    for t in range(18):
        mock_occupancy[("SEC-B", "EE201L", t)] = 1 if t in [0, 1, 2] else 0
        
    # Grid for Section A (slots 4, 5, 6, 7 are active)
    for t in range(18):
        mock_occupancy[("SEC-A", "CS201L", t)] = 1 if t in [4, 5, 6, 7] else 0

    # Add missing keys just to be safe
    for sec in sections:
        for sub_id in sec.core_subject_ids:
            for t in range(18):
                if (sec.id, sub_id, t) not in mock_occupancy:
                    mock_occupancy[(sec.id, sub_id, t)] = 0

    # Create a mock solver class that returns values of dict items directly
    class MockSolver:
        def Value(self, val_placeholder):
            return val_placeholder

    mock_solver = MockSolver()

    # Create Auditor with mock elements
    auditor = LabContinuityAuditor(
        solver=mock_solver,
        sections=sections,
        subjects_dict=subjects_dict,
        calendar=calendar,
        intervals=mock_intervals,
        occupancy=mock_occupancy
    )

    try:
        auditor.audit()
        print("[FAIL] Auditor unexpectedly passed an invalid cross-day spillover schedule!")
        sys.exit(1)
    except ContinuityViolationError as e:
        print("[PASS] Auditor correctly intercepted the invalid cross-day spillover!")
        print(f"Intercepted Error Message:\n  {e}")

    # Now simulate a fragmented block check:
    # Start = 0, End = 4, presence = 1, duration = 4.
    # But in the occupancy grid, we mock it as active at 0, 1, 3, 4 (period 2 is FREE!)
    print("\n--- Running Fragmented Block Occupancy Verification ---")
    mock_intervals_fragmented = {
        "SEC-A": {
            "CS201L": [
                {
                    "start": 0,
                    "end": 4,
                    "presence": 1,
                    "duration": 4
                }
            ]
        },
        "SEC-B": {
            "EE201L": [
                {
                    "start": 6,
                    "end": 9,
                    "presence": 1,
                    "duration": 3
                }
            ]
        }
    }
    
    mock_occupancy_fragmented = {}
    for t in range(18):
        mock_occupancy_fragmented[("SEC-B", "EE201L", t)] = 1 if t in [6, 7, 8] else 0
        # CS201L active at 0, 1, 3, 4 (missing slot 2)
        mock_occupancy_fragmented[("SEC-A", "CS201L", t)] = 1 if t in [0, 1, 3, 4] else 0

    for sec in sections:
        for sub_id in sec.core_subject_ids:
            for t in range(18):
                if (sec.id, sub_id, t) not in mock_occupancy_fragmented:
                    mock_occupancy_fragmented[(sec.id, sub_id, t)] = 0

    auditor_frag = LabContinuityAuditor(
        solver=mock_solver,
        sections=sections,
        subjects_dict=subjects_dict,
        calendar=calendar,
        intervals=mock_intervals_fragmented,
        occupancy=mock_occupancy_fragmented
    )

    try:
        auditor_frag.audit()
        print("[FAIL] Auditor unexpectedly passed a fragmented block grid!")
        sys.exit(1)
    except ContinuityViolationError as e:
        print("[PASS] Auditor correctly intercepted the fragmented block grid occupancy mismatch!")
        print(f"Intercepted Error Message:\n  {e}")

def print_timetable(solver, section_id: str, subjects_dict: Dict[str, Subject], occupancy, calendar):
    days_names = ["Mon", "Tue", "Wed"]
    print("Period\t| " + "\t\t| ".join(days_names))
    print("-" * 50)
    for period in range(calendar.periods_per_day):
        row_str = f"P{period}\t| "
        day_entries = []
        for day in range(calendar.days_per_week):
            ts_match = [ts for ts in calendar.time_slots if ts.day == day and ts.period == period]
            if not ts_match:
                day_entries.append("FREE")
                continue
            ts_id = ts_match[0].id
            
            active_subject = "FREE"
            for sub_id in subjects_dict.keys():
                occ_key = (section_id, sub_id, ts_id)
                if occ_key in occupancy:
                    val = solver.Value(occupancy[occ_key])
                    if val == 1:
                        active_subject = sub_id
                        break
            day_entries.append(active_subject)
        row_str += "\t\t| ".join(day_entries)
        print(row_str)

def main():
    print("[RUN] Starting Phase 3 Lab Continuity Validation Framework stress tests...")
    
    # 1. Feasible test with standard layout
    run_feasible_lab_stress(force_tight_alignment=False)
    
    # 2. Feasible test with tight boundary alignment (CS201L forced to Periods 2-5 of the day)
    run_feasible_lab_stress(force_tight_alignment=True)
    
    # 3. Negative validation runs (Validation Intercept testing)
    run_negative_auditor_validation()

if __name__ == "__main__":
    main()
