import json
import os

cache_path = r"F:\Desktop\Attendance SRM\scheduler\api\sata_cache.json"
if os.path.exists(cache_path):
    print("Found sata_cache.json!")
    with open(cache_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    print("Keys in cache:", list(data.keys()))
    if "sections" in data:
        print("Sections in cache:", list(data["sections"].keys()))
        for sec, tt in data["sections"].items():
            print(f"\nSection: {sec}")
            for idx, day in enumerate(tt):
                print(f"  Day {idx}: {day}")
else:
    print("sata_cache.json not found")
