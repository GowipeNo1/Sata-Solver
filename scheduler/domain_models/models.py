from pydantic import BaseModel, Field, field_validator, model_validator, ConfigDict
from typing import List, Optional, Set, Dict, Any
from scheduler.domain_models.enums import SubjectType, SubjectPriority, RoomType
from scheduler.domain_models.exceptions import DomainValidationError

# Config model for standard Pydantic validation behavior
class SchedulingBaseModel(BaseModel):
    model_config = ConfigDict(
        use_enum_values=True,
        validate_assignment=True,
        populate_by_name=True,
        frozen=True  # Ensure domain model immutability for mathematical/hashing stability
    )

class TimeWindow(SchedulingBaseModel):
    day: int = Field(..., ge=0, le=6, description="0=Monday, 6=Sunday")
    start_period: int = Field(..., ge=0, description="Start period of availability/unavailability index")
    end_period: int = Field(..., ge=0, description="End period of availability/unavailability index")

    @model_validator(mode="after")
    def validate_range(self) -> "TimeWindow":
        if self.start_period > self.end_period:
            raise DomainValidationError(f"Start period {self.start_period} cannot be greater than end period {self.end_period}")
        return self


class TimeSlot(SchedulingBaseModel):
    id: int = Field(..., ge=0, description="Unique sequential timeline offset ID")
    day: int = Field(..., ge=0, le=6)
    period: int = Field(..., ge=0)
    energy_score: float = Field(default=0.0, description="Period capacity: Morning (+) vs Late Afternoon (-)")
    is_active: bool = Field(default=True, description="Enables slot mask logic")
class Subject(SchedulingBaseModel):
    id: str = Field(..., min_length=1)
    code: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    type: SubjectType
    priority: SubjectPriority = Field(default=SubjectPriority.CORE)
    weekly_hours: int = Field(..., gt=0, description="Total class hours per week")
    contiguous_required: int = Field(default=1, ge=1, description="Minimum contiguous hours block length")
    sync_group: Optional[str] = Field(default=None, description="Group tag for synchronized JOINT subjects")
    energy_weight: float = Field(default=1.0, ge=0.0, le=5.0, description="Subject mental cost weight")
    requires_lab: bool = Field(default=False)
    allowed_room_ids: Optional[Set[str]] = Field(default=None, description="Subset of rooms allowed for this subject")
    faculty_ids: List[str] = Field(default_factory=list, description="IDs of faculties qualified to teach this subject")

    @model_validator(mode="after")
    def validate_type_rules(self) -> "Subject":
        if self.type == SubjectType.LAB:
            if not self.requires_lab:
                raise DomainValidationError("Subjects of type LAB must require a laboratory.", self.id)
            if self.contiguous_required < 2:
                raise DomainValidationError("LAB subjects require contiguous slots of at least 2 hours.", self.id)
        
        if self.type == SubjectType.JOINT and not self.sync_group:
            raise DomainValidationError("JOINT subjects require a non-empty synchronization sync_group.", self.id)
            
        if self.contiguous_required > self.weekly_hours:
            raise DomainValidationError(
                f"Contiguous requirement ({self.contiguous_required}) cannot exceed total weekly hours ({self.weekly_hours}).", 
                self.id
            )
        return self


class Faculty(SchedulingBaseModel):
    id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    department: str = Field(..., min_length=1)
    unavailable_windows: List[TimeWindow] = Field(default_factory=list, description="Hard constraints availability exclusions")
    preferred_windows: List[TimeWindow] = Field(default_factory=list, description="Soft preferences reward targets")
    max_daily_load: int = Field(..., gt=0, le=12, description="Max teaching periods allowed per day")
    max_weekly_load: int = Field(..., gt=0, le=60, description="Max teaching periods allowed per week")

    @model_validator(mode="after")
    def validate_load_limits(self) -> "Faculty":
        if self.max_daily_load > self.max_weekly_load:
            raise DomainValidationError(
                f"max_daily_load ({self.max_daily_load}) cannot exceed max_weekly_load ({self.max_weekly_load}).",
                self.id
            )
        return self


class Room(SchedulingBaseModel):
    id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    type: RoomType
    capacity: int = Field(..., gt=0, description="Student seating count capacity")
    building: str = Field(..., min_length=1)


class Lab(SchedulingBaseModel):
    id: str = Field(..., min_length=1)
    room_id: str = Field(..., min_length=1, description="Physical Room reference ID")
    equipment_tags: Set[str] = Field(default_factory=set, description="Labels identifying specialized equipment (e.g. GPU, BIO_HOOD)")
    specialized_capacity: int = Field(..., gt=0, description="Operating workstation capacity")


class Section(SchedulingBaseModel):
    id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    student_count: int = Field(..., gt=0)
    core_subject_ids: List[str] = Field(..., description="IDs of mandatory courses")
    elective_subject_ids: List[str] = Field(default_factory=list, description="IDs of non-core courses shared across sections")


class ScheduleBlock(SchedulingBaseModel):
    id: str = Field(..., min_length=1)
    section_id: str = Field(..., min_length=1)
    subject_id: str = Field(..., min_length=1)
    faculty_ids: List[str] = Field(..., min_items=1)
    room_id: str = Field(..., min_length=1)
    time_slot_ids: List[int] = Field(..., min_items=1)

    @field_validator("time_slot_ids")
    @classmethod
    def validate_sequential_slots(cls, v: List[int]) -> List[int]:
        # Enforce that schedule blocks must reside in chronological order
        sorted_v = sorted(v)
        for i in range(len(sorted_v) - 1):
            if sorted_v[i+1] - sorted_v[i] != 1:
                raise DomainValidationError("Timetable ScheduleBlocks must occupy contiguous time-slot tracks.")
        return sorted_v


class ConstraintProfile(SchedulingBaseModel):
    id: str = Field(..., min_length=1)
    max_consecutive_faculty_hours: int = Field(default=3, ge=1, le=8)
    max_consecutive_student_hours: int = Field(default=4, ge=1, le=8)
    lunch_break_mandatory: bool = Field(default=True)
    lunch_break_start_period: int = Field(default=4, ge=1, le=7)
    lunch_break_duration: int = Field(default=1, ge=1, le=2)


class OptimizationProfile(SchedulingBaseModel):
    id: str = Field(..., min_length=1)
    gap_penalty_weight: float = Field(default=100.0, ge=0.0)
    morning_preference_weight: float = Field(default=50.0, ge=0.0)
    workload_balance_weight: float = Field(default=30.0, ge=0.0)
    faculty_preference_weight: float = Field(default=40.0, ge=0.0)


class AcademicCalendar(SchedulingBaseModel):
    id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    days_per_week: int = Field(default=5, ge=1, le=7)
    periods_per_day: int = Field(default=8, ge=1, le=12)
    time_slots: List[TimeSlot] = Field(..., description="Array of time slots corresponding to days and periods count")

    @model_validator(mode="after")
    def validate_calendar_completeness(self) -> "AcademicCalendar":
        expected_slots_count = self.days_per_week * self.periods_per_day
        if len(self.time_slots) != expected_slots_count:
            raise DomainValidationError(
                f"AcademicCalendar has {len(self.time_slots)} slots, expected {expected_slots_count} "
                f"({self.days_per_week} days * {self.periods_per_day} periods)."
            )
        
        # Verify sequential uniqueness
        ids = [slot.id for slot in self.time_slots]
        if len(set(ids)) != expected_slots_count or sorted(ids) != list(range(expected_slots_count)):
            raise DomainValidationError("Time slots inside the calendar must have unique, contiguous sequential indices starting from 0.")
        return self


class CohortGroup(SchedulingBaseModel):
    id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    section_ids: List[str] = Field(..., min_items=1, description="List of section IDs participating in this cohort")


class SharedTeachingBlock(SchedulingBaseModel):
    id: str = Field(..., min_length=1)
    cohort_group_id: str = Field(..., min_length=1, description="ID of the CohortGroup")
    subject_id: str = Field(..., min_length=1, description="Subject taught in this shared block")
    faculty_ids: List[str] = Field(..., min_items=1, description="IDs of faculties teaching this block together")
    weekly_hours: int = Field(..., gt=0, description="Total class hours per week")
    contiguous_required: int = Field(default=1, ge=1, description="Minimum contiguous hours block length")
    requires_lab: bool = Field(default=False)
    allowed_room_ids: Optional[Set[str]] = Field(default=None, description="Subset of rooms allowed for this shared block")

    @model_validator(mode="after")
    def validate_block_rules(self) -> "SharedTeachingBlock":
        if self.contiguous_required > self.weekly_hours:
            raise DomainValidationError(
                f"Contiguous requirement ({self.contiguous_required}) cannot exceed total weekly hours ({self.weekly_hours}).",
                self.id
            )
        return self


class SynchronizationCluster(SchedulingBaseModel):
    id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    block_ids: List[str] = Field(..., min_items=1, description="List of block IDs (SharedTeachingBlock or standard Subject IDs) synchronized")
    sync_type: str = Field(default="TIME", description="TIME or TIME_AND_SPACE")


class ElectiveGroup(SchedulingBaseModel):
    id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    subject_ids: List[str] = Field(..., min_items=1, description="List of elective subject IDs inside this group")
    weekly_hours: int = Field(..., gt=0, description="Total class hours per week for this elective block")
    contiguous_required: int = Field(default=1, ge=1, description="Minimum contiguous hours block length")
    placeholder_mode: bool = Field(default=True, description="Schedules as a synchronized placeholder block when True")
    synchronized: bool = Field(default=True, description="Locks elective subjects to the same timeslots when True")

    @model_validator(mode="after")
    def validate_group_rules(self) -> "ElectiveGroup":
        if self.contiguous_required > self.weekly_hours:
            raise DomainValidationError(
                f"Contiguous requirement ({self.contiguous_required}) cannot exceed total weekly hours ({self.weekly_hours}).",
                self.id
            )
        return self


