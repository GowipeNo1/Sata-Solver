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
from scheduler.constraints.faculty_constraints import apply_faculty_daily_load
from scheduler.constraints.room_constraints import apply_room_capacity_and_overlap
from scheduler.constraints.cohort_constraints import apply_synchronization_clusters
from scheduler.constraints.synchronization_constraints import apply_room_synchronization
from scheduler.rendering.timetable_renderer import TimetableRenderer

# Validators
from scheduler.validation.cohort_validator import CohortValidator
from scheduler.validation.elective_validator import ElectiveValidator
from scheduler.validation.synchronization_validator import SynchronizationValidator
from scheduler.validation.rendering_validator import RenderingValidator
from scheduler.validation.occupancy_validator import OccupancyValidator

def generate_micro_universe() -> Tuple[
    List[Subject], List[Faculty], List[Room], List[Section], AcademicCalendar,
    List[CohortGroup], List[SharedTeachingBlock], List[SynchronizationCluster], List[ElectiveGroup]
]:
    """
    Generates a microscopic synthetic test universe containing:
    - 2 Sections
    - 1 CohortGroup
    - 1 ElectiveGroup
    - 3 Faculty
    - 2 Rooms
    - 5 Subjects
    """
    # 2 Days, 4 Periods per Day = 8 total timeslots
    slots = []
    slot_id = 0
    for day in range(2):
        for period in range(4):
            slots.append(TimeSlot(id=slot_id, day=day, period=period, energy_score=0.0))
            slot_id += 1
            
    calendar = AcademicCalendar(
        id="CAL-MICRO",
        name="Microscopic Validation Calendar",
        days_per_week=2,
        periods_per_day=4,
        time_slots=slots
    )

    # 5 Subjects:
    # 1. SUB-SHARED (shared cohort theory) - 2 hours
    shared_sub = Subject(
        id="SUB-SHARED", code="SUB-SHARED", name="Shared Cohort Class",
        type=SubjectType.THEORY, weekly_hours=2, contiguous_required=1,
        faculty_ids=["FAC-A"]
    )
    # 2. SUB-JOINT (J-code synchronized theory) - 2 hours
    joint_sub = Subject(
        id="SUB-JOINT", code="SUB-JOINT", name="Joint Class",
        type=SubjectType.JOINT, weekly_hours=2, contiguous_required=1,
        sync_group="J-SYNC-GROUP",
        faculty_ids=["FAC-A"]
    )
    # 3. SUB-LAB (contiguous lab) - 2 hours
    lab_sub = Subject(
        id="SUB-LAB", code="SUB-LAB", name="Practical Lab",
        type=SubjectType.LAB, weekly_hours=2, contiguous_required=2,  # Must be contiguous
        requires_lab=True,
        faculty_ids=["FAC-B"]
    )
    # 4. FR101 (Language Elective 1) - 2 hours
    french = Subject(
        id="FR101", code="FR101", name="French Language",
        type=SubjectType.THEORY, weekly_hours=2, contiguous_required=1,
        faculty_ids=["FAC-C"]
    )
    # 5. GER101 (Language Elective 2) - 2 hours
    german = Subject(
        id="GER101", code="GER101", name="German Language",
        type=SubjectType.THEORY, weekly_hours=2, contiguous_required=1,
        faculty_ids=["FAC-B"]
    )
    subjects = [shared_sub, joint_sub, lab_sub, french, german]

    # 3 Faculty:
    # FAC-A teaches shared and joint classes
    fac_a = Faculty(
        id="FAC-A", name="Dr. Alpha", department="CS", max_daily_load=4, max_weekly_load=8
    )
    # FAC-B teaches labs
    fac_b = Faculty(
        id="FAC-B", name="Dr. Beta", department="CS", max_daily_load=4, max_weekly_load=8
    )
    # FAC-C teaches language electives
    fac_c = Faculty(
        id="FAC-C", name="Dr. Gamma", department="Languages", max_daily_load=4, max_weekly_load=8
    )
    faculties = [fac_a, fac_b, fac_c]

    # 2 Rooms:
    # ROOM-1 is a large laboratory/classroom (capacity 60)
    # ROOM-2 is a medium lecture room (capacity 40)
    room1 = Room(
        id="ROOM-1", name="Multipurpose Lab", type=RoomType.LABORATORY, capacity=60, building="Block A"
    )
    room2 = Room(
        id="ROOM-2", name="Lecture Room 2", type=RoomType.LECTURE_HALL, capacity=40, building="Block B"
    )
    rooms = [room1, room2]

    # 2 Sections:
    # SEC-1: Mapped to shared, joint, and lab, plus language electives
    sec1 = Section(
        id="SEC-1", name="Section 1", student_count=30,
        core_subject_ids=["SUB-SHARED", "SUB-JOINT", "SUB-LAB"],
        elective_subject_ids=["FR101", "GER101"]
    )
    # SEC-2: Mapped to shared, joint
    sec2 = Section(
        id="SEC-2", name="Section 2", student_count=30,
        core_subject_ids=["SUB-SHARED", "SUB-JOINT"]
    )
    sections = [sec1, sec2]

    # 1 CohortGroup: CG-MICRO
    cg = CohortGroup(
        id="CG-MICRO", name="Cohort Section 1 & 2",
        section_ids=["SEC-1", "SEC-2"]
    )
    cohort_groups = [cg]

    # SharedTeachingBlock: SB-MICRO
    sb = SharedTeachingBlock(
        id="SB-MICRO", cohort_group_id=cg.id, subject_id="SUB-SHARED",
        faculty_ids=["FAC-A"], weekly_hours=2, contiguous_required=1,
        allowed_room_ids={"ROOM-1"}  # Forces shared block into the large room
    )
    shared_blocks = [sb]

    # SynchronizationCluster: For J-code sync joint subject
    sync_cluster = SynchronizationCluster(
        id="SC-JOINT", name="Parallel Joint Synchronizer",
        block_ids=["SUB-JOINT"], sync_type="TIME"
    )
    sync_clusters = [sync_cluster]

    # 1 ElectiveGroup: EG-MICRO
    eg = ElectiveGroup(
        id="EG-MICRO", name="Language Elective Block",
        subject_ids=["FR101", "GER101"], weekly_hours=2, contiguous_required=1
    )
    elective_groups = [eg]

    return subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, sync_clusters, elective_groups

def run_micro_universe_validation():
    print("[RUN] Loading Microscopic Synthetic Validation Universe...")
    (
        subjects, faculties, rooms, sections, calendar,
        cohort_groups, shared_blocks, sync_clusters, elective_groups
    ) = generate_micro_universe()
    
    subjects_dict = {s.id: s for s in subjects}
    sections_dict = {sec.id: sec for sec in sections}

    model = cp_model.CpModel()
    manager = VariableGenerationManager(
        model=model, calendar=calendar, sections=sections, subjects=subjects,
        faculties=faculties, rooms=rooms, cohort_groups=cohort_groups,
        shared_blocks=shared_blocks, sync_clusters=sync_clusters, elective_groups=elective_groups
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
    # 1. Faculty overlaps (excluding duplicate J-sync intervals)
    for fac in faculties:
        fac_intervals = []
        seen_subject_blocks = set()
        for sec in sections:
            for sub_id in sec.core_subject_ids:
                if any(sb.subject_id == sub_id for sb in shared_blocks):
                    continue
                if sub_id in elective_subjects:
                    continue
                sub = subjects_dict[sub_id]
                if fac.id in sub.faculty_ids:
                    sync_tag = sub.sync_group
                    for block_idx, block in enumerate(intervals[sec.id][sub_id]):
                        block_key = (sub_id, block_idx) if not sync_tag else (f"SYNC_{sync_tag}", block_idx)
                        if block_key not in seen_subject_blocks:
                            seen_subject_blocks.add(block_key)
                            fac_intervals.append(block["interval"])
            # Electives
            for sub_id in getattr(sec, "elective_subject_ids", []):
                if sub_id in intervals[sec.id]:
                    sub = subjects_dict[sub_id]
                    if fac.id in sub.faculty_ids:
                        for block in intervals[sec.id][sub_id]:
                            fac_intervals.append(block["interval"])
                            
        # Shared blocks (once only)
        for sb in shared_blocks:
            if fac.id in sb.faculty_ids:
                for block in registry["shared_intervals"][sb.id]:
                    fac_intervals.append(block["interval"])
                            
        if fac_intervals:
            model.AddNoOverlap(fac_intervals)

    # 2. Faculty daily load limit
    apply_faculty_daily_load(model, occupancy, faculties, sections, calendar.time_slots, calendar.periods_per_day, subjects_dict)

    # 3. Room capacity and overlaps
    apply_room_capacity_and_overlap(model, rooms_vars, intervals, rooms, sections, calendar.time_slots, subjects_dict)

    # 4. Synchronization clusters
    apply_synchronization_clusters(model, sync_clusters, registry, sections)

    # 5. Room synchronization (joint classes sit in the exact same room!)
    apply_room_synchronization(model, rooms_vars, sections, subjects_dict, intervals, rooms)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 5.0
    status = solver.Solve(model)

    print(f"\n--- CP-SAT Microscopic Solver Complete ---")
    print(f"Solver Status: {solver.StatusName(status)}")

    if status in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
        print("[SUCCESS] Microscopic Timetable generated successfully!")

        # Timetable renderer
        renderer = TimetableRenderer(calendar, subjects, cohort_groups, elective_groups, shared_blocks)
        sec1_ascii = renderer.export_text_timetable(solver, sections_dict["SEC-1"], occupancy, rooms_vars, intervals)
        sec2_ascii = renderer.export_text_timetable(solver, sections_dict["SEC-2"], occupancy, rooms_vars, intervals)
        
        print("\n" + sec1_ascii)
        print("\n" + sec2_ascii)

        # Validators
        print("[AUDIT] Running Microscopic Integrity Validators...")
        
        # 1. Cohort Group Validator
        cohort_val = CohortValidator(cohort_groups, shared_blocks)
        cohort_val.validate_cohort_integrity(
            solver, sections_dict, intervals, rooms_vars, occupancy, len(calendar.time_slots)
        )

        # 2. Elective Group Validator
        elective_val = ElectiveValidator(elective_groups)
        elective_val.validate_elective_integrity(
            solver, sections, intervals, rooms_vars, occupancy, len(calendar.time_slots)
        )

        # 3. Synchronization (J-code) Validator
        sync_val = SynchronizationValidator()
        sync_val.validate_synchronization_integrity(
            solver, subjects, intervals, rooms_vars, occupancy, len(calendar.time_slots)
        )

        # 4. Rendering Grid Validator
        render_val = RenderingValidator()
        sec1_grid = renderer.render_section_grid(solver, "SEC-1", occupancy, rooms_vars, intervals)
        render_val.validate_rendering_layout(
            sec1_grid, sections_dict["SEC-1"], occupancy, solver, len(calendar.time_slots),
            calendar.periods_per_day, calendar.days_per_week
        )

        # 5. Occupancy Channelling Validator
        occ_val = OccupancyValidator()
        occ_val.validate_occupancy_channelling(
            solver, sections, cohort_groups, elective_groups, occupancy, len(calendar.time_slots)
        )

        print("\n====================================================================")
        print(" [SUCCESS] 100% MICROSCOPIC ONTOLOGY & SCHEDULING INTEGRITY PASSED!")
        print("====================================================================")

    else:
        print("[FAIL] Microscopic Universe model is infeasible! Expected feasibility.")
        sys.exit(1)

def main():
    run_micro_universe_validation()

if __name__ == "__main__":
    main()
