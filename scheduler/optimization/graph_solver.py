import time
from typing import List, Dict, Set, Tuple, Any, Optional
from ortools.sat.python import cp_model
from scheduler.domain_models.graph_models import (
    StudentCohortNode, FacultyNode, RoomNode, InstitutionalEventNode, EventInstanceNode, ResourceType, RoomType, SubjectType
)
from scheduler.domain_models.enums import SubjectPriority
from scheduler.domain_models.models import AcademicCalendar, ElectiveGroup

class CPVarRegistry:
    def __init__(self):
        # event_instance_id -> {"start": IntVar, "end": IntVar, "interval": IntervalVar, "presence": BoolVar}
        self.event_vars: Dict[str, Dict[str, Any]] = {}
        # (event_instance_id, room_id) -> BoolVar
        self.room_allocations: Dict[Tuple[str, str], Any] = {}
        # (resource_type, resource_id, timeslot_id) -> List[BoolVar]  (kept for backward compat)
        self.occupancy_grid: Dict[Tuple[ResourceType, str, int], List[Any]] = {}

class GraphSolverEngine:
    def __init__(
        self,
        cohorts: List[StudentCohortNode],
        faculties: List[FacultyNode],
        rooms: List[RoomNode],
        events: List[InstitutionalEventNode],
        instances: List[EventInstanceNode],
        calendar: AcademicCalendar,
        elective_groups: List[ElectiveGroup] = None,
        home_rooms: Dict[str, str] = None
    ):
        self.cohorts = cohorts
        self.faculties = faculties
        self.rooms = rooms
        self.events = events
        self.instances = instances
        self.calendar = calendar
        self.elective_groups = elective_groups or []
        # home_rooms: cohort_id -> pre-assigned classroom room_id (lecture hall)
        # Faculty travel to these rooms; labs still allocated from the pool.
        self.home_rooms: Dict[str, str] = home_rooms or {}
        # Set of (inst_id, room_id) pairs where room is pinned (no BoolVar)
        self._pinned_room_pairs: set = set()
        
        self.model = cp_model.CpModel()
        self.registry = CPVarRegistry()
        self.timeslots = [ts.id for ts in calendar.time_slots]
        self.periods_per_day = calendar.periods_per_day
        self.days_per_week = calendar.days_per_week
        
        self.events_dict = {e.id: e for e in events}
        
        # Resource -> list of (optional) intervals for NoOverlap
        # Key: (resource_type, resource_id, suffix)  Value: list of IntervalVar
        self._resource_intervals: Dict[Tuple[ResourceType, str, str], List[Any]] = {}
        # Custom tracking for faculty intervals with course codes to allow combined elective overlaps
        self._custom_faculty_intervals: Dict[Tuple[str, str], List[Tuple[Any, str]]] = {}

        # Identify non-anchor elective events to bypass cohort NoOverlap constraints
        self._elective_event_ids: Set[str] = set()
        self._non_anchor_event_ids: Set[str] = set()
        for eg in self.elective_groups:
            eg_event_ids = []
            for e in self.events:
                for eg_sub_id in eg.subject_ids:
                    if eg_sub_id in e.id:
                        eg_event_ids.append(e.id)
                        break
            if eg_event_ids:
                self._elective_event_ids.update(eg_event_ids)
            if len(eg_event_ids) > 1:
                # Keep the first as anchor, register others as non-anchor
                for evt_id in eg_event_ids[1:]:
                    self._non_anchor_event_ids.add(evt_id)

    def _add_resource_interval(self, res_type: ResourceType, res_id: str, interval_var: Any, is_y4: bool = False):
        if res_type == ResourceType.STUDENT_COHORT and is_y4:
            return  # Skip Y4 section overlaps since electives are not modeled as ElectiveGroups
            
        # Faculty overlaps are tracked in custom pairwise checks, so skip here
        if res_type == ResourceType.FACULTY:
            return

        # LAB rooms are shared across all years, so use suffix 'CONCURRENT' to prevent Y1-Y3 and Y4 overlaps
        if res_type == ResourceType.ROOM and res_id.startswith("LAB-"):
            key = (res_type, res_id, "CONCURRENT")
        else:
            suffix = "Y4" if is_y4 else "Y1-Y3"
            key = (res_type, res_id, suffix)
            
        if key not in self._resource_intervals:
            self._resource_intervals[key] = []
        self._resource_intervals[key].append(interval_var)

    def build_variables(self):
        """
        Generates decision variables per EventInstanceNode.

        Room assignment strategy (SRM model — faculty travel to students):
          - LECTURE events: room is pre-determined from section’s home classroom.
            No solver BoolVar needed; no room collision possible (1 section per room).
          - LAB / JOINT events: room picked from the shared lab pool via optional
            interval variables and the standard AddExactlyOne constraint.
        """
        max_slot = len(self.timeslots)
        
        for inst in self.instances:
            event = self.events_dict[inst.parent_event_id]
            dur = inst.duration_periods
            is_y4 = any(c_id.startswith("Y4") or "Y4" in c_id for c_id in event.required_cohort_ids)
            
            # 1. Temporal variables — shared across all room choices for this instance
            start_var = self.model.NewIntVar(0, max_slot - dur, f"start_{inst.id}")
            end_var = self.model.NewIntVar(dur, max_slot, f"end_{inst.id}")
            
            # Enforce end = start + duration
            self.model.Add(end_var == start_var + dur)
            
            # Prevent overlap with lunch period (period index 4)
            for ts in self.timeslots:
                p = ts % 8
                if p == 4 or (p < 4 and p + dur > 4):
                    self.model.Add(start_var != ts)
            
            # Prevent overlap with morning break (between period index 1 and 2)
            if dur > 1:
                for ts in self.timeslots:
                    p = ts % 8
                    if p <= 1 and p + dur - 1 >= 2:
                        self.model.Add(start_var != ts)
            
            # No cross-day: session must not span midnight boundary
            start_day = self.model.NewIntVar(0, self.days_per_week - 1, f"sday_{inst.id}")
            end_day = self.model.NewIntVar(0, self.days_per_week - 1, f"eday_{inst.id}")
            self.model.AddDivisionEquality(start_day, start_var, self.periods_per_day)
            end_minus1 = self.model.NewIntVar(0, max_slot - 1, f"em1_{inst.id}")
            self.model.Add(end_minus1 == end_var - 1)
            self.model.AddDivisionEquality(end_day, end_minus1, self.periods_per_day)
            self.model.Add(start_day == end_day)

            # 2. Determine if this event has a pre-assigned home room
            #    A lecture is pinned to the section’s classroom if ALL cohorts share
            #    the same home room (true for single-section lectures).
            is_lab = (event.room_type == RoomType.LABORATORY) if hasattr(event, "room_type") else \
                     (event.required_room_type == RoomType.LABORATORY)

            # Collect unique home rooms for this event’s cohorts
            cohort_home_rooms = [
                self.home_rooms[c_id]
                for c_id in event.required_cohort_ids
                if c_id in self.home_rooms
            ]
            unique_home_rooms = list(dict.fromkeys(cohort_home_rooms))  # preserve order, deduplicate

            # Pin to home room only for non-lab, non-elective events with a single home room
            can_pin = (not is_lab) and (event.id not in self._elective_event_ids) and (len(unique_home_rooms) == 1)

            # 3a. LECTURE — pin room directly (no solver choice needed)
            if can_pin:
                pinned_room_id = unique_home_rooms[0]
                # Track as pinned — avoid storing a sentinel in room_allocations
                # (OR-Tools overrides __eq__ on BoolVars, string comparison breaks)
                self.registry.room_allocations[(inst.id, pinned_room_id)] = None
                self._pinned_room_pairs.add((inst.id, pinned_room_id))

                # Register a fixed interval for this room’s NoOverlap list
                presence_var = self.model.NewBoolVar(f"presence_{inst.id}")
                self.model.Add(presence_var == 1)
                fixed_interval = self.model.NewOptionalIntervalVar(
                    start_var, dur, end_var, presence_var, f"interval_{inst.id}"
                )
                # Room interval — also fixed since we own the room
                self._add_resource_interval(ResourceType.ROOM, pinned_room_id, fixed_interval, is_y4=is_y4)

            # 3b. LAB or shared event — solver picks from the matching room pool
            else:
                allowed_rooms = [r for r in self.rooms if r.room_type == event.required_room_type]
                if is_y4:
                    allowed_rooms = [r for r in allowed_rooms if r.id.endswith("_Y4")]
                else:
                    allowed_rooms = [r for r in allowed_rooms if not r.id.endswith("_Y4")]
                room_vars: Dict[str, Any] = {}

                for room in allowed_rooms:
                    room_bool = self.model.NewBoolVar(f"room_{room.id}_for_{inst.id}")
                    self.registry.room_allocations[(inst.id, room.id)] = room_bool
                    room_vars[room.id] = room_bool

                    opt_interval = self.model.NewOptionalIntervalVar(
                        start_var, dur, end_var, room_bool, f"rinterval_{inst.id}_{room.id}"
                    )
                    self._add_resource_interval(ResourceType.ROOM, room.id, opt_interval, is_y4=is_y4)

                if allowed_rooms:
                    self.model.AddExactlyOne(list(room_vars.values()))

                presence_var = self.model.NewBoolVar(f"presence_{inst.id}")
                self.model.Add(presence_var == 1)
                fixed_interval = self.model.NewOptionalIntervalVar(
                    start_var, dur, end_var, presence_var, f"interval_{inst.id}"
                )

            self.registry.event_vars[inst.id] = {
                "start": start_var,
                "end": end_var,
                "interval": fixed_interval,
                "presence": presence_var,
                "start_day": start_day,
            }

            # Register fixed interval for faculty (custom track) and cohort NoOverlap
            for f_id in event.required_faculty_ids:
                key = (f_id, "CONCURRENT")
                if key not in self._custom_faculty_intervals:
                    self._custom_faculty_intervals[key] = []
                self._custom_faculty_intervals[key].append((fixed_interval, event.subject_code))

            for c_id in event.required_cohort_ids:
                if event.id not in self._non_anchor_event_ids:
                    self._add_resource_interval(ResourceType.STUDENT_COHORT, c_id, fixed_interval, is_y4=is_y4)

    def apply_constraints(self):
        """
        Applies graph-wide scheduling rules using efficient NoOverlap constraints.
        """
        # 1. Resource Collision Avoidance via CP-SAT's native NoOverlap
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
                continue  # Skip day spreading check for Y4 since they are pre-pinned
                
            insts_for_evt = [i for i in self.instances if i.parent_event_id == event.id]
            if len(insts_for_evt) <= 1:
                continue
            
            day_vars = [self.registry.event_vars[i.id]["start_day"] for i in insts_for_evt]
            n = len(insts_for_evt)
            
            if n <= self.days_per_week:
                # Can spread at most 1 per day — use efficient AllDifferent
                self.model.AddAllDifferent(day_vars)
            else:
                # More instances than days: spread evenly (ceil per day)
                max_per_day = -(-n // self.days_per_week)  # ceil division
                for d in range(self.days_per_week):
                    on_day = []
                    for inst_idx, inst in enumerate(insts_for_evt):
                        b = self.model.NewBoolVar(f"on_day_{inst.id}_d{d}")
                        self.model.Add(day_vars[inst_idx] == d).OnlyEnforceIf(b)
                        self.model.Add(day_vars[inst_idx] != d).OnlyEnforceIf(b.Not())
                        on_day.append(b)
                    self.model.Add(sum(on_day) <= max_per_day)

        # 3. Elective groups time synchronization (parallel courses run at same time)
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

        # 4. Soft constraints:
        # - Higher credit subjects prefer earlier prime slots (periods P1 to P5, indices 0, 1, 2, 3, 5).
        #   Later periods (especially P6, P7) are penalized proportional to the weekly hours (credit weight).
        # - Namesake subjects (like library, seminar, ethics, etc.) prefer the very last slots of the day (P6, P7).
        #   Earlier periods are penalized to push namesake subjects to the end of the day.
        objective_terms = []
        
        for inst in self.instances:
            event = self.events_dict[inst.parent_event_id]
            h = event.weekly_frequency * event.duration_periods
            is_namesake = (event.subject_priority == SubjectPriority.SUPPORTING)
            start_var = self.registry.event_vars[inst.id]["start"]
            
            penalties_array = []
            for ts in self.timeslots:
                p = ts % 8
                if p == 4:
                    penalties_array.append(0)  # lunch slot is blocked anyway
                    continue
                
                penalty = 0
                # Rule A: Penalize later slots for higher-credit courses
                p_factors = {0: 0, 1: 10, 2: 30, 3: 60, 5: 120, 6: 200, 7: 300}
                penalty += h * p_factors.get(p, 0)
                
                # Rule B: Namesake subjects prefer late slots (P6, P7)
                if is_namesake:
                    namesake_penalties = {0: 100, 1: 80, 2: 60, 3: 40, 5: 20, 6: 10, 7: 0}
                    penalty += namesake_penalties.get(p, 0)
                    
                penalties_array.append(penalty)
                
            inst_penalty = self.model.NewIntVar(0, max(penalties_array), f"penalty_{inst.id}")
            self.model.AddElement(start_var, penalties_array, inst_penalty)
            objective_terms.append(inst_penalty)
            
        # 5. Encourage Period 1 (P1, index 0 of day) to be occupied for all cohorts on all days
        p1_bonuses = []
        for cohort in self.cohorts:
            cohort_instances = []
            for inst in self.instances:
                evt = self.events_dict[inst.parent_event_id]
                if cohort.id in evt.required_cohort_ids:
                    cohort_instances.append(inst)
            
            if not cohort_instances:
                continue
                
            for day in range(self.days_per_week):
                p1_slot_id = day * self.periods_per_day
                
                inst_starts_at_p1 = []
                for inst in cohort_instances:
                    start_var = self.registry.event_vars[inst.id]["start"]
                    is_p1 = self.model.NewBoolVar(f"p1_start_{inst.id}_d{day}")
                    self.model.Add(start_var == p1_slot_id).OnlyEnforceIf(is_p1)
                    self.model.Add(start_var != p1_slot_id).OnlyEnforceIf(is_p1.Not())
                    inst_starts_at_p1.append(is_p1)
                
                if inst_starts_at_p1:
                    cohort_day_p1_filled = self.model.NewBoolVar(f"p1_filled_{cohort.id}_d{day}")
                    self.model.AddMaxEquality(cohort_day_p1_filled, inst_starts_at_p1)
                    p1_bonuses.append(cohort_day_p1_filled)

        # 6. Penalize gaps before namesake subjects (like Yoga) to schedule them closer to other classes
        namesake_gap_vars = []
        for cohort in self.cohorts:
            cohort_instances = []
            for inst in self.instances:
                evt = self.events_dict[inst.parent_event_id]
                if cohort.id in evt.required_cohort_ids:
                    cohort_instances.append(inst)
            
            cohort_namesake_insts = [inst for inst in cohort_instances if self.events_dict[inst.parent_event_id].subject_priority == SubjectPriority.SUPPORTING]
            cohort_core_insts = [inst for inst in cohort_instances if self.events_dict[inst.parent_event_id].subject_priority != SubjectPriority.SUPPORTING]
            
            if not cohort_namesake_insts or not cohort_core_insts:
                continue
                
            for day in range(self.days_per_week):
                p1_slot_id = day * self.periods_per_day
                
                is_core_active = []
                is_namesake_active = []
                
                for p in range(self.periods_per_day):
                    slot_id = p1_slot_id + p
                    
                    core_at_slot = []
                    for inst in cohort_core_insts:
                        dur = inst.duration_periods
                        start_var = self.registry.event_vars[inst.id]["start"]
                        
                        is_at_slot = self.model.NewBoolVar(f"core_act_{cohort.id}_d{day}_p{p}_inst_{inst.id}")
                        cond1 = self.model.NewBoolVar(f"c1_{cohort.id}_d{day}_p{p}_inst_{inst.id}")
                        self.model.Add(start_var <= slot_id).OnlyEnforceIf(cond1)
                        self.model.Add(start_var > slot_id).OnlyEnforceIf(cond1.Not())
                        
                        cond2 = self.model.NewBoolVar(f"c2_{cohort.id}_d{day}_p{p}_inst_{inst.id}")
                        self.model.Add(start_var > slot_id - dur).OnlyEnforceIf(cond2)
                        self.model.Add(start_var <= slot_id - dur).OnlyEnforceIf(cond2.Not())
                        
                        self.model.Add(is_at_slot == 1).OnlyEnforceIf([cond1, cond2])
                        self.model.Add(is_at_slot == 0).OnlyEnforceIf(cond1.Not())
                        self.model.Add(is_at_slot == 0).OnlyEnforceIf(cond2.Not())
                        core_at_slot.append(is_at_slot)
                    
                    is_core_p = self.model.NewBoolVar(f"is_core_{cohort.id}_d{day}_p{p}")
                    if core_at_slot:
                        self.model.AddMaxEquality(is_core_p, core_at_slot)
                    else:
                        self.model.Add(is_core_p == 0)
                    is_core_active.append(is_core_p)
                    
                    namesake_at_slot = []
                    for inst in cohort_namesake_insts:
                        dur = inst.duration_periods
                        start_var = self.registry.event_vars[inst.id]["start"]
                        
                        is_at_slot = self.model.NewBoolVar(f"ns_act_{cohort.id}_d{day}_p{p}_inst_{inst.id}")
                        cond1 = self.model.NewBoolVar(f"nsc1_{cohort.id}_d{day}_p{p}_inst_{inst.id}")
                        self.model.Add(start_var <= slot_id).OnlyEnforceIf(cond1)
                        self.model.Add(start_var > slot_id).OnlyEnforceIf(cond1.Not())
                        
                        cond2 = self.model.NewBoolVar(f"nsc2_{cohort.id}_d{day}_p{p}_inst_{inst.id}")
                        self.model.Add(start_var > slot_id - dur).OnlyEnforceIf(cond2)
                        self.model.Add(start_var <= slot_id - dur).OnlyEnforceIf(cond2.Not())
                        
                        self.model.Add(is_at_slot == 1).OnlyEnforceIf([cond1, cond2])
                        self.model.Add(is_at_slot == 0).OnlyEnforceIf(cond1.Not())
                        self.model.Add(is_at_slot == 0).OnlyEnforceIf(cond2.Not())
                        namesake_at_slot.append(is_at_slot)
                        
                    is_ns_p = self.model.NewBoolVar(f"is_ns_{cohort.id}_d{day}_p{p}")
                    if namesake_at_slot:
                        self.model.AddMaxEquality(is_ns_p, namesake_at_slot)
                    else:
                        self.model.Add(is_ns_p == 0)
                    is_namesake_active.append(is_ns_p)
                
                for p in range(1, self.periods_per_day - 1):
                    core_before = self.model.NewBoolVar(f"ns_gap_core_bef_{cohort.id}_d{day}_p{p}")
                    self.model.AddMaxEquality(core_before, is_core_active[:p])
                    
                    ns_after = self.model.NewBoolVar(f"ns_gap_ns_aft_{cohort.id}_d{day}_p{p}")
                    self.model.AddMaxEquality(ns_after, is_namesake_active[p:])
                    
                    is_free = self.model.NewBoolVar(f"ns_gap_free_{cohort.id}_d{day}_p{p}")
                    self.model.Add(is_core_active[p] + is_namesake_active[p] == 0).OnlyEnforceIf(is_free)
                    self.model.Add(is_core_active[p] + is_namesake_active[p] > 0).OnlyEnforceIf(is_free.Not())
                    
                    gap_var = self.model.NewBoolVar(f"ns_gap_ind_{cohort.id}_d{day}_p{p}")
                    self.model.Add(gap_var >= core_before + ns_after + is_free - 2)
                    namesake_gap_vars.append(gap_var)

        if objective_terms:
            total_obj = sum(objective_terms)
            if p1_bonuses:
                total_obj -= 50000 * sum(p1_bonuses)
            if namesake_gap_vars:
                total_obj += 500 * sum(namesake_gap_vars)
            self.model.Minimize(total_obj)

    def solve(self, timeout_seconds: float = 60.0) -> Optional[Dict[str, Any]]:
        """
        Solves the CP-SAT model and returns assignments.
        """
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = timeout_seconds
        try:
            from backend.config import config
            workers = config.SOLVER_WORKERS
        except ImportError:
            import os
            workers = int(os.environ.get("SOLVER_WORKERS", "8"))
        solver.parameters.num_search_workers = workers
        solver.parameters.log_search_progress = False
        
        status = solver.Solve(self.model)
        if status not in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
            return None
            
        solved_assignments = {}
        for inst in self.instances:
            vars_dict = self.registry.event_vars[inst.id]
            start_val = solver.Value(vars_dict["start"])
            end_val = solver.Value(vars_dict["end"])
            
            # Find assigned room
            assigned_room = ""
            event = self.events_dict[inst.parent_event_id]
            is_y4 = any(c_id.startswith("Y4") or "Y4" in c_id for c_id in event.required_cohort_ids)
            allowed_rooms = [r for r in self.rooms if r.room_type == event.required_room_type]
            if is_y4:
                allowed_rooms = [r for r in allowed_rooms if r.id.endswith("_Y4")]
            else:
                allowed_rooms = [r for r in allowed_rooms if not r.id.endswith("_Y4")]
            for room in allowed_rooms:
                # Check if this inst+room was pinned (lecture home room)
                if (inst.id, room.id) in self._pinned_room_pairs:
                    assigned_room = room.id
                    break
                room_active = self.registry.room_allocations.get((inst.id, room.id))
                if room_active is not None and solver.Value(room_active) == 1:
                    assigned_room = room.id
                    break
                    
            solved_assignments[inst.id] = {
                "start_slot": start_val,
                "end_slot": end_val,
                "room_id": assigned_room
            }
            
        return solved_assignments
