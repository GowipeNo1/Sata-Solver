import json
import os

data_path = r"timetables/timetable_data.json"
if os.path.exists(data_path):
    with open(data_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    print("Top-level keys:", list(data.keys())[:10])
    if "sections" in data:
        print("sections keys:", list(data["sections"].keys())[:10])
        # Print a sample entry from one section
        first_sec = list(data["sections"].keys())[0]
        print(f"Sample from {first_sec}:", data["sections"][first_sec])
    elif "events" in data:
        print("events list length:", len(data["events"]))
        print("Sample event:", data["events"][0] if len(data["events"]) > 0 else "empty")
    else:
        # Just print keys and type
        print("Data type:", type(data))
        if isinstance(data, dict):
            for k in list(data.keys())[:3]:
                print(f"Key: {k}, type: {type(data[k])}")
else:
    print("timetable_data.json not found")
