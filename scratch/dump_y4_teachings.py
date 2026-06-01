import json

with open("timetables/academic_profile.json", "r", encoding="utf-8") as f:
    data = json.load(f)

for t in data["teachings"]:
    if t["cohort_id"].startswith("Y4_"):
        print(f"{t['cohort_id']} | {t['course_code']} | {t['assigned_faculty_ids']}")
