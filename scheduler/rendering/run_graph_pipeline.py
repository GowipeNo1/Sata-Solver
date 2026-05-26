import os
import sys
import time
from ortools.sat.python import cp_model

# Add parent directory to path to import scheduler modules
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from benchmarks.institutional_profiles import generate_mid_profile
from scheduler.normalization.graph_converter import GraphConverter
from scheduler.optimization.graph_solver import GraphSolverEngine
from scheduler.rendering.projection_renderer import ProjectionRenderer
from scheduler.validation.semantic_kernel import SemanticValidationKernel

def run_graph_scheduling_pipeline():
    print("=" * 80)
    print("      === INSTITUTIONAL EVENT GRAPH TIMETABLE OPTIMIZATION PIPELINE ===")
    print("=" * 80 + "\n")

    # 1. Load Legacy Academic Profile
    print("[1/5] Loading Mid-Scale Academic Profile...")
    (
        subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, sync_clusters, elective_groups
    ) = generate_mid_profile()

    print(f"      Legacy Input: {len(sections)} sections, {len(subjects)} subjects, {len(faculties)} faculty, {len(rooms)} rooms.")

    # 2. Translate to Institutional Event Graph
    print("[2/5] Translating legacy data structures to Institutional Event Graph...")
    graph_data = GraphConverter.convert_to_graph(
        sections=sections,
        subjects=subjects,
        faculties=faculties,
        rooms=rooms,
        cohort_groups=cohort_groups,
        shared_blocks=shared_blocks,
        elective_groups=elective_groups
    )
    
    cohorts_graph = graph_data["cohorts"]
    faculties_graph = graph_data["faculties"]
    rooms_graph = graph_data["rooms"]
    events_graph = graph_data["events"]
    instances_graph = graph_data["instances"]

    print(f"      Event Graph Nodes:")
    print(f"        - Student Cohorts: {len(cohorts_graph)}")
    print(f"        - Faculty Members: {len(faculties_graph)}")
    print(f"        - Rooms:           {len(rooms_graph)}")
    print(f"        - Master Events:   {len(events_graph)}")
    print(f"        - Event Instances: {len(instances_graph)}")

    # 3. Setup Solver Engine
    print("[3/5] Constructing CP-SAT variables & building constraints on the Event Graph...")
    solver_engine = GraphSolverEngine(
        cohorts=cohorts_graph,
        faculties=faculties_graph,
        rooms=rooms_graph,
        events=events_graph,
        instances=instances_graph,
        calendar=calendar,
        elective_groups=elective_groups
    )
    
    solver_engine.build_variables()
    solver_engine.apply_constraints()

    # 4. Invoke Solver
    print("[4/5] Invoking Google OR-Tools CP-SAT solver...")
    start_time = time.time()
    assignments = solver_engine.solve(timeout_seconds=15.0)
    solve_duration = time.time() - start_time

    if not assignments:
        print("[ERROR] Timetable generation failed: Event Graph model is structurally UNSAT.")
        sys.exit(1)

    print(f"      Solver Status: OPTIMAL / FEASIBLE")
    print(f"      Solve Time:    {solve_duration:.4f} seconds")
    print(f"      Total Scheduled Instances: {len(assignments)}")

    # 5. Semantic Validation Kernel Check
    print("[5/5] Running Semantic Validation Kernel assertions...")
    SemanticValidationKernel.validate_solution(
        solved_assignments=assignments,
        cohorts=cohorts_graph,
        faculties=faculties_graph,
        rooms=rooms_graph,
        events=events_graph,
        instances=instances_graph,
        periods_per_day=calendar.periods_per_day,
        days_per_week=calendar.days_per_week
    )

    # 6. Render Synchronized Timetables (Projection)
    renderer = ProjectionRenderer(
        cohorts=cohorts_graph,
        faculties=faculties_graph,
        rooms=rooms_graph,
        events=events_graph,
        instances=instances_graph,
        periods_per_day=calendar.periods_per_day,
        days_per_week=calendar.days_per_week
    )

    # Let's inspect a sample cohort's grid to verify synchronization
    sample_cohort_id = cohorts_graph[0].id
    sample_grid = renderer.project_cohort_grid(sample_cohort_id, assignments)

    print(f"\n>>> PIPELINE SUCCESS! Projected timetable grid preview for cohort: {sample_cohort_id}")
    print("-" * 100)
    days_labels = ["MON", "TUE", "WED", "THU", "FRI"]
    print("Period | " + " | ".join(f"{d:<15}" for d in days_labels))
    print("-" * 100)
    for p in range(calendar.periods_per_day):
        row_cells = []
        for d in range(calendar.days_per_week):
            cell = sample_grid[p][d]
            if not cell.is_occupied:
                row_cells.append(f"{'FREE':<15}")
            else:
                row_cells.append(f"{cell.subject_code:<15}")
        print(f"  P{p+1}   | " + " | ".join(row_cells))
    print("-" * 100 + "\n")

    print("[SUCCESS] IEG-OS TIMETABLE PIPELINE EXECUTION COMPLETED SUCCESSFULLY!")

if __name__ == "__main__":
    run_graph_scheduling_pipeline()
