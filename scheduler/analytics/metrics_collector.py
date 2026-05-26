import math
from typing import Dict, List, Tuple, Any, Optional
from ortools.sat.python import cp_model
from scheduler.domain_models.models import Section, Subject, Faculty, AcademicCalendar

class MetricsCollector:
    """
    Core metric engine calculating student idle gaps, faculty workload variance,
    cognitive academic energy scores, and synchronization integrity.
    """
    def __init__(
        self,
        solver: cp_model.CpSolver,
        registry: Dict[str, Any],
        calendar: AcademicCalendar,
        sections: List[Section],
        subjects: List[Subject],
        faculties: List[Faculty]
    ):
        self.solver = solver
        self.registry = registry
        self.calendar = calendar
        self.sections = sections
        self.subjects = subjects
        self.faculties = faculties
        
        self.subjects_dict = {sub.id: sub for sub in subjects}

    def collect_all(self) -> Dict[str, Any]:
        """Runs all metrics collections and returns a structured dictionary."""
        # Check if solver has a solution before calling solver.Value
        has_solution = self.solver.ResponseProto().status in [cp_model.OPTIMAL, cp_model.FEASIBLE]
        
        if not has_solution:
            return {
                "has_solution": False,
                "student_idle_gaps": 0,
                "student_gap_ratio": 0.0,
                "faculty_workload_variance": 0.0,
                "cognitive_energy_score": 0.0,
                "synchronization_integrity": 1.0
            }

        gaps, gap_ratio = self.calculate_student_gaps()
        fac_var = self.calculate_faculty_workload_variance()
        cog_score = self.calculate_cognitive_energy_score()
        sync_integrity = self.calculate_synchronization_integrity()

        return {
            "has_solution": True,
            "student_idle_gaps": gaps,
            "student_gap_ratio": gap_ratio,
            "faculty_workload_variance": fac_var,
            "cognitive_energy_score": cog_score,
            "synchronization_integrity": sync_integrity
        }

    def calculate_student_gaps(self) -> Tuple[int, float]:
        """
        Calculates total student idle gaps and idle gap ratio:
          Gap Ratio = Idle Gaps / Total Scheduled Hours
        """
        occupancy = self.registry.get("occupancy", {})
        total_gaps = 0
        total_scheduled_hours = 0
        
        days = range(self.calendar.days_per_week)
        periods = range(self.calendar.periods_per_day)

        for sec in self.sections:
            for day in days:
                active_p = []
                for p in periods:
                    slot_id = day * self.calendar.periods_per_day + p
                    is_active = 0
                    for sub_id in sec.core_subject_ids:
                        key = (sec.id, sub_id, slot_id)
                        if key in occupancy:
                            if self.solver.Value(occupancy[key]) == 1:
                                is_active = 1
                                break
                    active_p.append(is_active)
                
                # Increment total hours scheduled
                day_hours = sum(active_p)
                total_scheduled_hours += day_hours

                # Calculate sandwiched gaps: 0 between 1s
                if day_hours > 1:
                    first = active_p.index(1)
                    last = len(active_p) - 1 - active_p[::-1].index(1)
                    for idx in range(first, last):
                        if active_p[idx] == 0:
                            total_gaps += 1

        gap_ratio = total_gaps / total_scheduled_hours if total_scheduled_hours > 0 else 0.0
        return total_gaps, gap_ratio

    def calculate_faculty_workload_variance(self) -> float:
        """
        Calculates the standard deviation of total teaching hours across the faculty pool.
        """
        faculty_active = self.registry.get("faculty_active", {})
        total_slots = len(self.calendar.time_slots)
        
        faculty_loads = []
        for fac in self.faculties:
            load = 0
            for slot_id in range(total_slots):
                key = (fac.id, slot_id)
                if key in faculty_active:
                    if self.solver.Value(faculty_active[key]) == 1:
                        load += 1
            faculty_loads.append(load)

        if not faculty_loads:
            return 0.0

        n = len(faculty_loads)
        mean_load = sum(faculty_loads) / n
        variance = sum((x - mean_load) ** 2 for x in faculty_loads) / n
        return math.sqrt(variance)

    def calculate_cognitive_energy_score(self) -> float:
        """
        Calculates the cumulative cognitive score:
          Sum (subject.energy_weight * timeslot.energy_score) for all scheduled sessions.
        """
        occupancy = self.registry.get("occupancy", {})
        total_score = 0.0

        for sec in self.sections:
            for sub_id in sec.core_subject_ids:
                sub = self.subjects_dict[sub_id]
                for ts in self.calendar.time_slots:
                    key = (sec.id, sub_id, ts.id)
                    if key in occupancy:
                        if self.solver.Value(occupancy[key]) == 1:
                            total_score += sub.energy_weight * ts.energy_score

        return total_score

    def calculate_synchronization_integrity(self) -> float:
        """
        Verifies that JOINT (synchronized) subjects align perfectly across sections.
        Returns:
          Ratio of synchronized blocks successfully aligned to the total synchronized blocks.
        """
        intervals = self.registry.get("intervals", {})
        
        # Group scheduled blocks by sync_group
        sync_groups: Dict[str, Dict[int, List[int]]] = {} # sync_group -> {block_idx -> list of start_slots}
        
        for sec_id, sec_subjects in intervals.items():
            for sub_id, blocks in sec_subjects.items():
                subject = self.subjects_dict.get(sub_id)
                if not subject or not subject.sync_group:
                    continue
                    
                group = subject.sync_group
                if group not in sync_groups:
                    sync_groups[group] = {}
                    
                for idx, block in enumerate(blocks):
                    if self.solver.Value(block["presence"]) == 1:
                        start_slot = self.solver.Value(block["start"])
                        if idx not in sync_groups[group]:
                            sync_groups[group][idx] = []
                        sync_groups[group][idx].append(start_slot)

        # Check alignments
        total_sync_checks = 0
        aligned_syncs = 0

        for group, blocks_map in sync_groups.items():
            for idx, starts in blocks_map.items():
                if len(starts) > 1:
                    total_sync_checks += 1
                    # All sections must start this synchronized block at the same timeslot index
                    if len(set(starts)) == 1:
                        aligned_syncs += 1
                elif len(starts) == 1:
                    # Only one section scheduled, no partner to check, count as integrated
                    total_sync_checks += 1
                    aligned_syncs += 1

        if total_sync_checks == 0:
            return 1.0

        return aligned_syncs / total_sync_checks
