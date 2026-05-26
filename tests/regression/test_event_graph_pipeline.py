from ortools.sat.python import cp_model
from benchmarks.institutional_profiles import generate_mid_profile
from scheduler.normalization.graph_converter import GraphConverter
from scheduler.optimization.graph_solver import GraphSolverEngine
from scheduler.rendering.projection_renderer import ProjectionRenderer, RenderCell
from scheduler.validation.semantic_kernel import SemanticValidationKernel

def test_event_graph_scheduling_pipeline():
    """
    Verifies that the next-generation Institutional Event Graph (IEG) pipeline:
    - Successfully translates legacy configurations to graph-based structures.
    - Successfully schedules using GraphSolverEngine.
    - Passes all assertions inside the SemanticValidationKernel.
    - Projects correct timetable grids for all cohorts.
    """
    # 1. Load Profile
    subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, sync_clusters, elective_groups = generate_mid_profile()

    # 2. Convert to Event Graph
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

    # 3. Setup Graph Solver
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

    # 4. Solve
    assignments = solver_engine.solve(timeout_seconds=5.0)
    assert assignments is not None, "Graph Solver failed to schedule the mid profile"

    # 5. Validate using Semantic Validation Kernel
    validation_status = SemanticValidationKernel.validate_solution(
        solved_assignments=assignments,
        cohorts=cohorts_graph,
        faculties=faculties_graph,
        rooms=rooms_graph,
        events=events_graph,
        instances=instances_graph,
        periods_per_day=calendar.periods_per_day,
        days_per_week=calendar.days_per_week
    )
    assert validation_status is True

    # 6. Verify grid projections
    renderer = ProjectionRenderer(
        cohorts=cohorts_graph,
        faculties=faculties_graph,
        rooms=rooms_graph,
        events=events_graph,
        instances=instances_graph,
        periods_per_day=calendar.periods_per_day,
        days_per_week=calendar.days_per_week
    )

    # All cohorts must have a valid non-empty projection grid
    for cohort in cohorts_graph:
        grid = renderer.project_cohort_grid(cohort.id, assignments)
        assert len(grid) == calendar.periods_per_day
        assert len(grid[0]) == calendar.days_per_week
        
        # Verify cell formatting compatibility
        for period_grid in grid:
            for cell in period_grid:
                assert isinstance(cell, RenderCell)
