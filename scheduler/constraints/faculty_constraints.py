from ortools.sat.python import cp_model
from typing import Dict, List, Tuple
from scheduler.domain_models.models import Faculty, Subject, Section, TimeSlot

def apply_faculty_no_overlap(model: cp_model.CpModel, booleans: Dict[Tuple[str, str, int], cp_model.IntVar], faculties: List[Faculty], sections: List[Section], time_slots: List[TimeSlot], subjects_dict: Dict[str, Subject]):
    """
    Hard Constraint: A faculty member can teach at most one distinct subject at the same time.
    Supports JOINT parallel scheduling where one faculty teaches the same subject to multiple sections simultaneously.
    """
    for faculty in faculties:
        # Get all subjects this faculty can teach
        faculty_subjects = set()
        for section in sections:
            for sub_id in section.core_subject_ids:
                subject = subjects_dict[sub_id]
                if faculty.id in subject.faculty_ids:
                    faculty_subjects.add(sub_id)

        for ts in time_slots:
            subject_active_vars = []
            
            for sub_id in faculty_subjects:
                # Find all occupancy variables for this subject across all sections
                section_occ_vars = []
                for section in sections:
                    if sub_id in section.core_subject_ids:
                        occ_key = (section.id, sub_id, ts.id)
                        if occ_key in booleans:
                            section_occ_vars.append(booleans[occ_key])
                
                if section_occ_vars:
                    # Subject is active for the faculty at ts if it is scheduled for ANY section
                    sub_active_at_ts = model.NewBoolVar(f"fac_{faculty.id}_sub_{sub_id}_ts{ts.id}")
                    model.AddMaxEquality(sub_active_at_ts, section_occ_vars)
                    subject_active_vars.append(sub_active_at_ts)

            if subject_active_vars:
                # Faculty teaches at most one subject at a time
                model.AddAtMostOne(subject_active_vars)

def apply_faculty_availability(model: cp_model.CpModel, booleans: Dict[Tuple[str, str, int], cp_model.IntVar], faculties: List[Faculty], sections: List[Section], time_slots: List[TimeSlot], subjects_dict: Dict[str, Subject]):
    """
    Hard Constraint: Faculty cannot be scheduled within their unavailable windows.
    """
    for faculty in faculties:
        for window in faculty.unavailable_windows:
            for ts in time_slots:
                if ts.day == window.day and window.start_period <= ts.period <= window.end_period:
                    for section in sections:
                        for sub_id in section.core_subject_ids:
                            subject = subjects_dict[sub_id]
                            if faculty.id in subject.faculty_ids:
                                if (section.id, sub_id, ts.id) in booleans:
                                    model.Add(booleans[(section.id, sub_id, ts.id)] == 0)

def apply_faculty_daily_load(model: cp_model.CpModel, booleans: Dict[Tuple[str, str, int], cp_model.IntVar], faculties: List[Faculty], sections: List[Section], time_slots: List[TimeSlot], periods_per_day: int, subjects_dict: Dict[str, Subject]):
    """
    Hard Constraint: Enforce maximum daily load for faculty (based on distinct teaching slots).
    """
    days = set(ts.day for ts in time_slots)
    for faculty in faculties:
        # Get all subjects this faculty can teach
        faculty_subjects = set()
        for section in sections:
            for sub_id in section.core_subject_ids:
                subject = subjects_dict[sub_id]
                if faculty.id in subject.faculty_ids:
                    faculty_subjects.add(sub_id)

        for day in days:
            daily_active_slots = []
            
            # For each period of the day, check if the faculty is teaching any subject
            for period in range(periods_per_day):
                ts_match = [ts for ts in time_slots if ts.day == day and ts.period == period]
                if not ts_match:
                    continue
                ts = ts_match[0]

                teaching_any_sub_vars = []
                for sub_id in faculty_subjects:
                    for section in sections:
                        if sub_id in section.core_subject_ids:
                            occ_key = (section.id, sub_id, ts.id)
                            if occ_key in booleans:
                                teaching_any_sub_vars.append(booleans[occ_key])

                if teaching_any_sub_vars:
                    slot_active = model.NewBoolVar(f"fac_active_{faculty.id}_d{day}_p{period}")
                    model.AddMaxEquality(slot_active, teaching_any_sub_vars)
                    daily_active_slots.append(slot_active)

            if daily_active_slots:
                model.Add(sum(daily_active_slots) <= faculty.max_daily_load)
