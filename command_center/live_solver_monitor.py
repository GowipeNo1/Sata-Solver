from typing import Dict, Any

class LiveSolverMonitor:
    """
    Hooks into the solver execution status to gather real-time performance telemetry
    including solve times, branch count, conflict backtracking, restarts, and time boundaries.
    """
    def __init__(self):
        self.solve_count = 0

    def capture_solver_state(self, solver: Any, elapsed_time_sec: float) -> Dict[str, Any]:
        """
        Extracts execution statistics from the active solver response.
        """
        self.solve_count += 1
        
        # Check if solver has attributes
        num_branches = 0
        num_conflicts = 0
        num_restarts = 0
        
        if hasattr(solver, "NumBranches"):
            num_branches = solver.NumBranches()
        if hasattr(solver, "NumConflicts"):
            num_conflicts = solver.NumConflicts()
        if hasattr(solver, "ResponseProto"):
            proto = solver.ResponseProto()
            if hasattr(proto, "number_of_restarts"):
                num_restarts = proto.number_of_restarts

        metrics = {
            "run_index": self.solve_count,
            "status": solver.StatusName() if hasattr(solver, "StatusName") else "UNKNOWN",
            "elapsed_time_sec": elapsed_time_sec,
            "branches": num_branches,
            "conflicts": num_conflicts,
            "restarts": num_restarts,
            "propagation_density": num_conflicts / num_branches if num_branches > 0 else 0.0
        }
        
        print(f"[SOLVER-MONITOR] Capture #{self.solve_count} compiled. Status: {metrics['status']} | Solve time: {elapsed_time_sec:.4f}s")
        return metrics
