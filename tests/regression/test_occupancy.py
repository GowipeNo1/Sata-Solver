from ortools.sat.python import cp_model
from scheduler.variable_generation.manager import VariableGenerationManager
from scheduler.constraints.faculty_constraints import apply_faculty_availability
from scheduler.constraints.room_constraints import apply_room_capacity_and_overlap
from scheduler.constraints.symmetry_breaking import apply_symmetry_breaking
from benchmarks.institutional_profiles import generate_mid_profile

def test_room_occupancy_integrity():
    """
    Asserts room assignment correctness:
    - Seeding mid-scale profiling dataset.
    - Zero room capacity violations: section.student_count <= room.capacity.
    - Zero room collision overlaps: a room can host at most one active class per timeslot.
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

    # 1. Assert Room Capacity Limits (Seating Capacity)
    rooms_dict = {room.id: room for room in rooms}
    for k, v in rooms_vars.items():
        if solver.Value(v) == 1:
            sec_id = k[0]
            room_id = k[3]
            section = next(sec for sec in sections if sec.id == sec_id)
            room = rooms_dict[room_id]
            assert section.student_count <= room.capacity, \
                f"Capacity violation: Section '{sec_id}' ({section.student_count} students) assigned to Room '{room_id}' (Capacity {room.capacity})."

    # 2. Assert Zero Room Collision Overlaps
    for r in rooms:
        for t in range(len(calendar.time_slots)):
            active_events = set()
            for sec in sections:
                for sub_id in sec.core_subject_ids:
                    if sub_id in intervals[sec.id]:
                        blocks = intervals[sec.id][sub_id]
                        for block_idx, block in enumerate(blocks):
                            # Check if scheduled at slot t
                            start_val = solver.Value(block["start"])
                            duration = block["duration"]
                            if start_val <= t < start_val + duration:
                                # Check if room r is assigned
                                key = (sec.id, sub_id, block_idx, r.id)
                                if key in rooms_vars and solver.Value(rooms_vars[key]) == 1:
                                    subject = subjects_dict[sub_id]
                                    if subject.sync_group:
                                        event_id = f"JOINT_{subject.sync_group}_b{block_idx}"
                                    else:
                                        event_id = f"STANDARD_{sec.id}_{sub_id}_b{block_idx}"
                                    active_events.add(event_id)
            # A room can host at most one distinct event per slot
            assert len(active_events) <= 1, f"Room Overlap Collision: Room '{r.id}' hosting {len(active_events)} distinct events ({active_events}) at timeslot ID {t}!"

