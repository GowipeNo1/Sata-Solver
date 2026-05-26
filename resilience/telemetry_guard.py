import json
import os
from typing import Dict, List, Any

class TelemetryGuard:
    """
    Isolates metrics collection and secures telemetry records against corrupted runs.
    Logs and calculates recovery success rates, fallback frequency, degraded solve quality,
    and composite resilience effectiveness metrics.
    """
    def __init__(self, filepath: str = "resilience_telemetry.json"):
        self.filepath = os.path.abspath(filepath)
        self._ensure_file_exists()

    def _ensure_file_exists(self):
        if not os.path.exists(self.filepath):
            with open(self.filepath, 'w', encoding='utf-8') as f:
                json.dump([], f)

    def log_run(
        self,
        profile_name: str,
        initial_status: str,
        final_status: str,
        solve_time_sec: float,
        activated_recovery: bool,
        recovery_method: str = "NONE",
        degraded_quality: float = 1.0,
        success: bool = True
    ) -> Dict[str, Any]:
        """
        Logs a solver attempt including resilience and recovery metrics.
        Returns the logged record.
        """
        record = {
            "profile_name": profile_name,
            "initial_status": initial_status,
            "final_status": final_status,
            "solve_time_sec": solve_time_sec,
            "activated_recovery": activated_recovery,
            "recovery_method": recovery_method,
            "degraded_quality": degraded_quality,
            "success": success
        }

        try:
            records = self.load_all_records()
            records.append(record)
            with open(self.filepath, 'w', encoding='utf-8') as f:
                json.dump(records, f, indent=4)
            print(f"[TELEMETRY-GUARD] Recovery metric logged successfully to {self.filepath}")
        except Exception as e:
            print(f"[TELEMETRY-GUARD] [WARNING] Failed to write telemetry record: {e}")

        return record

    def load_all_records(self) -> List[Dict[str, Any]]:
        """Loads all logged telemetry records from disk safely."""
        self._ensure_file_exists()
        try:
            with open(self.filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"[TELEMETRY-GUARD] [ERROR] Failed to read telemetry file: {e}")
            return []

    def get_resilience_metrics(self) -> Dict[str, Any]:
        """
        Computes composite resilience metrics across all logged records:
        - Timeout Frequency
        - Recovery Success Rate
        - Average Degraded Solve Quality
        - Overall Resilience Effectiveness
        """
        records = self.load_all_records()
        if not records:
            return {
                "total_runs": 0,
                "timeout_frequency_pct": 0.0,
                "recovery_success_rate_pct": 0.0,
                "avg_degraded_quality_pct": 0.0,
                "resilience_effectiveness_pct": 0.0
            }

        total_runs = len(records)
        timeouts = sum(1 for r in records if r["activated_recovery"] and r["recovery_method"] in ["TIMEOUT_RELAXATION", "DEGRADED_FALLBACK"])
        recovery_attempts = sum(1 for r in records if r["activated_recovery"])
        successful_recoveries = sum(1 for r in records if r["activated_recovery"] and r["success"])
        
        sum_quality = sum(r["degraded_quality"] for r in records)
        avg_quality = sum_quality / total_runs

        timeout_freq = (timeouts / total_runs) * 100.0 if total_runs > 0 else 0.0
        rec_success = (successful_recoveries / recovery_attempts) * 100.0 if recovery_attempts > 0 else 100.0
        
        # Composite Effectiveness: (Successful Recoveries / Total Runs) + (1 - failure rate) weighted
        # For simplicity: overall success rate of the system (how many runs ended with OPTIMAL/FEASIBLE)
        runs_succeeded = sum(1 for r in records if r["final_status"] in ["OPTIMAL", "FEASIBLE"])
        effectiveness = (runs_succeeded / total_runs) * 100.0

        return {
            "total_runs": total_runs,
            "timeout_frequency_pct": timeout_freq,
            "recovery_success_rate_pct": rec_success,
            "avg_degraded_quality_pct": avg_quality * 100.0,
            "resilience_effectiveness_pct": effectiveness
        }

    def print_ascii_metrics_dashboard(self) -> str:
        """Generates an ASCII-art metrics dashboard to display resilience status in standard ASCII."""
        metrics = self.get_resilience_metrics()
        
        # Simple ASCII bars
        def make_bar(pct: float, width: int = 20) -> str:
            filled = int((pct / 100.0) * width)
            filled = max(0, min(width, filled))
            return "#" * filled + "-" * (width - filled)

        dashboard = f"""
==========================================================================
         ===   OPERATIONAL RESILIENCE METRICS SHIELD DASHBOARD   ===         
==========================================================================
  Storage Target: {os.path.basename(self.filepath)}
  Total Monitored Solve Runs: {metrics['total_runs']}
--------------------------------------------------------------------------
  > Timeout Frequency:            {metrics['timeout_frequency_pct']:5.1f}% | [{make_bar(metrics['timeout_frequency_pct'])}]
  > Recovery Success Rate:        {metrics['recovery_success_rate_pct']:5.1f}% | [{make_bar(metrics['recovery_success_rate_pct'])}]
  > Average Degraded Quality:     {metrics['avg_degraded_quality_pct']:5.1f}% | [{make_bar(metrics['avg_degraded_quality_pct'])}]
  > System Resilience Score:      {metrics['resilience_effectiveness_pct']:5.1f}% | [{make_bar(metrics['resilience_effectiveness_pct'])}]
--------------------------------------------------------------------------
  Status: {"SECURE" if metrics['resilience_effectiveness_pct'] >= 80.0 else "VULNERABLE"}
==========================================================================
"""
        return dashboard
