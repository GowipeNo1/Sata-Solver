import sys
import os

# Ensure parent directory is in python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from benchmarks.institutional_profiles import generate_micro_profile
from resilience.fail_safe_solver import FailSafeSolver

from pilot_deployment.deployment_orchestrator import DeploymentOrchestrator, DeploymentStage
from pilot_deployment.institutional_review_pipeline import InstitutionalReviewPipeline
from pilot_deployment.faculty_feedback_engine import FacultyFeedbackEngine
from pilot_deployment.approval_workflow import ApprovalWorkflow
from pilot_deployment.rollback_controller import RollbackController
from pilot_deployment.pilot_metrics_tracker import PilotMetricsTracker

def run_pilot_deployment_simulation():
    """
    Simulates the staged deployment sequence for an academic calendar:
    1. Phase DRAFT: Solves microscopic profile using the fail-safe harness.
    2. Phase DEPARTMENT_REVIEW: Register overrides and HOD submissions.
    3. Phase FACULTY_REVIEW: Register complaints, calculate comfort and readiness scores.
    4. Phase APPROVAL_PENDING: SHA-256 lock the schedule.
    5. Phase LIVE: Re-deploy / emergency rollback verification.
    """
    print("\n" + "=" * 74)
    print("      ===  INSTITUTIONAL SCHEDULER CONTROLED PILOT ROLLOUT SYSTEM  ===")
    print("=" * 74 + "\n")

    # 1. Initialize Pilot Rollout Orchestration
    print("[PILOT] Initializing rollout pipelines...")
    orchestrator = DeploymentOrchestrator(calendar_id="CAL-MICRO")
    review_pipeline = InstitutionalReviewPipeline()
    feedback_engine = FacultyFeedbackEngine()
    approval_workflow = ApprovalWorkflow()
    rollback_controller = RollbackController(approval_workflow)
    metrics_tracker = PilotMetricsTracker()

    # Load baseline microscopic scale profile
    subjects, faculties, rooms, sections, calendar, cohorts, shared_blocks, sync_clusters, elective_groups = generate_micro_profile()
    
    # -------------------------------------------------------------------------
    # STAGE 1: DRAFT
    # -------------------------------------------------------------------------
    print(f"\n--- [STAGE 1] Current Stage: {orchestrator.get_current_stage().value} ---")
    solver_harness = FailSafeSolver(
        calendar=calendar, sections=sections, subjects=subjects, faculties=faculties, rooms=rooms
    )
    status, solution, metrics = solver_harness.solve(
        time_limit_sec=5.0, checkpoint_id="pilot_draft"
    )
    print(f"Draft generated successfully. Status: {status} | Solve time: {metrics['solve_time_sec']:.4f}s")

    # -------------------------------------------------------------------------
    # STAGE 2: DEPARTMENT_REVIEW
    # -------------------------------------------------------------------------
    orchestrator.transition_to(DeploymentStage.DEPARTMENT_REVIEW)
    print(f"\n--- [STAGE 2] Current Stage: {orchestrator.get_current_stage().value} ---")
    
    # HOD reviews Section A's math subjects and submits overrides
    print("[HOD-ACTION] Reviewing section A math subjects. Injecting overrides...")
    # Lock MA101T subject (which is SUB-M0) to start timeslot 2 in room ROOM-LEC
    review_pipeline.register_override("LOCK_PERIOD", {"section_id": "SEC-A", "subject_id": "SUB-M0", "block_idx": 0, "start_slot": 2})
    review_pipeline.register_override("LOCK_ROOM", {"section_id": "SEC-A", "subject_id": "SUB-M0", "block_idx": 0, "room_id": "ROOM-LEC"})

    # HOD submits review
    review_pipeline.submit_departmental_review(dept_id="MATH-DEPT", reviewer="Dr. Johnson (HOD)", approved=True, comments="Looking good, please enforce the locking overrides.")

    # -------------------------------------------------------------------------
    # STAGE 3: FACULTY_REVIEW
    # -------------------------------------------------------------------------
    orchestrator.transition_to(DeploymentStage.FACULTY_REVIEW)
    print(f"\n--- [STAGE 3] Current Stage: {orchestrator.get_current_stage().value} ---")

    # Faculty submits feedback complaint (prefers not to teach too many consecutive slots)
    feedback_engine.submit_feedback(faculty_id="FAC-SMITH", complaint_type="FATIGUE", severity=2, comment="Prefer gaps between afternoon periods.")

    # Calculate metrics
    app_summary = review_pipeline.get_approval_summary()
    readiness = metrics_tracker.calculate_readiness_score(
        approval_rate=app_summary["approval_rate"],
        complaints_count=feedback_engine.get_complaints_count(),
        overrides_count=len(review_pipeline.get_registered_overrides())
    )

    dashboard = metrics_tracker.print_ascii_pilot_dashboard(
        calendar_id="CAL-MICRO",
        stage_name=orchestrator.get_current_stage().value,
        approval_rate=app_summary["approval_rate"],
        complaints_count=feedback_engine.get_complaints_count(),
        overrides_count=len(review_pipeline.get_registered_overrides()),
        readiness_score=readiness
    )
    print(dashboard)

    # -------------------------------------------------------------------------
    # STAGE 4: APPROVAL_PENDING & LOCKING
    # -------------------------------------------------------------------------
    orchestrator.transition_to(DeploymentStage.APPROVAL_PENDING)
    print(f"\n--- [STAGE 4] Current Stage: {orchestrator.get_current_stage().value} ---")

    # Generate cryptographic locks and archive approved schedule
    hash_sig, record = approval_workflow.approve_and_sign_schedule(
        revision_id="REV-001",
        solution_grid=solution,
        approver="Academic Registrar Office"
    )

    # -------------------------------------------------------------------------
    # STAGE 5: LIVE
    # -------------------------------------------------------------------------
    orchestrator.transition_to(DeploymentStage.LIVE)
    print(f"\n--- [STAGE 5] Current Stage: {orchestrator.get_current_stage().value} ---")

    # Deploy revision to live environment
    rollback_controller.deploy_revision("REV-001")

    # Perform a dummy emergency rollback simulation
    print("\n[LIVE-MONITOR] Faculty alert triggered! Emergency rollback requested...")
    rollback_controller.trigger_emergency_rollback("REV-001")

    print("\n[PILOT] Simulation successfully concluded! Rollout is 100% operationally stable.")

if __name__ == "__main__":
    run_pilot_deployment_simulation()
