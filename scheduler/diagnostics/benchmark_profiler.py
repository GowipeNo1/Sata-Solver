import time
from typing import Dict, Any
from ortools.sat.python import cp_model

class BenchmarkProfiler:
    """
    Programmatically extracts search-space, branch, conflict, and propagation
    metrics directly from the CP-SAT CpSolver response protobuf to validate scalability.
    """
    def __init__(self, solver: cp_model.CpSolver):
        self.solver = solver

    def profile(self, wall_time: float) -> Dict[str, Any]:
        """
        Profiles the solver execution run.
        Returns a dictionary of high-precision search-space and search performance metrics.
        """
        response = self.solver.ResponseProto()
        
        # 1. Retrieve raw search-space properties from protobuf response
        num_branches = getattr(response, "num_branches", 0)
        num_conflicts = getattr(response, "num_conflicts", 0)
        num_int_propagations = getattr(response, "num_integer_propagations", 0)
        num_bool_propagations = getattr(response, "num_boolean_propagations", 0)
        num_restarts = getattr(response, "num_restarts", 0)
        deterministic_time = getattr(response, "deterministic_time", 0.0)
        
        # 2. Compute propagation and branching efficiencies
        total_propagations = num_int_propagations + num_bool_propagations
        propagation_rate = total_propagations / wall_time if wall_time > 0 else 0.0
        branching_rate = num_branches / wall_time if wall_time > 0 else 0.0
        conflict_density = num_conflicts / num_branches if num_branches > 0 else 0.0
        propagation_density = total_propagations / num_branches if num_branches > 0 else 0.0
        restart_frequency = num_restarts / wall_time if wall_time > 0 else 0.0

        return {
            "status": self.solver.StatusName(response.status),
            "wall_time": wall_time,
            "deterministic_time": deterministic_time,
            "branches_explored": num_branches,
            "conflicts_encountered": num_conflicts,
            "restarts": num_restarts,
            "restart_frequency_per_sec": restart_frequency,
            "integer_propagations": num_int_propagations,
            "boolean_propagations": num_bool_propagations,
            "total_propagations": total_propagations,
            "propagation_rate_per_sec": propagation_rate,
            "branching_rate_per_sec": branching_rate,
            "conflict_density_ratio": conflict_density,
            "propagation_density": propagation_density,
            "pruning_effectiveness": 1.0 - conflict_density if conflict_density <= 1.0 else 0.0
        }
