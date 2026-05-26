from ortools.sat.python import cp_model
from scheduler.variable_generation.manager import VariableGenerationManager
from scheduler.constraints.faculty_constraints import apply_faculty_availability
from scheduler.constraints.room_constraints import apply_room_capacity_and_overlap
from scheduler.constraints.symmetry_breaking import apply_symmetry_breaking
from benchmarks.institutional_profiles import generate_mid_profile

def test_cohort_and_joint_synchronization():
    """
    Asserts that synchronized joint courses (J-codes) and shared cohort blocks
    remain 100% time-synchronized. Under a valid solved schedule:
    - Section A and Section B must start the synchronized block J-MATH at the same timeslot ID.
    - Section A and Section B must start J-PHYSICS at the same timeslot ID.
    """
    subjects, faculties, rooms, sections, calendar, cohorts, shared_blocks, sync_clusters, elective_groups = generate_mid_profile()
    subjects_dict = {s.id: s for s in subjects}

    model = cp_model.CpModel()
    
    manager = VariableGenerationManager(
        model=model,
        calendar=calendar,
        sections=sections,
        subjects=subjects,
        faculties=faculties,
        rooms=rooms
    )
    registry = manager.generate_all_variables()

    intervals = registry["intervals"]
    occupancy = registry["occupancy"]
    rooms_vars = registry["rooms"]

    # Apply core constraints
    apply_faculty_availability(model, occupancy, faculties, sections, calendar.time_slots, subjects_dict)
    apply_room_capacity_and_overlap(model, rooms_vars, intervals, rooms, sections, calendar.time_slots, subjects_dict)
    apply_symmetry_breaking(model, occupancy, sections, calendar.time_slots, intervals)

    # Force presence = 1
    for sec in sections:
        for sub_id in sec.core_subject_ids:
            if sub_id in intervals[sec.id]:
                for block in intervals[sec.id][sub_id]:
                    model.Add(block["presence"] == 1)

    # Solve
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 5.0
    status = solver.Solve(model)

    assert status in [cp_model.OPTIMAL, cp_model.FEASIBLE], "Solver failed to find a valid Mid-Scale schedule."

    # Assert J-MATH Time Synchronization
    math_a_start = solver.Value(intervals["SEC-A"]["SUB-JMATH"][0]["start"])
    math_b_start = solver.Value(intervals["SEC-B"]["SUB-JMATH"][0]["start"])
    assert math_a_start == math_b_start, f"J-MATH synchronization broke! Sec A: {math_a_start} vs Sec B: {math_b_start}"

    # Assert J-PHYSICS Time Synchronization
    phys_a_start = solver.Value(intervals["SEC-A"]["SUB-JPHYS"][0]["start"])
    phys_b_start = solver.Value(intervals["SEC-B"]["SUB-JPHYS"][0]["start"])
    assert phys_a_start == phys_b_start, f"J-PHYSICS synchronization broke! Sec A: {phys_a_start} vs Sec B: {phys_b_start}"
