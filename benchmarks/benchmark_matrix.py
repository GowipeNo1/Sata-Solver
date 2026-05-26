import itertools
import time
from typing import Dict, List, Any
from ortools.sat.python import cp_model
from benchmarks.scalability_suite import ScalabilitySuite

class BenchmarkMatrix:
    """
    Executes a multi-parameter configuration search (Grid Sweep) against a
    reference dataset profile to identify optimal CP-SAT solver tuning profiles.
    """
    def __init__(self, target_profile: str = "MID"):
        self.target_profile = target_profile
        self.workers_options = [1, 4, 8]
        self.linearization_options = [0, 1, 2]
        self.branching_options = [
            ("AUTOMATIC", cp_model.AUTOMATIC_SEARCH),
            ("PORTFOLIO", cp_model.PORTFOLIO_SEARCH)
        ]

    def execute_grid_search(self) -> List[Dict[str, Any]]:
        """
        Runs the full cross-product of solver parameter configurations.
        Returns a sorted list of run performance logs.
        """
        print(f"\n[MATRIX] Starting configuration grid search against profile: {self.target_profile}...")
        suite = ScalabilitySuite()
        
        results = []
        combinations = list(itertools.product(
            self.workers_options,
            self.linearization_options,
            self.branching_options
        ))
        
        total_runs = len(combinations)
        for idx, (workers, linearization, branching) in enumerate(combinations):
            branching_name, branching_val = branching
            print(f"  [RUN {idx+1}/{total_runs}] Config: workers={workers} | linearization={linearization} | branching={branching_name} ...")
            
            # Construct a parameterized config function to inject into the suite
            def config_fn(params: Any):
                params.num_search_workers = workers
                params.linearization_level = linearization
                params.search_branching = branching_val
                params.cp_model_presolve = True
                
            try:
                res = suite.execute_profile_run(self.target_profile, config_fn)
                t = res["telemetry"]
                
                # Append configuration metadata to the metrics payload
                results.append({
                    "workers": workers,
                    "linearization": linearization,
                    "branching": branching_name,
                    "solve_status": res["solve_status"],
                    "solve_time_sec": res["solve_time_sec"],
                    "branches": t["branches_explored"],
                    "conflicts": t["conflicts_encountered"],
                    "propagation_rate": t["propagation_rate_per_sec"],
                    "pruning_effectiveness": t.get("pruning_effectiveness", 0.0)
                })
            except Exception as e:
                print(f"    [FAILED] Configuration crash: {e}")
                
        # Sort results by solve time ascending (fastest configurations first!)
        results.sort(key=lambda x: x["solve_time_sec"])
        return results

    def get_best_configuration(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Returns the fastest successful configuration."""
        successful = [r for r in results if r["solve_status"] in ["OPTIMAL", "FEASIBLE"]]
        if not successful:
            return {}
        return successful[0]
