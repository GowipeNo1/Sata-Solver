import os
import sys
import json
import time

# Add project root to python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from scheduler.domain_models.graph_models import ResourceType
from scheduler.optimization.graph_solver import GraphSolverEngine
from render_project_timetables import load_json_academic_profile
from ortools.sat.python import cp_model

def test_solve():
    json_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../timetables/academic_profile.json"))
    saved_assignments_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../timetables/saved_assignments.json"))
    
    print("Loading academic profile...")
    subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, sync_clusters, elective_groups, section_home_rooms = load_json_academic_profile(json_path)
    
    # Map graph nodes
    from scheduler.normalization.graph_converter import GraphConverter
    graph_data = GraphConverter.convert_to_graph(
        sections=sections,
        subjects=subjects,
        faculties=faculties,
        rooms=rooms,
        cohort_groups=cohort_groups,
        shared_blocks=shared_blocks,
        elective_groups=elective_groups
    )
    
    cohorts_graph = graph_data["cohorts"]
    faculties_graph = graph_data["faculties"]
    rooms_graph = graph_data["rooms"]
    events_graph = graph_data["events"]
    instances_graph = graph_data["instances"]
    
    print("Loading saved assignments (to get Y4 frozen slots)...")
    with open(saved_assignments_path, "r", encoding="utf-8") as f:
        saved_assignments = json.load(f)

    class ConcurrentGraphSolverEngine(GraphSolverEngine):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self._custom_faculty_intervals = {}

        def _add_resource_interval(self, res_type: ResourceType, res_id: str, interval_var: Any, is_y4: bool = False):
            # Cohort no-overlap is bypassed for Y4 since electives aren't grouped as ElectiveGroups
            if res_type == ResourceType.STUDENT_COHORT and is_y4:
                return
                
            # Room no-overlap is bypassed for Y4 home rooms (ending in _Y4)
            if res_type == ResourceType.ROOM and res_id.endswith("_Y4"):
                return

            # Faculty overlaps and lab room overlaps are concurrent across all years, so no suffix distinction!
            if res_type == ResourceType.FACULTY:
                # Track in _custom_faculty_intervals instead of _resource_intervals to allow same-elective overlaps
                return
            elif res_type == ResourceType.ROOM and res_id.startswith("LAB-"):
                # LAB rooms are shared across all years, so use suffix 'CONCURRENT' to prevent Y1-Y3 and Y4 overlaps
                key = (res_type, res_id, "CONCURRENT")
            else:
                suffix = "Y4" if is_y4 else "Y1-Y3"
                key = (res_type, res_id, suffix)
                
            if key not in self._resource_intervals:
                self._resource_intervals[key] = []
            self._resource_intervals[key].append(interval_var)

        def build_variables(self):
            super().build_variables()
            # Populate custom faculty intervals with course codes across all years
            for inst in self.instances:
                event = self.events_dict[inst.parent_event_id]
                interval_var = self.registry.event_vars[inst.id]["interval"]
                for f_id in event.required_faculty_ids:
                    key = (f_id, "CONCURRENT")
                    if key not in self._custom_faculty_intervals:
                        self._custom_faculty_intervals[key] = []
                    self._custom_faculty_intervals[key].append((interval_var, event.subject_code))

        def apply_constraints(self):
            # 1. Resource Collision Avoidance via CP-SAT's native NoOverlap (for cohorts and rooms)
            for (res_type, res_id, suffix), intervals in self._resource_intervals.items():
                if len(intervals) > 1:
                    self.model.AddNoOverlap(intervals)

            # Faculty custom pairwise overlap checks across all years (allowing same course code overlap)
            for (f_id, suffix), intervals_with_codes in self._custom_faculty_intervals.items():
                n_intervals = len(intervals_with_codes)
                for i in range(n_intervals):
                    for j in range(i + 1, n_intervals):
                        int1, code1 = intervals_with_codes[i]
                        int2, code2 = intervals_with_codes[j]
                        if code1 != code2:
                            self.model.AddNoOverlap([int1, int2])

            # 2. Day Spreading: instances of the same event spread across different days
            for event in self.events:
                is_y4 = any(c_id.startswith("Y4") or "Y4" in c_id for c_id in event.required_cohort_ids)
                if is_y4:
                    continue # Skip day spreading check for Y4 since they are pre-pinned
                
                insts_for_evt = [i for i in self.instances if i.parent_event_id == event.id]
                if len(insts_for_evt) <= 1:
                    continue
                
                day_vars = [self.registry.event_vars[i.id]["start_day"] for i in insts_for_evt]
                n = len(insts_for_evt)
                
                if n <= self.days_per_week:
                    self.model.AddAllDifferent(day_vars)
                else:
                    max_per_day = -(-n // self.days_per_week)
                    for d in range(self.days_per_week):
                        on_day = []
                        for inst_idx, inst in enumerate(insts_for_evt):
                            b = self.model.NewBoolVar(f"on_day_{inst.id}_d{d}")
                            self.model.Add(day_vars[inst_idx] == d).OnlyEnforceIf(b)
                            self.model.Add(day_vars[inst_idx] != d).OnlyEnforceIf(b.Not())
                            on_day.append(b)
                        self.model.Add(sum(on_day) <= max_per_day)

            # 3. Elective groups time synchronization
            for eg in self.elective_groups:
                eg_event_ids = []
                for e in self.events:
                    for eg_sub_id in eg.subject_ids:
                        if eg_sub_id in e.id:
                            eg_event_ids.append(e.id)
                            break
                num_occurrences = max(1, eg.weekly_hours // max(1, eg.contiguous_required))
                for occ_idx in range(num_occurrences):
                    anchor_inst_id = None
                    for evt_id in eg_event_ids:
                        inst_id = f"inst_{evt_id}_occ_{occ_idx}"
                        if inst_id in self.registry.event_vars:
                            if anchor_inst_id is None:
                                anchor_inst_id = inst_id
                            else:
                                anchor_vars = self.registry.event_vars[anchor_inst_id]
                                inst_vars = self.registry.event_vars[inst_id]
                                self.model.Add(inst_vars["start"] == anchor_vars["start"])

    solver_engine = ConcurrentGraphSolverEngine(
        cohorts=cohorts_graph,
        faculties=faculties_graph,
        rooms=rooms_graph,
        events=events_graph,
        instances=instances_graph,
        calendar=calendar,
        elective_groups=elective_groups,
        home_rooms=section_home_rooms
    )
    
    print("Building variables...")
    solver_engine.build_variables()
    
    print("Pinning Y4 assignments to PDF values...")
    pinned_count = 0
    for inst in instances_graph:
        event = solver_engine.events_dict[inst.parent_event_id]
        is_y4 = any(c_id.startswith("Y4") or "Y4" in c_id for c_id in event.required_cohort_ids)
        if is_y4:
            if inst.id in saved_assignments:
                assign = saved_assignments[inst.id]
                start_slot = assign["start_slot"]
                room_id = assign["room_id"]
                
                start_var = solver_engine.registry.event_vars[inst.id]["start"]
                solver_engine.model.Add(start_var == start_slot)
                
                for (evt_inst_id, r_id), var in solver_engine.registry.room_allocations.items():
                    if evt_inst_id == inst.id and var is not None:
                        if r_id == room_id:
                            solver_engine.model.Add(var == 1)
                        else:
                            solver_engine.model.Add(var == 0)
                pinned_count += 1
            else:
                print(f"Warning: Y4 instance {inst.id} not found in saved assignments!")
                
    print(f"Pinned {pinned_count} Y4 instances.")
    
    print("Applying constraints...")
    solver_engine.apply_constraints()
    
    print("Solving...")
    start_time = time.time()
    # Give solver more time (60s) to find concurrent solution
    assignments = solver_engine.solve(timeout_seconds=60.0)
    duration = time.time() - start_time
    
    if assignments:
        print(f"SUCCESS! Timetable is FEASIBLE (Time: {duration:.4f}s)")
        print(f"Total instances scheduled: {len(assignments)}")
    else:
        print("FAILED! Solver returned UNSAT.")

if __name__ == "__main__":
    test_solve()
