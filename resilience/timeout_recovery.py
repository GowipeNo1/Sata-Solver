from ortools.sat.python import cp_model
from typing import Dict, Any, List

class TimeoutRecovery:
    """
    Handles automatic relaxation of model constraints and parameters when solver
    reaches execution time limits (timeouts).
    Allows lexicographic constraint threshold relaxation and solver presets tuning.
    """
    def __init__(self, fallback_tolerance_multiplier: float = 2.0):
        self.fallback_tolerance_multiplier = fallback_tolerance_multiplier

    def apply_fast_solver_presets(self, parameters: Any):
        """
        Switches the CP-SAT solver parameters to high-speed mode:
        1. Reduce portfolio search workers to 4.
        2. Set LP linearization level to 1 (faster bounds computations).
        3. Keep symmetry level to 1.
        4. Enable aggressive pre-solver simplification.
        """
        print("[TIMEOUT-RECOVERY] Applying fast-preset parameter overrides to solver...")
        parameters.num_search_workers = 4
        parameters.linearization_level = 1
        parameters.symmetry_level = 1
        parameters.cp_model_presolve = True

    def relax_lexicographic_phases(self, phases: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Relaxes the locking tolerance of each lexicographic phase by the fallback multiplier.
        For example, if tolerance was 0.05 (5%), it increases to 0.10 (10%) to expand the search space.
        """
        print("[TIMEOUT-RECOVERY] Relaxing lexicographic locking tolerances...")
        relaxed_phases = []
        for phase in phases:
            new_phase = dict(phase)
            if "tolerance" in phase:
                old_tol = phase["tolerance"]
                new_tol = old_tol * self.fallback_tolerance_multiplier
                new_phase["tolerance"] = new_tol
                print(f"  > Phase '{phase['name']}': relaxed tolerance from {old_tol} to {new_tol}")
            relaxed_phases.append(new_phase)
        return relaxed_phases
