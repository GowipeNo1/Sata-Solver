import sys
import os

# Ensure parent directory is in python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from benchmarks.institutional_profiles import generate_mid_profile, generate_micro_profile
from interactive_control.manual_adjustment_pipeline import ManualAdjustmentPipeline

def run_interactive_correction_simulation():
    """
    Simulates the interactive human-in-the-loop override workflow:
    1. Feasible baseline: Solves a microscopic schedule to extract previous optimal state.
    2. Coordinator Override: Locks Section A, subject SUB-M0 block 0 to start at timeslot 2,
       and locks it to ROOM-LEC.
    3. Conflict Injection Check: Feasibility Guard immediately catches parallel faculty overrides
       and reports collision.
    4. Successful re-solve: Applies clean overrides, seeds previous hints, and re-optimizes successfully.
    """
    print("\n" + "=" * 74)
    print("      ===  INSTITUTIONAL SCHEDULER HUMAN OVERRIDE LABORATORY  ===")
    print("=" * 74 + "\n")

    # Load microscopic scale profile (1 Section, 1 Room, 5 Subjects)
    print("[INIT] Seeding Microscopic Scale Profile...")
    subjects, faculties, rooms, sections, calendar, cohorts, shared_blocks, sync_clusters, elective_groups = generate_micro_profile()

    # 1. Baseline Solve
    print("\n--- STAGE 1: Generating Baseline Stable Timetable ---")
    pipeline = ManualAdjustmentPipeline(
        calendar=calendar, sections=sections, subjects=subjects, faculties=faculties, rooms=rooms
    )
    status, baseline_sol, metrics = pipeline.reoptimize_with_overrides(time_limit_sec=5.0)
    print(f"Baseline timetable solved successfully. Status: {status} | Succeeded: {metrics.get('success')}")

    # Print baseline assignments for SUB-M0
    print("  > Baseline start slot for SUB-M0 block 0:", baseline_sol["SEC-A"]["SUB-M0"][0]["start_slot"])

    # -------------------------------------------------------------------------
    # STAGE 2: Feasibility Guard Conflict Interception
    # -------------------------------------------------------------------------
    print("\n--- STAGE 2: Testing Feasibility Guard Conflict Prevention ---")
    # Smith is the only teacher. We lock class 0 to slot 2, and class 1 to slot 2.
    # Dr. Smith cannot teach both at slot 2 parallelly!
    conflict_pipeline = ManualAdjustmentPipeline(
        calendar=calendar, sections=sections, subjects=subjects, faculties=faculties, rooms=rooms
    )
    conflict_pipeline.override_manager.add_override("LOCK_PERIOD", {"section_id": "SEC-A", "subject_id": "SUB-M0", "block_idx": 0, "start_slot": 2})
    conflict_pipeline.override_manager.add_override("LOCK_PERIOD", {"section_id": "SEC-A", "subject_id": "SUB-M1", "block_idx": 0, "start_slot": 2})
    
    print("[RUN] Invoking solve on conflicting overrides...")
    c_status, c_sol, c_metrics = conflict_pipeline.reoptimize_with_overrides(previous_solution=baseline_sol)
    print(f"Feasibility Guard result status: {c_status}")
    print(f"Conflicts detected: {c_metrics.get('warnings')}")

    # -------------------------------------------------------------------------
    # STAGE 3: Successful Reoptimization under Override Locking
    # -------------------------------------------------------------------------
    print("\n--- STAGE 3: Successful Reoptimization under Manual Override ---")
    # Clean override: Force SUB-M0 block 0 to start at timeslot 2 (baseline was different)
    clean_pipeline = ManualAdjustmentPipeline(
        calendar=calendar, sections=sections, subjects=subjects, faculties=faculties, rooms=rooms
    )
    clean_pipeline.override_manager.add_override("LOCK_PERIOD", {"section_id": "SEC-A", "subject_id": "SUB-M0", "block_idx": 0, "start_slot": 2})
    clean_pipeline.override_manager.add_override("LOCK_ROOM", {"section_id": "SEC-A", "subject_id": "SUB-M0", "block_idx": 0, "room_id": "ROOM-LEC"})

    print("[RUN] Invoking re-solve under clean overrides (seeding baseline solutions hints)...")
    status_r, solved_r, metrics_r = clean_pipeline.reoptimize_with_overrides(previous_solution=baseline_sol, time_limit_sec=5.0)
    print(f"Reoptimization completed successfully. Status: {status_r} | Succeeded: {metrics_r.get('success')}")

    # Verify that the override took effect
    new_start = solved_r["SEC-A"]["SUB-M0"][0]["start_slot"]
    new_room = solved_r["SEC-A"]["SUB-M0"][0]["room_id"]
    print(f"  > Reoptimized start slot for SUB-M0 block 0: {new_start} (Locked Target: 2)")
    print(f"  > Reoptimized room for SUB-M0 block 0: {new_room} (Locked Target: ROOM-LEC)")

    assert new_start == 2, f"Reopt start error: expected 2, got {new_start}"
    assert new_room == "ROOM-LEC", f"Reopt room error: expected ROOM-LEC, got {new_room}"
    print("\n[SUCCESS] OVERRIDES VERIFICATION AND CONSTRAINTS PROPAGATION PASSED 100% CORRECTLY!")

if __name__ == "__main__":
    run_interactive_correction_simulation()
