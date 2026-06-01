import json
import os

saved_path = r"timetables/saved_assignments.json"
if os.path.exists(saved_path):
    with open(saved_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    y4_assignments = {}
    for key, val in data.items():
        if "Y4" in key:
            y4_assignments[key] = val
            
    print(f"Total Y4 assignments in saved_assignments.json: {len(y4_assignments)}")
    for k, v in list(y4_assignments.items())[:10]:
        print(f"{k}: {v}")
else:
    print("saved_assignments.json not found")
