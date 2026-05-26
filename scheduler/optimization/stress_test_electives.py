import sys
import os
from typing import List, Tuple, Dict, Any
from ortools.sat.python import cp_model

# Ensure parent directory is in python path to import scheduler
sys.path.insert(0, os.path.abspath("f:/Desktop/Sata Solver"))

from scheduler.domain_models.enums import SubjectType, SubjectPriority, RoomType
from scheduler.domain_models.models import (
    Subject, Faculty, Room, Section, TimeSlot, AcademicCalendar,
    CohortGroup, SharedTeachingBlock, SynchronizationCluster, ElectiveGroup
)
from scheduler.variable_generation.manager import VariableGenerationManager
from scheduler.constraints.faculty_constraints import (
    apply_faculty_no_overlap, apply_faculty_availability, apply_faculty_daily_load
)
from scheduler.constraints.room_constraints import apply_room_capacity_and_overlap
from scheduler.constraints.elective_constraints import validate_elective_integrity

def generate_elective_stress_universe() -> Tuple[
    List[Subject], List[Faculty], List[Room], List[Section], AcademicCalendar, List[ElectiveGroup]
]:
    """Generates the controlled ElectiveGroup stress-testing universe."""
    # 3 Days, 4 Periods per Day = 12 slots
    slots = []
    slot_id = 0
    for day in range(3):
        for period in range(4):
            slots.append(TimeSlot(id=slot_id, day=day, period=period, energy_score=0.0))
            slot_id += 1
            
    calendar = AcademicCalendar(
        id="CAL-ELECTIVES",
        name="Elective Stress Calendar",
        days_per_week=3,
        periods_per_day=4,
        time_slots=slots
    )

    # Core Subject:
    # MA101T: Calculus Theory - 3 hours
    math_core = Subject(
        id="MA101T", code="MA101T", name="Calculus Theory",
        type=SubjectType.THEORY, weekly_hours=3, contiguous_required=1,
        faculty_ids=["FAC-SMITH"]
    )

    # Elective Subjects in LANG_GROUP_1:
    # French (FR101), German (GER101), Japanese (JAP101) - 2 hours
    french = Subject(
        id="FR101", code="FR101", name="French Language",
        type=SubjectType.THEORY, weekly_hours=2, contiguous_required=1,
        faculty_ids=["FAC-FR"]
    )
    german = Subject(
        id="GER101", code="GER101", name="German Language",
        type=SubjectType.THEORY, weekly_hours=2, contiguous_required=1,
        faculty_ids=["FAC-GER"]
    )
    japanese = Subject(
        id="JAP101", code="JAP101", name="Japanese Language",
        type=SubjectType.THEORY, weekly_hours=2, contiguous_required=1,
        faculty_ids=["FAC-JAP"]
    )
    subjects = [math_core, french, german, japanese]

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

    # Rooms:
    # ROOM-LEC1, ROOM-LEC2, ROOM-LEC3 (capacity 40)
    room1 = Room(
        id="ROOM-LEC1", name="Lecture Hall 1", type=RoomType.LECTURE_HALL, capacity=40, building="Main"
    )
    room2 = Room(
        id="ROOM-LEC2", name="Lecture Hall 2", type=RoomType.LECTURE_HALL, capacity=40, building="Main"
    )
    room3 = Room(
        id="ROOM-LEC3", name="Lecture Hall 3", type=RoomType.LECTURE_HALL, capacity=40, building="Main"
    )
    rooms = [room1, room2, room3]

    # Sections:
    # SEC-A: 30 students, core subjects = ["MA101T"]
    # Section offers ElectiveGroup LANG_GROUP_1 (which contains French, German, Japanese)
    sec_a = Section(
        id="SEC-A", name="CSE Year 1 Section A", student_count=30,
        core_subject_ids=["MA101T"], elective_subject_ids=["FR101", "GER101", "JAP101"]
    )
    sections = [sec_a]

    # ElectiveGroup
    eg = ElectiveGroup(
        id="LANG_GROUP_1", name="Language Elective Track",
        subject_ids=["FR101", "GER101", "JAP101"], weekly_hours=2, contiguous_required=1
    )
    elective_groups = [eg]

    return subjects, faculties, rooms, sections, calendar, elective_groups

def run_elective_stress_pipeline():
    print("[ELECTIVE TEST] Seeding ElectiveGroup stress testing universe...")
    (
        subjects, faculties, rooms, sections, calendar, elective_groups
    ) = generate_elective_stress_universe()
    
    subjects_dict = {s.id: s for s in subjects}

    model = cp_model.CpModel()
    manager = VariableGenerationManager(
        model=model, calendar=calendar, sections=sections, subjects=subjects,
        faculties=faculties, rooms=rooms, elective_groups=elective_groups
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

    # Apply hard constraints
    # 1. Faculty overlaps
    for fac in faculties:
        fac_intervals = []
        for sec in sections:
            # Scan core subjects
            for sub_id in sec.core_subject_ids:
                if sub_id in elective_subjects:
                    continue
                sub = subjects_dict[sub_id]
                if fac.id in sub.faculty_ids:
                    for block in intervals[sec.id][sub_id]:
                        fac_intervals.append(block["interval"])
            # Scan elective subjects
            for sub_id in getattr(sec, "elective_subject_ids", []):
                if sub_id in intervals[sec.id]:
                    sub = subjects_dict[sub_id]
                    if fac.id in sub.faculty_ids:
                        for block in intervals[sec.id][sub_id]:
                            fac_intervals.append(block["interval"])
                            
        if fac_intervals:
            model.AddNoOverlap(fac_intervals)

    # 2. Faculty daily load limit
    apply_faculty_daily_load(model, occupancy, faculties, sections, calendar.time_slots, calendar.periods_per_day, subjects_dict)

    # 3. Room collisions (with event grouping!)
    apply_room_capacity_and_overlap(model, rooms_vars, intervals, rooms, sections, calendar.time_slots, subjects_dict)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10.0
    status = solver.Solve(model)

    print(f"\n--- Elective Timetable Optimization Solve Complete ---")
    print(f"Solver Status: {solver.StatusName(status)}")

    if status in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
        print("[SUCCESS] Feasible elective-group timetable generated successfully!")

        # Run strict mathematical ElectiveGroup integrity checks
        validate_elective_integrity(solver, registry, elective_groups, sections, len(calendar.time_slots))

        # Print ASCII timelines with unified Elective Block representation
        for sec in sections:
            print(f"\n=========================================================================================")
            print(f" TIMETABLE FOR SECTION: {sec.name} ({sec.id})")
            print(f"=========================================================================================")
            print_section_timetable(solver, sec.id, subjects_dict, occupancy, rooms_vars, calendar, intervals, elective_groups)

    else:
        print("[FAIL] Model is infeasible! Expected feasibility.")
        sys.exit(1)

def print_section_timetable(solver, section_id: str, subjects_dict: Dict[str, Subject], occupancy, rooms_vars, calendar, intervals, elective_groups):
    days_names = ["Monday", "Tuesday", "Wednesday"]
    # Header
    print(f"{'Period':<8} | " + " | ".join(f"{day:<45}" for day in days_names))
    print("-" * 150)
    for period in range(calendar.periods_per_day):
        row_str = f"P{period:<7} | "
        day_entries = []
        for day in range(calendar.days_per_week):
            ts_match = [ts for ts in calendar.time_slots if ts.day == day and ts.period == period]
            if not ts_match:
                day_entries.append(f"{'FREE':<45}")
                continue
            ts_id = ts_match[0].id
            
            active_subject = "FREE"
            elective_active = False

            # Check if elective group is active
            for eg in elective_groups:
                occ_key = (section_id, eg.id, ts_id)
                if occ_key in occupancy:
                    if solver.Value(occupancy[occ_key]) == 1:
                        rooms_desc = []
                        for sub_id in eg.subject_ids:
                            sub_blocks = intervals[section_id][sub_id]
                            for block_idx, block in enumerate(sub_blocks):
                                start_val = solver.Value(block["start"])
                                end_val = solver.Value(block["end"])
                                if start_val <= ts_id < end_val:
                                    for k, v in rooms_vars.items():
                                        if k[0] == section_id and k[1] == sub_id and k[2] == block_idx:
                                            if solver.Value(v) == 1:
                                                rooms_desc.append(f"{sub_id} in {k[3]}")
                                                break
                        active_subject = f"LANGUAGE ELECTIVE BLOCK ({' / '.join(rooms_desc)})"
                        elective_active = True
                        break

            if not elective_active:
                for sub_id, sub in subjects_dict.items():
                    # Skip elective group subjects
                    if sub_id in [g.id for g in elective_groups] or any(sub_id in g.subject_ids for g in elective_groups):
                        continue
                    occ_key = (section_id, sub_id, ts_id)
                    if occ_key in occupancy:
                        if solver.Value(occupancy[occ_key]) == 1:
                            active_room = ""
                            blocks = intervals[section_id][sub_id]
                            for block_idx, block in enumerate(blocks):
                                start_val = solver.Value(block["start"])
                                end_val = solver.Value(block["end"])
                                if start_val <= ts_id < end_val:
                                    for k, v in rooms_vars.items():
                                        if k[0] == section_id and k[1] == sub_id and k[2] == block_idx:
                                            if solver.Value(v) == 1:
                                                active_room = k[3]
                                                break
                            active_subject = f"{sub_id} ({active_room})"
                            break

            day_entries.append(f"{active_subject:<45}")
        row_str += " | ".join(day_entries)
        print(row_str)

def main():
    print("====================================================================")
    print(" STARTING PHASE 9 ELECTIVE GROUP PLACEHOLDER SCHEDULING stress test")
    print("====================================================================")
    run_elective_stress_pipeline()

if __name__ == "__main__":
    main()
