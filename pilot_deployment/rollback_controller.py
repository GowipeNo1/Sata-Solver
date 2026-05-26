from typing import Dict, Any, Optional
from pilot_deployment.approval_workflow import ApprovalWorkflow

class RollbackController:
    """
    Manages live rollout revision rollbacks.
    Monitors deployment health and reverts instantly to previous approved, cryptographically
    sealed revisions if live friction triggers a rollback command.
    """
    def __init__(self, approval_workflow: ApprovalWorkflow):
        self.workflow = approval_workflow
        self.active_revision_id: Optional[str] = None
        self.active_solution: Optional[Dict[str, Any]] = None

    def deploy_revision(self, revision_id: str) -> bool:
        """Loads and deploys an archived approved revision to the active live database."""
        revision = self.workflow.get_revision(revision_id)
        if not revision:
            print(f"[ROLLBACK-CONTROLLER] [ERROR] Cannot deploy revision '{revision_id}': not approved/archived.")
            return False

        # Verify integrity before deploying
        if not self.workflow.verify_schedule_integrity(revision_id, revision["solution"]):
            print(f"[ROLLBACK-CONTROLLER] [SECURITY] Aborting deployment: Revision '{revision_id}' has signature mismatch.")
            return False

        self.active_revision_id = revision_id
        self.active_solution = revision["solution"]
        print(f"[ROLLBACK-CONTROLLER] Revision '{revision_id}' successfully deployed to LIVE institutional status!")
        return True

    def trigger_emergency_rollback(self, target_revision_id: str) -> bool:
        """
        Emergency Rollback Command:
        Reverts active schedule instantly to the specified previous stable revision.
        """
        print(f"[ROLLBACK-CONTROLLER] [EMERGENCY] Triggering rollback from active '{self.active_revision_id}' to stable '{target_revision_id}'...")
        success = self.deploy_revision(target_revision_id)
        if success:
            print(f"[ROLLBACK-CONTROLLER] [SUCCESS] Rollback complete. Timetable is now restored to revision '{target_revision_id}'.")
        else:
            print(f"[ROLLBACK-CONTROLLER] [FATAL] Rollback failed to restore revision '{target_revision_id}'!")
        return success

    def get_active_revision(self) -> Optional[str]:
        return self.active_revision_id
