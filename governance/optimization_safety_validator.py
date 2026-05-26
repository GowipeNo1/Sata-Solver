from typing import Dict, Any, List, Tuple
from benchmarks.historical_tracker import HistoricalTracker

class OptimizationSafetyValidator:
    """
    Executes pre-commit performance safety validation checks.
    Asserts that the latest solve run does not violate structural baseline regression thresholds:
    - Solve times must not degrade by > 15% (absolute difference > 50ms).
    - Branch counts must not degrade by > 15%.
    - Conflicts must not degrade by > 20%.
    """
    def __init__(self):
        self.tracker = HistoricalTracker()

    def validate_performance_safety(self) -> Tuple[bool, List[str]]:
        """
        Extracts recent historical benchmarking data and asserts performance thresholds.
        """
        is_safe = True
        warnings = []

        history = self.tracker.load_history()
        if len(history) < 2:
            print("[SAFETY-VALIDATOR] Insufficient historical runs database to perform regression validation.")
            return True, []

        latest = history[-1]
        baseline = history[0]

        for p_name, cur_data in latest["profiles"].items():
            if p_name in baseline["profiles"]:
                base_data = baseline["profiles"][p_name]

                # 1. Solve Time Check (< 15% degradation, ignore < 50ms differences)
                t_base = base_data["solve_time_sec"]
                t_cur = cur_data["solve_time_sec"]
                if t_base > 0:
                    t_delta = (t_cur - t_base) / t_base
                    if t_delta > 0.15 and (t_cur - t_base) > 0.05:
                        is_safe = False
                        warnings.append(f"Solve time for '{p_name}' degraded by {t_delta*100:.1f}% ({t_base:.4f}s -> {t_cur:.4f}s)")

                # 2. Branches Check (< 15% degradation)
                b_base = base_data["branches"]
                b_cur = cur_data["branches"]
                if b_base > 0:
                    b_delta = (b_cur - b_base) / b_base
                    if b_delta > 0.15:
                        is_safe = False
                        warnings.append(f"Branch count for '{p_name}' increased by {b_delta*100:.1f}% ({b_base} -> {b_cur})")

                # 3. Conflicts Check (< 20% degradation)
                c_base = base_data["conflicts"]
                c_cur = cur_data["conflicts"]
                if c_base > 0:
                    c_delta = (c_cur - c_base) / c_base
                    if c_delta > 0.20:
                        is_safe = False
                        warnings.append(f"Conflict count for '{p_name}' increased by {c_delta*100:.1f}% ({c_base} -> {c_cur})")

        if is_safe:
            print("[SAFETY-VALIDATOR] Performance safety check: 100% compliant with baseline regression limits.")
        else:
            print("[SAFETY-VALIDATOR] [WARNING] Performance regression checks failed!")

        return is_safe, warnings
