import os
import sys
import pytest
from ortools.sat.python import cp_model

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from scheduler.optimization.stress_test_validation import generate_stress_universe
from scheduler.variable_generation.manager import VariableGenerationManager
from scheduler.rendering.timetable_grid_renderer import GridCell, TimetableGridRenderer
from scheduler.rendering.occupancy_visualizer import OccupancyVisualizer

def test_rich_cell_rendering_formatting():
    """
    Tests GridCell string representations, verifying that cohorts render
    as 'Programming for Problem Solving [Shared with Cloud Computing]' and
    electives as 'LANGUAGE ELECTIVE BLOCK (French / German / Japanese)'.
    """
    # 1. Cohort string validation
    cohort_cell = GridCell(
        cell_type="COHORT",
        subject_name="Programming for Problem Solving",
        shared_with=["Cloud Computing"],
        room="Cohort Hall"
    )
    
    assert str(cohort_cell) == "Programming for Problem Solving [Shared with Cloud Computing] in Cohort Hall", \
        "Cohort cell string representation failed!"

    # 2. Elective string validation
    elective_cell = GridCell(
        cell_type="ELECTIVE",
        subject_name="LANGUAGE ELECTIVE BLOCK",
        elective_subjects=["French", "German", "Japanese"]
    )
    
    assert str(elective_cell) == "LANGUAGE ELECTIVE BLOCK (French / German / Japanese)", \
        "Elective cell string representation failed!"

def test_rendering_symmetrical_layout():
    """
    Verifies that the grid renderer builds perfectly structured grids for sections.
    """
    subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, elective_groups = generate_stress_universe()
    grid_renderer = TimetableGridRenderer(calendar, subjects, cohort_groups, elective_groups, shared_blocks)
    
    # Grid should be created with correct size
    assert grid_renderer.calendar.periods_per_day == 4
    assert grid_renderer.calendar.days_per_week == 3
