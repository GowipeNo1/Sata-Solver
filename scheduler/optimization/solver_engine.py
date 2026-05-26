import time
from ortools.sat.python import cp_model
from typing import Dict, List, Tuple, Any, Optional

def configure_hardened_parameters(parameters: Any):
    """
    Applies production performance-hardening presets to CP-SAT solver parameters:
    1. Multi-threaded portfolio search (8 concurrent workers).
    2. High-intensity LP linearization (Level 2) for strong relaxed bounds.
    3. Maximum symmetry breaking (Level 2) to reduce permuted paths.
    4. Diverse portfolio branching choices.
    5. Active pre-solver simplification.
    """
    parameters.num_search_workers = 8
    parameters.linearization_level = 2
    parameters.symmetry_level = 2
    parameters.search_branching = cp_model.PORTFOLIO_SEARCH
    parameters.cp_model_presolve = True

class LexicographicSolver:
    """
    Orchestrates the multi-phase CP-SAT optimization.
    Enables lexicographic optimization by progressively locking previous phase
    objective scores within custom tolerance ratios.
    """
    def __init__(self, model: cp_model.CpModel):
        self.model = model
        self.solver = cp_model.CpSolver()
        configure_hardened_parameters(self.solver.parameters)
        self.solver.parameters.max_time_in_seconds = 10.0
        self.solver.parameters.log_search_progress = False

    def optimize(self, phases: List[Dict[str, Any]]) -> Tuple[int, Dict[str, Any]]:
        """
        Executes lexicographic optimization.
        `phases` should define the objective, direction ('minimize'/'maximize'), and tolerance.
        Returns the final solver status index and a dictionary of telemetry results.
        """
        last_status = cp_model.UNKNOWN
        telemetry = {}
        
        for idx, phase in enumerate(phases):
            phase_name = phase["name"]
            print(f"[LEXICOGRAPHIC] Starting Phase {idx + 1}: {phase_name}...")
            
            # 1. Clear previous objectives and bind current phase objective expression
            if "objective" in phase:
                obj_expr = phase["objective"]
                if phase["direction"] == "maximize":
                    self.model.Maximize(obj_expr)
                else:
                    self.model.Minimize(obj_expr)

            # 2. Run solve phase
            start_time = time.perf_counter()
            status = self.solver.Solve(self.model)
            solve_time = time.perf_counter() - start_time
            
            # Robust Fallback Recovery:
            # If the model is returned as invalid (often due to hints containing values that violate
            # new objective bounds or domain limits), we clear all hints and retry solving without them!
            if status == cp_model.MODEL_INVALID:
                print("  [WARNING] Model returned invalid (likely hint domain conflict). Clearing hints and retrying...")
                try:
                    empty_model = cp_model.CpModel()
                    self.model.Proto().solution_hint.copy_from(empty_model.Proto().solution_hint)
                except Exception:
                    pass
                start_time = time.perf_counter()
                status = self.solver.Solve(self.model)
                solve_time = time.perf_counter() - start_time

            last_status = status
            print(f"  Status: {self.solver.StatusName(status)} | Solve Time: {solve_time:.4f}s")
            
            if status in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
                obj_val = self.solver.ObjectiveValue()
                print(f"  Objective value: {obj_val}")
                
                # Record metrics
                telemetry[phase_name] = {
                    "status": self.solver.StatusName(status),
                    "solve_time": solve_time,
                    "objective_value": obj_val
                }

                # Lock this objective score for all future phases with custom tolerance
                if "objective" in phase:
                    tolerance = phase.get("tolerance", 0.0)
                    if phase["direction"] == "maximize":
                        # Lock bound: score >= optimal - abs(optimal) * tolerance
                        lock_val = int(obj_val - abs(obj_val) * tolerance)
                        self.model.Add(obj_expr >= lock_val)
                        print(f"  [LOCKED] Objective '{phase_name}' forced >= {lock_val} (Tolerance: {tolerance})")
                    else:
                        # Lock bound: score <= optimal + abs(optimal) * tolerance
                        lock_val = int(obj_val + abs(obj_val) * tolerance)
                        self.model.Add(obj_expr <= lock_val)
                        print(f"  [LOCKED] Objective '{phase_name}' forced <= {lock_val} (Tolerance: {tolerance})")

                # 3. Dynamic Solution Hinting
                # Warm-start subsequent phases using the current solution vector
                response = self.solver.ResponseProto()
                if response.solution:
                    # Bulletproof clearing of repeated fields in OR-Tools wrappers using copy_from
                    try:
                        empty_model = cp_model.CpModel()
                        self.model.Proto().solution_hint.copy_from(empty_model.Proto().solution_hint)
                    except Exception:
                        pass
                    
                    hinted_count = 0
                    for var_idx in range(len(self.model.Proto().variables)):
                        if var_idx < len(response.solution):
                            var_proto = self.model.Proto().variables[var_idx]
                            name = var_proto.name
                            # Only hint core decision variables (starts, occupancy, room assignments)
                            if name and any(prefix in name for prefix in ["THEORY_", "LAB_", "JOINT_", "ELECTIVE_", "room_", "occ_"]):
                                self.model.Proto().solution_hint.vars.append(var_idx)
                                self.model.Proto().solution_hint.values.append(response.solution[var_idx])
                                hinted_count += 1
                    print(f"  [HINTS] Seeded {hinted_count} decision variables as warm-start hints.")
            else:
                print(f"[CRITICAL] Phase {idx + 1} ({phase_name}) failed! Solver Status: {self.solver.StatusName(status)}")
                telemetry[phase_name] = {
                    "status": self.solver.StatusName(status),
                    "solve_time": solve_time,
                    "objective_value": None
                }
                break

        return last_status, telemetry
