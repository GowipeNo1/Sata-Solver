import json
from typing import Dict, Any

class OptimizationDashboard:
    """
    Renders consolidated scheduling telemetry in an interactive, clean, 
    and ASCII-safe console report dashboard, and handles JSON exports.
    """
    def __init__(self, telemetry: Dict[str, Any]):
        self.telemetry = telemetry

    def render_ascii_dashboard(self) -> str:
        """
        Renders the complete ASCII-safe telemetry dashboard as a string.
        Ensures 100% compatibility in Windows environments by avoiding high-unicode/emojis.
        """
        core = self.telemetry.get("core_metrics", {})
        search = self.telemetry.get("search_statistics", {})
        util = self.telemetry.get("utilization_metrics", {})
        phases = self.telemetry.get("phases", {})

        lines = []
        lines.append("=========================================================================================")
        lines.append("                    INSTITUTIONAL SCHEDULER: TELEMETRY OPERATING LAYER")
        lines.append("=========================================================================================")
        lines.append(f"  Timestamp: {self.telemetry.get('timestamp')} | Global Status: {self.telemetry.get('status')}")
        lines.append(f"  Total Solver Wall-Time: {self.telemetry.get('total_solve_time', 0.0):.4f}s")
        lines.append("-----------------------------------------------------------------------------------------")
        
        # 1. Core Scheduling Quality Scores
        lines.append(" [ACADEMIC QUALITY & SCHEDULING QUALITY INDEXES]")
        lines.append(f"   * Cognitive Energy Score  : {core.get('cognitive_energy_score', 0.0):.2f}")
        lines.append(f"   * Student Idle Gaps Count : {core.get('student_idle_gaps', 0)}")
        lines.append(f"   * Student Gap Ratio       : {core.get('student_gap_ratio', 0.0) * 100.0:.2f}% (free/busy scheduled ratio)")
        lines.append(f"   * Faculty Workload StDev  : {core.get('faculty_workload_variance', 0.0):.4f} periods")
        lines.append(f"   * Synchronization Index   : {core.get('synchronization_integrity', 1.0) * 100.0:.2f}% (J-sync alignment)")
        lines.append("-----------------------------------------------------------------------------------------")

        # 2. Room Asset Utilization
        lines.append(" [PHYSICAL ASSET UTILIZATION TRACKER]")
        lines.append(f"   * Average Room Temporal Utilization : {util.get('average_temporal_utilization', 0.0) * 100.0:.2f}% (hours busy)")
        lines.append(f"   * Average Room Spatial Efficiency   : {util.get('average_spatial_utilization', 0.0) * 100.0:.2f}% (seats occupied)")
        lines.append("   * Room Reports Breakdown:")
        
        room_reports = util.get("room_reports", {})
        for r_id, rep in room_reports.items():
            lines.append(
                f"     - Room {r_id:<10} | Type: {rep.get('type'):<10} | Capacity: {rep.get('capacity'):>3} "
                f"| Occupied Hours: {rep.get('occupied_hours'):>2} "
                f"| Temporal: {rep.get('temporal_utilization', 0.0) * 100.0:>5.1f}% "
                f"| Spatial: {rep.get('average_spatial_utilization', 0.0) * 100.0:>5.1f}%"
            )
        lines.append("-----------------------------------------------------------------------------------------")

        # 3. Solver Propagation Statistics
        lines.append(" [CP-SAT SOLVER PERFORMANCE & SEARCH-SPACE ANALYTICS]")
        lines.append(f"   * Explored Decision Nodes : {search.get('branches_explored', 0)}")
        lines.append(f"   * Conflicts Encountered   : {search.get('conflicts_encountered', 0)}")
        lines.append(f"   * Deterministic Time      : {search.get('deterministic_time', 0.0):.4f}")
        lines.append(f"   * Total Propagations      : {search.get('total_propagations', 0)}")
        lines.append(f"     - Integer Propagations  : {search.get('integer_propagations', 0)}")
        lines.append(f"     - Boolean Propagations  : {search.get('boolean_propagations', 0)}")
        lines.append(f"   * Execution Efficiencies:")
        lines.append(f"     - Propagation Rate      : {search.get('propagation_rate_per_sec', 0.0):.1f} props/sec")
        lines.append(f"     - Branching Rate        : {search.get('branching_rate_per_sec', 0.0):.1f} branches/sec")
        lines.append(f"     - Search-Space Density  : {search.get('conflict_density', 0.0):.4f} conflicts/branch")
        lines.append(f"     - Pruning Effectiveness : {search.get('pruning_effectiveness', 0.0) * 100.0:.2f}% (subspace reduction)")
        lines.append("-----------------------------------------------------------------------------------------")

        # 4. Lexicographic Sequential Objective Phases
        if phases:
            lines.append(" [LEXICOGRAPHIC MULTI-PHASE SEQUENCE LOG]")
            lines.append(f"   {'Phase Name':<20} | {'Status':<10} | {'Solve Time':<12} | {'Objective Value':<15}")
            lines.append("   " + "-" * 65)
            for p_name, p_data in phases.items():
                s_time = f"{p_data.get('solve_time', 0.0):.4f}s"
                o_val = str(p_data.get('objective_value')) if p_data.get('objective_value') is not None else "N/A"
                lines.append(f"   {p_name:<20} | {p_data.get('status'):<10} | {s_time:<12} | {o_val:<15}")
        else:
            lines.append(" [OPTIMIZATION OBJECTIVES: NO LEXICOGRAPHIC PHASE LOG RECORDED]")

        lines.append("=========================================================================================")
        return "\n".join(lines)

    def print_ascii_dashboard(self) -> None:
        """Prints the rendered dashboard directly to stdout."""
        print(self.render_ascii_dashboard())

    def export_report(self, filepath: str) -> None:
        """Exports the raw consolidated telemetry dict to a JSON report file."""
        with open(filepath, "w") as f:
            json.dump(self.telemetry, f, indent=4)
        print(f"[TELEMETRY] Consolidated analytics database successfully written to {filepath}")
