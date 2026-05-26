import sys
import os

# Ensure project root is in python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from benchmarks.institutional_profiles import generate_mid_profile, generate_micro_profile
from resilience.fail_safe_solver import FailSafeSolver

def run_resilience_demonstration():
    """
    Executes a production-grade operational resilience demonstration.
    1. Normal Feasible Run: Establishes baseline solve and saves a stable checkpoint.
    2. Simulated Timeout: Triggers degraded partial-solution fallback recovery.
    3. Simulated Infeasibility: Triggers UNSAT core detection and automatic relaxation.
    4. Prints final Telemetry Dashboard.
    """
    print("\n" + "=" * 74)
    print("      ===  INSTITUTIONAL SCHEDULER OPERATIONAL RESILIENCE LABORATORY  ===")
    print("=" * 74 + "\n")

    # Load dataset profiles
    print("[INIT] Seeding Microscopic Scale Profile...")
    subjects, faculties, rooms, sections, calendar, cohorts, shared_blocks, sync_clusters, elective_groups = generate_micro_profile()

    # Initialize FailSafeSolver
    solver_harness = FailSafeSolver(
        calendar=calendar,
        sections=sections,
        subjects=subjects,
        faculties=faculties,
        rooms=rooms,
        cohort_groups=cohorts,
        shared_blocks=shared_blocks,
        sync_clusters=sync_clusters,
        elective_groups=elective_groups,
        telemetry_filepath="resilience_telemetry.json",
        checkpoint_dir="resilience_checkpoints"
    )

    # -------------------------------------------------------------------------
    # RUN 1: Normal Solve
    # -------------------------------------------------------------------------
    print("\n--- STAGE 1: Normal Performance-Hardened Solve ---")
    status, solution, metrics = solver_harness.solve(
        time_limit_sec=10.0,
        checkpoint_id="mid_stable_baseline"
    )
    print(f"Result Status: {status} | Solve Time: {metrics['solve_time_sec']:.4f}s | Succeeded: {metrics['success']}")

    # -------------------------------------------------------------------------
    # RUN 2: Simulated Solver Timeout
    # -------------------------------------------------------------------------
    print("\n--- STAGE 2: Simulated Execution Timeout (Time limit: 1ms) ---")
    status, solution, metrics = solver_harness.solve(
        time_limit_sec=0.001,
        checkpoint_id="mid_timeout_fallback",
        force_timeout_simulation=True
    )
    print(f"Result Status: {status} | Succeeded: {metrics['success']} | Degraded Coverage Quality: {metrics['degraded_quality']*100:.1f}%")

    # -------------------------------------------------------------------------
    # RUN 3: Simulated Infeasibility (UNSAT Core)
    # -------------------------------------------------------------------------
    print("\n--- STAGE 3: Simulated Model Infeasibility (UNSAT Conflict Core) ---")
    status, solution, metrics = solver_harness.solve(
        time_limit_sec=5.0,
        checkpoint_id="mid_unsat_relaxed",
        force_unsat_simulation=True
    )
    print(f"Result Status: {status} | Succeeded: {metrics['success']} | Succeeded under relaxation: {metrics['success']}")

    # -------------------------------------------------------------------------
    # RUN 4: Emergency Rollback
    # -------------------------------------------------------------------------
    print("\n--- STAGE 4: Emergency Rollback Protection Recovery ---")
    restored_state = solver_harness.trigger_emergency_rollback(checkpoint_id="mid_stable_baseline")
    if restored_state:
        print("[SUCCESS] Successfully recovered 100% valid stable timetable from previous checkpoint database!")
    else:
        print("[FAILED] Failed to restore previous checkpoint.")

    # -------------------------------------------------------------------------
    # DISPLAY METRICS DASHBOARD
    # -------------------------------------------------------------------------
    print("\n--- STAGE 5: Operational Resilience Dashboard ---")
    dashboard = solver_harness.telemetry_guard.print_ascii_metrics_dashboard()
    print(dashboard)

if __name__ == "__main__":
    run_resilience_demonstration()
