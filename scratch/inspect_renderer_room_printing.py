import re

renderer_path = r"f:\Desktop\Sata Solver\scheduler\rendering\timetable_renderer_new.py"

print("Searching for room/cell references in timetable_renderer_new.py...")
with open(renderer_path, "r", encoding="utf-8") as f:
    for i, line in enumerate(f):
        if "room" in line.lower() or "cell" in line.lower():
            if any(x in line for x in ["render", "cell.", "room_id", "Room"]):
                print(f"Line {i+1}: {line.strip()}")
