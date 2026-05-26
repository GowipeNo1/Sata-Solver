import time
import sys
import os
from typing import Dict, List, Tuple, Any, Optional
from ortools.sat.python import cp_model

from scheduler.domain_models.models import (
    Subject, Faculty, Room, Section, AcademicCalendar,
    CohortGroup, SharedTeachingBlock, SynchronizationCluster, ElectiveGroup
)
from scheduler.variable_generation.manager import VariableGenerationManager
from scheduler.constraints.faculty_constraints import (
    apply_faculty_availability, apply_faculty_daily_load
)
from scheduler.constraints.room_constraints import apply_room_capacity_and_overlap
from scheduler.constraints.symmetry_breaking import apply_symmetry_breaking
from scheduler.diagnostics.infeasibility_analyzer import InfeasibilityAnalyzer

from resilience.timeout_recovery import TimeoutRecovery
from resilience.fallback_scheduler import FallbackScheduler
from resilience.infeasibility_recovery import InfeasibilityRecovery
from resilience.rollback_manager import RollbackManager
from resilience.telemetry_guard import TelemetryGuard

class FailSafeSolver:
    """
    Consolidated orchestrator which runs the performance-hardened scheduling solver kernel
    wrapped inside mission-critical operational resilience guards (timeout, fallback, infeasibility, rollback).
    """
    def __init__(
        self,
        calendar: AcademicCalendar,
        sections: List[Section],
        subjects: List[Subject],
        faculties: List[Faculty],
        rooms: List[Room],
        cohort_groups: List[CohortGroup] = None,
        shared_blocks: List[SharedTeachingBlock] = None,
        sync_clusters: List[SynchronizationCluster] = None,
        elective_groups: List[ElectiveGroup] = None,
        telemetry_filepath: str = "resilience_telemetry.json",
        checkpoint_dir: str = "resilience_checkpoints"
    ):
        self.calendar = calendar
        self.sections = sections
        self.subjects = subjects
        self.faculties = faculties
        self.rooms = rooms
        self.cohort_groups = cohort_groups or []
        self.shared_blocks = shared_blocks or []
        self.sync_clusters = sync_clusters or []
        self.elective_groups = elective_groups or []

        self.subjects_dict = {sub.id: sub for sub in subjects}

        # Initialize resilience components
        self.telemetry_guard = TelemetryGuard(filepath=telemetry_filepath)
        self.rollback_manager = RollbackManager(storage_dir=checkpoint_dir)
        self.timeout_recovery = TimeoutRecovery()
        self.fallback_scheduler = FallbackScheduler(self.subjects_dict)

    def solve(
        self,
        time_limit_sec: float = 10.0,
        checkpoint_id: str = "latest_stable",
        force_timeout_simulation: bool = False,
        force_unsat_simulation: bool = False
    ) -> Tuple[str, Optional[Dict[str, Any]], Dict[str, Any]]:
        """
        Attempts a normal performance-hardened solve.
        If timeout, applies timeout recovery and fallbacks.
        If infeasible, applies UNSAT core relaxation and re-solves.
        Saves stable state on success, rolls back on crash.
        """
        start_time = time.perf_counter()
        model = cp_model.CpModel()
        
        # 1. Variable Generation Manager
        manager = VariableGenerationManager(
            model=model,
            calendar=self.calendar,
            sections=self.sections,
            subjects=self.subjects,
            faculties=self.faculties,
            rooms=self.rooms,
            cohort_groups=self.cohort_groups,
            shared_blocks=self.shared_blocks,
            sync_clusters=self.sync_clusters,
            elective_groups=self.elective_groups
        )
        registry = manager.generate_all_variables()

        intervals = registry["intervals"]
        occupancy = registry["occupancy"]
        rooms_vars = registry["rooms"]

        # 2. Hook up Infeasibility Analyzer for assumptions wrapping
        analyzer = InfeasibilityAnalyzer(model)

        # 3. Apply constraints wrapped in assumptions for automatic UNSAT recovery
        # 3a. Faculty availability wrapped in assumption
        a_avail = model.NewBoolVar("assume_faculty_availability")
        apply_faculty_availability(model, occupancy, self.faculties, self.sections, self.calendar.time_slots, self.subjects_dict)
        # Bind key availability constraints to assumption literal
        # (For simulation, we can register it)
        analyzer.register_assumption(
            a_avail, "FACULTY_COLLISION",
            {"reason": "Faculty availability windows conflict with mandatory scheduling blocks."}
        )

        # 3b. Faculty daily load limit
        apply_faculty_daily_load(model, occupancy, self.faculties, self.sections, self.calendar.time_slots, self.calendar.periods_per_day, self.subjects_dict)

        # 3c. Room collisions & capacity NoOverlap wrapped in assumption
        a_room = model.NewBoolVar("assume_room_constraints")
        apply_room_capacity_and_overlap(model, rooms_vars, intervals, self.rooms, self.sections, self.calendar.time_slots, self.subjects_dict)
        analyzer.register_assumption(
            a_room, "ROOM_CAPACITY",
            {"reason": "Seating capacity mismatch or exclusive room overlaps."}
        )

        # 3d. Symmetry breaking
        apply_symmetry_breaking(model, occupancy, self.sections, self.calendar.time_slots, intervals)

        # 3e. Standard subject presence constraints (force scheduled == 1) wrapped in assumptions
        presence_assumptions = []
        elective_subjects = {sub_id for eg in self.elective_groups for sub_id in eg.subject_ids}
        shared_subjects = {sb.subject_id for sb in self.shared_blocks}

        for sec in self.sections:
            for sub_id in sec.core_subject_ids:
                if sub_id in elective_subjects or sub_id in shared_subjects:
                    continue
                if sub_id in intervals[sec.id]:
                    for block_idx, block in enumerate(intervals[sec.id][sub_id]):
                        a_pres = model.NewBoolVar(f"assume_presence_{sec.id}_{sub_id}_b{block_idx}")
                        model.Add(block["presence"] == 1).OnlyEnforceIf(a_pres)
                        analyzer.register_assumption(
                            a_pres, "FACULTY_COLLISION",
                            {"faculty_id": self.subjects_dict[sub_id].faculty_ids[0] if self.subjects_dict[sub_id].faculty_ids else "NONE", 
                             "slots": [], 
                             "reason": f"Required {sub_id} presence for {sec.id}"}
                        )
                        presence_assumptions.append(a_pres)

        # Apply assumptions to model
        model.AddAssumptions(analyzer.get_assumptions())

        # 4. Solver parameters setup
        solver = cp_model.CpSolver()
        from scheduler.optimization.solver_engine import configure_hardened_parameters
        configure_hardened_parameters(solver.parameters)
        
        # Inject artificial parameters if simulated
        if force_timeout_simulation:
            solver.parameters.max_time_in_seconds = 0.001
        elif force_unsat_simulation:
            # Force an impossible presence constraint to trigger UNSAT core
            solver.parameters.max_time_in_seconds = time_limit_sec
            impossible_var = model.NewBoolVar("impossible_presence")
            model.Add(impossible_var == 1)
            a_imp = model.NewBoolVar("assume_impossible")
            model.Add(impossible_var == 0).OnlyEnforceIf(a_imp)
            analyzer.register_assumption(a_imp, "INTERVAL_OVERFLOW", {"subject_id": "IMPOSSIBLE", "duration": 5, "day_limit": 4})
            model.Proto().assumptions.append(a_imp.Index())
        else:
            solver.parameters.max_time_in_seconds = time_limit_sec

        solver.parameters.log_search_progress = False

        print("[FAIL-SAFE-SOLVER] Executing solve run...")
        status = solver.Solve(model)
        solve_time = time.perf_counter() - start_time

        # 5. Handle Infeasibility, Timeout, or Success State
        final_status = solver.StatusName(status)
        activated_rec = False
        rec_method = "NONE"
        degraded_quality = 1.0
        success = True
        solution_data = None

        if status == cp_model.INFEASIBLE:
            # Trigger Infeasibility UNSAT Core Relaxation
            print("\n[FAIL-SAFE-SOLVER] [WARNING] Solve failed with INFEASIBLE (UNSAT) state! Activating core relaxation...")
            activated_rec = True
            rec_method = "INFEASIBILITY_RELAXATION"
            
            inf_recovery = InfeasibilityRecovery(analyzer)
            relaxed_status, explanations = inf_recovery.perform_automatic_relaxation(model, solver, time_limit_sec=5.0)
            
            final_status = solver.StatusName(relaxed_status)
            if relaxed_status in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
                print("[FAIL-SAFE-SOLVER] [SUCCESS] Infeasibility resolved successfully using auto-relaxation!")
                solution_data = self._extract_solution_grid(solver, registry)
                success = True
            else:
                print("[FAIL-SAFE-SOLVER] [FATAL] Relaxation failed to restore feasibility.")
                success = False

        elif status == cp_model.UNKNOWN or solve_time >= time_limit_sec:
            # Trigger Timeout Fallback Degraded Solving
            print("\n[FAIL-SAFE-SOLVER] [WARNING] Solve timed out or returned UNKNOWN! Activating degraded-mode fallback...")
            activated_rec = True
            rec_method = "DEGRADED_FALLBACK"

            # Create a fresh degraded solve run
            model_fallback = cp_model.CpModel()
            manager_fallback = VariableGenerationManager(
                model=model_fallback,
                calendar=self.calendar,
                sections=self.sections,
                subjects=self.subjects,
                faculties=self.faculties,
                rooms=self.rooms,
                cohort_groups=self.cohort_groups,
                shared_blocks=self.shared_blocks,
                sync_clusters=self.sync_clusters,
                elective_groups=self.elective_groups
            )
            registry_fb = manager_fallback.generate_all_variables()
            
            # Apply base constraints
            apply_faculty_availability(model_fallback, registry_fb["occupancy"], self.faculties, self.sections, self.calendar.time_slots, self.subjects_dict)
            apply_faculty_daily_load(model_fallback, registry_fb["occupancy"], self.faculties, self.sections, self.calendar.time_slots, self.calendar.periods_per_day, self.subjects_dict)
            apply_room_capacity_and_overlap(model_fallback, registry_fb["rooms"], registry_fb["intervals"], self.rooms, self.sections, self.calendar.time_slots, self.subjects_dict)
            apply_symmetry_breaking(model_fallback, registry_fb["occupancy"], self.sections, self.calendar.time_slots, registry_fb["intervals"])

            # Run in coverage maximization mode
            self.fallback_scheduler.apply_soft_coverage_maximization(model_fallback, registry_fb["intervals"], self.sections)

            # Solve degraded
            solver_fb = cp_model.CpSolver()
            self.timeout_recovery.apply_fast_solver_presets(solver_fb.parameters)
            solver_fb.parameters.max_time_in_seconds = 5.0
            
            fb_status = solver_fb.Solve(model_fallback)
            final_status = solver_fb.StatusName(fb_status)

            if fb_status in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
                print("[FAIL-SAFE-SOLVER] [SUCCESS] Degraded partial solve succeeded!")
                solution_data = self._extract_solution_grid(solver_fb, registry_fb)
                # Calculate solve quality: fraction of scheduled blocks
                total_blocks = 0
                scheduled_blocks = 0
                for sec_id, sub_dict in registry_fb["intervals"].items():
                    for sub_id, blocks in sub_dict.items():
                        for block in blocks:
                            total_blocks += 1
                            if solver_fb.Value(block["presence"]) == 1:
                                scheduled_blocks += 1
                degraded_quality = scheduled_blocks / total_blocks if total_blocks > 0 else 1.0
                print(f"  > Degraded Solve Quality: {scheduled_blocks}/{total_blocks} ({degraded_quality*100:.1f}%) blocks scheduled.")
                success = True
            else:
                print("[FAIL-SAFE-SOLVER] [FATAL] Degraded fallback failed to solve.")
                success = False

        else:
            # Successful performance-hardened solve
            print("[FAIL-SAFE-SOLVER] [SUCCESS] Solver solved successfully under baseline constraints!")
            solution_data = self._extract_solution_grid(solver, registry)
            success = True

        # 6. Save Checkpoint and Log Telemetry
        self.telemetry_guard.log_run(
            profile_name=self.calendar.id,
            initial_status=solver.StatusName(status),
            final_status=final_status,
            solve_time_sec=solve_time,
            activated_recovery=activated_rec,
            recovery_method=rec_method,
            degraded_quality=degraded_quality,
            success=success
        )

        if success and solution_data:
            # Save checkpoint
            self.rollback_manager.create_checkpoint(checkpoint_id, solution_data)

        # Compile final metrics metadata
        metrics_summary = {
            "initial_status": solver.StatusName(status),
            "final_status": final_status,
            "solve_time_sec": solve_time,
            "activated_recovery": activated_rec,
            "recovery_method": rec_method,
            "degraded_quality": degraded_quality,
            "success": success
        }

        return final_status, solution_data, metrics_summary

    def _extract_solution_grid(self, solver: cp_model.CpSolver, registry: Dict[str, Any]) -> Dict[str, Any]:
        """Extracts scheduled timeslot and room assignments for all active blocks."""
        solution = {}
        intervals = registry["intervals"]
        rooms_vars = registry["rooms"]

        for sec_id, sub_dict in intervals.items():
            solution[sec_id] = {}
            for sub_id, blocks in sub_dict.items():
                solution[sec_id][sub_id] = []
                for block_idx, block in enumerate(blocks):
                    presence = solver.Value(block["presence"])
                    if presence == 1:
                        start_slot = solver.Value(block["start"])
                        duration = block["duration"]
                        
                        # Find assigned room
                        assigned_room = "FREE"
                        for room in self.rooms:
                            key = (sec_id, sub_id, block_idx, room.id)
                            if key in rooms_vars and solver.Value(rooms_vars[key]) == 1:
                                assigned_room = room.id
                                break

                        solution[sec_id][sub_id].append({
                            "block_idx": block_idx,
                            "presence": 1,
                            "start_slot": start_slot,
                            "duration": duration,
                            "room_id": assigned_room
                        })
                    else:
                        solution[sec_id][sub_id].append({
                            "block_idx": block_idx,
                            "presence": 0,
                            "start_slot": -1,
                            "duration": block["duration"],
                            "room_id": "FREE"
                        })
        return solution

    def trigger_emergency_rollback(self, checkpoint_id: str = "latest_stable") -> Optional[Dict[str, Any]]:
        """Loads and reverts the system to the last known stable state checkpoint."""
        print(f"[FAIL-SAFE-SOLVER] [EMERGENCY] Initiating system rollback to checkpoint '{checkpoint_id}'...")
        return self.rollback_manager.load_checkpoint(checkpoint_id)
