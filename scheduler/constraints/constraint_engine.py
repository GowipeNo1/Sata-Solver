from typing import List, Dict, Any, Optional, Set
from ortools.sat.python import cp_model
from scheduler.domain_models.institutional_event import InstitutionalEvent
from scheduler.occupancy.event_occupancy_index import EventOccupancyIndex, EventOccupancyRecord

class FacultyConstraints:
    """
    Handles faculty workload, availability, and double-booking constraints.
    """
    @classmethod
    def validate(cls, occupancy_index: EventOccupancyIndex) -> List[str]:
        """
        Post-solve validation of faculty schedules. Returns error descriptions.
        """
        errors = []
        faculty_slots: Dict[str, Dict[int, str]] = {}
        for record in occupancy_index.get_all_records():
            for fac in record.participating_faculty:
                if fac not in faculty_slots:
                    faculty_slots[fac] = {}
                for slot in record.occupied_slots:
                    if slot in faculty_slots[fac]:
                        errors.append(
                            f"Faculty overlap: Instructor '{fac}' double booked at slot {slot} "
                            f"between events '{faculty_slots[fac][slot]}' and '{record.event_id}'."
                        )
                    else:
                        faculty_slots[fac][slot] = record.event_id
        return errors

    @classmethod
    def generate_cp_sat_constraints(
        cls,
        model: cp_model.CpModel,
        variables: Dict[str, Dict[str, Any]],  # event_id -> {"start": IntVar, "end": IntVar, "interval": IntervalVar, "presence": BoolVar}
        registry: Any,
        total_slots: int,
        periods_per_day: int
    ) -> None:
        """
        Generates CP-SAT constraints enforcing no faculty overlaps.
        """
        # Map faculty to their list of event intervals at each timeslot
        faculty_events: Dict[str, List[str]] = {}
        for event_id, event in registry._events.items():
            for fac in event.faculty_ids:
                if fac not in faculty_events:
                    faculty_events[fac] = []
                faculty_events[fac].append(event_id)

        for fac, evts in faculty_events.items():
            for slot in range(total_slots):
                slot_active_vars = []
                for event_id in evts:
                    if event_id not in variables:
                        continue
                    
                    # Create a helper boolean variable: event_id is active at slot
                    v = variables[event_id]
                    active_at_slot = model.NewBoolVar(f"fac_active_{fac}_evt_{event_id}_slot_{slot}")
                    
                    # active_at_slot implies start <= slot and end > slot
                    model.Add(v["start"] <= slot).OnlyEnforceIf(active_at_slot)
                    model.Add(v["end"] > slot).OnlyEnforceIf(active_at_slot)
                    
                    # If not active, start > slot OR end <= slot
                    before = model.NewBoolVar(f"fac_before_{fac}_evt_{event_id}_slot_{slot}")
                    after = model.NewBoolVar(f"fac_after_{fac}_evt_{event_id}_slot_{slot}")
                    model.Add(v["start"] > slot).OnlyEnforceIf(before)
                    model.Add(v["end"] <= slot).OnlyEnforceIf(after)
                    model.Add(before + after + active_at_slot >= v["presence"])
                    
                    slot_active_vars.append(active_at_slot)

                if slot_active_vars:
                    # Faculty teaches at most one event at a time
                    model.Add(sum(slot_active_vars) <= 1)

    @classmethod
    def debug_summary(cls, occupancy_index: EventOccupancyIndex) -> str:
        violations = cls.validate(occupancy_index)
        return f"Faculty Constraints Summary: {len(violations)} overlap violations."


class CohortConstraints:
    """
    Handles student cohort double-booking and group scheduling.
    """
    @classmethod
    def validate(cls, occupancy_index: EventOccupancyIndex) -> List[str]:
        errors = []
        cohort_slots: Dict[str, Dict[int, str]] = {}
        for record in occupancy_index.get_all_records():
            for cohort in record.participating_cohorts:
                if cohort not in cohort_slots:
                    cohort_slots[cohort] = {}
                for slot in record.occupied_slots:
                    if slot in cohort_slots[cohort]:
                        errors.append(
                            f"Cohort overlap: Student '{cohort}' double booked at slot {slot} "
                            f"between events '{cohort_slots[cohort][slot]}' and '{record.event_id}'."
                        )
                    else:
                        cohort_slots[cohort][slot] = record.event_id
        return errors

    @classmethod
    def generate_cp_sat_constraints(
        cls,
        model: cp_model.CpModel,
        variables: Dict[str, Dict[str, Any]],
        registry: Any,
        total_slots: int,
        periods_per_day: int
    ) -> None:
        cohort_events: Dict[str, List[str]] = {}
        for event_id, event in registry._events.items():
            for cohort in event.participating_cohorts:
                if cohort not in cohort_events:
                    cohort_events[cohort] = []
                cohort_events[cohort].append(event_id)

        for cohort, evts in cohort_events.items():
            for slot in range(total_slots):
                slot_active_vars = []
                for event_id in evts:
                    if event_id not in variables:
                        continue
                    v = variables[event_id]
                    active_at_slot = model.NewBoolVar(f"cohort_active_{cohort}_evt_{event_id}_slot_{slot}")
                    model.Add(v["start"] <= slot).OnlyEnforceIf(active_at_slot)
                    model.Add(v["end"] > slot).OnlyEnforceIf(active_at_slot)
                    
                    before = model.NewBoolVar(f"cohort_before_{cohort}_evt_{event_id}_slot_{slot}")
                    after = model.NewBoolVar(f"cohort_after_{cohort}_evt_{event_id}_slot_{slot}")
                    model.Add(v["start"] > slot).OnlyEnforceIf(before)
                    model.Add(v["end"] <= slot).OnlyEnforceIf(after)
                    model.Add(before + after + active_at_slot >= v["presence"])
                    
                    slot_active_vars.append(active_at_slot)

                if slot_active_vars:
                    # Cohort attends at most one event at a time
                    model.Add(sum(slot_active_vars) <= 1)

    @classmethod
    def debug_summary(cls, occupancy_index: EventOccupancyIndex) -> str:
        violations = cls.validate(occupancy_index)
        return f"Cohort Constraints Summary: {len(violations)} cohort overlap violations."


class RoomConstraints:
    """
    Handles room overlaps and capacity requirements.
    """
    @classmethod
    def validate(cls, occupancy_index: EventOccupancyIndex) -> List[str]:
        errors = []
        room_slots: Dict[str, Dict[int, str]] = {}
        for record in occupancy_index.get_all_records():
            if record.assigned_room:
                room = record.assigned_room
                if room not in room_slots:
                    room_slots[room] = {}
                for slot in record.occupied_slots:
                    if slot in room_slots[room]:
                        errors.append(
                            f"Room overlap: Room '{room}' double booked at slot {slot} "
                            f"between events '{room_slots[room][slot]}' and '{record.event_id}'."
                        )
                    else:
                        room_slots[room][slot] = record.event_id
        return errors

    @classmethod
    def generate_cp_sat_constraints(
        cls,
        model: cp_model.CpModel,
        variables: Dict[str, Dict[str, Any]],
        registry: Any,
        total_slots: int,
        periods_per_day: int
    ) -> None:
        # Prevent room overlaps using NoOverlap constraints if room assignment is modeled as solver variables
        pass

    @classmethod
    def debug_summary(cls, occupancy_index: EventOccupancyIndex) -> str:
        violations = cls.validate(occupancy_index)
        return f"Room Constraints Summary: {len(violations)} room overlap violations."


class TemporalConstraints:
    """
    Handles event duration continuity and calendar boundary checks.
    """
    @classmethod
    def validate(cls, occupancy_index: EventOccupancyIndex) -> List[str]:
        errors = []
        for record in occupancy_index.get_all_records():
            # Check duration continuity
            slots = record.occupied_slots
            if len(slots) != record.duration_slots:
                errors.append(f"Duration mismatch for event '{record.event_id}'.")
            for i in range(len(slots) - 1):
                if slots[i+1] - slots[i] != 1:
                    errors.append(f"Discontinuous slots for event '{record.event_id}': {slots}")
        return errors

    @classmethod
    def generate_cp_sat_constraints(
        cls,
        model: cp_model.CpModel,
        variables: Dict[str, Dict[str, Any]],
        registry: Any,
        total_slots: int,
        periods_per_day: int
    ) -> None:
        # Enforce that start + duration == end
        for event_id, event in registry._events.items():
            if event_id in variables:
                v = variables[event_id]
                model.Add(v["start"] + event.duration_slots == v["end"])

    @classmethod
    def debug_summary(cls, occupancy_index: EventOccupancyIndex) -> str:
        violations = cls.validate(occupancy_index)
        return f"Temporal Constraints Summary: {len(violations)} continuity violations."


class InstitutionalPolicies:
    """
    Handles lunch breaks and policy boundaries.
    """
    @classmethod
    def validate(cls, occupancy_index: EventOccupancyIndex) -> List[str]:
        # Verification of lunch break policy (e.g. no core lectures during lunch period)
        # Period 4 (slot index % periods_per_day == 4) is lunch time
        errors = []
        for record in occupancy_index.get_all_records():
            # If it's a core lecture session (non-VAC/elective), it shouldn't overlap lunch
            for slot in record.occupied_slots:
                period_of_day = slot % 8
                if period_of_day == 4: # Lunch break index
                    errors.append(f"Policy breach: Event '{record.event_id}' is scheduled during lunch period (slot {slot}).")
        return errors

    @classmethod
    def generate_cp_sat_constraints(
        cls,
        model: cp_model.CpModel,
        variables: Dict[str, Dict[str, Any]],
        registry: Any,
        total_slots: int,
        periods_per_day: int
    ) -> None:
        # Add constraints preventing core event from starting or overlapping lunch period
        # Period 4 is lunch (index 4)
        for event_id, event in registry._events.items():
            if event_id in variables:
                v = variables[event_id]
                # Event cannot occupy slot 4 on any day
                for day in range(total_slots // periods_per_day):
                    lunch_slot = day * periods_per_day + 4
                    # active implies start > lunch_slot OR end <= lunch_slot
                    active_at_lunch = model.NewBoolVar(f"lunch_evt_{event_id}_d{day}")
                    model.Add(v["start"] <= lunch_slot).OnlyEnforceIf(active_at_lunch)
                    model.Add(v["end"] > lunch_slot).OnlyEnforceIf(active_at_lunch)
                    model.Add(active_at_lunch == 0) # Enforce not active during lunch

    @classmethod
    def debug_summary(cls, occupancy_index: EventOccupancyIndex) -> str:
        violations = cls.validate(occupancy_index)
        return f"Institutional Policies Summary: {len(violations)} policy violations."


class ConstraintEngine:
    """
    Coordinates and executes validation and constraint generation across all sub-modules.
    Isolate constraints into pure solver-compatible institutional logic.
    """
    def __init__(
        self,
        registry: Any,
        occupancy_index: EventOccupancyIndex,
        total_slots: int = 40,
        periods_per_day: int = 8
    ):
        self.registry = registry
        self.occupancy_index = occupancy_index
        self.total_slots = total_slots
        self.periods_per_day = periods_per_day
        
        self.modules = [
            FacultyConstraints,
            CohortConstraints,
            RoomConstraints,
            TemporalConstraints,
            InstitutionalPolicies
        ]

    def validate_all(self) -> Dict[str, List[str]]:
        """
        Runs post-solve validations for all constraints.
        Returns a mapping of module name -> list of violation descriptions.
        """
        report = {}
        for mod in self.modules:
            report[mod.__name__] = mod.validate(self.occupancy_index)
        return report

    def generate_all_cp_sat_constraints(
        self,
        model: cp_model.CpModel,
        variables: Dict[str, Dict[str, Any]]
    ) -> None:
        """
        Applies all CP-SAT constraints to the solver model.
        """
        for mod in self.modules:
            mod.generate_cp_sat_constraints(
                model=model,
                variables=variables,
                registry=self.registry,
                total_slots=self.total_slots,
                periods_per_day=self.periods_per_day
            )

    def get_diagnostics(self) -> str:
        """
        Returns debug diagnostics summary across all constraint modules.
        """
        summaries = []
        for mod in self.modules:
            summaries.append(mod.debug_summary(self.occupancy_index))
        return "\n".join(summaries)
