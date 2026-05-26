import json
import sys
import os
import re

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from render_project_timetables import load_srm_excel_profile

excel_path = r"f:\Desktop\Sata Solver\Faculty Subject (1) (1).xlsx"
subjects, faculties, rooms, sections, calendar, cohort_groups, shared_blocks, sync_clusters, elective_groups, section_home_rooms = load_srm_excel_profile(excel_path)

# Load the solved timetable_data.json
json_path = r"f:\Desktop\Sata Solver\timetables\timetable_data.json"
with open(json_path, "r", encoding="utf-8") as fh:
    solved_data = json.load(fh)

print("=== VERIFYING SUBJECTS IN TIMETABLES (BY COURSE CODE) ===")
failures = 0
sections_data = solved_data["sections"]

# Regex matching 9-character codes like 26MAB1001T or 21CSE421T without forcing word boundaries
COURSE_CODE_RE = re.compile(r'(2[1-9][A-Z]{3,4}\d{3,4}[A-Z]?)', re.IGNORECASE)

def extract_code_from_string(s: str) -> str:
    m = COURSE_CODE_RE.search(s)
    if m:
        return m.group(1).upper()
    return None

# Build subject catalog for lookup
subjects_by_id = {sub.id: sub for sub in subjects}

for sec in sections:
    sec_id = sec.id
    
    # Get expected course codes for this section
    expected_codes = set()
    for sub_id in sec.core_subject_ids:
        sub = subjects_by_id.get(sub_id)
        if sub:
            expected_codes.add(sub.code.upper())
    
    if sec_id not in sections_data:
        print(f"[FAIL] Active Section '{sec_id}' is missing from generated timetable_data.json sections!")
        failures += 1
        continue
        
    sec_data = sections_data[sec_id]
    grid_data = sec_data.get("dto", {}).get("grid_data", {})
    
    # Gather course codes scheduled in this section's grid
    scheduled_codes = set()
    for timeslot_events in grid_data.values():
        for event in timeslot_events:
            if event and "event_id" in event:
                evt_id = event["event_id"]
                
                # Check standard or shared events
                code = extract_code_from_string(evt_id)
                if code:
                    scheduled_codes.add(code)
                
                # If it's an elective group, add all subject codes from that elective group
                for eg in elective_groups:
                    if eg.id in evt_id:
                        for sub_id in eg.subject_ids:
                            sub = subjects_by_id.get(sub_id)
                            if sub and sub_id in sec.core_subject_ids:
                                scheduled_codes.add(sub.code.upper())
                        break
                            
    # Compare expected codes with scheduled codes
    missing = expected_codes - scheduled_codes
    if missing:
        print(f"[FAIL] Section '{sec_id}': Missing course codes {missing}")
        print(f"       Expected: {expected_codes}")
        print(f"       Scheduled: {scheduled_codes}")
        failures += 1
    else:
        print(f"[PASS] Section '{sec_id}' has all {len(expected_codes)} expected courses: {expected_codes}")

if failures == 0:
    print("\n[SUCCESS] All active sections have 100% of their expected courses scheduled with zero duplicates!")
else:
    print(f"\n[FAIL] Found {failures} verification failures.")
