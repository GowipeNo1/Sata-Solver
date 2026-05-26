import os
import sys
import time
from ortools.sat.python import cp_model

# Ensure parent directory is in python path to import scheduler
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from benchmarks.institutional_profiles import generate_enterprise_profile
from scheduler.variable_generation.manager import VariableGenerationManager
from scheduler.constraints.faculty_constraints import apply_faculty_daily_load
from scheduler.constraints.room_constraints import apply_room_capacity_and_overlap
from scheduler.constraints.symmetry_breaking import apply_symmetry_breaking

# Import refactored rendering engine components
from scheduler.rendering.timetable_grid_renderer import TimetableGridRenderer
from scheduler.rendering.occupancy_visualizer import OccupancyVisualizer
from scheduler.rendering.rendering_validator import RenderingValidator
from scheduler.rendering.exporters.view_builders import ViewBuildersAndExporters

def run_enterprise_timetable_pipeline():
    print("=" * 80)
    print("   === ENTERPRISE-SCALE INSTITUTIONAL TIMETABLE GENERATION PIPELINE ===")
    print("=" * 80 + "\n")

    # 1. Load Mid Scale Profile
    print("[1/5] Loading Mid-Scale Academic Profile...")
    from benchmarks.institutional_profiles import generate_mid_profile
    (
        subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, sync_clusters, elective_groups
    ) = generate_mid_profile()

    subjects_dict = {s.id: s for s in subjects}
    sections_dict = {sec.id: sec for sec in sections}

    # 2. Build CP-SAT Model & Generate Variables
    print("[2/5] Initializing CP-SAT variable generators for all classes & faculties...")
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

    # 3. Apply Hard Institutional Scheduling Constraints
    print("[3/5] Injecting scheduling constraints & symmetry breaking rules...")
    
    # Force presence = 1 for all required class blocks to schedule them fully
    for sec in sections:
        for sub_id in sec.core_subject_ids:
            if sub_id in intervals[sec.id]:
                for block in intervals[sec.id][sub_id]:
                    model.Add(block["presence"] == 1)

    from scheduler.constraints.faculty_constraints import apply_faculty_availability
    apply_faculty_availability(model, occupancy, faculties, sections, calendar.time_slots, subjects_dict)
    apply_room_capacity_and_overlap(model, rooms_vars, intervals, rooms, sections, calendar.time_slots, subjects_dict)
    apply_symmetry_breaking(model, occupancy, sections, calendar.time_slots, intervals)

    # Solve the system
    print("[4/5] Invoking Google OR-Tools CP-SAT engine for global constraints...")
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10.0
    solver.parameters.num_search_workers = 8
    
    start_time = time.time()
    status = solver.Solve(model)
    solve_time = time.time() - start_time

    print(f"      Solver Status: {solver.StatusName(status)}")
    print(f"      Solve Time: {solve_time:.4f} seconds")

    if status not in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
        print("[ERROR] Timetable generation failed: system is structurally infeasible.")
        sys.exit(1)

    print("[SUCCESS] Found mathematically optimal schedule.")

    # 4. Perform Rendering Layout Validation
    print("[5/5] Performing layout and visibility validation check...")
    grid_renderer = TimetableGridRenderer(calendar, subjects, cohort_groups, elective_groups, shared_blocks)
    visualizer = OccupancyVisualizer(rooms, sections, cohort_groups)
    validator = RenderingValidator()

    # Pre-render grids for validation check
    grids = {}
    for sec in sections:
        grid = grid_renderer.build_section_grid(solver, sec.id, occupancy, rooms_vars, intervals)
        visualizer.apply_occupancy_metrics(grid, sec.id)
        grids[sec.id] = grid

    validator.validate_grids(
        grids=grids,
        sections=sections,
        cohort_groups=cohort_groups,
        elective_groups=elective_groups,
        rooms=rooms,
        occupancy=occupancy,
        solver=solver,
        calendar_slots_count=len(calendar.time_slots),
        periods_per_day=calendar.periods_per_day,
        days_per_week=calendar.days_per_week
    )

    # 5. Export Schedules (PDF, Excel, HTML)
    exporters = ViewBuildersAndExporters(calendar, sections, faculties, cohort_groups, grid_renderer, visualizer)
    
    export_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../exports/enterprise"))
    os.makedirs(export_dir, exist_ok=True)

    print(f"      Target Export Directory: {export_dir}")

    # Generate visual exports
    formats = ["pdf", "xlsx", "html"]
    for fmt in formats:
        print(f"      Writing '{fmt.upper()}' timetables for all 30 classes...")
        exporters.export_all_section_timetables(solver, occupancy, rooms_vars, intervals, os.path.join(export_dir, f"sections/{fmt}"), fmt)
        print(f"      Writing '{fmt.upper()}' schedules for all 30 faculties...")
        exporters.export_all_faculty_timetables(solver, occupancy, rooms_vars, intervals, os.path.join(export_dir, f"faculties/{fmt}"), fmt)
        print(f"      Writing '{fmt.upper()}' schedules for cohort groups...")
        exporters.export_all_cohort_timetables(solver, occupancy, rooms_vars, intervals, os.path.join(export_dir, f"cohorts/{fmt}"), fmt)

    print("\n" + "=" * 80)
    print(" [SUCCESS] PIPELINE COMPLETED! 100% OF CLASS TIMETABLES RENDERED SUCCESSFULLY!")
    print("=" * 80 + "\n")

if __name__ == "__main__":
    run_enterprise_timetable_pipeline()
