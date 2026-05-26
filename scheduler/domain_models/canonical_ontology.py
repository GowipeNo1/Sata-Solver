from pydantic import BaseModel, Field, model_validator, field_validator
from typing import List, Set, Optional, Dict, Any, Tuple
from enum import Enum
import hashlib

class ProjectionType(str, Enum):
    FACULTY = "FACULTY"
    SECTION = "SECTION"
    ROOM = "ROOM"

class ClassType(str, Enum):
    THEORY = "THEORY"
    LAB = "LAB"
    TUTORIAL = "TUTORIAL"

class CanonicalBaseModel(BaseModel):
    class Config:
        frozen = True
        validate_assignment = True
        populate_by_name = True
        use_enum_values = True


class EventIdentity(CanonicalBaseModel):
    """
    Immutable representation of an event's identity.
    Provides deterministic hash calculation based on semantic coordinates to prevent duplicates.
    """
    subject_code: str = Field(..., min_length=1)
    class_type: ClassType
    cohort_ids: Set[str] = Field(..., min_length=1)
    faculty_ids: Set[str] = Field(..., min_length=1)
    sequence_index: int = Field(default=0, ge=0)

    @property
    def canonical_id(self) -> str:
        """
        Generates a unique, deterministic, immutable URI for the event.
        Format: EVT:<subject_code>:<class_type>:<cohort_hash>:<faculty_hash>:<sequence_index>
        """
        cohort_str = ",".join(sorted(list(self.cohort_ids)))
        faculty_str = ",".join(sorted(list(self.faculty_ids)))
        
        cohort_hash = hashlib.sha256(cohort_str.encode()).hexdigest()[:8]
        faculty_hash = hashlib.sha256(faculty_str.encode()).hexdigest()[:8]
        
        return f"EVT:{self.subject_code}:{self.class_type}:{cohort_hash}:{faculty_hash}:{self.sequence_index}"


class FacultyProjection(CanonicalBaseModel):
    """
    Represents the projection of a scheduling event onto an instructor's timeline.
    """
    faculty_id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    role: str = Field(default="PRIMARY_INSTRUCTOR")
    weekly_load_impact: int = Field(..., gt=0, description="Load periods consumed by this projection")


class SectionProjection(CanonicalBaseModel):
    """
    Represents the projection of a scheduling event onto a student cohort.
    Supports sub-cohort groupings for electives and labs, and merged groups for joint lectures.
    """
    cohort_id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    student_count: int = Field(..., gt=0)
    is_sub_cohort: bool = Field(default=False)
    parent_section_id: Optional[str] = None


class RoomProjection(CanonicalBaseModel):
    """
    Represents the spatial requirements projected by a scheduling event.
    """
    required_room_type: str = Field(..., min_length=1)
    capacity_demanded: int = Field(..., gt=0)
    equipment_tags: Set[str] = Field(default_factory=set)
    allowed_room_ids: Optional[Set[str]] = None


class EventProjection(CanonicalBaseModel):
    """
    Aggregates all bipartite resource projection coordinates for a scheduling event.
    """
    faculty_projections: List[FacultyProjection] = Field(..., min_length=1)
    section_projections: List[SectionProjection] = Field(..., min_length=1)
    room_projection: RoomProjection

    @model_validator(mode="after")
    def validate_projection_capacities(self) -> "EventProjection":
        # Assert room capacity is sufficient for the total cohort size
        total_students = sum(s.student_count for s in self.section_projections)
        room_cap = self.room_projection.capacity_demanded
        if total_students > room_cap:
            raise ValueError(
                f"Projection capacity violation: total cohort size ({total_students}) "
                f"exceeds room capacity demand ({room_cap})."
            )
        return self


class OccupancyBinding(CanonicalBaseModel):
    """
    Locks the logical requirements of an event to spatial/temporal constraints.
    """
    duration_periods: int = Field(..., gt=0, le=4)
    weekly_frequency: int = Field(..., gt=0, le=10)
    contiguous_required: int = Field(default=1, ge=1)
    allowed_timeslots: Optional[Set[int]] = None
    day_spread_required: bool = Field(default=True)

    @model_validator(mode="after")
    def validate_durations(self) -> "OccupancyBinding":
        if self.contiguous_required > self.duration_periods:
            raise ValueError("contiguous_required cannot exceed duration_periods")
        return self


class InstitutionalEvent(CanonicalBaseModel):
    """
    The Single Source of Truth representing an indivisible academic event.
    """
    identity: EventIdentity
    subject_name: str = Field(..., min_length=1)
    projections: EventProjection
    occupancy_binding: OccupancyBinding
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @property
    def id(self) -> str:
        return self.identity.canonical_id

    @model_validator(mode="after")
    def validate_semantic_integrity(self) -> "InstitutionalEvent":
        # 1. Assert Identity and Projection IDs match
        identity_faculties = self.identity.faculty_ids
        projection_faculties = {f.faculty_id for f in self.projections.faculty_projections}
        if identity_faculties != projection_faculties:
            raise ValueError("Semantic mismatch: EventIdentity faculties do not match EventProjection faculties.")

        identity_cohorts = self.identity.cohort_ids
        projection_cohorts = {c.cohort_id for c in self.projections.section_projections}
        if identity_cohorts != projection_cohorts:
            raise ValueError("Semantic mismatch: EventIdentity cohorts do not match EventProjection cohorts.")

        return self
