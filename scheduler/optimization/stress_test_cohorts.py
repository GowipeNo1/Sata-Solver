import sys
import os
from typing import List, Tuple, Dict, Any
from ortools.sat.python import cp_model

# Ensure parent directory is in python path to import scheduler
sys.path.insert(0, os.path.abspath("f:/Desktop/Sata Solver"))

from scheduler.domain_models.enums import SubjectType, SubjectPriority, RoomType
from scheduler.domain_models.models import (
    Subject, Faculty, Room, Section, TimeSlot, AcademicCalendar,
    CohortGroup, SharedTeachingBlock, SynchronizationCluster
)
from scheduler.variable_generation.manager import VariableGenerationManager
from scheduler.constraints.faculty_constraints import (
    apply_faculty_no_overlap, apply_faculty_availability, apply_faculty_daily_load
)
from scheduler.constraints.room_constraints import apply_room_capacity_and_overlap
from scheduler.constraints.cohort_constraints import (
    apply_synchronization_clusters, validate_cohort_integrity
)

def generate_cohort_stress_universe() -> Tuple[
    List[Subject], List[Faculty], List[Room], List[Section], AcademicCalendar,
    List[CohortGroup], List[SharedTeachingBlock], List[SynchronizationCluster]
]:
    """Generates the controlled Cohort-Based Scheduling stress-testing universe."""
    # 3 Days, 4 Periods per Day = 12 slots
    slots = []
    slot_id = 0
    for day in range(3):
        for period in range(4):
            slots.append(TimeSlot(id=slot_id, day=day, period=period, energy_score=0.0))
            slot_id += 1
            
    calendar = AcademicCalendar(
        id="CAL-COHORT",
        name="Cohort Stress Calendar",
        days_per_week=3,
        periods_per_day=4,
        time_slots=slots
    )

    # Subjects:
    # CS1001J: Programming for Problem Solving (Shared) - 3 hours
    # BDA101: Big Data Analytics (Elective for BDA section) - 2 hours
    # CC101: Cloud Computing (Elective for CC section) - 2 hours
    cs_shared = Subject(
        id="CS1001J", code="CS1001J", name="Prog Problem Solving",
        type=SubjectType.THEORY, weekly_hours=3, contiguous_required=1,
        faculty_ids=["FAC-DR-X"]
    )
    bda_elective = Subject(
        id="BDA101", code="BDA101", name="Big Data Analytics",
        type=SubjectType.THEORY, weekly_hours=2, contiguous_required=1,
        faculty_ids=["FAC-DR-Y"]
    )
    cc_elective = Subject(
        id="CC101", code="CC101", name="Cloud Computing",
        type=SubjectType.THEORY, weekly_hours=2, contiguous_required=1,
        faculty_ids=["FAC-DR-Z"]
    )
    subjects = [cs_shared, bda_elective, cc_elective]

    # Faculty members
    dr_x = Faculty(
        id="FAC-DR-X", name="Dr. X", department="CS", max_daily_load=3, max_weekly_load=6
    )
    dr_y = Faculty(
        id="FAC-DR-Y", name="Dr. Y", department="CS", max_daily_load=3, max_weekly_load=6
    )
    dr_z = Faculty(
        id="FAC-DR-Z", name="Dr. Z", department="CS", max_daily_load=3, max_weekly_load=6
    )
    faculties = [dr_x, dr_y, dr_z]

    # Rooms:
    # ROOM-LEC: Large Room (capacity 80)
    # ROOM-SMALL: Small Room (capacity 35)
    room_lec = Room(
        id="ROOM-LEC", name="Large Lecture Hall", type=RoomType.LECTURE_HALL, capacity=80, building="Main"
    )
    room_small = Room(
        id="ROOM-SMALL", name="Small Seminar Room", type=RoomType.LECTURE_HALL, capacity=35, building="Main"
    )
    rooms = [room_lec, room_small]

    # Sections:
    # SEC-BDA: 30 students, core subjects = ["CS1001J", "BDA101"]
    # SEC-CC: 30 students, core subjects = ["CS1001J", "CC101"]
    sec_bda = Section(
        id="SEC-BDA", name="B.Tech BDA", student_count=30, core_subject_ids=["CS1001J", "BDA101"]
    )
    sec_cc = Section(
        id="SEC-CC", name="B.Tech CC", student_count=30, core_subject_ids=["CS1001J", "CC101"]
    )
    sections = [sec_bda, sec_cc]

    # CohortGroup
    cohort = CohortGroup(
        id="CG-BTECH", name="B.Tech BDA + CC Cohort", section_ids=["SEC-BDA", "SEC-CC"]
    )
    cohort_groups = [cohort]

    # SharedTeachingBlock
    shared_block = SharedTeachingBlock(
        id="SB-CS1001J", cohort_group_id="CG-BTECH", subject_id="CS1001J",
        faculty_ids=["FAC-DR-X"], weekly_hours=3, contiguous_required=1
    )
    shared_blocks = [shared_block]

    # SynchronizationCluster
    # Sync parallel electives BDA101 and CC101 in time!
    sync_cluster = SynchronizationCluster(
        id="SC-ELECTIVES", name="Parallel Elective Cluster",
        block_ids=["BDA101", "CC101"], sync_type="TIME"
    )
    sync_clusters = [sync_cluster]

    return subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, sync_clusters

def is_subject_shared(sub_id: str, shared_blocks: List[SharedTeachingBlock]) -> bool:
    return any(sb.subject_id == sub_id for sb in shared_blocks)

def run_cohort_stress_pipeline():
    print("[COHORT TEST] Seeding Cohort stress testing universe...")
    (
        subjects, faculties, rooms, sections, calendar,
        cohort_groups, shared_blocks, sync_clusters
    ) = generate_cohort_stress_universe()
    
    subjects_dict = {s.id: s for s in subjects}

    model = cp_model.CpModel()
    manager = VariableGenerationManager(
        model=model, calendar=calendar, sections=sections, subjects=subjects,
        faculties=faculties, rooms=rooms, cohort_groups=cohort_groups,
        shared_blocks=shared_blocks, sync_clusters=sync_clusters
    )
    registry = manager.generate_all_variables()

    intervals = registry["intervals"]
    occupancy = registry["occupancy"]
    rooms_vars = registry["rooms"]

    # Apply hard constraints
    # 1. Faculty overlaps
    for fac in faculties:
        fac_intervals = []
        # Add standard subject intervals
        for sec in sections:
            for sub_id in sec.core_subject_ids:
                if is_subject_shared(sub_id, shared_blocks):
                    continue
                sub = subjects_dict[sub_id]
                if fac.id in sub.faculty_ids:
                    for block in intervals[sec.id][sub_id]:
                        fac_intervals.append(block["interval"])
        # Add shared block intervals
        for sb in shared_blocks:
            if fac.id in sb.faculty_ids:
                for block in registry["shared_intervals"][sb.id]:
                    fac_intervals.append(block["interval"])
                    
        if fac_intervals:
            model.AddNoOverlap(fac_intervals)

    # 2. Faculty daily load limit
    apply_faculty_daily_load(model, occupancy, faculties, sections, calendar.time_slots, calendar.periods_per_day, subjects_dict)

    # 3. Room collisions (with event grouping!)
    apply_room_capacity_and_overlap(model, rooms_vars, intervals, rooms, sections, calendar.time_slots, subjects_dict)

    # 4. Synchronization clusters
    apply_synchronization_clusters(model, sync_clusters, registry, sections)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10.0
    status = solver.Solve(model)

    print(f"\n--- Cohort Timetable Optimization Solve Complete ---")
    print(f"Solver Status: {solver.StatusName(status)}")

    if status in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
        print("[SUCCESS] Feasible cohort-based timetable generated successfully!")

        # Run mathematical variable sharing integrity checks
        validate_cohort_integrity(registry, cohort_groups, shared_blocks, sections)

        # Print ASCII timelines
        for sec in sections:
            print(f"\n========================================================")
            print(f" TIMETABLE FOR SECTION: {sec.name} ({sec.id})")
            print(f"========================================================")
            print_section_timetable(solver, sec.id, subjects_dict, occupancy, rooms_vars, calendar, intervals)
            
        # Assert mathematical locks
        # 1. Check if CS1001J is scheduled at the exact same slots in both BDA and CC
        shared_slots_bda = get_scheduled_slots(solver, "SEC-BDA", "CS1001J", occupancy, calendar)
        shared_slots_cc = get_scheduled_slots(solver, "SEC-CC", "CS1001J", occupancy, calendar)
        assert shared_slots_bda == shared_slots_cc, "Cohort sharing broke: timeslots do not match!"
        print(f"[ASSERT] CS1001J perfectly shared at timeslot IDs: {shared_slots_bda}")

        # 2. Check if CS1001J is scheduled in ROOM-LEC (because capacity of small room 35 < 60)
        cs_rooms = get_assigned_rooms(solver, "SEC-BDA", "CS1001J", rooms_vars, intervals)
        for r_id in cs_rooms:
            assert r_id == "ROOM-LEC", f"Cohort block scheduled in small room {r_id} exceeding capacity!"
        print(f"[ASSERT] Room Capacity Check verified: CS1001J correctly forced into ROOM-LEC: {cs_rooms}")

        # 3. Check synchronization of electives (BDA101 vs CC101)
        bda_slots = get_scheduled_slots(solver, "SEC-BDA", "BDA101", occupancy, calendar)
        cc_slots = get_scheduled_slots(solver, "SEC-CC", "CC101", occupancy, calendar)
        assert bda_slots == cc_slots, "Synchronization Cluster broke: Elective timeslots do not match!"
        print(f"[ASSERT] Synchronization Cluster verified: BDA101 and CC101 perfectly locked at timeslots: {bda_slots}")

    else:
        print("[FAIL] Model is infeasible! Expected feasibility.")
        sys.exit(1)

def get_scheduled_slots(solver, sec_id: str, sub_id: str, occupancy, calendar) -> List[int]:
    slots = []
    for ts in calendar.time_slots:
        occ_key = (sec_id, sub_id, ts.id)
        if occ_key in occupancy:
            if solver.Value(occupancy[occ_key]) == 1:
                slots.append(ts.id)
    return sorted(slots)

def get_assigned_rooms(solver, sec_id: str, sub_id: str, rooms_vars, intervals) -> List[str]:
    rooms_assigned = []
    blocks = intervals[sec_id][sub_id]
    for block_idx in range(len(blocks)):
        for k, v in rooms_vars.items():
            if k[0] == sec_id and k[1] == sub_id and k[2] == block_idx:
                if solver.Value(v) == 1:
                    rooms_assigned.append(k[3])
    return rooms_assigned

def print_section_timetable(solver, section_id: str, subjects_dict: Dict[str, Subject], occupancy, rooms_vars, calendar, intervals):
    days_names = ["Monday", "Tuesday", "Wednesday"]
    # Header
    print(f"{'Period':<8} | " + " | ".join(f"{day:<25}" for day in days_names))
    print("-" * 90)
    for period in range(calendar.periods_per_day):
        row_str = f"P{period:<7} | "
        day_entries = []
        for day in range(calendar.days_per_week):
            ts_match = [ts for ts in calendar.time_slots if ts.day == day and ts.period == period]
            if not ts_match:
                day_entries.append(f"{'FREE':<25}")
                continue
            ts_id = ts_match[0].id
            
            active_subject = "FREE"
            active_room = ""
            for sub_id, sub in subjects_dict.items():
                occ_key = (section_id, sub_id, ts_id)
                if occ_key in occupancy:
                    if solver.Value(occupancy[occ_key]) == 1:
                        # Find room assigned to this block at timeslot
                        blocks = intervals[section_id][sub_id]
                        for block_idx, block in enumerate(blocks):
                            # Verify if this block covers ts_id
                            start_val = solver.Value(block["start"])
                            end_val = solver.Value(block["end"])
                            if start_val <= ts_id < end_val:
                                # Find room assignment
                                for k, v in rooms_vars.items():
                                    if k[0] == section_id and k[1] == sub_id and k[2] == block_idx:
                                        if solver.Value(v) == 1:
                                            active_room = k[3]
                                            break
                        active_subject = f"{sub_id} ({active_room})"
                        break
            # Highlight shared courses
            if "CS1001J" in active_subject:
                # Add SHARED tag visually
                active_subject = f"[SHARED] {active_subject}"
            day_entries.append(f"{active_subject:<25}")
        row_str += " | ".join(day_entries)
        print(row_str)

def main():
    print("====================================================================")
    print(" STARTING PHASE 8 COHORT & SHARED BLOCK SCHEDULING stress test harness")
    print("====================================================================")
    run_cohort_stress_pipeline()

if __name__ == "__main__":
    main()
