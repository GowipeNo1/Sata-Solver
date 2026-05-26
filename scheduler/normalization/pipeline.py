from typing import List, Dict, Tuple, Any
from scheduler.normalization.base_normalizer import logger, NormalizationError
from scheduler.normalization.subject_normalizer import SubjectNormalizer
from scheduler.normalization.visiting_normalizer import VisitingNormalizer
from scheduler.normalization.room_normalizer import RoomNormalizer
from scheduler.normalization.lab_normalizer import LabNormalizer
from scheduler.normalization.faculty_normalizer import FacultyNormalizer
from scheduler.normalization.workload_normalizer import WorkloadNormalizer
from scheduler.normalization.cohort_normalizer import CohortNormalizer

from scheduler.domain_models.models import (
    Subject, Faculty, Room, Lab, Section, TimeSlot, AcademicCalendar,
    CohortGroup, SharedTeachingBlock
)

class IngestionPipeline:
    """
    Coordinator responsible for executing normalization sequentially,
    checking relational bounds, and compiling a unified canonical schema block.
    """
    def __init__(self, data_dir: str):
        self.data_dir = data_dir

    def run(self, days: int = 5, periods_per_day: int = 8) -> Tuple[
        List[Subject],
        List[Faculty],
        List[Room],
        List[Lab],
        List[Section],
        AcademicCalendar,
        List[CohortGroup],
        List[SharedTeachingBlock]
    ]:
        """
        Runs the complete normalization funnel.
        Returns a tuple of parsed, verified canonical domain objects.
        """
        logger.info(f"Starting ingestion pipeline from data directory: {self.data_dir}")

        # 1. Normalize Subjects
        sub_norm = SubjectNormalizer()
        subjects = sub_norm.normalize(self.data_dir)
        logger.info(f"Successfully normalized {len(subjects)} Subjects.")

        # 2. Normalize Visiting Faculty availability exclusions
        visit_norm = VisitingNormalizer()
        visiting_availability = visit_norm.normalize(self.data_dir)
        logger.info(f"Successfully parsed availability for {len(visiting_availability)} Visiting Faculty members.")

        # 3. Normalize Rooms
        room_norm = RoomNormalizer()
        rooms = room_norm.normalize(self.data_dir)
        logger.info(f"Successfully normalized {len(rooms)} physical Rooms.")

        # 4. Normalize Labs and crosscheck room links
        lab_norm = LabNormalizer()
        labs = lab_norm.normalize(self.data_dir, rooms)
        logger.info(f"Successfully normalized {len(labs)} specialized Laboratories.")

        # 5. Create synthetic TimeSlots & AcademicCalendar
        time_slots = []
        slot_id = 0
        for day in range(days):
            for period in range(periods_per_day):
                # Morning (period 0-3) has high energy weight; Late afternoon (6-7) has penalty
                energy = 100.0 if period < 4 else (-200.0 if period >= 6 else 0.0)
                time_slots.append(
                    TimeSlot(
                        id=slot_id,
                        day=day,
                        period=period,
                        energy_score=energy,
                        is_active=True
                    )
                )
                slot_id += 1

        calendar = AcademicCalendar(
            id="CAL-CURRENT",
            name="Current Academic Calendar",
            days_per_week=days,
            periods_per_day=periods_per_day,
            time_slots=time_slots
        )

        # 6. Normalize Faculty from Workload records, merge visiting availability masks
        fac_norm = FacultyNormalizer()
        faculties = fac_norm.normalize(
            self.data_dir, 
            visiting_availability, 
            time_slots, 
            periods_per_day
        )
        logger.info(f"Successfully normalized {len(faculties)} Faculty rosters.")

        # 7. Normalize Sections, map core class assignments
        sec_norm = WorkloadNormalizer()
        sections = sec_norm.normalize(self.data_dir, subjects)
        logger.info(f"Successfully normalized {len(sections)} student Sections.")

        # 8. Normalize Cohorts, extract CohortGroups and SharedTeachingBlocks
        sections_dict = {sec.id: sec for sec in sections}
        subjects_dict = {sub.id: sub for sub in subjects}
        cohort_norm = CohortNormalizer()
        cohort_groups, shared_blocks = cohort_norm.normalize(self.data_dir, subjects_dict, sections_dict)
        
        # Update the sections list from the updated/mutated sections dictionary
        sections = list(sections_dict.values())
        logger.info(f"Successfully normalized and extracted {len(cohort_groups)} CohortGroups and {len(shared_blocks)} SharedTeachingBlocks.")

        logger.info("Ingestion pipeline successfully completed. No schema or structural issues detected.")
        return subjects, faculties, rooms, labs, sections, calendar, cohort_groups, shared_blocks

