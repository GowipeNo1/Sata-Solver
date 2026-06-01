import json
import os

saved_path = r"timetables/saved_assignments.json"
if os.path.exists(saved_path):
    with open(saved_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    y4_assignments = {}
    for key, val in data.items():
        if "Y4" in key:
            y4_assignments[key] = val
            
    print(f"Total Y4 assignments: {len(y4_assignments)}")
    # Group by cohort
    cohorts_data = {}
    for k, v in y4_assignments.items():
        # Extact cohort name. The key usually contains the cohort_id
        # e.g., inst_std_evt_Y4_B.Tech-AIML-Sec-A_21CSC401J_Y4_B.Tech-AIML_Sec_A_occ_0
        # or inst_shared_evt_SB-CG-Y4_B.Tech-AIML_B.Tech-BDA_B.Tech-CSBS-Sec-A-21CSE421T_occ_0
        cohort_found = None
        for cohort in ["Y4_B.Tech-AIML-Sec-A", "Y4_B.Tech-AIML-Sec-B", "Y4_B.Tech-BDA-Sec-A", "Y4_B.Tech-CSBS-Sec-A"]:
            if cohort in k:
                cohort_found = cohort
                break
        
        # Fallback if shared
        if not cohort_found:
            if "B.Tech-AIML" in k:
                cohort_found = "Y4_B.Tech-AIML-Sec-A (Shared)"
            else:
                cohort_found = "Shared/Other"
                
        if cohort_found not in cohorts_data:
            cohorts_data[cohort_found] = []
        cohorts_data[cohort_found].append((k, v))
        
    for cohort, items in cohorts_data.items():
        print(f"\nCohort: {cohort} ({len(items)} items)")
        # Sort items by start_slot
        items_sorted = sorted(items, key=lambda x: x[1]['start_slot'])
        for k, v in items_sorted:
            # Print slot in terms of Day and Period
            slot = v['start_slot']
            day = slot // 8
            period = slot % 8
            day_names = ["Mon", "Tue", "Wed", "Thu", "Fri"]
            print(f"  Slot {slot:2d} ({day_names[day]} P{period+1}): {k} -> Room {v['room_id']}")
else:
    print("saved_assignments.json not found")
