import json
import os

def check():
    data_path = "timetables/timetable_data.json"
    if not os.path.exists(data_path):
        print("timetable_data.json not found")
        return
        
    with open(data_path, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    sections = data.get("sections", {})
    y4_sections = {sec_id: sec for sec_id, sec in sections.items() if "Y4" in sec_id}
    
    if not y4_sections:
        print("No Y4 sections found in timetable_data.json")
        return
        
    for sec_id, sec_data in sorted(y4_sections.items()):
        print(f"\nCohort Section: {sec_id} (Label: {sec_data.get('label')}, Home Room: {sec_data.get('home_room')})")
        grid_data = sec_data.get("dto", {}).get("grid_data", {})
        
        seen_events = set()
        for slot_str, events in grid_data.items():
            if isinstance(events, list):
                for evt in events:
                    if not evt:
                        continue
                    evt_id = evt.get("event_id")
                    if evt_id and evt_id not in seen_events:
                        seen_events.add(evt_id)
                        course_code = evt.get("course_code")
                        course_name = evt.get("course_name")
                        instructors = evt.get("instructors", [])
                        print(f"  - Subject: {course_code} | Title: {course_name} | Instructors: {', '.join(instructors)}")

if __name__ == "__main__":
    check()
