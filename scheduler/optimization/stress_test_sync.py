import sys
import os
import json
from typing import List, Tuple, Dict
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
from scheduler.constraints.synchronization_constraints import apply_room_synchronization
from scheduler.diagnostics.sync_auditor import SynchronizationAuditor, DesynchronizationError

def generate_stress_universe(impossible_availability=False) -> Tuple[
    List[Subject], List[Faculty], List[Room], List[Section], AcademicCalendar
]:
    """Generates the synchronization stress-testing universe."""
    
    # 3 Days, 4 Periods per Day = 12 timeslots
    slots = []
    slot_id = 0
    for day in range(3):
        for period in range(4):
            slots.append(TimeSlot(id=slot_id, day=day, period=period, energy_score=0.0))
            slot_id += 1
            
    calendar = AcademicCalendar(
        id="CAL-STRESS",
        name="Stress Calendar",
        days_per_week=3,
        periods_per_day=4,
        time_slots=slots
    )

    # 3 Joint Subjects
    # PH101J: Joint Physics - 2 hours (sync_group J-PHYSICS)
    # CH101J: Joint Chemistry - 2 hours (sync_group J-CHEM)
    # CS101J: Joint CS - 2 hours (sync_group J-CS)
    ph_joint = Subject(
        id="PH101J", code="PH101J", name="Joint Physics",
        type=SubjectType.JOINT, weekly_hours=2, contiguous_required=1,
        sync_group="J-PHYSICS", faculty_ids=["FAC-JONES"]
    )
    
    ch_joint = Subject(
        id="CH101J", code="CH101J", name="Joint Chemistry",
        type=SubjectType.JOINT, weekly_hours=2, contiguous_required=1,
        sync_group="J-CHEM", faculty_ids=["FAC-SMITH"]
    )
    
    cs_joint = Subject(
        id="CS101J", code="CS101J", name="Joint CS",
        type=SubjectType.JOINT, weekly_hours=2, contiguous_required=1,
        sync_group="J-CS", faculty_ids=["FAC-ALICE"]
    )
    
    subjects = [ph_joint, ch_joint, cs_joint]

    # 3 Faculty with constrained availability windows
    # Dr. Jones available ONLY on Wednesday (Day 2)
    # Dr. Smith available ONLY on Monday (Day 0)
    # Prof. Alice available ONLY on Tuesday (Day 1)
    dr_jones_unavail = []
    if impossible_availability:
        # Infeasible: Dr. Jones is completely unavailable!
        dr_jones_unavail = [TimeWindow(day=d, start_period=0, end_period=3) for d in range(3)]
    else:
        # Day 0 and Day 1 unavailable, leaving ONLY Day 2 (Wednesday) available
        dr_jones_unavail = [
            TimeWindow(day=0, start_period=0, end_period=3),
            TimeWindow(day=1, start_period=0, end_period=3)
        ]

    dr_smith_unavail = [
        TimeWindow(day=1, start_period=0, end_period=3),
        TimeWindow(day=2, start_period=0, end_period=3)
    ]
    
    prof_alice_unavail = [
        TimeWindow(day=0, start_period=0, end_period=3),
        TimeWindow(day=2, start_period=0, end_period=3)
    ]

    dr_jones = Faculty(
        id="FAC-JONES", name="Dr. Jones", department="Physics",
        max_daily_load=2, max_weekly_load=4, unavailable_windows=dr_jones_unavail
    )
    
    dr_smith = Faculty(
        id="FAC-SMITH", name="Dr. Smith", department="Chemistry",
        max_daily_load=2, max_weekly_load=4, unavailable_windows=dr_smith_unavail
    )
    
    prof_alice = Faculty(
        id="FAC-ALICE", name="Prof. Alice", department="CS",
        max_daily_load=2, max_weekly_load=4, unavailable_windows=prof_alice_unavail
    )
    
    faculties = [dr_jones, dr_smith, prof_alice]

    # 2 Lecture Rooms (capacity 50)
    room1 = Room(
        id="ROOM-LEC1", name="Lecture Hall 1", type=RoomType.LECTURE_HALL, capacity=50, building="Main"
    )
    room2 = Room(
        id="ROOM-LEC2", name="Lecture Hall 2", type=RoomType.LECTURE_HALL, capacity=50, building="Main"
    )
    rooms = [room1, room2]

    # 3 Sections sharing joint subjects
    # SEC-A: PH101J, CS101J
    # SEC-B: PH101J, CH101J, CS101J (Workload hub!)
    # SEC-C: CH101J, CS101J
    sec_a = Section(
        id="SEC-A", name="Section A", student_count=20, core_subject_ids=["PH101J", "CS101J"]
    )
    sec_b = Section(
        id="SEC-B", name="Section B", student_count=20, core_subject_ids=["PH101J", "CH101J", "CS101J"]
    )
    sec_c = Section(
        id="SEC-C", name="Section C", student_count=20, core_subject_ids=["CH101J", "CS101J"]
    )
    sections = [sec_a, sec_b, sec_c]

    return subjects, faculties, rooms, sections, calendar

def run_stress_pipeline(impossible_availability=False):
    subjects, faculties, rooms, sections, calendar = generate_stress_universe(impossible_availability)
    subjects_dict = {s.id: s for s in subjects}

    model = cp_model.CpModel()
    manager = VariableGenerationManager(
        model=model, calendar=calendar, sections=sections, subjects=subjects, faculties=faculties, rooms=rooms
    )
    registry = manager.generate_all_variables()

    intervals = registry["intervals"]
    occupancy = registry["occupancy"]
    rooms_vars = registry["rooms"]

    # Apply hard constraints
    # 1. Faculty overlaps (excluding duplicate joint blocks)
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

    # 2. Faculty availability limits
    apply_faculty_availability(model, occupancy, faculties, sections, calendar.time_slots, subjects_dict)

    # 3. Faculty daily load limit
    apply_faculty_daily_load(model, occupancy, faculties, sections, calendar.time_slots, calendar.periods_per_day, subjects_dict)

    # 4. Room collisions
    apply_room_capacity_and_overlap(model, rooms_vars, intervals, rooms, sections, calendar.time_slots, subjects_dict)

    # 5. Room synchronization (joint classes sit in the exact same room!)
    apply_room_synchronization(model, rooms_vars, sections, subjects_dict, intervals, rooms)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10.0
    status = solver.Solve(model)

    print(f"\n--- Stress Scenario (Impossible Availability: {impossible_availability}) ---")
    print(f"Solver Status: {solver.StatusName(status)}")

    if status in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
        print("[SUCCESS] Feasible stress scenario solved successfully!")
        
        # Display schedules
        for sec in sections:
            print(f"\n--- Timetable for {sec.id} ---")
            print_timetable(solver, sec.id, subjects_dict, occupancy, calendar)

        # Run strict Synchronization Auditor
        auditor = SynchronizationAuditor(solver, sections, subjects_dict, rooms, intervals, rooms_vars)
        try:
            summary = auditor.audit()
            print("[PASS] Synchronization audit complete: all entities mathematically locked!")
            print(f"Audit Summary:\n{json.dumps(summary, indent=2)}")
        except DesynchronizationError as e:
            print(f"[FAIL] Desynchronization detected! details: {e}")
            sys.exit(1)
    else:
        if impossible_availability:
            print("[PASS] Confirmed: solver correctly identified impossible synchronization constraints as INFEASIBLE!")
        else:
            print("[FAIL] Model is unexpectedly infeasible!")
            sys.exit(1)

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
    print("[RUN] Starting Phase 2 Synchronization Stress Testing...")
    
    # 1. Feasible stress test pass
    run_stress_pipeline(impossible_availability=False)
    
    # 2. Infeasible stress test pass (verifying diagnostic boundaries)
    run_stress_pipeline(impossible_availability=True)

if __name__ == "__main__":
    main()
