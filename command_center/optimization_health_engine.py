from typing import List, Dict, Any

class OptimizationHealthEngine:
    """
    Measures optimization convergence health and drift.
    Analyzes solve phases progression, restarted search nodes, and objective values
    to detect if optimization performance is degrading or stable.
    """
    def __init__(self):
        self.health_history: List[Dict[str, Any]] = []

    def evaluate_optimization_health(self, telemetry: Dict[str, Any]) -> float:
        """
        Calculates a composite Solver Health Score (0-100%):
        - Status must be FEASIBLE/OPTIMAL (drops by 50% if INFEASIBLE/UNKNOWN).
        - Backtracking Conflicts penalty (drops by 1% per 10 conflicts, max 20%).
        - Restart frequency penalty (drops by 0.5% per restart, max 10%).
        """
        score = 100.0
        
        status = telemetry.get("status", "UNKNOWN")
        if status not in ["OPTIMAL", "FEASIBLE"]:
            score -= 50.0

        conflicts = telemetry.get("conflicts", 0)
        conflict_penalty = min(20.0, (conflicts / 10.0))
        score -= conflict_penalty

        restarts = telemetry.get("restarts", 0)
        restart_penalty = min(10.0, (restarts * 0.5))
        score -= restart_penalty

        final_score = max(0.0, min(100.0, score))
        print(f"[HEALTH-ENGINE] Calculated Solver Health Score: {final_score:.1f}%")
        return final_score
