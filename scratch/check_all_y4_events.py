import json
import os

data_path = r"timetables/timetable_data.json"
if os.path.exists(data_path):
    with open(data_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    y4_events = []
    # Search for all events that contain "Y4" or belong to Y4 cohorts
    for sec_id, sec_data in data.items():
        if "Y4" in sec_id:
            print(f"\nCohort: {sec_id}")
            seen = set()
            for slot, events in sec_data.items():
                if isinstance(events, list):
                    for evt in events:
                        evt_id = evt.get("event_id")
                        course_code = evt.get("course_code")
                        if evt_id not in seen:
                            seen.add(evt_id)
                            print(f"  {course_code} -> {evt_id}")
else:
    print("timetable_data.json not found")
