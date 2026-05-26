import json
import urllib.request
import urllib.error
import time

url = "http://localhost:8001/api/save"
json_path = r"f:\Desktop\Sata Solver\timetables\saved_assignments.json"

try:
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    print("Loaded saved_assignments.json successfully.")
    
    # Send POST request to local server
    payload = json.dumps(data).encode('utf-8')
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    
    print("Sending POST request to /api/save...")
    start_time = time.time()
    with urllib.request.urlopen(req) as res:
        response_data = res.read().decode('utf-8')
        response_json = json.loads(response_data)
        
    duration = time.time() - start_time
    print(f"Server Response (Time: {duration:.2f}s):", response_json)
    
    if response_json.get("status") == "success":
        print("[SUCCESS] Rescheduling save and automatic rebuild completed successfully!")
    else:
        print("[FAIL] Server returned non-success status:", response_json)

except urllib.error.URLError as e:
    print("[FAIL] Connection error (make sure start_editor.py is running):", e)
except Exception as e:
    print("[FAIL] Unexpected error:", e)
