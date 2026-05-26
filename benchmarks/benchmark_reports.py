from typing import Dict, List, Any
import os

class BenchmarkReports:
    """
    Renders comparative Markdown performance logs, detailed trend summaries,
    and terminal-friendly ASCII dashboards representing historical solver metrics.
    """
    def __init__(self, history: List[Dict[str, Any]]):
        self.history = history

    def compile_markdown_report(self) -> str:
        """
        Generates a consolidated comparative Markdown report summarizing scalability
        and historical trends.
        """
        if not self.history:
            return "# Benchmark Report\n\nNo historical logs found."
            
        latest = self.history[-1]
        baseline = self.history[0]
        
        md = []
        md.append("# CP-SAT Optimization Infrastructure Sizing & Telemetry Report")
        md.append(f"\n- **Run ID:** #{latest['run_id']}")
        md.append(f"- **Timestamp:** {latest['timestamp']}")
        md.append("\n## 📊 Scalability & Solver Metrics Dashboard")
        md.append("\n| Sizing Profile | Solve Status | Solve Time | Branches | Conflicts | Restarts | Health Score |")
        md.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: |")
        
        for name, profile in latest["profiles"].items():
            time_str = f"{profile['solve_time_sec']:.4f}s"
            md.append(f"| **{name}** | `{profile['solve_status']}` | {time_str} | {profile['branches']} | {profile['conflicts']} | {profile['restarts']} | **{profile['health_score']:.1f}%** |")
            
        md.append("\n---\n")
        md.append("## 📈 Historical Regression Trends (Delta Baseline)")
        md.append("\n| Profile | Solve Time % | Branches % | Conflicts % | Health Delta |")
        md.append("| :--- | :---: | :---: | :---: | :---: |")
        
        for name, cur_profile in latest["profiles"].items():
            if name in baseline["profiles"]:
                base_profile = baseline["profiles"][name]
                
                # Deltas
                t_base = base_profile["solve_time_sec"]
                t_delta = ((cur_profile["solve_time_sec"] - t_base) / t_base * 100) if t_base > 0 else 0.0
                
                b_base = base_profile["branches"]
                b_delta = ((cur_profile["branches"] - b_base) / b_base * 100) if b_base > 0 else 0.0
                
                c_base = base_profile["conflicts"]
                c_delta = ((cur_profile["conflicts"] - c_base) / c_base * 100) if c_base > 0 else 0.0
                
                h_delta = cur_profile["health_score"] - base_profile["health_score"]
                
                t_str = f"{'+' if t_delta > 0 else ''}{t_delta:.1f}%"
                b_str = f"{'+' if b_delta > 0 else ''}{b_delta:.1f}%"
                c_str = f"{'+' if c_delta > 0 else ''}{c_delta:.1f}%"
                h_str = f"{'+' if h_delta > 0 else ''}{h_delta:.1f}%"
                
                md.append(f"| **{name}** | {t_str} | {b_str} | {c_str} | **{h_str}** |")
                
        return "\n".join(md)

    def render_ascii_dashboard(self) -> str:
        """
        Renders a stunning terminal-friendly ASCII performance dashboard,
        drawing sparkline bars representing branches and solve-time histories.
        """
        if not self.history:
            return "[DASHBOARD] Empty history database."
            
        latest = self.history[-1]
        
        dashboard = []
        dashboard.append("==========================================================================")
        dashboard.append("         ===  INSTITUTIONAL SCHEDULER PERFORMANCE LABORATORY  ===         ")
        dashboard.append("==========================================================================")
        dashboard.append(f"  Run Sequence: #{latest['run_id']:<3} | Ingest Timestamp: {latest['timestamp']} ")
        dashboard.append("--------------------------------------------------------------------------")
        
        for name, profile in latest["profiles"].items():
            # Get historical sparkline for health score of this profile
            history_scores = []
            for run in self.history:
                if name in run["profiles"]:
                    history_scores.append(run["profiles"][name]["health_score"])
            
            sparkline = self._generate_ascii_sparkline(history_scores)
            
            dashboard.append(f"  > Sizing Profile: {name:<14} | Health Score: {profile['health_score']:>5.1f}% [{sparkline}]")
            dashboard.append(f"    - Status: {profile['solve_status']:<10} | Solve Time: {profile['solve_time_sec']:>7.4f}s | Restart Freq: {profile['restarts']:>4} counts")
            dashboard.append(f"    - Branches: {profile['branches']:<8} | Conflicts: {profile['conflicts']:<8} | Prop Density: {profile['propagation_density']:>6.1f} /br")
            dashboard.append("--------------------------------------------------------------------------")
            
        if latest.get("matrix_best_config"):
            c = latest["matrix_best_config"]
            dashboard.append("  * OPTIMAL TUNING PROFILE CONVERGENCE")
            dashboard.append(f"    Best Config: workers={c['workers']} | linearization={c['linearization']} | branching={c['branching']}")
            dashboard.append(f"    Performance: solve_time={c['solve_time_sec']:.4f}s | branches={c['branches']} | conflicts={c['conflicts']}")
            dashboard.append("==========================================================================\n")
            
        return "\n".join(dashboard)

    def _generate_ascii_sparkline(self, data: List[float]) -> str:
        """Generates simple visual bars (e.g. ▄▅▆▇█) representing historical values."""
        if not data:
            return ""
        if len(data) == 1:
            return "@"
            
        min_v = min(data)
        max_v = max(data)
        rng = max_v - min_v
        
        bars = [".", ".", "-", "=", "+", "*", "#", "%", "@"]
        spark = []
        
        for val in data:
            if rng == 0:
                idx = 4 # Middle bar if constant
            else:
                idx = int((val - min_v) / rng * (len(bars) - 1))
            spark.append(bars[idx])
            
        return "".join(spark)
