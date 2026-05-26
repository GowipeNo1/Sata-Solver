import json
import os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data_path = os.path.join(BASE, "timetables", "timetable_data.json")

with open(data_path, "r", encoding="utf-8") as f:
    database = json.load(f)

sec_id = "Y4_B.Tech-AIML-Sec-A"
print(f"Events for {sec_id}:")
grid = database["sections"][sec_id]["dto"]["grid_data"]
for slot_str, evts in sorted(grid.items(), key=lambda x: int(x[0])):
    for ev in evts:
        print(f"  Slot {slot_str}: {ev['event_id']}, room={ev.get('room_assigned')}")
