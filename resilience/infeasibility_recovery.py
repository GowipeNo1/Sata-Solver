from ortools.sat.python import cp_model
from typing import Dict, List, Any, Set, Tuple
from scheduler.diagnostics.infeasibility_analyzer import InfeasibilityAnalyzer

class InfeasibilityRecovery:
    """
    Rigorously detects UNSAT cores using CP-SAT assumption literals and
    automatically relaxes conflicting bounds (such as faculty overlaps, room capacities,
    or required class presences) to restore solver feasibility.
    """
    def __init__(self, analyzer: InfeasibilityAnalyzer):
        self.analyzer = analyzer

    def extract_unsat_core_variables(self, solver: cp_model.CpSolver) -> List[Any]:
        """
        Retrieves the list of registered assumption variables that are part of the UNSAT core.
        """
        unsat_indices = set(solver.SufficientAssumptionsForInfeasibility())
        core_vars = []
        for var in self.analyzer.get_assumptions():
            if var.Index() in unsat_indices:
                core_vars.append(var)
        return core_vars

    def perform_automatic_relaxation(
        self,
        model: cp_model.CpModel,
        solver: cp_model.CpSolver,
        time_limit_sec: float = 5.0
    ) -> Tuple[int, List[Dict[str, Any]]]:
        """
        Automatically identifies conflicting constraints in the UNSAT core and relaxes them.
        Returns a tuple of (new_solver_status, list_of_relaxed_constraint_explanations).
        """
        print("[INFEASIBILITY-RECOVERY] Analyzing infeasible state to resolve conflict core...")
        
        # 1. Run diagnostic analyzer to parse conflict reasons
        diagnostics = self.analyzer.analyze(solver)
        core_vars = self.extract_unsat_core_variables(solver)
        
        print(f"  [CORE] Extracted UNSAT core containing {len(core_vars)} conflicting assumptions.")
        
        # 2. Relax conflicting constraints
        # To relax them in CP-SAT, we create a new model proto copy or we simply disable the
        # conflicting assumptions by adding constraints that force them to False.
        # When an assumption is forced to False, any constraint tied to it via OnlyEnforceIf(var) is deactivated!
        relaxed_explanations = []
        for var in core_vars:
            # Force the assumption to False to disable the constraint
            model.Add(var == 0)
            
            # Record what was relaxed using the registered metadata
            var_idx = var.Index()
            if var_idx in self.analyzer.assumption_meta:
                meta = self.analyzer.assumption_meta[var_idx]
                relaxed_explanations.append(meta)
                print(f"  [RELAXED] Deactivated constraint: {meta['category']} | Details: {meta['metadata']}")

        # 3. Clear all assumptions in the model proto so they don't force them to True anymore
        model.Proto().assumptions.clear()
        
        # 4. Add the remaining non-conflicting assumptions back to the model as active assumptions (True)
        remaining_assumptions = []
        for var in self.analyzer.get_assumptions():
            if var not in core_vars:
                remaining_assumptions.append(var)
                
        if remaining_assumptions:
            model.AddAssumptions(remaining_assumptions)
            
        print(f"  [RE-SOLVE] Re-initiating solver with {len(remaining_assumptions)} active assumptions...")
        
        # 5. Solve the relaxed model
        solver.parameters.max_time_in_seconds = time_limit_sec
        new_status = solver.Solve(model)
        
        print(f"  [RE-SOLVE-STATUS] Status: {solver.StatusName(new_status)}")
        return new_status, relaxed_explanations
