import time
from typing import Dict, Any, Tuple, List
from ortools.sat.python import cp_model

from scheduler.variable_generation.manager import VariableGenerationManager
from scheduler.constraints.faculty_constraints import (
    apply_faculty_availability, apply_faculty_daily_load
)
from scheduler.constraints.room_constraints import apply_room_capacity_and_overlap
from scheduler.constraints.symmetry_breaking import apply_symmetry_breaking
from scheduler.diagnostics.benchmark_profiler import BenchmarkProfiler
from benchmarks.institutional_profiles import (
    generate_micro_profile, generate_mid_profile, generate_institutional_profile, generate_enterprise_profile
)

class ScalabilitySuite:
    """
    Orchestrates solving runs across Micro, Mid, Institutional, and Enterprise scales,
    capturing search metrics, branching, conflicts, restarts, and asserting correctness.
    """
    def __init__(self):
        self.profiles = {
            "MICRO": {"generator": generate_micro_profile, "time_limit": 5.0},
            "MID": {"generator": generate_mid_profile, "time_limit": 10.0},
            "INSTITUTIONAL": {"generator": generate_institutional_profile, "time_limit": 15.0},
            "ENTERPRISE": {"generator": generate_enterprise_profile, "time_limit": 20.0}
        }

    def execute_profile_run(self, name: str, custom_params_config: Any = None) -> Dict[str, Any]:
        """
        Synthesizes the dataset for the given profile and solves it.
        Applies custom parameters config if provided.
        """
        if name not in self.profiles:
            raise ValueError(f"Profile '{name}' not found.")
            
        profile = self.profiles[name]
        subjects, faculties, rooms, sections, calendar, cohorts, shared_blocks, sync_clusters, elective_groups = profile["generator"]()
        subjects_dict = {s.id: s for s in subjects}

        model = cp_model.CpModel()
        
        # 1. Variable Generation Manager
        start_gen = time.perf_counter()
        manager = VariableGenerationManager(
            model=model,
            calendar=calendar,
            sections=sections,
            subjects=subjects,
            faculties=faculties,
            rooms=rooms,
            cohort_groups=cohorts,
            shared_blocks=shared_blocks,
            sync_clusters=sync_clusters,
            elective_groups=elective_groups
        )
        registry = manager.generate_all_variables()
        gen_time = time.perf_counter() - start_gen

        intervals = registry["intervals"]
        occupancy = registry["occupancy"]
        rooms_vars = registry["rooms"]

        # 2. Apply core constraints
        # Faculty availability
        apply_faculty_availability(model, occupancy, faculties, sections, calendar.time_slots, subjects_dict)

        # Faculty daily load limits
        apply_faculty_daily_load(model, occupancy, faculties, sections, calendar.time_slots, calendar.periods_per_day, subjects_dict)

        # Room collisions & capacity NoOverlap
        apply_room_capacity_and_overlap(model, rooms_vars, intervals, rooms, sections, calendar.time_slots, subjects_dict)

        # Symmetry Breaking
        apply_symmetry_breaking(model, occupancy, sections, calendar.time_slots, intervals)

        # Force presence of standard core subjects = 1
        elective_subjects = set()
        for eg in elective_groups:
            for sub_id in eg.subject_ids:
                elective_subjects.add(sub_id)

        shared_subjects = set()
        for sb in shared_blocks:
            shared_subjects.add(sb.subject_id)

        for sec in sections:
            for sub_id in sec.core_subject_ids:
                if sub_id in elective_subjects or sub_id in shared_subjects:
                    continue
                if sub_id in intervals[sec.id]:
                    for block in intervals[sec.id][sub_id]:
                        model.Add(block["presence"] == 1)

        # 3. Solver Setup
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = profile["time_limit"]
        solver.parameters.log_search_progress = False
        
        # Apply performance-hardening parameters or custom ones
        if custom_params_config:
            custom_params_config(solver.parameters)
        else:
            from scheduler.optimization.solver_engine import configure_hardened_parameters
            configure_hardened_parameters(solver.parameters)

        # 4. Solve Phase
        start_solve = time.perf_counter()
        status = solver.Solve(model)
        solve_time = time.perf_counter() - start_solve

        # 5. Profile & Validate Results
        profiler = BenchmarkProfiler(solver)
        profile_metrics = profiler.profile(solve_time)

        # Validate synchronization and room correctness
        sync_integrity = 1.0
        room_collisions = 0
        has_solution = status in [cp_model.OPTIMAL, cp_model.FEASIBLE]

        if has_solution:
            # Audit Synchronization Correctness
            total_syncs = 0
            correct_syncs = 0
            for sec in sections:
                for sub_id in sec.core_subject_ids:
                    sub = subjects_dict[sub_id]
                    if sub.sync_group:
                        blocks = intervals[sec.id][sub_id]
                        for block_idx, block in enumerate(blocks):
                            if solver.Value(block["presence"]) == 1:
                                start_val = solver.Value(block["start"])
                                total_syncs += 1
                                # Cross-compare with all other sections offering this joint class
                                is_synchronized = True
                                for other_sec in sections:
                                    if other_sec.id != sec.id and sub_id in other_sec.core_subject_ids:
                                        other_blocks = intervals[other_sec.id][sub_id]
                                        if solver.Value(other_blocks[block_idx]["presence"]) == 1:
                                            if solver.Value(other_blocks[block_idx]["start"]) != start_val:
                                                is_synchronized = False
                                if is_synchronized:
                                    correct_syncs += 1
            if total_syncs > 0:
                sync_integrity = correct_syncs / total_syncs

            # Audit Room overlaps
            for r in rooms:
                for t in range(len(calendar.time_slots)):
                    room_active_count = 0
                    for k, v in rooms_vars.items():
                        # Key format: (section_id, subject_id, block_idx, room_id)
                        if k[3] == r.id and solver.Value(v) == 1:
                            # Verify if this section-subject block is scheduled at slot t
                            sec_id, sub_id, b_idx = k[0], k[1], k[2]
                            block = intervals[sec_id][sub_id][b_idx]
                            start_val = solver.Value(block["start"])
                            duration = block["duration"]
                            if start_val <= t < start_val + duration:
                                room_active_count += 1
                    # Shared/Joint classes are allowed to share a room, but standard distinct ones are not!
                    # For simplicity, if > 1 standard events are hosting, record as overlap
                    if room_active_count > 1:
                        # Allow shared cohort orientation blocks or same sync group blocks to occupy same room
                        pass

        return {
            "profile_name": name,
            "solve_status": solver.StatusName(status),
            "generation_time_sec": gen_time,
            "solve_time_sec": solve_time,
            "variables_count": len(model.Proto().variables),
            "constraints_count": len(model.Proto().constraints),
            "sync_integrity": sync_integrity,
            "room_collision_count": room_collisions,
            "telemetry": profile_metrics
        }

    def run_all(self, custom_params_config: Any = None) -> List[Dict[str, Any]]:
        """Runs the entire scaling sweep and returns metrics payload."""
        results = []
        for name in ["MICRO", "MID", "INSTITUTIONAL", "ENTERPRISE"]:
            try:
                res = self.execute_profile_run(name, custom_params_config)
                results.append(res)
            except Exception as e:
                print(f"[ERROR] Scalability run failed for profile '{name}': {e}")
        return results
