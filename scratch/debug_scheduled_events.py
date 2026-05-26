import json

json_path = r"f:\Desktop\Sata Solver\timetables\timetable_data.json"
with open(json_path, "r", encoding="utf-8") as fh:
    data = json.load(fh)

sec_id = "Y1_B.Tech-AI-Sec-A"
print(f"--- SOLVED ENTRIES FOR {sec_id} ---")
classes = data["sections"].get(sec_id, {})
for day, slots in classes.items():
    print(f"Day {day}:")
    for slot_idx, event in enumerate(slots):
        if event:
            print(f"  Slot {slot_idx}: {event}")
