import json
import os
import sys

# Ensure current directory is in Python path for importing renderer functions
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

from render_project_timetables import load_srm_excel_profile

def migrate():
    excel_path = os.path.join(BASE_DIR, "Faculty Subject (1) (1).xlsx")
    json_output_path = os.path.join(BASE_DIR, "timetables", "academic_profile.json")
    
    print(f"[*] Reading academic profile from Excel: {excel_path}")
    if not os.path.exists(excel_path):
        print(f"[ERROR] Excel file not found at: {excel_path}")
        sys.exit(1)
        
    # Extract data using the existing spreadsheet loader
    (
        subjects,
        faculties,
        rooms,
        sections,
        calendar,
        cohort_groups,
        shared_blocks,
        sync_clusters,
        elective_groups,
        section_home_rooms_raw
    ) = load_srm_excel_profile(excel_path)
    
    # Initialize JSON profile structure
    profile = {
        "academic_year": "2025-2026",
        "semester_type": "ODD",
        "calendar": {
            "days_per_week": calendar.days_per_week,
            "periods_per_day": calendar.periods_per_day,
            "lunch_period_index": 4
        },
        "rooms": [],
        "subjects": [],
        "faculties": [],
        "cohorts": [],
        "teachings": []
    }
    
    # 1. Rooms
    for r in rooms:
        profile["rooms"].append({
            "room_id": r.id,
            "name": r.name,
            "type": r.type,
            "capacity": r.capacity,
            "building": r.building
        })
        
    # 2. Subjects (Deduplicated by code)
    seen_subjects = {}
    for s in subjects:
        if s.code not in seen_subjects:
            seen_subjects[s.code] = {
                "course_code": s.code,
                "course_name": s.name,
                "type": s.type,
                "weekly_hours": s.weekly_hours
            }
    for code in sorted(seen_subjects.keys()):
        profile["subjects"].append(seen_subjects[code])
        
    # 3. Faculties (Deduplicated)
    for f in faculties:
        profile["faculties"].append({
            "faculty_id": f.id,
            "name": f.name,
            "department": f.department
        })
        
    # 4. Cohorts (Sections)
    for s in sections:
        profile["cohorts"].append({
            "cohort_id": s.id,
            "name": s.name,
            "student_count": s.student_count,
            "home_room_id": section_home_rooms_raw.get(s.id, "")
        })
        
    # 5. Teachings (Class assignments mapping)
    subjects_by_id = {s.id: s for s in subjects}
    
    for s in sections:
        # Combine core and elective subject IDs to map all assigned teachings
        all_section_subjects = s.core_subject_ids + s.elective_subject_ids
        for sub_id in all_section_subjects:
            sub = subjects_by_id.get(sub_id)
            if not sub:
                continue
            
            # Map teaching assignment
            teaching_entry = {
                "cohort_id": s.id,
                "course_code": sub.code,
                "assigned_faculty_ids": sub.faculty_ids
            }
            profile["teachings"].append(teaching_entry)
            
    # Write to target directory
    os.makedirs(os.path.dirname(json_output_path), exist_ok=True)
    with open(json_output_path, "w", encoding="utf-8") as fh:
        json.dump(profile, fh, indent=2)
        
    print(f"[+] Successfully migrated Excel workload to JSON configuration.")
    print(f"    Saved profile:  {json_output_path}")

if __name__ == "__main__":
    migrate()
