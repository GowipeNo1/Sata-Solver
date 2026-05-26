import json
import urllib.request
import urllib.parse
import time
import os

def test_api():
    # Read active port from server_port.txt
    port_path = os.path.join(os.path.dirname(__file__), "..", "timetables", "server_port.txt")
    port = "8000"
    if os.path.exists(port_path):
        with open(port_path, "r") as pf:
            port = pf.read().strip()
            print(f"[*] Detected active server port: {port}")
            
    url_get = f"http://localhost:{port}/api/profile"
    url_post = f"http://localhost:{port}/api/profile"
    
    # 1. Fetch current profile
    try:
        with urllib.request.urlopen(url_get) as response:
            profile = json.loads(response.read().decode('utf-8'))
            print("[+] Successfully fetched academic profile via GET /api/profile")
    except Exception as e:
        print(f"[ERROR] Failed to fetch profile: {e}")
        return False

    # 2. Modify one teaching assignment
    # Let's find teaching for Y1_B.Tech-AI-Sec-A and 26CYB1002J
    target_teaching = None
    for t in profile["teachings"]:
        if t["cohort_id"] == "Y1_B.Tech-AI-Sec-A" and t["course_code"] == "26CYB1002J":
            target_teaching = t
            break
            
    if not target_teaching:
        print("[ERROR] Target teaching not found in profile.")
        return False
        
    original_teachers = list(target_teaching["assigned_faculty_ids"])
    # Let's assign a different teacher, say "Dr. Jessy Sujana G"
    new_teachers = ["Dr. Jessy Sujana G"]
    target_teaching["assigned_faculty_ids"] = new_teachers
    print(f"[*] Modifying teaching Y1_B.Tech-AI-Sec-A / 26CYB1002J: {original_teachers} -> {new_teachers}")
    
    # 3. Post back modified profile
    data = json.dumps(profile).encode('utf-8')
    req = urllib.request.Request(
        url_post,
        data=data,
        headers={'Content-Type': 'application/json'},
        method='POST'
    )
    
    print("[*] Submitting POST /api/profile (this runs the CP-SAT solver and might take ~60 seconds)...")
    start_time = time.time()
    try:
        with urllib.request.urlopen(req) as response:
            result = json.loads(response.read().decode('utf-8'))
            duration = time.time() - start_time
            print(f"[+] POST returned: {result} (Time taken: {duration:.2f}s)")
            if result.get("status") != "success":
                print("[ERROR] POST did not return success status.")
                return False
    except Exception as e:
        print(f"[ERROR] POST failed: {e}")
        return False
        
    # 4. Verify timetable_data.json has the updated teacher assignment
    timetable_data_path = os.path.join(os.path.dirname(__file__), "..", "timetables", "timetable_data.json")
    if not os.path.exists(timetable_data_path):
        print(f"[ERROR] timetable_data.json not found at {timetable_data_path}")
        return False
        
    with open(timetable_data_path, "r", encoding="utf-8") as f:
        timetable_data = json.load(f)
        
    # Check grid_data for Y1_B.Tech-AI-Sec-A to see if 26CYB1002J has "Dr. Jessy Sujana G" as instructor
    section_data = timetable_data["sections"].get("Y1_B.Tech-AI-Sec-A")
    if not section_data:
        print("[ERROR] Y1_B.Tech-AI-Sec-A section data not found in timetable_data.json")
        return False
        
    grid_data = section_data["dto"]["grid_data"]
    found_updated_teacher = False
    for slot_str, events in grid_data.items():
        for ev in events:
            if ev.get("course_code") == "26CYB1002J":
                instructors = ev.get("instructors", [])
                if instructors == new_teachers:
                    found_updated_teacher = True
                    print(f"[+] Verified event at slot {slot_str} has updated instructors: {instructors}")
                    break
                    
    if not found_updated_teacher:
        print("[ERROR] Could not find scheduled event for 26CYB1002J with updated teacher.")
        return False
        
    # 5. Restore original teacher assignment to keep the workspace clean
    target_teaching["assigned_faculty_ids"] = original_teachers
    data_restore = json.dumps(profile).encode('utf-8')
    req_restore = urllib.request.Request(
        url_post,
        data=data_restore,
        headers={'Content-Type': 'application/json'},
        method='POST'
    )
    print("[*] Restoring original teacher assignment...")
    try:
        with urllib.request.urlopen(req_restore) as response:
            result = json.loads(response.read().decode('utf-8'))
            print(f"[+] Restore POST returned: {result}")
    except Exception as e:
        print(f"[ERROR] Restore POST failed: {e}")
        return False
        
    print("[SUCCESS] End-to-end API integration and re-solving test passed successfully!")
    return True

if __name__ == "__main__":
    test_api()
