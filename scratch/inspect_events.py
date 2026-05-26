import json
import os

data_path = os.path.join(os.path.dirname(__file__), "..", "timetables", "timetable_data.json")
if not os.path.exists(data_path):
    print("timetable_data.json not found!")
    exit(1)

with open(data_path, "r", encoding="utf-8") as f:
    data = json.load(f)

prefixes = set()
elective_event_ids = []
non_elective_event_ids = []

for sec_id, sec_data in data.get("sections", {}).items():
    grid = sec_data.get("dto", {}).get("grid_data", {})
    for slot_str, evts in grid.items():
        for ev in evts:
            if not ev or "event_id" not in ev:
                continue
            evt_id = ev["event_id"]
            parts = evt_id.split("_")
            if len(parts) > 1:
                prefixes.add(parts[0] + "_" + parts[1])
            else:
                prefixes.add(parts[0])
            
            if "elective" in evt_id.lower() or ev.get("is_elective"):
                elective_event_ids.append((evt_id, ev.get("course_code"), ev.get("course_name")))
            else:
                non_elective_event_ids.append((evt_id, ev.get("course_code"), ev.get("course_name")))

print("All event ID prefixes:")
for pref in sorted(list(prefixes)):
    print(f" - {pref}")

print(f"\nTotal elective event IDs: {len(elective_event_ids)}")
if elective_event_ids:
    print("Sample elective events:")
    for eid, code, name in elective_event_ids[:10]:
        print(f" - ID: {eid} | Code: {code} | Name: {name}")

print(f"\nTotal non-elective event IDs: {len(non_elective_event_ids)}")
if non_elective_event_ids:
    print("Sample non-elective events:")
    for eid, code, name in non_elective_event_ids[:10]:
        print(f" - ID: {eid} | Code: {code} | Name: {name}")
