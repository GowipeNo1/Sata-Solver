import os
import json
import time
from typing import Dict, List, Any, Tuple

class HistoricalTracker:
    """
    Manages loading, saving, delta regression calculating, and optimization health scoring
    for performance histories stored in 'benchmarks/history_database.json'.
    """
    def __init__(self, db_path: str = "benchmarks/history_database.json"):
        self.db_path = db_path
        self._ensure_db_exists()

    def _ensure_db_exists(self):
        """Creates the history database JSON file if missing."""
        dir_name = os.path.dirname(self.db_path)
        if dir_name and not os.path.exists(dir_name):
            os.makedirs(dir_name)
        if not os.path.exists(self.db_path):
            with open(self.db_path, 'w') as f:
                json.dump([], f, indent=4)

    def load_history(self) -> List[Dict[str, Any]]:
        """Loads and returns historical benchmarks logs."""
        try:
            with open(self.db_path, 'r') as f:
                return json.load(f)
        except Exception:
            return []

    def save_run(self, scalability_results: List[Dict[str, Any]], matrix_results: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Calculates health scores, packaging a unified run entry and archiving it.
        Returns the structured run entry dictionary.
        """
        history = self.load_history()
        
        # Calculate optimization health scores for each profile
        scored_profiles = {}
        for res in scalability_results:
            name = res["profile_name"]
            score = self.calculate_health_score(res)
            scored_profiles[name] = {
                "solve_status": res["solve_status"],
                "solve_time_sec": res["solve_time_sec"],
                "variables": res["variables_count"],
                "assertions": res["constraints_count"],
                "branches": res["telemetry"]["branches_explored"],
                "conflicts": res["telemetry"]["conflicts_encountered"],
                "restarts": res["telemetry"].get("restarts", 0),
                "propagation_density": res["telemetry"].get("propagation_density", 0.0),
                "pruning_effectiveness": res["telemetry"].get("pruning_effectiveness", 1.0),
                "sync_integrity": res["sync_integrity"],
                "health_score": score
            }

        run_entry = {
            "run_id": len(history) + 1,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime()),
            "profiles": scored_profiles,
            "matrix_best_config": matrix_results[0] if matrix_results else None
        }
        
        history.append(run_entry)
        with open(self.db_path, 'w') as f:
            json.dump(history, f, indent=4)
            
        return run_entry

    def calculate_health_score(self, run_metrics: Dict[str, Any]) -> float:
        """
        Optimization Health Score:
        SH = 0.4 * Feasibility + 0.2 * PruningEffectiveness + 0.2 * (1 - ConflictDensity) + 0.2 * SyncIntegrity
        Maps standard output metric bounds to 0.0 - 100.0.
        """
        t = run_metrics["telemetry"]
        
        # 1. Feasibility (optimal / feasible status)
        feasibility = 100.0 if run_metrics["solve_status"] in ["OPTIMAL", "FEASIBLE"] else 0.0
        
        # 2. Pruning effectiveness
        pruning = t.get("pruning_effectiveness", 1.0) * 100.0
        
        # 3. Conflict density ratio (ideal is 0, high conflicts is low score)
        conflict_density = t.get("conflict_density_ratio", t.get("conflict_density", 0.0))
        # Clamp conflict density score between 0.0 and 100.0
        conflict_score = max(0.0, min(100.0, (1.0 - conflict_density) * 100.0))
        
        # 4. Sync Integrity Correctness
        sync_score = run_metrics["sync_integrity"] * 100.0
        
        # Unified score calculation
        health_score = (0.4 * feasibility) + (0.2 * pruning) + (0.2 * conflict_score) + (0.2 * sync_score)
        return round(health_score, 2)

    def analyze_regressions(self) -> Dict[str, Any]:
        """
        Compares the last run against the baseline (Run 1 or preceding run)
        to identify regression alerts on branches, conflicts, or solve times.
        """
        history = self.load_history()
        if len(history) < 2:
            return {"has_regression": False, "alerts": []}
            
        current = history[-1]
        baseline = history[0] # Baseline is our original run
        
        alerts = []
        has_regression = False
        
        for profile_name, cur_data in current["profiles"].items():
            if profile_name in baseline["profiles"]:
                base_data = baseline["profiles"][profile_name]
                
                # Check Solve Time Explosion (>15% increase)
                t_base = base_data["solve_time_sec"]
                t_cur = cur_data["solve_time_sec"]
                if t_base > 0:
                    t_delta = (t_cur - t_base) / t_base
                    if t_delta > 0.15:
                        has_regression = True
                        alerts.append(f"[ALARM] Profile '{profile_name}' solve time exploded by {t_delta*100:.1f}% ({t_base:.4f}s -> {t_cur:.4f}s)")
                        
                # Check Branches Increase (>15%)
                b_base = base_data["branches"]
                b_cur = cur_data["branches"]
                if b_base > 0:
                    b_delta = (b_cur - b_base) / b_base
                    if b_delta > 0.15:
                        has_regression = True
                        alerts.append(f"[WARNING] Profile '{profile_name}' branch count increased by {b_delta*100:.1f}% ({b_base} -> {b_cur})")
                        
                # Check Conflicts Increase (>20%)
                c_base = base_data["conflicts"]
                c_cur = cur_data["conflicts"]
                if c_base > 0:
                    c_delta = (c_cur - c_base) / c_base
                    if c_delta > 0.20:
                        has_regression = True
                        alerts.append(f"[WARNING] Profile '{profile_name}' conflict count increased by {c_delta*100:.1f}% ({c_base} -> {c_cur})")

                # Check UNSAT increase / solve state degradation
                if base_data["solve_status"] in ["OPTIMAL", "FEASIBLE"] and cur_data["solve_status"] not in ["OPTIMAL", "FEASIBLE"]:
                    has_regression = True
                    alerts.append(f"[CRITICAL] Profile '{profile_name}' degraded from solved to {cur_data['solve_status']}!")

        return {
            "has_regression": has_regression,
            "alerts": alerts,
            "comparisons": {
                p: {
                    "time_delta_pct": round(((current["profiles"][p]["solve_time_sec"] - baseline["profiles"][p]["solve_time_sec"]) / baseline["profiles"][p]["solve_time_sec"] * 100), 2) if baseline["profiles"][p]["solve_time_sec"] > 0 else 0.0,
                    "branch_delta_pct": round(((current["profiles"][p]["branches"] - baseline["profiles"][p]["branches"]) / baseline["profiles"][p]["branches"] * 100), 2) if baseline["profiles"][p]["branches"] > 0 else 0.0,
                    "conflict_delta_pct": round(((current["profiles"][p]["conflicts"] - baseline["profiles"][p]["conflicts"]) / baseline["profiles"][p]["conflicts"] * 100), 2) if baseline["profiles"][p]["conflicts"] > 0 else 0.0
                }
                for p in current["profiles"].keys() if p in baseline["profiles"]
            }
        }
