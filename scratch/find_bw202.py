import json
import os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data_path = os.path.join(BASE, "timetables", "timetable_data.json")

with open(data_path, "r", encoding="utf-8") as f:
    database = json.load(f)

# Find any event with BW202
count = 0
for sec_id, section in database["sections"].items():
    grid = section["dto"]["grid_data"]
    for slot_str, evts in grid.items():
        for ev in evts:
            if ev and (ev.get("room_assigned") == "BW202" or ev.get("room_assigned") == "BW202_Y4"):
                print(f"Section {sec_id}, Slot {slot_str}: {ev['event_id']}, room={ev['room_assigned']}")
                count += 1
                if count >= 10:
                    break
        if count >= 10:
            break
    if count >= 10:
        break
