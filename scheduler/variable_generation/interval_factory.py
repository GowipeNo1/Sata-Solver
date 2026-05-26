from ortools.sat.python import cp_model
from typing import Dict, List, Tuple, Any
from scheduler.domain_models.models import Subject, Section, AcademicCalendar, Faculty
from scheduler.domain_models.enums import SubjectType

class IntervalFactory:
    """
    Creates CP-SAT IntervalVar objects for THEORY, LAB, and JOINT subjects,
    enforcing contiguity, day-boundary limits (no spillover), and pre-solve
    domain pruning based on faculty availability constraints.
    """
    def __init__(self, model: cp_model.CpModel, calendar: AcademicCalendar, faculties: List[Faculty] = None):
        self.model = model
        self.calendar = calendar
        self.periods_per_day = calendar.periods_per_day
        self.total_slots = len(calendar.time_slots)
        self.faculties_dict = {f.id: f for f in faculties} if faculties else {}

    def create_subject_intervals(
        self, 
        section: Section, 
        subject: Subject
    ) -> List[Dict[str, Any]]:
        """
        Generates intervals for a section-subject pair.
        Returns a list of dictionaries, each containing:
          - 'interval': cp_model.IntervalVar
          - 'start': cp_model.IntVar
          - 'end': cp_model.IntVar
          - 'presence': cp_model.BoolVar (True if optional interval is scheduled)
        """
        intervals = []
        
        if subject.type == SubjectType.LAB:
            # 1. LAB Contiguous multi-hour blocks
            # Labs require split blocks based on contiguous_required duration
            num_blocks = subject.weekly_hours // subject.contiguous_required
            for b in range(num_blocks):
                block_data = self._create_contiguous_block(
                    name=f"LAB_{section.id}_{subject.id}_b{b}",
                    duration=subject.contiguous_required,
                    is_optional=False,
                    subject=subject
                )
                intervals.append(block_data)
                
        elif subject.type == SubjectType.THEORY or subject.type == SubjectType.ELECTIVE or subject.type == SubjectType.VALUE_ADDED:
            # 2. THEORY / Standalone classes: scheduled as single-hour intervals
            for h in range(subject.weekly_hours):
                block_data = self._create_contiguous_block(
                    name=f"THEORY_{section.id}_{subject.id}_h{h}",
                    duration=1,
                    is_optional=False,
                    subject=subject
                )
                intervals.append(block_data)
                
        elif subject.type == SubjectType.JOINT:
            # 3. JOINT Parallel sessions
            # Handled in cooperation with synchronization_factory.py
            # But we create standard intervals here which will then be bound together
            for h in range(subject.weekly_hours):
                block_data = self._create_contiguous_block(
                    name=f"JOINT_{section.id}_{subject.id}_h{h}",
                    duration=1,
                    is_optional=False,
                    subject=subject
                )
                intervals.append(block_data)

        return intervals

    def _create_contiguous_block(
        self, 
        name: str, 
        duration: int, 
        is_optional: bool = False,
        subject: Subject = None
    ) -> Dict[str, Any]:
        """
        Helper that builds start/end integer variables, applies strict day-boundary
        pruning, performs pre-solve domain pruning based on faculty availability,
        and returns the constructed CP-SAT IntervalVar.
        """
        # Day spillover pruning:
        # A block of size 'duration' cannot start at periods where it would spill into the next day.
        # Valid start timeslot IDs:
        valid_starts = []
        for ts_id in range(self.total_slots):
            day_offset = ts_id % self.periods_per_day
            if day_offset + duration <= self.periods_per_day:
                valid_starts.append(ts_id)

        # Faculty unavailable window domain pruning:
        # Remove any start slot that would cause the block to overlap with a faculty unavailable period
        invalid_starts = set()
        if subject and self.faculties_dict:
            for fac_id in subject.faculty_ids:
                if fac_id in self.faculties_dict:
                    fac = self.faculties_dict[fac_id]
                    for window in getattr(fac, "unavailable_windows", []):
                        for ts in self.calendar.time_slots:
                            if ts.day == window.day and window.start_period <= ts.period <= window.end_period:
                                # Timeslot ts.id is unavailable.
                                # A block of length `duration` starting at S occupies [S, S + duration - 1].
                                # S <= ts.id <= S + duration - 1  <=>  ts.id - duration + 1 <= S <= ts.id
                                for s in range(ts.id - duration + 1, ts.id + 1):
                                    invalid_starts.add(s)

        valid_starts = [v for v in valid_starts if v not in invalid_starts]

        # Handle empty valid_starts domain gracefully (avoid CP-SAT MODEL_INVALID crash)
        has_invalid_domain = False
        if not valid_starts:
            valid_starts = [0]
            has_invalid_domain = True

        # Create start variable with pruned domain
        start_domain = cp_model.Domain.FromValues(valid_starts)
        start_var = self.model.NewIntVarFromDomain(start_domain, f"{name}_start")
        
        # End variable is bounded by total timeslots
        end_var = self.model.NewIntVar(0, self.total_slots, f"{name}_end")
        
        # If the block is optional or has an invalid domain, we create it as an optional interval
        if is_optional or has_invalid_domain:
            presence_var = self.model.NewBoolVar(f"{name}_presence")
            if has_invalid_domain:
                # Force presence to 0 since no valid scheduling start exists
                self.model.Add(presence_var == 0)
            interval_var = self.model.NewOptionalIntervalVar(
                start_var, duration, end_var, presence_var, f"{name}_interval"
            )
        else:
            presence_var = self.model.NewBoolVar(f"{name}_presence")
            # Enforce always present (value is 1)
            self.model.Add(presence_var == 1)
            interval_var = self.model.NewIntervalVar(
                start_var, duration, end_var, f"{name}_interval"
            )

        return {
            "interval": interval_var,
            "start": start_var,
            "end": end_var,
            "presence": presence_var,
            "duration": duration
        }
