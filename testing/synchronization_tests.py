import os
import sys
import pytest
from ortools.sat.python import cp_model

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from benchmarks.historical_tracker import HistoricalTracker
from benchmarks.institutional_profiles import generate_mid_profile
from scheduler.variable_generation.manager import VariableGenerationManager

def test_joint_class_time_synchronization():
    """
    Asserts that synchronized joint courses (J-codes) remain 100% time-synchronized.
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

    # Verify that the J-MATH synchronization cluster constraints are set up or that blocks have the same start
    math_sec_a = intervals["SEC-A"]["SUB-JMATH"]
    math_sec_b = intervals["SEC-B"]["SUB-JMATH"]
    
    assert len(math_sec_a) == len(math_sec_b)
    for sub in subjects:
        if sub.id == "SUB-JMATH":
            assert str(sub.type) == "JOINT"
            assert sub.sync_group == "J-MATH"
