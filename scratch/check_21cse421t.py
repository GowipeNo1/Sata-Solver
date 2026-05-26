import sys
import os
import json
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from render_project_timetables import load_srm_excel_profile

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, sync_clusters, elective_groups, section_home_rooms = load_srm_excel_profile(excel_path)

print("=== SUBJECTS MATCHING 21CSE421T ===")
for sub in subjects:
    if "21CSE421T" in sub.id:
        print(f"Subject ID: {sub.id}")
        print(f"  Code: {sub.code}, Name: {sub.name}, Type: {sub.type}, Weekly Hours: {sub.weekly_hours}")
        print(f"  Faculties: {sub.faculty_ids}")

# Load solved timetable data
json_path = r"f:\Desktop\Sata Solver\timetables\timetable_data.json"
with open(json_path, "r", encoding="utf-8") as f:
    data = json.load(f)

print("\n=== SCHEDULED EVENTS FOR 21CSE421T ===")
for sec_id, sec_data in data["sections"].items():
    grid_data = sec_data.get("dto", {}).get("grid_data", {})
    for slot, events in grid_data.items():
        for event in events:
            if event and "21CSE421T" in event.get("event_id", ""):
                print(f"Section {sec_id} | Slot {slot} | Event: {event['event_id']} | Room: {event.get('room_id')}")
