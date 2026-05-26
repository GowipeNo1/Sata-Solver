import json
from ortools.sat.python import cp_model
from typing import Dict, List, Any

class DiagnosticsExplainer:
    """
    Solver explanation layer to extract reasons for infeasibility or assignment decisions.
    """
    def __init__(self, model: cp_model.CpModel):
        self.model = model
        self.assumptions: List[cp_model.IntVar] = []
        self.assumption_map: Dict[int, str] = {}
        
    def add_assumption(self, variable: cp_model.IntVar, description: str):
        """Adds a boolean variable as an assumption for the solver."""
        self.assumptions.append(variable)
        self.assumption_map[variable.Index()] = description
        
    def extract_unsat_core(self, solver: cp_model.CpSolver) -> List[str]:
        """
        If the model is INFEASIBLE, extracts the exact core of conflicting assumptions.
        Requires solver.SolveWithAssumptions(model, assumptions) to have been called.
        """
        conflicts = []
        unsat_core = solver.SufficientAssumptionsForInfeasibility()
        for idx in unsat_core:
            if idx in self.assumption_map:
                conflicts.append(self.assumption_map[idx])
        return conflicts
        
    def export_conflict_graph(self, filepath: str, conflicts: List[str]):
        """Exports the conflict pressure points to a JSON file."""
        payload = {
            "status": "INFEASIBLE",
            "reasons": conflicts,
            "recommendation": "Relax the soft constraints tied to these assumptions."
        }
        with open(filepath, 'w') as f:
            json.dump(payload, f, indent=4)
