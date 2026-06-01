import json
import os

profile_path = r"timetables/academic_profile.json"
if os.path.exists(profile_path):
    with open(profile_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    print("Cohorts:")
    for cohort in data.get("cohorts", []):
        if "Y4" in cohort.get("cohort_id", "") or cohort.get("year") == "Y4":
            print("Cohort:", cohort)
    
    print("\nTeachings for Y4:")
    for t in data.get("teachings", []):
        if "Y4" in t.get("cohort_id", ""):
            print("Teaching:", t)
else:
    print("profile not found")
