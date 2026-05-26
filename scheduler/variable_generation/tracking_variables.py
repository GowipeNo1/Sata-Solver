from ortools.sat.python import cp_model
from typing import Dict, List, Tuple, Any
from scheduler.domain_models.models import Section, Subject, Faculty, AcademicCalendar, ElectiveGroup

class TrackingVariables:
    """
    Creates and channels active tracking variables for faculty and student section timeslots,
    enabling high-performance conflict detection.
    """
    def __init__(self, model: cp_model.CpModel, calendar: AcademicCalendar):
        self.model = model
        self.calendar = calendar
        self.total_slots = len(calendar.time_slots)

    def create_tracking_variables(
        self,
        sections: List[Section],
        faculties: List[Faculty],
        subjects_dict: Dict[str, Subject],
        occupancy_grid: Dict[Tuple[str, str, int], cp_model.IntVar],
        elective_groups: List[ElectiveGroup] = None
    ) -> Tuple[
        Dict[Tuple[str, int], cp_model.IntVar],
        Dict[Tuple[str, int], cp_model.IntVar]
    ]:
        """
        Creates and channels:
          - faculty_active[faculty_id, slot_id] -> BoolVar
          - section_active[section_id, slot_id] -> BoolVar
        """
        faculty_active = {}
        section_active = {}
        elective_groups = elective_groups or []

        # 1. Section Occupancy Tracking
        # section_active[sec_id, t] == Sum_{sub} x[sec_id, sub, t] + Sum_{eg} x[sec_id, eg, t]
        for section in sections:
            for t in range(self.total_slots):
                active_vars = []
                for sub_id in section.core_subject_ids:
                    occ_key = (section.id, sub_id, t)
                    if occ_key in occupancy_grid:
                        active_vars.append(occupancy_grid[occ_key])

                # Also add active variables for any elective group this section participates in
                for eg in elective_groups:
                    has_group = any(sub_id in section.core_subject_ids or sub_id in getattr(section, "elective_subject_ids", []) for sub_id in eg.subject_ids)
                    if has_group:
                        occ_key = (section.id, eg.id, t)
                        if occ_key in occupancy_grid:
                            active_vars.append(occupancy_grid[occ_key])

                sec_active_var = self.model.NewBoolVar(f"section_active_{section.id}_ts{t}")
                section_active[(section.id, t)] = sec_active_var
                
                # Channeling: since a section cannot attend >1 class, the sum of subject booleans
                # is exactly equal to the section occupancy boolean state.
                if active_vars:
                    self.model.Add(sec_active_var == sum(active_vars))
                else:
                    self.model.Add(sec_active_var == 0)

        # 2. Faculty Occupancy Tracking
        # faculty_active[fac_id, t] == Sum_{sub} active_sub_t (distinct subjects taught by faculty)
        for faculty in faculties:
            # Find distinct subjects taught by this faculty
            faculty_subjects = set()
            for section in sections:
                # Scan core subjects
                for sub_id in section.core_subject_ids:
                    if sub_id in subjects_dict:
                        subject = subjects_dict[sub_id]
                        if faculty.id in subject.faculty_ids:
                            faculty_subjects.add(sub_id)
                # Scan elective subjects
                for sub_id in getattr(section, "elective_subject_ids", []):
                    if sub_id in subjects_dict:
                        subject = subjects_dict[sub_id]
                        if faculty.id in subject.faculty_ids:
                            faculty_subjects.add(sub_id)

            for t in range(self.total_slots):
                fac_active_var = self.model.NewBoolVar(f"faculty_active_{faculty.id}_ts{t}")
                faculty_active[(faculty.id, t)] = fac_active_var

                distinct_sub_active_vars = []
                for sub_id in faculty_subjects:
                    section_sub_vars = []
                    for section in sections:
                        # Check core and elective subjects mapping
                        if sub_id in section.core_subject_ids or sub_id in getattr(section, "elective_subject_ids", []):
                            occ_key = (section.id, sub_id, t)
                            if occ_key in occupancy_grid:
                                section_sub_vars.append(occupancy_grid[occ_key])
                    
                    if section_sub_vars:
                        sub_active_at_t = self.model.NewBoolVar(f"fac_{faculty.id}_sub_{sub_id}_ts{t}")
                        self.model.AddMaxEquality(sub_active_at_t, section_sub_vars)
                        distinct_sub_active_vars.append(sub_active_at_t)

                if distinct_sub_active_vars:
                    self.model.Add(fac_active_var == sum(distinct_sub_active_vars))
                else:
                    self.model.Add(fac_active_var == 0)

        return faculty_active, section_active

