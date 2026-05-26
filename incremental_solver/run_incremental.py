import sys
import os
import time

# Ensure parent directory is in python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from benchmarks.institutional_profiles import generate_micro_profile
from resilience.fail_safe_solver import FailSafeSolver
from ortools.sat.python import cp_model

from scheduler.variable_generation.manager import VariableGenerationManager
from scheduler.constraints.faculty_constraints import apply_faculty_availability, apply_faculty_daily_load
from scheduler.constraints.room_constraints import apply_room_capacity_and_overlap
from scheduler.constraints.symmetry_breaking import apply_symmetry_breaking

from incremental_solver.delta_scheduler import DeltaScheduler
from incremental_solver.localized_resolver import LocalizedResolver
from incremental_solver.disruption_minimizer import DisruptionMinimizer
from incremental_solver.stability_tracker import StabilityTracker
from incremental_solver.partial_feasibility_engine import PartialFeasibilityEngine

def run_incremental_reoptimization_simulation():
    """
    Simulates the incremental localized reoptimization process:
    1. Feasible baseline: Solves microscopic profile using the fail-safe harness.
    2. Delta Incident: Room LEC goes offline at Day 1 (which translates to timeslot index 4).
    3. Delta Solving:
       - Identifies affected blocks.
       - Freezes unaffected region blocks.
       - Formulates disruption penalty objective.
       - Re-solves model and checks stability metrics.
    4. Feasibility Expansion check: Demonstrates how feasibility engine unlocks
       neighboring classes if a solver bottleneck occurs.
    """
    print("\n" + "=" * 74)
    print("      ===  INSTITUTIONAL SCHEDULER INCREMENTAL REOPTIMIZATION LAB  ===")
    print("=" * 74 + "\n")

    # Load microscopic scale profile (1 Section, 1 Room, 5 Subjects)
    print("[INIT] Seeding Microscopic Scale Profile...")
    subjects, faculties, rooms, sections, calendar, cohorts, shared_blocks, sync_clusters, elective_groups = generate_micro_profile()
    subjects_dict = {s.id: s for s in subjects}

    # 1. Baseline Solve
    print("\n--- STAGE 1: Generating Baseline Stable Timetable ---")
    solver_harness = FailSafeSolver(
        calendar=calendar, sections=sections, subjects=subjects, faculties=faculties, rooms=rooms
    )
    status, baseline_sol, metrics = solver_harness.solve(
        time_limit_sec=5.0, checkpoint_id="incremental_baseline"
    )
    print(f"Baseline timetable solved successfully. Status: {status} | Solve time: {metrics['solve_time_sec']:.4f}s")

    # Print baseline start times
    for sub_id in ["SUB-M0", "SUB-M1", "SUB-M2", "SUB-M3", "SUB-M4"]:
        block = baseline_sol["SEC-A"][sub_id][0]
        print(f"  > Baseline {sub_id} start slot: {block['start_slot']} | Room: {block['room_id']}")

    # -------------------------------------------------------------------------
    # STAGE 2: Register Delta Incident (Room Outage)
    # -------------------------------------------------------------------------
    print("\n--- STAGE 2: Registering Room Outage Delta Incident ---")
    # Room Outage registered: 'ROOM-LEC' offline Day 1 periods 0-0 (timeslot index 4)
    delta_scheduler = DeltaScheduler()
    delta_scheduler.register_room_outage(room_id="ROOM-LEC", day=1, start_period=0, end_period=0)

    # Identify which blocks are scheduled in ROOM-LEC at slot index 4
    unlocked_blocks = delta_scheduler.identify_affected_blocks(baseline_sol, calendar, subjects_dict)

    # -------------------------------------------------------------------------
    # STAGE 3: Localized Reoptimization solving with Disruption Penalties
    # -------------------------------------------------------------------------
    print("\n--- STAGE 3: Running Stability-Aware Localized Reoptimization ---")
    model = cp_model.CpModel()
    manager = VariableGenerationManager(
        model=model, calendar=calendar, sections=sections, subjects=subjects, faculties=faculties, rooms=rooms
    )
    registry = manager.generate_all_variables()
    intervals = registry["intervals"]
    occupancy = registry["occupancy"]
    rooms_vars = registry["rooms"]

    # Apply standard constraints
    apply_faculty_availability(model, occupancy, faculties, sections, calendar.time_slots, subjects_dict)
    apply_faculty_daily_load(model, occupancy, faculties, sections, calendar.time_slots, calendar.periods_per_day, subjects_dict)
    apply_room_capacity_and_overlap(model, rooms_vars, intervals, rooms, sections, calendar.time_slots, subjects_dict)
    apply_symmetry_breaking(model, occupancy, sections, calendar.time_slots, intervals)

    # Force all core subject presence = 1
    for sec in sections:
        for sub_id in sec.core_subject_ids:
            if sub_id in intervals[sec.id]:
                for block in intervals[sec.id][sub_id]:
                    model.Add(block["presence"] == 1)

    # Enforce Room Outage Incident in re-solved model
    # (ROOM-LEC cannot host any classes at slot 4)
    for sec in sections:
        for sub_id in sec.core_subject_ids:
            occ_key = (sec.id, sub_id, 4)
            if occ_key in occupancy:
                model.Add(occupancy[occ_key] == 0)
    print("  [INCIDENT] Added hard Room Outage exclusion at timeslot index 4 to reoptimization model.")

    # Freeze Unaffected Region blocks
    resolver = LocalizedResolver(model, registry)
    resolver.apply_freeze_boundaries(baseline_sol, unlocked_blocks)

    # Formulate Disruption Minimization Objective for unlocked blocks
    minimizer = DisruptionMinimizer(model, registry)
    minimizer.formulate_disruption_objective(baseline_sol, unlocked_blocks)

    # Solve Reoptimization model
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 5.0
    solver.parameters.log_search_progress = False
    
    start_solve = time.perf_counter()
    new_status = solver.Solve(model)
    solve_time = time.perf_counter() - start_solve
    print(f"Reoptimization completed. Status: {solver.StatusName(new_status)} | Solve Time: {solve_time:.4f}s")

    # Extract new reoptimized solution grid
    new_solution = solver_harness._extract_solution_grid(solver, registry)

    # Print new assignments
    print("\nReoptimized Timetable Assignments:")
    for sub_id in ["SUB-M0", "SUB-M1", "SUB-M2", "SUB-M3", "SUB-M4"]:
        block = new_solution["SEC-A"][sub_id][0]
        print(f"  > Reoptimized {sub_id} start slot: {block['start_slot']} | Room: {block['room_id']}")

    # -------------------------------------------------------------------------
    # STAGE 4: Evaluate Continuity & Stability
    # -------------------------------------------------------------------------
    print("\n--- STAGE 4: Evaluating Reoptimization Stability metrics ---")
    tracker = StabilityTracker()
    stability_metrics = tracker.evaluate_stability(baseline_sol, new_solution)

    print(f"  Total Scheduled Timetable Blocks: {stability_metrics['total_blocks']}")
    print(f"  Changed / Displaced Blocks Count:  {stability_metrics['changed_intervals']}")
    print(f"  Reschedule Density Score:          {stability_metrics['reschedule_density_pct']:.1f}% (Lower is better)")
    print(f"  Stability Retention Score:         {stability_metrics['stability_retention_pct']:.1f}% (Target > 80%)")

    # -------------------------------------------------------------------------
    # STAGE 5: Partial Feasibility Expansion Engine Verification
    # -------------------------------------------------------------------------
    print("\n--- STAGE 5: Testing Feasibility Expansion Engine ---")
    feasibility_engine = PartialFeasibilityEngine(calendar, subjects_dict)
    
    # Simulate an expansion run on current unlocked blocks
    expanded_region = feasibility_engine.expand_unlock_region(unlocked_blocks, baseline_sol)
    print(f"  > Baseline Unlocked Region Size: {len(unlocked_blocks)} blocks.")
    print(f"  > Expanded Unlocked Region Size: {len(expanded_region)} blocks (Neighboring boundaries unlocked).")

    assert new_status in [cp_model.OPTIMAL, cp_model.FEASIBLE], "Reopt solve failed!"
    assert stability_metrics['stability_retention_pct'] >= 80.0, "Stability Retention Score is too low!"
    print("\n[SUCCESS] INCREMENTAL REOPTIMIZATION ENGINE VERIFIED 100% SUCCESSFULLY!")

if __name__ == "__main__":
    run_incremental_reoptimization_simulation()
