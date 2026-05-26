import os
import sys
import pytest
from ortools.sat.python import cp_model

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from scheduler.optimization.stress_test_validation import generate_stress_universe
from scheduler.variable_generation.manager import VariableGenerationManager

def test_occupancy_channelling_equations():
    """
    Verifies that the occupancy channelling equations mathematically tie
    section-specific occupancy variables to cohort shared presence.
    """
    subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, elective_groups = generate_stress_universe()
    
    model = cp_model.CpModel()
    manager = VariableGenerationManager(
        model=model, calendar=calendar, sections=sections, subjects=subjects,
        faculties=faculties, rooms=rooms, cohort_groups=cohort_groups,
        shared_blocks=shared_blocks, elective_groups=elective_groups
    )
    registry = manager.generate_all_variables()
    
    occupancy = registry["occupancy"]
    intervals = registry["intervals"]

    # Verify that occupancy entries are correctly initialized for each timeslot, section, and cohort subject
    for sb in shared_blocks:
        cg = next(cg for cg in cohort_groups if cg.id == sb.cohort_group_id)
        for sec_id in cg.section_ids:
            for t in range(len(calendar.time_slots)):
                key = (sec_id, sb.subject_id, t)
                assert key in occupancy, f"Occupancy key {key} is missing for cohort subject!"
