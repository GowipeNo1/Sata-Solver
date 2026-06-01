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
from scheduler.domain_models.institutional_event import InstitutionalEventRegistry, InstitutionalEvent
from scheduler.occupancy.event_occupancy_index import EventOccupancyIndex, EventOccupancyRecord
from scheduler.occupancy.cohort_participation_resolver import CohortParticipationResolver

def check_solution():
    json_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../timetables/academic_profile.json"))
    saved_assignments_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../timetables/saved_assignments.json"))
    
    subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, sync_clusters, elective_groups, section_home_rooms = load_json_academic_profile(json_path)
    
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
    events_by_id = {e.id: e for e in events_graph}
    instances_by_id = {i.id: i for i in instances_graph}
    
    with open(saved_assignments_path, "r", encoding="utf-8") as f:
        saved_assignments = json.load(f)

    class ConcurrentGraphSolverEngine(GraphSolverEngine):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self._custom_faculty_intervals = {}

        def _add_resource_interval(self, res_type: ResourceType, res_id: str, interval_var: Any, is_y4: bool = False):
            if res_type == ResourceType.STUDENT_COHORT and is_y4:
                return
            if res_type == ResourceType.ROOM and res_id.endswith("_Y4"):
                return
            if res_type == ResourceType.FACULTY:
                return
            elif res_type == ResourceType.ROOM and res_id.startswith("LAB-"):
                key = (res_type, res_id, "CONCURRENT")
            else:
                suffix = "Y4" if is_y4 else "Y1-Y3"
                key = (res_type, res_id, suffix)
                
            if key not in self._resource_intervals:
                self._resource_intervals[key] = []
            self._resource_intervals[key].append(interval_var)

        def build_variables(self):
            super().build_variables()
            for inst in self.instances:
                event = self.events_dict[inst.parent_event_id]
                interval_var = self.registry.event_vars[inst.id]["interval"]
                for f_id in event.required_faculty_ids:
                    key = (f_id, "CONCURRENT")
                    if key not in self._custom_faculty_intervals:
                        self._custom_faculty_intervals[key] = []
                    self._custom_faculty_intervals[key].append((interval_var, event.subject_code))

        def apply_constraints(self):
            for (res_type, res_id, suffix), intervals in self._resource_intervals.items():
                if len(intervals) > 1:
                    self.model.AddNoOverlap(intervals)

            for (f_id, suffix), intervals_with_codes in self._custom_faculty_intervals.items():
                n_intervals = len(intervals_with_codes)
                for i in range(n_intervals):
                    for j in range(i + 1, n_intervals):
                        int1, code1 = intervals_with_codes[i]
                        int2, code2 = intervals_with_codes[j]
                        if code1 != code2:
                            self.model.AddNoOverlap([int1, int2])

            for event in self.events:
                is_y4 = any(c_id.startswith("Y4") or "Y4" in c_id for c_id in event.required_cohort_ids)
                if is_y4:
                    continue
                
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
    solver_engine.build_variables()
    
    # Pin Y4
    for inst in instances_graph:
        event = solver_engine.events_dict[inst.parent_event_id]
        is_y4 = any(c_id.startswith("Y4") or "Y4" in c_id for c_id in event.required_cohort_ids)
        if is_y4 and inst.id in saved_assignments:
            assign = saved_assignments[inst.id]
            start_var = solver_engine.registry.event_vars[inst.id]["start"]
            solver_engine.model.Add(start_var == assign["start_slot"])
            for (evt_inst_id, r_id), var in solver_engine.registry.room_allocations.items():
                if evt_inst_id == inst.id and var is not None:
                    if r_id == assign["room_id"]:
                        solver_engine.model.Add(var == 1)
                    else:
                        solver_engine.model.Add(var == 0)
                            
    solver_engine.apply_constraints()
    assignments = solver_engine.solve(timeout_seconds=60.0)
    
    if not assignments:
        print("FAILED to solve.")
        return
        
    print("SOLVED successfully. Validating physical constraints...")
    
    registry = InstitutionalEventRegistry()
    for inst_id, assign in assignments.items():
        inst = instances_by_id[inst_id]
        evt_node = events_by_id[inst.parent_event_id]
        is_elective = evt_node.id.startswith("elective_evt_") or any(
            x in evt_node.id for x in ["21CSE421T", "21CSE454T", "21CSE420T", "21CSE414T", "21CSE415T"]
        )
        event_def = InstitutionalEvent(
            event_id=inst_id,
            course_code=evt_node.subject_code,
            course_name=evt_node.name,
            participating_cohorts=list(evt_node.required_cohort_ids),
            faculty_ids=list(evt_node.required_faculty_ids),
            duration_slots=inst.duration_periods,
            required_room_type=str(evt_node.required_room_type),
            requires_lab=(evt_node.subject_type == "LAB"),
            session_type="LAB" if evt_node.subject_type == "LAB" else "LECTURE",
            recurrence_pattern=f"OCCURRENCE_{inst.instance_index}",
            metadata={"elective": is_elective or (evt_node.subject_type == "LAB")}
        )
        registry.register(event_def)

    index = EventOccupancyIndex()
    for inst_id, assign in assignments.items():
        evt = registry.get_by_id(inst_id)
        record = EventOccupancyRecord(
            event_id=inst_id,
            assigned_timeslot=assign["start_slot"],
            duration_slots=evt.duration_slots,
            assigned_room=assign["room_id"],
            participating_cohorts=evt.participating_cohorts,
            participating_faculty=evt.faculty_ids,
            metadata=evt.metadata
        )
        index.add_record(record)

    errors = []
    
    # 1. Section collision detection
    section_slots = {}
    for record in index.get_all_records():
        for cohort in record.participating_cohorts:
            if cohort not in section_slots:
                section_slots[cohort] = {}
            for slot in record.occupied_slots:
                if slot in section_slots[cohort]:
                    evt_a = registry.get_by_id(section_slots[cohort][slot])
                    evt_b = registry.get_by_id(record.event_id)
                    is_real_collision = CohortParticipationResolver.is_collision(cohort, evt_a, evt_b)
                    if is_real_collision:
                        errors.append(f"Section overlap: {cohort} at slot {slot} between {section_slots[cohort][slot]} and {record.event_id}")
                else:
                    section_slots[cohort][slot] = record.event_id

    # 2. Faculty collision detection (NO Y4 BYPASS)
    faculty_slots = {}
    for record in index.get_all_records():
        for fac in record.participating_faculty:
            if fac not in faculty_slots:
                faculty_slots[fac] = {}
            for slot in record.occupied_slots:
                if slot in faculty_slots[fac]:
                    evt_a = registry.get_by_id(faculty_slots[fac][slot])
                    evt_b = registry.get_by_id(record.event_id)
                    if evt_a and evt_b and evt_a.course_code == evt_b.course_code:
                        continue
                    errors.append(f"Faculty overlap: {fac} at slot {slot} between {faculty_slots[fac][slot]} and {record.event_id}")
                else:
                    faculty_slots[fac][slot] = record.event_id

    # 3. Room collision detection (NO Y4 BYPASS & STRIPPING _Y4)
    room_slots = {}
    for record in index.get_all_records():
        if record.assigned_room:
            # Strip _Y4 to check physical room overlap!
            room = record.assigned_room.replace("_Y4", "")
            if room not in room_slots:
                room_slots[room] = {}
            for slot in record.occupied_slots:
                if slot in room_slots[room]:
                    evt_a = registry.get_by_id(room_slots[room][slot])
                    evt_b = registry.get_by_id(record.event_id)
                    is_real_collision = True
                    if evt_a and evt_b:
                        shared_cohorts = set(evt_a.participating_cohorts) & set(evt_b.participating_cohorts)
                        if shared_cohorts:
                            cohort_sample = next(iter(shared_cohorts))
                            is_real_collision = CohortParticipationResolver.is_collision(cohort_sample, evt_a, evt_b)
                        else:
                            is_real_collision = True
                    if is_real_collision:
                        errors.append(f"Room overlap (physical): {room} at slot {slot} between {room_slots[room][slot]} and {record.event_id}")
                else:
                    room_slots[room][slot] = record.event_id

    print(f"\nTotal physical world conflicts: {len(errors)}")
    for err in errors[:20]:
        print(f" - {err}")
    if len(errors) > 20:
        print(f" ... and {len(errors) - 20} more.")

if __name__ == "__main__":
    check_solution()
