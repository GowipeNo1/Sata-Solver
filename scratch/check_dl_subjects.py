import json
import os

profile_path = r"timetables/academic_profile.json"
if os.path.exists(profile_path):
    with open(profile_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    print("Deep Learning subjects:")
    for sub in data.get("subjects", []):
        if "deep learning" in sub.get("course_name", "").lower() or "21csc401" in sub.get("course_code", "").lower():
            print(sub)
            
    print("\nDeep Learning teachings:")
    for t in data.get("teachings", []):
        if "21csc401" in t.get("course_code", "").lower():
            print(t)
else:
    print("academic_profile.json not found")
