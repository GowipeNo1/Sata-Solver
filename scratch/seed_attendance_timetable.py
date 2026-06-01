import json
import os

profile_path = "timetables/academic_profile.json"
saved_path = "timetables/saved_assignments.json"
dest_path = r"F:\Desktop\Attendance SRM\software\domains\attendance\data\timetable.json"

with open(profile_path, "r", encoding="utf-8") as f:
    profile = json.load(f)

with open(saved_path, "r", encoding="utf-8") as f:
    saved = json.load(f)

# Build lookups
subject_names = {s["course_code"]: s["course_name"] for s in profile["subjects"]}

faculty_names = {f["faculty_id"]: f["name"] for f in profile["faculties"]}

teachings = {}
for t in profile["teachings"]:
    cohort_id = t["cohort_id"]
    course_code = t["course_code"]
    teachings[(cohort_id, course_code)] = t["assigned_faculty_ids"]

# Faculty names translation mapping for Y4 placeholders
faculty_translation = {
    "mba": "Mrs. R. Prabha",
    "mba_bda": "Dr. S. Kannan",
    "mba_csbs": "Dr. S. Kannan",
    "Ullagammi": "Dr. Ulagammai M",
    "TBD_MECH_21MEO110T_Y4_B.Tech-AIML_Sec_A": "Dr. Anbarasu K G",
    "TBD_MECH_21MEO110T_Y4_B.Tech-AIML_Sec_B": "Dr. A. Lalitha Saravanan",
    "TBD_MECH_21MEO110T_Y4_B.Tech-BDA_Sec_A": "Dr. R. Naveenkumar",
    "TBD_CSE-ETECH_21CSE295T_Y4_B.Tech-BDA_Sec_A": "Mr. K. Virupakshan",
    "TBD_MBA_21MGH401T_Y4_B.Tech-CSBS_Sec_A": "TBD MBA Faculty",
    "TBD_MBA_21MGH402T_Y4_B.Tech-CSBS_Sec_A": "Mr. K. Virupakshan"
}

def clean_faculty_name(fac_id):
    if fac_id in faculty_translation:
        return faculty_translation[fac_id]
    if fac_id in faculty_names:
        return faculty_names[fac_id]
    return fac_id

def get_email(fac_name):
    if fac_name == "-":
        return "-"
    cleaned_name = fac_name.lower().replace(".", " ").strip()
    words = [w for w in cleaned_name.split() if w]
    return ".".join(words) + "@srm.edu"

cohort_mapping = {
    "Y4_B.Tech-AIML-Sec-A": "CSE AIML-A",
    "Y4_B.Tech-AIML-Sec-B": "CSE AIML-B",
    "Y4_B.Tech-BDA-Sec-A": "CSE BDA-A",
    "Y4_B.Tech-CSBS-Sec-A": "CSE CSBS-A"
}

# Load existing timetable
if os.path.exists(dest_path):
    with open(dest_path, "r", encoding="utf-8-sig") as f:
        dest_data = json.load(f)
else:
    dest_data = {}

days_of_week = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]

for cohort_id, dest_section in cohort_mapping.items():
    dest_data[dest_section] = {}
    
    # Initialize the week schedule
    for day_idx, day_name in enumerate(days_of_week):
        day_slots = []
        for period in range(8):
            slot = day_idx * 8 + period
            if period == 4:
                # Lunch slot
                day_slots.append({
                    "hour": 5,
                    "subject": "LUNCH",
                    "faculty": "-",
                    "email": "-"
                })
            else:
                day_slots.append(None)
        
        # Populate scheduled slots
        for k, v in saved.items():
            if cohort_id in k:
                # Find which course code
                course_code = None
                for c in subject_names.keys():
                    if c in k:
                        course_code = c
                        break
                
                if course_code:
                    start_slot = v["start_slot"]
                    end_slot = v["end_slot"]
                    for s in range(start_slot, end_slot):
                        s_day = s // 8
                        s_period = s % 8
                        if s_day == day_idx:
                            # Get faculty name
                            fac_ids = teachings.get((cohort_id, course_code), [])
                            fac_name = clean_faculty_name(fac_ids[0]) if fac_ids else "TBD"
                            email = get_email(fac_name)
                            subject_name = subject_names.get(course_code, course_code)
                            
                            day_slots[s_period] = {
                                "hour": s_period + 1,
                                "subject": f"{course_code} - {subject_name}",
                                "faculty": fac_name,
                                "email": email
                            }
        
        # Replace empty slots in the middle with FREE
        for period in range(8):
            if day_slots[period] is None:
                day_slots[period] = {
                    "hour": period + 1,
                    "subject": "FREE",
                    "faculty": "-",
                    "email": "-"
                }
        
        # Trim trailing FREE periods
        while len(day_slots) > 0 and day_slots[-1]["subject"] == "FREE":
            day_slots.pop()
            
        dest_data[dest_section][day_name] = day_slots

# Save to destination
with open(dest_path, "w", encoding="utf-8") as f:
    json.dump(dest_data, f, indent=4)

print(f"[+] Timetable successfully seeded into {dest_path}")
