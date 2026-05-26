from ortools.sat.python import cp_model
from typing import Dict, List, Tuple, Any
from scheduler.domain_models.models import (
    Subject, Faculty, Room, Section, AcademicCalendar,
    CohortGroup, SharedTeachingBlock, SynchronizationCluster, ElectiveGroup
)
from scheduler.variable_generation.interval_factory import IntervalFactory
from scheduler.variable_generation.occupancy_factory import OccupancyFactory
from scheduler.variable_generation.synchronization_factory import SynchronizationFactory
from scheduler.variable_generation.room_variable_factory import RoomVariableFactory
from scheduler.variable_generation.tracking_variables import TrackingVariables
from scheduler.variable_generation.cohort_variable_factory import CohortVariableFactory
from scheduler.variable_generation.elective_variable_factory import ElectiveVariableFactory

class VariableGenerationManager:
    """
    Orchestrates the variable creation factories to construct the CP-SAT
    variable registry and applies interval-to-boolean occupancy channelling.
    """
    def __init__(
        self,
        model: cp_model.CpModel,
        calendar: AcademicCalendar,
        sections: List[Section],
        subjects: List[Subject],
        faculties: List[Faculty],
        rooms: List[Room],
        cohort_groups: List[CohortGroup] = None,
        shared_blocks: List[SharedTeachingBlock] = None,
        sync_clusters: List[SynchronizationCluster] = None,
        elective_groups: List[ElectiveGroup] = None
    ):
        self.model = model
        self.calendar = calendar
        self.sections = sections
        self.subjects = subjects
        self.faculties = faculties
        self.rooms = rooms
        self.cohort_groups = cohort_groups or []
        self.shared_blocks = shared_blocks or []
        self.sync_clusters = sync_clusters or []
        self.elective_groups = elective_groups or []
        
        self.subjects_dict = {sub.id: sub for sub in subjects}

    def generate_all_variables(self) -> Dict[str, Any]:
        """
        Coordinates the sequential generation of all variables.
        Returns a dictionary containing all variable registries.
        """
        # 1. Initialize factories
        interval_factory = IntervalFactory(self.model, self.calendar, self.faculties)
        occupancy_factory = OccupancyFactory(self.model, self.calendar)
        sync_factory = SynchronizationFactory(self.model)
        room_factory = RoomVariableFactory(self.model, self.rooms)
        tracking_factory = TrackingVariables(self.model, self.calendar)

        # Map shared subjects per section to skip standard generation
        sections_dict = {sec.id: sec for sec in self.sections}
        shared_subjects_per_section = {sec.id: set() for sec in self.sections}
        cohort_groups_dict = {cg.id: cg for cg in self.cohort_groups}
        
        for sb in self.shared_blocks:
            if sb.cohort_group_id in cohort_groups_dict:
                cg = cohort_groups_dict[sb.cohort_group_id]
                for sec_id in cg.section_ids:
                    if sec_id in shared_subjects_per_section:
                        shared_subjects_per_section[sec_id].add(sb.subject_id)

        # Map elective subjects to skip standard generation
        elective_subjects = set()
        for eg in self.elective_groups:
            for sub_id in eg.subject_ids:
                elective_subjects.add(sub_id)

        # Initialize variable registries
        intervals: Dict[str, Dict[str, List[Dict[str, Any]]]] = {}
        for section in self.sections:
            intervals[section.id] = {}

        occupancy = occupancy_factory.create_occupancy_grid(self.sections, self.subjects_dict)
        rooms_vars = {}

        # 2. Step 1: Create high-level standard session IntervalVars
        for section in self.sections:
            for sub_id in section.core_subject_ids:
                # Skip shared subjects here; they are generated as shared blocks below
                if sub_id in shared_subjects_per_section[section.id]:
                    continue
                # Skip elective group subjects here; they are generated as elective groups below
                if sub_id in elective_subjects:
                    continue
                subject = self.subjects_dict[sub_id]
                block_list = interval_factory.create_subject_intervals(section, subject)
                
                # Inject subject sync metadata into block records
                for block in block_list:
                    block["sync_group"] = subject.sync_group
                    
                intervals[section.id][sub_id] = block_list

        # Generate Shared Cohort IntervalVars
        shared_intervals_dict = {}
        if self.shared_blocks and self.cohort_groups:
            cohort_factory = CohortVariableFactory(self.model, self.calendar, self.rooms)
            for sb in self.shared_blocks:
                cg = cohort_groups_dict[sb.cohort_group_id]
                shared_intervals = cohort_factory.create_shared_intervals(sb)
                shared_intervals_dict[sb.id] = shared_intervals
                
                # Map the same shared intervals list to all constituent sections
                for sec_id in cg.section_ids:
                    intervals[sec_id][sb.subject_id] = shared_intervals

        # Generate ElectiveGroup Anchor & time-locked sub-intervals
        if self.elective_groups:
            elective_factory = ElectiveVariableFactory(self.model, self.calendar, self.rooms)
            for eg in self.elective_groups:
                for section in self.sections:
                    has_group = any(sub_id in section.core_subject_ids or sub_id in getattr(section, "elective_subject_ids", []) for sub_id in eg.subject_ids)
                    if has_group:
                        elective_factory.create_elective_group_variables(
                            section=section,
                            elective_group=eg,
                            subjects_dict=self.subjects_dict,
                            intervals=intervals,
                            occupancy=occupancy,
                            room_allocations=rooms_vars
                        )

        # 4. Step 3: Channel IntervalVar states to the BoolVar occupancy grid
        # For standard and shared cohort subjects, we channel them standardly
        for section in self.sections:
            for sub_id in section.core_subject_ids:
                # Elective group subjects have already channelled their occupancy directly,
                # but standard and shared subjects must be channelled here:
                if sub_id in elective_subjects:
                    continue
                if sub_id in intervals[section.id]:
                    blocks = intervals[section.id][sub_id]
                    occupancy_factory.channel_intervals_to_occupancy(
                        section.id, sub_id, blocks, occupancy
                    )

            # Channel the elective group anchor interval to its occupancy variable too!
            for eg in self.elective_groups:
                if eg.id in intervals[section.id]:
                    blocks = intervals[section.id][eg.id]
                    occupancy_factory.channel_intervals_to_occupancy(
                        section.id, eg.id, blocks, occupancy
                    )

        # 5. Step 4: Synchronize parallel JOINT classes
        sync_factory.synchronize_joint_groups(intervals)

        # 6. Step 5: Generate room allocation variables for standard subjects
        # Filter standard intervals to exclude shared subjects and elective subjects
        standard_intervals = {}
        for sec_id, subj_dict in intervals.items():
            standard_intervals[sec_id] = {}
            for sub_id, blocks in subj_dict.items():
                is_shared = (sec_id in shared_subjects_per_section and sub_id in shared_subjects_per_section[sec_id])
                is_elective = (sub_id in elective_subjects or sub_id in [eg.id for eg in self.elective_groups])
                if is_shared or is_elective:
                    standard_intervals[sec_id][sub_id] = []
                else:
                    standard_intervals[sec_id][sub_id] = blocks

        standard_rooms_vars = room_factory.create_room_assignments(
            self.sections, self.subjects_dict, standard_intervals
        )
        rooms_vars.update(standard_rooms_vars)

        # Generate Shared Room Assignments and merge
        shared_rooms_vars = {}
        if self.shared_blocks and self.cohort_groups:
            cohort_factory = CohortVariableFactory(self.model, self.calendar, self.rooms)
            for sb in self.shared_blocks:
                cg = cohort_groups_dict[sb.cohort_group_id]
                sb_intervals = shared_intervals_dict[sb.id]
                block_room_vars = cohort_factory.create_shared_room_assignments(
                    shared_block=sb,
                    cohort_group=cg,
                    sections_dict=sections_dict,
                    shared_intervals=sb_intervals,
                    room_allocations=rooms_vars
                )
                shared_rooms_vars.update(block_room_vars)

        # 7. Step 6: Create timeslot occupancy tracking for faculty and sections
        fac_active, sec_active = tracking_factory.create_tracking_variables(
            self.sections, self.faculties, self.subjects_dict, occupancy, self.elective_groups
        )

        # 8. Return unified registry
        return {
            "intervals": intervals,
            "occupancy": occupancy,
            "rooms": rooms_vars,
            "faculty_active": fac_active,
            "section_active": sec_active,
            "shared_rooms": shared_rooms_vars,
            "shared_intervals": shared_intervals_dict
        }


