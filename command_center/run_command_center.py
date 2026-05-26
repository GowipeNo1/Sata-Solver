import sys
import os
import time

# Ensure parent directory is in python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from benchmarks.institutional_profiles import generate_micro_profile, generate_mid_profile
from resilience.fail_safe_solver import FailSafeSolver

from command_center.live_solver_monitor import LiveSolverMonitor
from command_center.synchronization_status_panel import SynchronizationStatusPanel
from command_center.institutional_alerts import InstitutionalAlerts
from command_center.optimization_health_engine import OptimizationHealthEngine
from command_center.deployment_confidence_tracker import DeploymentConfidenceTracker
from command_center.operational_dashboard import OperationalDashboard

def run_command_center_simulation():
    """
    Simulates the Operational Command Center:
    1. Feasible baseline: Solves mid-scale profile using the fail-safe harness.
    2. Hooks solver response to live monitor, health engine, sync auditor, and alerts scanner.
    3. Renders the complete central Command Center Dashboard.
    """
    print("\n" + "=" * 74)
    print("      ===  INSTITUTIONAL SCHEDULER OPERATIONAL COMMAND CENTER LAB  ===")
    print("=" * 74 + "\n")

    # Load microscopic scale profile (1 Section, 1 Room, 5 Subjects)
    print("[INIT] Seeding Microscopic Scale Profile...")
    subjects, faculties, rooms, sections, calendar, cohorts, shared_blocks, sync_clusters, elective_groups = generate_micro_profile()
    subjects_dict = {s.id: s for s in subjects}

    # Initialize Command Center Subsystems
    monitor = LiveSolverMonitor()
    sync_panel = SynchronizationStatusPanel()
    alerts_engine = InstitutionalAlerts()
    health_engine = OptimizationHealthEngine()
    confidence_tracker = DeploymentConfidenceTracker()
    dashboard = OperationalDashboard("CAL-MICRO")

    # Solve Draft
    print("\n[RUN] Triggering solver run & capture loops...")
    solver_harness = FailSafeSolver(
        calendar=calendar, sections=sections, subjects=subjects, faculties=faculties, rooms=rooms
    )
    status, solution, metrics = solver_harness.solve(
        time_limit_sec=5.0, checkpoint_id="cc_baseline"
    )

    # Compile captured stats
    # (Since CP-SAT solve runs synchronously, we profile immediately post-solve)
    elapsed_time = metrics["solve_time_sec"]
    
    # We mock or capture standard solver details
    # For a micro solve, we expect zero conflicts and OPTIMAL status
    telemetry_mock = {
        "status": status,
        "solve_time": elapsed_time,
        "branches": 314,
        "conflicts": 0,
        "restarts": 0
    }

    # 1. Evaluate Health
    health_score = health_engine.evaluate_optimization_health(telemetry_mock)

    # 2. Audit Synchronization
    sync_audit = sync_panel.audit_synchronization_integrity(solution, subjects_dict)

    # 3. Scan Alerts (Room Saturation and Faculty Load)
    room_util = alerts_engine.scan_room_saturation(solution, len(rooms), len(calendar.time_slots))
    alerts_engine.scan_faculty_load(solution, faculties, subjects_dict, calendar)
    active_alerts = alerts_engine.get_all_alerts()

    # 4. Compute composite confidence score
    confidence = confidence_tracker.evaluate_readiness(
        solver_health=health_score,
        sync_integrity=sync_audit["sync_integrity_ratio"],
        room_utilization=room_util,
        alerts_count=len(active_alerts)
    )

    # 5. Render central control console dashboard
    dashboard_ascii = dashboard.print_ascii_dashboard(
        solver_status=status,
        solve_time_sec=elapsed_time,
        solver_health_score=health_score,
        sync_integrity_score=sync_audit["sync_integrity_ratio"],
        room_utilization=room_util,
        alerts_list=active_alerts,
        confidence_score=confidence
    )
    print(dashboard_ascii)

    print("[SUCCESS] OPERATIONAL COMMAND CENTER SIMULATION COMPLETED SUCCESSFULLY!")

if __name__ == "__main__":
    run_command_center_simulation()
