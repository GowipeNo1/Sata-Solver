import time
from ortools.sat.python import cp_model
from typing import Dict, List, Tuple, Any, Optional

from scheduler.variable_generation.manager import VariableGenerationManager
from scheduler.constraints.faculty_constraints import apply_faculty_availability, apply_faculty_daily_load
from scheduler.constraints.room_constraints import apply_room_capacity_and_overlap
from scheduler.constraints.symmetry_breaking import apply_symmetry_breaking

from interactive_control.override_manager import OverrideManager
from interactive_control.lock_engine import LockEngine
from interactive_control.feasibility_guard import FeasibilityGuard
from interactive_control.synchronization_protector import SynchronizationProtector

class ManualAdjustmentPipeline:
    """
    Coordinates the human-in-the-loop reoptimization process.
    Validates semantic overrides, propagates them to joint cohorts, translates them to CP-SAT,
    and resolves the model using solution hints to preserve stability and speed.
    """
    def __init__(
        self,
        calendar: Any,
        sections: List[Any],
        subjects: List[Any],
        faculties: List[Any],
        rooms: List[Any],
        cohort_groups: List[Any] = None,
        shared_blocks: List[Any] = None,
        sync_clusters: List[Any] = None,
        elective_groups: List[Any] = None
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

        self.subjects_dict = {s.id: s for s in subjects}

        # Initialize override logic
        self.override_manager = OverrideManager()
        self.feasibility_guard = FeasibilityGuard(self.subjects_dict)
        self.sync_protector = SynchronizationProtector(sections, self.subjects_dict)

    def reoptimize_with_overrides(
        self,
        previous_solution: Dict[str, Any] = None,
        time_limit_sec: float = 10.0
    ) -> Tuple[str, Optional[Dict[str, Any]], Dict[str, Any]]:
        """
        Applies admin overrides, propagates syncs, builds CP-SAT model,
        seeds previous solution hints (if provided) and resolves the corrected schedule.
        """
        start_time = time.perf_counter()
        
        # 1. Retrieve and validate overrides
        overrides = self.override_manager.get_all_overrides()
        
        # 2. Feasibility pre-check
        is_feasible, warnings = self.feasibility_guard.pre_check_overrides(overrides)
        if not is_feasible:
            print("[MANUAL-ADJUSTMENT] [ABORT] Structural conflicts detected by Feasibility Guard. Aborting solve.")
            return "FEASIBILITY_GUARD_REJECTED", None, {"warnings": warnings, "success": False}

        # 3. Propagate synchronization locks to peer sections
        expanded_overrides = self.sync_protector.propagate_synchronized_overrides(overrides)

        # 4. Build fresh CP-SAT Model & Variables
        model = cp_model.CpModel()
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

        # 5. Apply standard hard constraints
        apply_faculty_availability(model, occupancy, self.faculties, self.sections, self.calendar.time_slots, self.subjects_dict)
        apply_faculty_daily_load(model, occupancy, self.faculties, self.sections, self.calendar.time_slots, self.calendar.periods_per_day, self.subjects_dict)
        apply_room_capacity_and_overlap(model, rooms_vars, intervals, self.rooms, self.sections, self.calendar.time_slots, self.subjects_dict)
        apply_symmetry_breaking(model, occupancy, self.sections, self.calendar.time_slots, intervals)

        # Force baseline core subjects presence = 1
        elective_subjects = {sub_id for eg in self.elective_groups for sub_id in eg.subject_ids}
        shared_subjects = {sb.subject_id for sb in self.shared_blocks}

        for sec in self.sections:
            for sub_id in sec.core_subject_ids:
                if sub_id in elective_subjects or sub_id in shared_subjects:
                    continue
                if sub_id in intervals[sec.id]:
                    for block in intervals[sec.id][sub_id]:
                        model.Add(block["presence"] == 1)

        # 6. Apply administrator locks via Lock Engine
        lock_engine = LockEngine(model, registry)
        bounds_count = lock_engine.apply_overrides_to_model(expanded_overrides)
        print(f"[MANUAL-ADJUSTMENT] Lock Engine successfully injected {bounds_count} hard constraints bounds.")

        # 7. Seed Dynamic Solution Hints (Warm Start)
        if previous_solution:
            print("[MANUAL-ADJUSTMENT] Seeding previous optimal variables as solver warm-start hints...")
            hinted_count = 0
            
            # Simple approach: match previous timeslots and rooms
            for sec_id, sub_dict in previous_solution.items():
                for sub_id, blocks_list in sub_dict.items():
                    for block_idx, block_data in enumerate(blocks_list):
                        # Find matching block in current variables
                        if sec_id in intervals and sub_id in intervals[sec_id]:
                            curr_blocks = intervals[sec_id][sub_id]
                            if block_idx < len(curr_blocks):
                                block_var = curr_blocks[block_idx]
                                
                                # Seed start slot and presence hints
                                model.Proto().solution_hint.vars.append(block_var["start"].Index())
                                model.Proto().solution_hint.values.append(block_data["start_slot"])
                                
                                model.Proto().solution_hint.vars.append(block_var["presence"].Index())
                                model.Proto().solution_hint.values.append(block_data["presence"])
                                hinted_count += 2

                                # Seed room assignments hints
                                room_id = block_data["room_id"]
                                if room_id != "FREE":
                                    room_key = (sec_id, sub_id, block_idx, room_id)
                                    if room_key in rooms_vars:
                                        model.Proto().solution_hint.vars.append(rooms_vars[room_key].Index())
                                        model.Proto().solution_hint.values.append(1)
                                        hinted_count += 1
            print(f"  [HINTS] Seeded {hinted_count} warm-start variables to solver.")

        # 8. Solve phase
        solver = cp_model.CpSolver()
        from scheduler.optimization.solver_engine import configure_hardened_parameters
        configure_hardened_parameters(solver.parameters)
        solver.parameters.max_time_in_seconds = time_limit_sec
        solver.parameters.log_search_progress = False

        status = solver.Solve(model)
        solve_time = time.perf_counter() - start_time
        print(f"[MANUAL-ADJUSTMENT] Reoptimization complete. Status: {solver.StatusName(status)} | Solve Time: {solve_time:.4f}s")

        if status in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
            # Extract final corrected solution
            from resilience.fail_safe_solver import FailSafeSolver
            # We can borrow the extraction from FailSafeSolver
            dummy_solver = FailSafeSolver(self.calendar, self.sections, self.subjects, self.faculties, self.rooms)
            corrected_solution = dummy_solver._extract_solution_grid(solver, registry)
            
            metrics = {
                "success": True,
                "solve_time_sec": solve_time,
                "bounds_applied": bounds_count,
                "overrides_density": bounds_count / len(model.Proto().variables) if len(model.Proto().variables) > 0 else 0.0
            }
            return solver.StatusName(status), corrected_solution, metrics
        else:
            return solver.StatusName(status), None, {"success": False, "solve_time_sec": solve_time}
