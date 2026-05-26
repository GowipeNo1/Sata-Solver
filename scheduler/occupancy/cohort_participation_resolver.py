from enum import Enum
from typing import List, Dict, Any, Optional
from scheduler.domain_models.institutional_event import InstitutionalEvent

class ParticipationType(str, Enum):
    FULL = "FULL"         # Core lecture / mandatory event. Cohort must attend fully.
    PARTIAL = "PARTIAL"   # Elective pools or laboratory sections where cohort split occurs.
    OPTIONAL = "OPTIONAL" # Non-mandatory events (e.g. guest seminars, optional workshops).


class CohortParticipationResolver:
    """
    Resolves cohort participation types across shared courses and elective blocks.
    Determines if two events scheduled at the same slot constitute a hard timetable collision
    or a valid parallel elective / optional session.
    """
    
    @staticmethod
    def resolve_participation(
        cohort_id: str,
        event: InstitutionalEvent
    ) -> ParticipationType:
        """
        Evaluates the event metadata and session type to return the ParticipationType.
        """
        if not event:
            return ParticipationType.FULL
            
        meta = event.metadata or {}
        
        # 1. Seminars and workshops are optional
        if event.session_type in {"SEMINAR", "WORKSHOP"} or meta.get("optional", False):
            return ParticipationType.OPTIONAL
            
        # 2. Lab classes or metadata flagging elective/partial pools
        if event.session_type == "LAB" or meta.get("elective", False) or meta.get("partial", False):
            return ParticipationType.PARTIAL
            
        # 3. Default to FULL for standard core lectures
        return ParticipationType.FULL

    @classmethod
    def is_collision(
        cls,
        cohort_id: str,
        event_a: Optional[InstitutionalEvent],
        event_b: Optional[InstitutionalEvent]
    ) -> bool:
        """
        Determines if scheduling event_a and event_b at the same timeslot represents a collision.
        If either event is a FULL core session, it's a conflict.
        If both are PARTIAL (e.g. parallel electives) or OPTIONAL, it is conflict-free.
        """
        if not event_a or not event_b:
            return False
            
        type_a = cls.resolve_participation(cohort_id, event_a)
        type_b = cls.resolve_participation(cohort_id, event_b)
        
        # If either requires full attendance, they cannot run in parallel for the same cohort
        if type_a == ParticipationType.FULL or type_b == ParticipationType.FULL:
            return True
            
        return False
