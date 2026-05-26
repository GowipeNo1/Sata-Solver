from typing import List, Dict, Set, Tuple, Any
from scheduler.domain_models.models import (
    Section, Subject, Faculty, Room, CohortGroup, SharedTeachingBlock, ElectiveGroup
)
from scheduler.domain_models.graph_models import (
    StudentCohortNode, FacultyNode, RoomNode, InstitutionalEventNode, EventInstanceNode, RoomType, SubjectType
)

class GraphConverter:
    """
    Translates legacy domain models into canonical Institutional Event Graph representation.
    """
    @staticmethod
    def convert_to_graph(
        sections: List[Section],
        subjects: List[Subject],
        faculties: List[Faculty],
        rooms: List[Room],
        cohort_groups: List[CohortGroup] = None,
        shared_blocks: List[SharedTeachingBlock] = None,
        elective_groups: List[ElectiveGroup] = None
    ) -> Dict[str, Any]:
        cohort_groups = cohort_groups or []
        shared_blocks = shared_blocks or []
        elective_groups = elective_groups or []

        subjects_dict = {s.id: s for s in subjects}
        sections_dict = {sec.id: sec for sec in sections}
        cohort_groups_dict = {cg.id: cg for cg in cohort_groups}

        # 1. Map Faculty
        faculty_nodes = []
        for f in faculties:
            faculty_nodes.append(
                FacultyNode(
                    id=f.id,
                    name=f.name,
                    department=f.department,
                    max_daily_load=f.max_daily_load,
                    max_weekly_load=f.max_weekly_load
                )
            )

        # 2. Map Rooms
        room_nodes = []
        for r in rooms:
            room_nodes.append(
                RoomNode(
                    id=r.id,
                    name=r.name,
                    room_type=RoomType.LABORATORY if (r.type == "LABORATORY" or getattr(r.type, "value", None) == "LABORATORY") else RoomType.LECTURE_HALL,
                    capacity=r.capacity,
                    equipment_tags=set()
                )
            )

        # 3. Map Student Cohorts
        cohort_nodes = []
        # Create a standard cohort for each section
        for sec in sections:
            cohort_nodes.append(
                StudentCohortNode(
                    id=sec.id,
                    name=sec.name,
                    parent_section_id=None,
                    size=sec.student_count
                )
            )

        # Build list of elective subject IDs and shared block subject/section combinations
        elective_subjects = set()
        for eg in elective_groups:
            for sub_id in eg.subject_ids:
                elective_subjects.add(sub_id)

        shared_subjects_per_section = {sec.id: set() for sec in sections}
        for sb in shared_blocks:
            if sb.cohort_group_id in cohort_groups_dict:
                cg = cohort_groups_dict[sb.cohort_group_id]
                for sec_id in cg.section_ids:
                    shared_subjects_per_section[sec_id].add(sb.subject_id)

        # 4. Map Institutional Events & Event Instances
        event_nodes = []
        instance_nodes = []

        # Track processed events to prevent duplicate creation
        processed_event_ids = set()

        # Helper to register an event and its instances
        def register_event(evt: InstitutionalEventNode):
            if evt.id in processed_event_ids:
                return
            processed_event_ids.add(evt.id)
            event_nodes.append(evt)
            for idx in range(evt.weekly_frequency):
                inst_id = f"inst_{evt.id}_occ_{idx}"
                instance_nodes.append(
                    EventInstanceNode(
                        id=inst_id,
                        parent_event_id=evt.id,
                        instance_index=idx,
                        duration_periods=evt.duration_periods
                    )
                )

        # Scenario A: Shared Teaching Blocks (Merged Cohorts)
        for sb in shared_blocks:
            if sb.cohort_group_id in cohort_groups_dict:
                cg = cohort_groups_dict[sb.cohort_group_id]
                subject = subjects_dict[sb.subject_id]
                
                # Shared teaching block represents a single canonical institutional event
                event_id = f"shared_evt_{sb.id}"
                evt = InstitutionalEventNode(
                    id=event_id,
                    subject_code=subject.code,
                    name=subject.name,
                    subject_type=SubjectType.LAB if sb.requires_lab else SubjectType.THEORY,
                    subject_priority=subject.priority,
                    required_faculty_ids=set(sb.faculty_ids),
                    required_cohort_ids=set(cg.section_ids),
                    required_room_type=RoomType.LABORATORY if sb.requires_lab else RoomType.LECTURE_HALL,
                    duration_periods=sb.contiguous_required,
                    weekly_frequency=sb.weekly_hours // sb.contiguous_required
                )
                register_event(evt)

        # Scenario B: Elective Groups (Parallel Courses)
        # For each ElectiveGroup, we synchronize the subjects to run in parallel
        # We model each subject as an InstitutionalEvent projecting onto the cohorts that can take it
        for eg in elective_groups:
            # Gather all sections that contain any of these elective subjects
            participating_sections = []
            for sec in sections:
                has_sub = any(sub_id in sec.core_subject_ids or sub_id in getattr(sec, "elective_subject_ids", []) for sub_id in eg.subject_ids)
                if has_sub:
                    participating_sections.append(sec.id)

            # We create an event for each elective subject within the elective group
            for sub_id in eg.subject_ids:
                subject = subjects_dict[sub_id]
                event_id = f"elective_evt_{eg.id}_{sub_id}"

                # In standard scenarios, students split across electives.
                # Project the elective event only onto sections that actually offer this specific subject ID.
                sub_cohorts = {sec.id for sec in sections if sub_id in sec.core_subject_ids or sub_id in getattr(sec, "elective_subject_ids", [])}
                evt = InstitutionalEventNode(
                    id=event_id,
                    subject_code=subject.code,
                    name=subject.name,
                    subject_type=SubjectType.LAB if subject.requires_lab else SubjectType.THEORY,
                    subject_priority=subject.priority,
                    required_faculty_ids=set(subject.faculty_ids),
                    required_cohort_ids=sub_cohorts,
                    required_room_type=RoomType.LABORATORY if subject.requires_lab else RoomType.LECTURE_HALL,
                    duration_periods=eg.contiguous_required,
                    weekly_frequency=eg.weekly_hours // eg.contiguous_required
                )
                register_event(evt)

        # Scenario C: Standard Subjects (Section-Specific)
        for sec in sections:
            for sub_id in sec.core_subject_ids:
                # Skip if already handled by shared teaching block or elective groups
                if sub_id in shared_subjects_per_section[sec.id]:
                    continue
                if sub_id in elective_subjects:
                    continue

                subject = subjects_dict[sub_id]
                event_id = f"std_evt_{sec.id}_{sub_id}"
                
                evt = InstitutionalEventNode(
                    id=event_id,
                    subject_code=subject.code,
                    name=subject.name,
                    subject_type=SubjectType.LAB if subject.requires_lab else SubjectType.THEORY,
                    subject_priority=subject.priority,
                    required_faculty_ids=set(subject.faculty_ids),
                    required_cohort_ids={sec.id},
                    required_room_type=RoomType.LABORATORY if subject.requires_lab else RoomType.LECTURE_HALL,
                    duration_periods=subject.contiguous_required,
                    weekly_frequency=subject.weekly_hours // subject.contiguous_required
                )
                register_event(evt)

        return {
            "faculties": faculty_nodes,
            "rooms": room_nodes,
            "cohorts": cohort_nodes,
            "events": event_nodes,
            "instances": instance_nodes
        }
