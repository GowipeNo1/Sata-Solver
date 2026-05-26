import time
from typing import Dict, List, Any, Optional
from ortools.sat.python import cp_model
from scheduler.domain_models.models import Section, Subject, Faculty, Room, AcademicCalendar
from scheduler.analytics.metrics_collector import MetricsCollector
from scheduler.analytics.utilization_tracker import UtilizationTracker
from scheduler.analytics.propagation_analyzer import PropagationAnalyzer

class TelemetryEngine:
    """
    Global telemetry logging and orchestration engine. Coordinates all analytics components
    to compile, structure, and serialize comprehensive execution telemetry.
    """
    def __init__(
        self,
        solver: cp_model.CpSolver,
        registry: Dict[str, Any],
        calendar: AcademicCalendar,
        sections: List[Section],
        subjects: List[Subject],
        faculties: List[Faculty],
        rooms: List[Room]
    ):
        self.solver = solver
        self.registry = registry
        self.calendar = calendar
        self.sections = sections
        self.subjects = subjects
        self.faculties = faculties
        self.rooms = rooms

    def compile(
        self,
        wall_time: float,
        phases_telemetry: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Coordinates metrics collection and aggregates results into a structured telemetry payload.
        """
        # 1. Propagation & Search-Space stats
        prop_analyzer = PropagationAnalyzer(self.solver)
        prop_stats = prop_analyzer.analyze(wall_time)

        # 2. Quality Metrics
        collector = MetricsCollector(
            self.solver, self.registry, self.calendar, self.sections, self.subjects, self.faculties
        )
        quality_stats = collector.collect_all()

        # 3. Physical Asset Utilization
        tracker = UtilizationTracker(
            self.solver, self.registry, self.calendar, self.rooms, self.sections
        )
        util_stats = tracker.collect_all()

        # 4. Consolidated payload
        telemetry = {
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime()),
            "status": prop_stats.get("status"),
            "total_solve_time": wall_time,
            "has_solution": quality_stats.get("has_solution", False),
            "search_statistics": prop_stats,
            "core_metrics": {
                "student_idle_gaps": quality_stats.get("student_idle_gaps", 0),
                "student_gap_ratio": quality_stats.get("student_gap_ratio", 0.0),
                "faculty_workload_variance": quality_stats.get("faculty_workload_variance", 0.0),
                "cognitive_energy_score": quality_stats.get("cognitive_energy_score", 0.0),
                "synchronization_integrity": quality_stats.get("synchronization_integrity", 1.0)
            },
            "utilization_metrics": {
                "average_spatial_utilization": util_stats.get("average_spatial_utilization", 0.0),
                "average_temporal_utilization": util_stats.get("average_temporal_utilization", 0.0),
                "room_reports": util_stats.get("room_reports", {})
            },
            "phases": phases_telemetry or {}
        }

        return telemetry
