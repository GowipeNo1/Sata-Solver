from typing import Dict, List, Any, Optional

class RegressionMetrics:
    """
    Evaluates objective value shifts, Pareto deviation indices, and performance regressions
    relative to a designated baseline profile or across lexicographic steps.
    """
    def __init__(self, current_run: Dict[str, Any], baseline_run: Optional[Dict[str, Any]] = None):
        self.current_run = current_run
        self.baseline_run = baseline_run

    def analyze_lexicographic_deviations(self) -> List[Dict[str, Any]]:
        """
        Analyzes consecutive objective value shifts and verification of locking bounds.
        Returns a list of deviance reports per phase.
        """
        deviations = []
        phases = self.current_run.get("phases", {})
        
        # We can analyze the performance step-by-step
        for phase_name, data in phases.items():
            val = data.get("objective_value")
            status = data.get("status")
            solve_time = data.get("solve_time", 0.0)

            baseline_val = None
            deviation_pct = 0.0
            
            if self.baseline_run:
                baseline_phase = self.baseline_run.get("phases", {}).get(phase_name, {})
                baseline_val = baseline_phase.get("objective_value")
                
                if baseline_val is not None and val is not None:
                    if baseline_val != 0.0:
                        deviation_pct = ((val - baseline_val) / abs(baseline_val)) * 100.0
                    else:
                        deviation_pct = (val - baseline_val) * 100.0

            deviations.append({
                "phase_name": phase_name,
                "status": status,
                "solve_time_sec": solve_time,
                "objective_value": val,
                "baseline_value": baseline_val,
                "deviation_percentage": deviation_pct
            })
            
        return deviations

    def check_for_performance_regression(self, max_solve_time_ratio: float = 1.3) -> Dict[str, Any]:
        """
        Compares total solve times and metrics against a baseline run.
        Alerts if solve time degrades by more than the specified ratio (default 30%).
        """
        if not self.baseline_run:
            return {
                "regression_detected": False,
                "details": "No baseline run provided for regression checking."
            }

        curr_time = self.current_run.get("total_solve_time", 0.0)
        base_time = self.baseline_run.get("total_solve_time", 0.0)

        time_ratio = curr_time / base_time if base_time > 0 else 1.0
        regression_detected = time_ratio > max_solve_time_ratio

        details = f"Total solve time is {curr_time:.4f}s compared to baseline {base_time:.4f}s (Ratio: {time_ratio:.2f}x)"

        # Check metrics shifts
        metric_shifts = {}
        curr_metrics = self.current_run.get("metrics", {})
        base_metrics = self.baseline_run.get("metrics", {})

        for m_key, curr_val in curr_metrics.items():
            if curr_val is not None:
                base_val = base_metrics.get(m_key)
                if base_val is not None:
                    shift = curr_val - base_val
                    metric_shifts[m_key] = {
                        "current": curr_val,
                        "baseline": base_val,
                        "shift": shift
                    }

        return {
            "regression_detected": regression_detected,
            "solve_time_ratio": time_ratio,
            "details": details,
            "metric_shifts": metric_shifts
        }
