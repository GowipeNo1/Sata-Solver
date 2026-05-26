from enum import Enum
from typing import Dict, Any, List

class DeploymentStage(Enum):
    DRAFT = "DRAFT"
    DEPARTMENT_REVIEW = "DEPARTMENT_REVIEW"
    FACULTY_REVIEW = "FACULTY_REVIEW"
    APPROVAL_PENDING = "APPROVAL_PENDING"
    LIVE = "LIVE"

class DeploymentOrchestrator:
    """
    State machine that manages active rollout phases of a timetable from initial solver output
    to active live deployment within an academic institution.
    """
    def __init__(self, calendar_id: str):
        self.calendar_id = calendar_id
        self.current_stage = DeploymentStage.DRAFT
        self.logs: List[str] = [f"Initialized rollout pipeline in DRAFT stage for Calendar {calendar_id}."]

    def get_current_stage(self) -> DeploymentStage:
        return self.current_stage

    def transition_to(self, target_stage: DeploymentStage) -> bool:
        """
        Validates and transitions the deployment stage:
        DRAFT -> DEPARTMENT_REVIEW -> FACULTY_REVIEW -> APPROVAL_PENDING -> LIVE
        Can revert back to DEPARTMENT_REVIEW from any review/approval stage if conflicts occur.
        """
        current = self.current_stage
        valid = False

        if target_stage == current:
            return True

        # Forward transitions
        if current == DeploymentStage.DRAFT and target_stage == DeploymentStage.DEPARTMENT_REVIEW:
            valid = True
        elif current == DeploymentStage.DEPARTMENT_REVIEW and target_stage == DeploymentStage.FACULTY_REVIEW:
            valid = True
        elif current == DeploymentStage.FACULTY_REVIEW and target_stage == DeploymentStage.APPROVAL_PENDING:
            valid = True
        elif current == DeploymentStage.APPROVAL_PENDING and target_stage == DeploymentStage.LIVE:
            valid = True
        # Revert transitions (HOD rejects/coordinator adjusts)
        elif target_stage == DeploymentStage.DEPARTMENT_REVIEW:
            valid = True

        if valid:
            self.current_stage = target_stage
            log_msg = f"Transitioned successfully from {current.value} to {target_stage.value}."
            self.logs.append(log_msg)
            print(f"[ORCHESTRATOR] {log_msg}")
            return True
        else:
            log_msg = f"[REJECTED] Unauthorized transition from {current.value} to {target_stage.value}."
            self.logs.append(log_msg)
            print(f"[ORCHESTRATOR] [WARNING] {log_msg}")
            return False

    def get_transition_logs(self) -> List[str]:
        return self.logs
