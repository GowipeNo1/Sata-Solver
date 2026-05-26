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
from scheduler.rendering.timetable_renderer import TimetableRenderer

# Validators
from scheduler.validation.cohort_validator import CohortValidator
from scheduler.validation.elective_validator import ElectiveValidator
from scheduler.validation.synchronization_validator import SynchronizationValidator
from scheduler.validation.rendering_validator import RenderingValidator
from scheduler.validation.occupancy_validator import OccupancyValidator

def generate_stress_universe() -> Tuple[
    List[Subject], List[Faculty], List[Room], List[Section], AcademicCalendar, List[CohortGroup], List[SharedTeachingBlock], List[ElectiveGroup]
]:
    """Generates the integrated Cohort + Elective stress-testing universe."""
    # 3 Days, 4 Periods per Day = 12 slots
    slots = []
    slot_id = 0
    for day in range(3):
        for period in range(4):
            slots.append(TimeSlot(id=slot_id, day=day, period=period, energy_score=0.0))
            slot_id += 1
            
    calendar = AcademicCalendar(
        id="CAL-INTEGRATED",
        name="Integrated Validation Calendar",
        days_per_week=3,
        periods_per_day=4,
        time_slots=slots
    )

    # 1. Standard/Shared Cohort Course
    # 26CSE1001J: Programming for Problem Solving (Joint/Theory) - 2 hours, contiguous=1
    shared_sub = Subject(
        id="26CSE1001J", code="26CSE1001J", name="Prog Problem Solving",
        type=SubjectType.THEORY, weekly_hours=2, contiguous_required=1,
        faculty_ids=["FAC-SMITH"]
    )

    # 2. Elective Group Courses: French, German, Japanese - 2 hours, contiguous=1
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

    # Rooms:
    # ROOM-COHORT (cap 80)
    # ROOM-FR (cap 40), ROOM-GER (cap 40), ROOM-JAP (cap 40)
    cohort_room = Room(
        id="ROOM-COHORT", name="Cohort Hall", type=RoomType.LECTURE_HALL, capacity=80, building="Main"
    )
    room_fr = Room(
        id="ROOM-FR", name="Room French", type=RoomType.LECTURE_HALL, capacity=40, building="Main"
    )
    room_ger = Room(
        id="ROOM-GER", name="Room German", type=RoomType.LECTURE_HALL, capacity=40, building="Main"
    )
    room_jap = Room(
        id="ROOM-JAP", name="Room Japanese", type=RoomType.LECTURE_HALL, capacity=40, building="Main"
    )
    rooms = [cohort_room, room_fr, room_ger, room_jap]

    # Constituent Sections:
    # BDA (student count 30), CC (student count 30)
    # Both sections have 26CSE1001J in core_subject_ids
    sec_bda = Section(
        id="B.Tech-BDA", name="B.Tech-BDA", student_count=30,
        core_subject_ids=["26CSE1001J"], elective_subject_ids=["FR101", "GER101", "JAP101"]
    )
    sec_cc = Section(
        id="Cloud Computing", name="Cloud Computing", student_count=30,
        core_subject_ids=["26CSE1001J"], elective_subject_ids=[]
    )
    sections = [sec_bda, sec_cc]

    # Cohort Group
    cg = CohortGroup(
        id="CG-B.Tech_BDACloud_Computing", name="Cohort of B.Tech-BDA + Cloud Computing",
        section_ids=["B.Tech-BDA", "Cloud Computing"]
    )
    cohort_groups = [cg]

    # Shared Teaching Block
    sb = SharedTeachingBlock(
        id="SB-CG-B.Tech_BDACloud_Computing-26CSE1001J",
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

    return subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, elective_groups

def run_stress_test_validation():
    print("[RUN] Seeding Integrated stress testing universe...")
    (
        subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, elective_groups
    ) = generate_stress_universe()
    
    subjects_dict = {s.id: s for s in subjects}
    sections_dict = {sec.id: sec for sec in sections}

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

    # Apply hard constraints
    # 1. Faculty overlaps (core & elective blocks)
    for fac in faculties:
        fac_intervals = []
        # Add standard subject intervals (excluding shared cohort subjects & elective group subjects)
        for sec in sections:
            for sub_id in sec.core_subject_ids:
                # Skip shared subjects
                if any(sb.subject_id == sub_id for sb in shared_blocks):
                    continue
                # Skip elective subjects
                if sub_id in elective_subjects:
                    continue
                sub = subjects_dict[sub_id]
                if fac.id in sub.faculty_ids:
                    for block in intervals[sec.id][sub_id]:
                        fac_intervals.append(block["interval"])
            # Elective subjects
            for sub_id in getattr(sec, "elective_subject_ids", []):
                if sub_id in intervals[sec.id]:
                    sub = subjects_dict[sub_id]
                    if fac.id in sub.faculty_ids:
                        for block in intervals[sec.id][sub_id]:
                            fac_intervals.append(block["interval"])
                            
        # Add shared block intervals exactly once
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

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10.0
    status = solver.Solve(model)

    print(f"\n--- CP-SAT Timetable Solve Complete ---")
    print(f"Solver Status: {solver.StatusName(status)}")

    if status in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
        print("[SUCCESS] Feasible timetable generated successfully!")

        # ------------------------------------------------------------
        # RENDERING TEST
        # ------------------------------------------------------------
        renderer = TimetableRenderer(calendar, subjects, cohort_groups, elective_groups, shared_blocks)
        
        # Render and print Section Timetables
        bda_ascii = renderer.export_text_timetable(solver, sections_dict["B.Tech-BDA"], occupancy, rooms_vars, intervals)
        cc_ascii = renderer.export_text_timetable(solver, sections_dict["Cloud Computing"], occupancy, rooms_vars, intervals)
        
        print("\n" + bda_ascii)
        print("\n" + cc_ascii)

        # Assert rendering output tags are correct!
        assert "Prog Problem Solving [Shared with Cloud Computing] in ROOM-COHORT" in bda_ascii or "Prog Problem Solving [Shared with Cloud Computing]" in bda_ascii, \
            "Cohort shared tag did not render correctly in BDA timetable!"
        assert "LANGUAGE ELECTIVE BLOCK" in bda_ascii, \
            "Elective group tag did not render correctly in BDA timetable!"
        assert "Prog Problem Solving [Shared with B.Tech-BDA] in ROOM-COHORT" in cc_ascii or "Prog Problem Solving [Shared with B.Tech-BDA]" in cc_ascii, \
            "Cohort shared tag did not render correctly in CC timetable!"
        
        print("[ASSERT] Rendering tags successfully validated.")

        # ------------------------------------------------------------
        # VALIDATORS INTEGRITY SCANS
        # ------------------------------------------------------------
        # 1. CohortValidator
        cohort_val = CohortValidator(cohort_groups, shared_blocks)
        cohort_val.validate_cohort_integrity(
            solver, sections_dict, intervals, rooms_vars, occupancy, len(calendar.time_slots)
        )

        # 2. ElectiveValidator
        elective_val = ElectiveValidator(elective_groups)
        elective_val.validate_elective_integrity(
            solver, sections, intervals, rooms_vars, occupancy, len(calendar.time_slots)
        )

        # 3. SynchronizationValidator
        sync_val = SynchronizationValidator()
        sync_val.validate_synchronization_integrity(
            solver, subjects, intervals, rooms_vars, occupancy, len(calendar.time_slots)
        )

        # 4. RenderingValidator
        render_val = RenderingValidator()
        bda_grid = renderer.render_section_grid(solver, "B.Tech-BDA", occupancy, rooms_vars, intervals)
        render_val.validate_rendering_layout(
            bda_grid, sections_dict["B.Tech-BDA"], occupancy, solver, len(calendar.time_slots),
            calendar.periods_per_day, calendar.days_per_week
        )

        # 5. OccupancyValidator
        occ_val = OccupancyValidator()
        occ_val.validate_occupancy_channelling(
            solver, sections, cohort_groups, elective_groups, occupancy, len(calendar.time_slots)
        )

        print("\n====================================================================")
        print(" [SUCCESS] 100% RENDERING AND VALIDATION INTEGRITY SCANS PASSED!")
        print("====================================================================")

    else:
        print("[FAIL] Model is infeasible! Expected feasibility.")
        sys.exit(1)

def main():
    print("====================================================================")
    print(" STARTING INTEGRATED RENDERING & VALIDATION STRESS TEST HARNESS")
    print("====================================================================")
    run_stress_test_validation()

if __name__ == "__main__":
    main()
