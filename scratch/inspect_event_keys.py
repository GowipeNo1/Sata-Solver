import json

json_path = r"f:\Desktop\Sata Solver\timetables\timetable_data.json"
with open(json_path, "r", encoding="utf-8") as f:
    data = json.load(f)

# Find first non-empty event in sections
found = False
for sec_id, sec_data in data["sections"].items():
    grid_data = sec_data.get("dto", {}).get("grid_data", {})
    for slot, events in grid_data.items():
        for event in events:
            if event:
                print("Event keys:")
                print(json.dumps(event, indent=2))
                found = True
                break
        if found:
            break
    if found:
        break
