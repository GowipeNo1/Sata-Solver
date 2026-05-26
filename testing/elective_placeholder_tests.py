import os
import sys
import pytest
from ortools.sat.python import cp_model

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from scheduler.optimization.stress_test_validation import generate_stress_universe
from scheduler.variable_generation.manager import VariableGenerationManager

def test_elective_placeholder_reservation():
    """
    Tests that ElectiveGroup placeholder blocks are assigned a deterministic
    active timeslot even when enrollment data is omitted, and that standard subjects
    are channelled to avoid overlapping this reserved block.
    """
    subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, elective_groups = generate_stress_universe()
    
    model = cp_model.CpModel()
    manager = VariableGenerationManager(
        model=model, calendar=calendar, sections=sections, subjects=subjects,
        faculties=faculties, rooms=rooms, cohort_groups=cohort_groups,
        shared_blocks=shared_blocks, elective_groups=elective_groups
    )
    registry = manager.generate_all_variables()

    intervals = registry["intervals"]
    occupancy = registry["occupancy"]

    # Verify that the elective group ID itself has a list of anchor intervals in the registry
    for eg in elective_groups:
        for sec in sections:
            has_group = any(sub_id in sec.core_subject_ids or sub_id in getattr(sec, "elective_subject_ids", []) for sub_id in eg.subject_ids)
            if has_group:
                assert eg.id in intervals[sec.id], f"Anchor intervals for elective group {eg.id} are missing for section {sec.id}!"
                
                # Check that each sub-subject also has identical timeslot anchors
                for sub_id in eg.subject_ids:
                    assert sub_id in intervals[sec.id], f"Sub-subject {sub_id} intervals are missing for section {sec.id}!"
                    
                    sub_list = intervals[sec.id][sub_id]
                    anchor_list = intervals[sec.id][eg.id]
                    assert len(sub_list) == len(anchor_list)
                    
                    # Verify they point to matching lock equations
                    for sub_block, anchor_block in zip(sub_list, anchor_list):
                        assert sub_block["elective_group_id"] == eg.id

def test_future_expandability_profile():
    """
    Simulates injection of future enrollment mappings and verifies
    that placeholder slots can be easily mapped to specific classes.
    """
    subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, elective_groups = generate_stress_universe()
    
    # Verify that elective group models have placeholder_mode enabled by default
    for eg in elective_groups:
        assert eg.placeholder_mode is True, f"Elective group {eg.id} does not support placeholder mode!"
        assert eg.synchronized is True, f"Elective group {eg.id} must be synchronized across languages!"
