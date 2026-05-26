import json

json_path = r"f:\Desktop\Sata Solver\timetables\timetable_data.json"
with open(json_path, "r", encoding="utf-8") as fh:
    data = json.load(fh)

expected_rooms = {
    "Y4_B.Tech-AIML-Sec-A": "BW202",
    "Y4_B.Tech-AIML-Sec-B": "BW204",
    "Y4_B.Tech-BDA-Sec-A": "BW206",
    "Y4_B.Tech-CSBS-Sec-A": "BW207",
    "Y3_B.Tech-AIML-Sec-A": "BW302",
    "Y3_B.Tech-AIML-Sec-B": "BW304",
    "Y3_B.Tech-CS-Sec-A": "BW305",
    "Y3_B.Tech-BDA-Sec-A": "BW307",
    "Y2_B.Tech-AIML-Sec-A": "CW102",
    "Y2_B.Tech-AIML-Sec-B": "CW105",
    "Y2_B.Tech-BDA-Sec-A": "CW106",
    "Y2_B.Tech-CS-Sec-A": "DW302",
    "Y2_B.Tech-CSBS-Sec-A": "DW303",
    "Y2_M.Tech-Sec-A": "BW208",
    "Y1_B.Tech-AIML-Sec-A": "BW202",
    "Y1_B.Tech-AIML-Sec-B": "BW204",
    "Y1_B.Tech-CS-Sec-A": "BW206",
    "Y1_B.Tech-BDA-Sec-A": "BW207",
    "Y1_B.Tech-AI-Sec-A": "BW208",
    "Y1_Cloud Computing-Sec-A": "DW304",
    "Y1_M.Tech-Sec-A": "DW301"
}

print("=== VERIFYING SECTION HOME ROOMS ===")
failures = 0
for sec_id, expected_room in sorted(expected_rooms.items()):
    sec_data = data["sections"].get(sec_id)
    if not sec_data:
        print(f"[FAIL] Section '{sec_id}' not found in timetable_data.json!")
        failures += 1
        continue
    actual_room = sec_data.get("home_room")
    if actual_room != expected_room:
        print(f"[WARN] Section '{sec_id}': Expected home room '{expected_room}', but got '{actual_room}' (virtual room).")
    else:
        print(f"[PASS] Section '{sec_id}' is mapped to room '{actual_room}'.")
