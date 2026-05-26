from typing import Dict, Any, List

class PilotMetricsTracker:
    """
    Tracks and aggregates pilot deployment metrics to evaluate readiness and rollout stability.
    Computes HOD overrides, faculty correction frequency, stability indicators, and composite confidence score.
    Renders an ASCII-art metrics dashboard.
    """
    def __init__(self):
        self.metrics_history: List[Dict[str, Any]] = []

    def calculate_readiness_score(
        self,
        approval_rate: float,
        complaints_count: int,
        overrides_count: int,
        unlocked_slots_count: int = 0
    ) -> float:
        """
        Calculates a composite Readiness Score (0-100%):
        - Approval Rate (weight 40%)
        - Faculty Complaints penalty (drops by 5% per complaint, weight 30%)
        - HOD Overrides penalty (drops by 2% per override, weight 20%)
        - Reschedule Density stability (drops by 2% per unlocked period, weight 10%)
        """
        # Score terms
        app_term = approval_rate * 40.0
        
        complaint_penalty = max(0.0, 30.0 - (complaints_count * 5.0))
        override_penalty = max(0.0, 20.0 - (overrides_count * 2.0))
        stability_penalty = max(0.0, 10.0 - (unlocked_slots_count * 2.0))

        score = app_term + complaint_penalty + override_penalty + stability_penalty
        return round(max(0.0, min(100.0, score)), 2)

    def print_ascii_pilot_dashboard(
        self,
        calendar_id: str,
        stage_name: str,
        approval_rate: float,
        complaints_count: int,
        overrides_count: int,
        readiness_score: float
    ) -> str:
        """Renders the Pilot Deployment rollout dashboard in standard ASCII."""
        def make_bar(pct: float, width: int = 20) -> str:
            filled = int((pct / 100.0) * width)
            filled = max(0, min(width, filled))
            return "#" * filled + "-" * (width - filled)

        dashboard = f"""
==========================================================================
         ===   CONTROLLED PILOT ROLLOUT READINESS STATUS PANEL   ===         
==========================================================================
  Calendar ID: {calendar_id:15} | Rollout Stage: {stage_name:20}
--------------------------------------------------------------------------
  > Department HOD Approvals:     {approval_rate*100:5.1f}% | [{make_bar(approval_rate*100)}]
  > Active Overrides Registered:  {overrides_count:5d}  | (Total manual constraint locks)
  > Faculty Burnout Complaints:   {complaints_count:5d}  | (Fatigue alerts / comfort polls)
  > Deployment Readiness Score:   {readiness_score:5.1f}% | [{make_bar(readiness_score)}]
--------------------------------------------------------------------------
  Rollout Health: {"STABLE & SECURE" if readiness_score >= 80.0 else "WARNING: CORRECTIONS REQ"}
==========================================================================
"""
        return dashboard
