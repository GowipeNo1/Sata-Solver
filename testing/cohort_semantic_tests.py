import os
import sys
import pytest
from ortools.sat.python import cp_model

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from benchmarks.historical_tracker import HistoricalTracker
from benchmarks.institutional_profiles import generate_mid_profile
from scheduler.optimization.stress_test_validation import generate_stress_universe
from scheduler.variable_generation.manager import VariableGenerationManager
from scheduler.constraints.faculty_constraints import apply_faculty_availability, apply_faculty_daily_load
from scheduler.constraints.room_constraints import apply_room_capacity_and_overlap

def test_cohort_single_interval_assertion():
    """
    Verifies that for a SharedTeachingBlock, exactly ONE unique interval variable
    is instantiated in the solver registry, but mapped across multiple sections.
    """
    subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, elective_groups = generate_stress_universe()
    subjects_dict = {s.id: s for s in subjects}

    model = cp_model.CpModel()
    manager = VariableGenerationManager(
        model=model, calendar=calendar, sections=sections, subjects=subjects,
        faculties=faculties, rooms=rooms, cohort_groups=cohort_groups,
        shared_blocks=shared_blocks, elective_groups=elective_groups
    )
    registry = manager.generate_all_variables()

    intervals = registry["intervals"]
    shared_intervals_dict = registry["shared_intervals"]

    # Verify that the shared block ID has exactly one unique block list generated
    for sb in shared_blocks:
        assert sb.id in shared_intervals_dict, f"Shared block {sb.id} is missing from shared_intervals registry!"
        
        # Verify that all sections in the cohort share the EXACT same list (by object identity)
        cg = next(cg for cg in cohort_groups if cg.id == sb.cohort_group_id)
        first_section_list = intervals[cg.section_ids[0]][sb.subject_id]
        
        for sec_id in cg.section_ids[1:]:
            other_section_list = intervals[sec_id][sb.subject_id]
            # Verify object identity: they reference the same exact block list
            assert other_section_list is first_section_list, \
                f"Section {sec_id} has a duplicate or disconnected interval list for shared subject {sb.subject_id}!"

def test_cohort_room_capacity_integrity():
    """
    Verifies that room assignments for shared blocks are made in rooms capable
    of seating the sum of all sections' student counts.
    """
    subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, elective_groups = generate_stress_universe()
    subjects_dict = {s.id: s for s in subjects}

    model = cp_model.CpModel()
    manager = VariableGenerationManager(
        model=model, calendar=calendar, sections=sections, subjects=subjects,
        faculties=faculties, rooms=rooms, cohort_groups=cohort_groups,
        shared_blocks=shared_blocks, elective_groups=elective_groups
    )
    registry = manager.generate_all_variables()

    intervals = registry["intervals"]
    rooms_vars = registry["rooms"]

    # Verify each room variable mapped to the shared block meets combined seating requirements
    for sb in shared_blocks:
        cg = next(cg for cg in cohort_groups if cg.id == sb.cohort_group_id)
        total_students = sum(s.student_count for s in sections if s.id in cg.section_ids)
        
        # Check active rooms assigned
        for block_idx, block in enumerate(registry["shared_intervals"][sb.id]):
            for r in rooms:
                key = (cg.section_ids[0], sb.subject_id, block_idx, r.id)
                if key in rooms_vars:
                    # If this room can't fit the cohort, it should not be generated or must be forced 0
                    if total_students > r.capacity:
                        # In CohortVariableFactory, if total_students > room.capacity, the var shouldn't exist or is locked to 0
                        assert False, f"Room {r.id} with capacity {r.capacity} is too small for cohort {cg.id} ({total_students} students)!"
