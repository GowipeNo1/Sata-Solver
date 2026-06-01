import json
import os

profile_path = r"timetables/academic_profile.json"
saved_path = r"timetables/saved_assignments.json"

# Load profile
with open(profile_path, "r", encoding="utf-8") as f:
    profile = json.load(f)

# 1. Update weekly_hours of subjects to match PDF
subject_hours = {
    "21CSC401J": 9,  # DLT: 5 theory + 4 lab
    "21CSC402P": 3,  # RW: 3 hours
    "21GNH401T": 5,  # BP (AIML/BDA): 5 hours
    "21GNH401TA": 5, # BP (CSBS): 5 hours
    "21CSE421T": 6,  # PE-V Business Intelligence
    "21CSE454T": 6,  # PE-V Computer Vision
    "21CSE414T": 6,  # PE-VI IoT
    "21CSE415T": 6,  # PE-VI Fuzzy
    "21MEO110T": 6,  # OE-III Energy Systems
    
    # BDA
    "21CSE423T": 6,  # PE-VI Big Data
    "21CSE295T": 6,  # PE-VII Statistical Data Analytics
    "21CSE424T": 6,  # PE-VIII Deep Learning for Data Analytics
    
    # CSBS
    "21MGH401T": 6,  # EFBM
    "21MGH402T": 6,  # SSSOM
    "21CSE419T": 6,  # PE-VI Usability Design
    "21CSE420T": 6,  # PE-V Scilab
}

for sub in profile.get("subjects", []):
    code = sub.get("course_code")
    if code in subject_hours:
        sub["weekly_hours"] = subject_hours[code]

# Deduplicate subjects just in case
seen_subs = {}
dedup_subs = []
for sub in profile["subjects"]:
    code = sub["course_code"]
    if code not in seen_subs:
        seen_subs[code] = sub
        dedup_subs.append(sub)
profile["subjects"] = dedup_subs

# Save updated profile
with open(profile_path, "w", encoding="utf-8") as f:
    json.dump(profile, f, indent=2)
print("[+] Updated academic_profile.json subjects and weekly hours.")

# 2. Overwrite saved_assignments.json for Y4
with open(saved_path, "r", encoding="utf-8") as f:
    saved = json.load(f)

# Clear existing Y4 assignments
keys_to_delete = [k for k in saved.keys() if "Y4" in k]
for k in keys_to_delete:
    del saved[k]

# We will populate the exact assignments for each cohort
# Standard events:
# normal format: inst_std_evt_{cohort_id}_{course_code}_{cohort_id_normalised}_occ_{occ_index}
# Suffix maps:
cohort_suffixes = {
    "Y4_B.Tech-AIML-Sec-A": "Y4_B.Tech-AIML_Sec_A",
    "Y4_B.Tech-AIML-Sec-B": "Y4_B.Tech-AIML_Sec_B",
    "Y4_B.Tech-BDA-Sec-A": "Y4_B.Tech-BDA_Sec_A",
    "Y4_B.Tech-CSBS-Sec-A": "Y4_B.Tech-CSBS_Sec_A"
}

rooms = {
    "Y4_B.Tech-AIML-Sec-A": "BW202_Y4",
    "Y4_B.Tech-AIML-Sec-B": "BW204_Y4",
    "Y4_B.Tech-BDA-Sec-A": "BW206_Y4",
    "Y4_B.Tech-CSBS-Sec-A": "BW207_Y4"
}

# Timetables representation (subject_code -> list of start_slots)
aiml_a_slots = {
    "21CSC401J": [0, 1, 32, 37, 6, 7, 30, 31, 33], # 5 theory (Mon P1-P2, Fri P1, Fri P5, Fri P2) + 4 lab (Mon P6-P7, Thu P6-P7)
    "21GNH401T": [8, 22, 23, 38, 39],             # Tue P1, Wed P6-P7, Fri P6-P7
    "21CSC402P": [9, 10, 11],                     # Tue P2-P4
    "21CSE421T": [18, 19, 21, 24, 25, 26],         # Wed P3-P5, Thu P1-P3
    "21CSE454T": [18, 19, 21, 24, 25, 26],         # CV runs in parallel to 21CSE421T
    "21CSE414T": [16, 17, 27, 29, 34, 35],         # Wed P1-P2, Thu P4-P5, Fri P3-P4
    "21CSE415T": [16, 17, 27, 29, 34, 35],         # Fuzzy runs in parallel
    "21MEO110T": [2, 3, 5, 13, 14, 15]             # Mon P3-P5, Tue P5-P7
}

aiml_b_slots = {
    "21CSC401J": [0, 1, 2, 5, 37, 14, 15, 22, 23], # Mon P1-P3, Mon P5, Fri P5 + Lab (Tue P6-P7, Wed P6-P7)
    "21GNH401T": [3, 6, 7, 9, 13],                 # Mon P4, Mon P6-P7, Tue P2, Tue P5
    "21CSC402P": [8, 10, 11],                     # Tue P1, Tue P3-P4
    "21CSE421T": [18, 19, 21, 24, 25, 33],         # Wed P3-P5, Thu P1-P2, Fri P2
    "21CSE454T": [18, 19, 21, 24, 25, 33],         # CV parallel
    "21CSE414T": [16, 17, 26, 27, 29, 34, 35],     # Wed P1-P2, Thu P3-P5, Fri P3-P4
    "21CSE415T": [16, 17, 26, 27, 29, 34, 35],     # parallel
    "21MEO110T": [30, 31, 32, 38, 39, 5]           # Thu P6-P7, Fri P1, Fri P6-P7, Mon P6 (filler)
}

bda_slots = {
    "21GNH401T": [2, 13, 21, 37, 39],             # Mon P3, Tue P5, Wed P5, Fri P5, Fri P7
    "21CSE421T": [3, 5, 27, 29, 1, 11],            # Mon P4, Mon P5, Thu P4, Thu P5, Mon P2, Tue P4
    "21CSE423T": [8, 9, 16, 17, 22, 23],           # Tue P1-P2, Wed P1-P2, Wed P6-P7
    "21CSE295T": [18, 19, 38, 14, 15, 33],         # Wed P3-P4, Fri P6 + Lab (Tue P6-P7) + Fri P2
    "21CSE424T": [0, 6, 7, 10, 30, 31],            # Mon P1, Mon P6-P7, Tue P3, Thu P6-P7
    "21MEO110T": [24, 25, 26, 32, 34, 35]          # Thu P1-P3, Fri P1, Fri P3-P4
}

csbs_slots = {
    "21GNH401TA": [0, 1, 19, 24, 35],              # Mon P1-P2, Wed P4, Thu P1, Fri P4
    "21MGH401T": [2, 3, 5, 38, 39, 13],            # Mon P3-P5, Fri P6-P7, Tue P5
    "21MGH402T": [8, 9, 10, 22, 23, 21],           # Tue P1-P3, Wed P6-P7, Wed P5
    "21CSE421T": [6, 7, 11, 14, 15, 29],           # Mon P6-P7, Tue P4, Tue P6-P7, Thu P5
    "21CSE420T": [6, 7, 11, 14, 15, 29],           # parallel
    "21CSE419T": [16, 17, 18, 25, 26, 27],         # Wed P1-P3, Thu P2-P4
    "21CSE424T": [30, 31, 32, 33, 34, 37]          # Thu P6-P7, Fri P1-P3, Fri P5
}

def add_assignments(cohort_id, schedule):
    normalised = cohort_suffixes[cohort_id]
    room_id = rooms[cohort_id]
    for sub, slots in schedule.items():
        for occ_idx, start_slot in enumerate(slots):
            # Special check for Lab room
            assigned_room = room_id
            if sub in ["21CSC402P", "21CSE420T"] and start_slot in [21, 22]:
                assigned_room = "LAB-1"
            elif sub == "21CSC402P" and start_slot in [18, 19]:
                assigned_room = "LAB-1"
            elif sub == "21CSC402P" and start_slot in [21, 23] and cohort_id == "Y4_B.Tech-AIML-Sec-A":
                assigned_room = "LAB-3"
            
            # Key
            key = f"inst_std_evt_{cohort_id}_{sub}_{normalised}_occ_{occ_idx}"
            saved[key] = {
                "start_slot": start_slot,
                "end_slot": start_slot + 1,
                "room_id": assigned_room
            }

add_assignments("Y4_B.Tech-AIML-Sec-A", aiml_a_slots)
add_assignments("Y4_B.Tech-AIML-Sec-B", aiml_b_slots)
add_assignments("Y4_B.Tech-BDA-Sec-A", bda_slots)
add_assignments("Y4_B.Tech-CSBS-Sec-A", csbs_slots)

# Write updated saved_assignments.json
with open(saved_path, "w", encoding="utf-8") as f:
    json.dump(saved, f, indent=2)
print("[+] Overwrote saved_assignments.json with Y4 schedules.")
