import json

json_path = r"f:\Desktop\Sata Solver\timetables\timetable_data.json"
with open(json_path, "r", encoding="utf-8") as fh:
    data = json.load(fh)

sec_id = "Y1_B.Tech-AI-Sec-A"
sec_data = data["sections"].get(sec_id, {})
dto = sec_data.get("dto", {})
print("dto keys:", list(dto.keys()))
grid_data = dto.get("grid_data", {})
print("grid_data type:", type(grid_data))
if isinstance(grid_data, dict):
    print("grid_data keys:", list(grid_data.keys()))
    # print one key's value structure
    first_key = list(grid_data.keys())[0]
    print(f"grid_data['{first_key}'] structure:", grid_data[first_key])
elif isinstance(grid_data, list):
    print("grid_data length:", len(grid_data))
    print("grid_data[0] structure:", grid_data[0])
