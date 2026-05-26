from typing import Dict, Any, List

class DeploymentConfidenceTracker:
    """
    Evaluates final deployment readiness rating.
    Combines optimization stability, room pressures, cohort drifts, and faculty fatigue complaints
    into a unified Readiness Score (0-100%).
    """
    def __init__(self):
        pass

    def evaluate_readiness(
        self,
        solver_health: float,
        sync_integrity: float,
        room_utilization: float,
        alerts_count: int
    ) -> float:
        """
        Calculates the composite Deployment Confidence/Readiness Score (0-100%):
        - Solver Health (weight 30%)
        - Synchronization Integrity (weight 35%)
        - Room Utilization (optimal between 40-75%, penalized if >80%, weight 15%)
        - Active Alerts Penalty (drops by 5% per alert, weight 20%)
        """
        health_term = (solver_health / 100.0) * 30.0
        sync_term = sync_integrity * 35.0
        
        # Room utilization term (15% max)
        if room_utilization > 0.85:
            room_term = 5.0 # penalized
        elif room_utilization > 0.75:
            room_term = 10.0
        else:
            room_term = 15.0

        alert_term = max(0.0, 20.0 - (alerts_count * 5.0))

        confidence = health_term + sync_term + room_term + alert_term
        return round(max(0.0, min(100.0, confidence)), 2)
