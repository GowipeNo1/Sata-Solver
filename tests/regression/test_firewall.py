import os
import json
import pytest
from benchmarks.historical_tracker import HistoricalTracker

def test_regression_protection_firewall():
    """
    Continuous Regression Firewall:
    Loads historical benchmarks from 'history_database.json' and verifies that
    the latest run does not violate performance regression thresholds:
    - Solve times must not explode by > 15% compared to baseline.
    - Branch counts must not degrade by > 15% compared to baseline.
    - Backtracking conflicts must not increase by > 20% compared to baseline.
    """
    tracker = HistoricalTracker()
    history = tracker.load_history()
    
    # If history database has fewer than 2 runs, we cannot perform delta regression checks
    if len(history) < 2:
        pytest.skip("Insufficient historical benchmarking logs to perform delta regression comparisons.")
        
    latest = history[-1]
    baseline = history[0]
    
    regression_warnings = []
    
    for profile_name, cur_data in latest["profiles"].items():
        if profile_name in baseline["profiles"]:
            base_data = baseline["profiles"][profile_name]
            
            # 1. Solve Time Delta Verification (< 15% degradation allowed, ignore if absolute difference is < 50ms)
            t_base = base_data["solve_time_sec"]
            t_cur = cur_data["solve_time_sec"]
            if t_base > 0:
                t_delta = (t_cur - t_base) / t_base
                if t_delta > 0.15 and (t_cur - t_base) > 0.05:
                    regression_warnings.append(
                        f"Solve time for '{profile_name}' degraded by {t_delta*100:.1f}% ({t_base:.4f}s -> {t_cur:.4f}s)"
                    )
                    
            # 2. Branches Delta Verification (< 15% degradation allowed)
            b_base = base_data["branches"]
            b_cur = cur_data["branches"]
            if b_base > 0:
                b_delta = (b_cur - b_base) / b_base
                if b_delta > 0.15:
                    regression_warnings.append(
                        f"Branch count for '{profile_name}' increased by {b_delta*100:.1f}% ({b_base} -> {b_cur})"
                    )
                    
            # 3. Conflicts Delta Verification (< 20% degradation allowed)
            c_base = base_data["conflicts"]
            c_cur = cur_data["conflicts"]
            if c_base > 0:
                c_delta = (c_cur - c_base) / c_base
                if c_delta > 0.20:
                    regression_warnings.append(
                        f"Conflict count for '{profile_name}' increased by {c_delta*100:.1f}% ({c_base} -> {c_cur})"
                    )

            # 4. Success State degradation
            if base_data["solve_status"] in ["OPTIMAL", "FEASIBLE"] and cur_data["solve_status"] not in ["OPTIMAL", "FEASIBLE"]:
                regression_warnings.append(
                    f"Profile '{profile_name}' degraded from solved state to UNKNOWN/INFEASIBLE!"
                )

    # If any regression limits were violated, fail the test suite with detailed alarm logs!
    if regression_warnings:
        assert False, "⚠️ PERFORMANCE REGRESSION DETECTED! ⚠️\n" + "\n".join(regression_warnings)
