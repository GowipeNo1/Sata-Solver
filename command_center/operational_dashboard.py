from typing import Dict, Any, List

class OperationalDashboard:
    """
    Centralized administrative dashboard console. Renders aggregated telemetry, Alerts count,
    restarts, room pressure indices, and deployment readiness rating inside a beautiful ASCII dashboard.
    """
    def __init__(self, calendar_id: str):
        self.calendar_id = calendar_id

    def print_ascii_dashboard(
        self,
        solver_status: str,
        solve_time_sec: float,
        solver_health_score: float,
        sync_integrity_score: float,
        room_utilization: float,
        alerts_list: List[Dict[str, Any]],
        confidence_score: float
    ) -> str:
        """Renders the comprehensive Command Center Dashboard in ASCII."""
        def make_bar(pct: float, width: int = 20) -> str:
            filled = int((pct / 100.0) * width)
            filled = max(0, min(width, filled))
            return "#" * filled + "-" * (width - filled)

        # Format alerts
        alerts_str = ""
        if not alerts_list:
            alerts_str = "  > [PASS] Zero active alerts detected. Institutional boundaries are safe."
        else:
            for idx, a in enumerate(alerts_list[:3]):
                alerts_str += f"  > [{a['level']}] {a['category']}: {a['message']}\n"
            if len(alerts_list) > 3:
                alerts_str += f"  > ... and {len(alerts_list) - 3} more critical alerts."

        dashboard = f"""
==========================================================================
         ===  INSTITUTIONAL SCHEDULER OPERATIONAL COMMAND CENTER  ===         
==========================================================================
  Calendar ID: {self.calendar_id:15} | Active Target Status: {solver_status:15}
  Solver Wall Solve Time: {solve_time_sec:6.4f}s
--------------------------------------------------------------------------
  > Optimization Solver Health:  {solver_health_score:5.1f}% | [{make_bar(solver_health_score)}]
  > Synchronization Integrity:    {sync_integrity_score*100:5.1f}% | [{make_bar(sync_integrity_score*100)}]
  > Room Capacity Utilization:    {room_utilization*100:5.1f}% | [{make_bar(room_utilization*100)}]
  > Overall Deployment Readiness: {confidence_score:5.1f}% | [{make_bar(confidence_score)}]
--------------------------------------------------------------------------
  === ACTIVE INSTITUTIONAL ALERTS ===
{alerts_str.rstrip()}
--------------------------------------------------------------------------
  Rollout Recommendation: {"SECURE FOR FULL ROLLOUT" if confidence_score >= 80.0 else "LOCK & RESCHEDULE REQUIRED"}
==========================================================================
"""
        return dashboard
