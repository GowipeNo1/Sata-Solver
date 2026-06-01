import json

saved_path = r"timetables/saved_assignments.json"

with open(saved_path, "r", encoding="utf-8") as f:
    saved = json.load(f)

# 1. Clean up the 6 shared event keys for 21CSE421T
shared_event_prefix = "inst_shared_evt_SB-CG-Y4_B.Tech-AIML_B.Tech-BDA_B.Tech-CSBS-Sec-A-21CSE421T"
for idx in range(6):
    key = f"{shared_event_prefix}_occ_{idx}"
    if key in saved:
        del saved[key]
        print(f"Deleted {key}")

# 2. Add individual 21CSE421T keys for AIML A, BDA, CSBS
# AIML A: Wed P3, P4, P5 (18, 19, 21), Thu P1, P2, P3 (24, 25, 26)
aimla_slots = [18, 19, 21, 24, 25, 26]
for idx, slot in enumerate(aimla_slots):
    key = f"inst_std_evt_Y4_B.Tech-AIML-Sec-A_21CSE421T_Y4_B.Tech-AIML_Sec_A_occ_{idx}"
    saved[key] = {
        "start_slot": slot,
        "end_slot": slot + 1,
        "room_id": "BW202_Y4"
    }
print("Added AIML A BI keys.")

# BDA: Mon P4, P5, P6 (3, 5, 6), Tue P4 (11), Thu P4, P5 (27, 29)
bda_slots = [3, 5, 6, 11, 27, 29]
for idx, slot in enumerate(bda_slots):
    key = f"inst_std_evt_Y4_B.Tech-BDA-Sec-A_21CSE421T_Y4_B.Tech-BDA_Sec_A_occ_{idx}"
    saved[key] = {
        "start_slot": slot,
        "end_slot": slot + 1,
        "room_id": "BW206_Y4"
    }
print("Added BDA BI keys.")

# CSBS: Mon P7, P8 (6, 7), Tue P4 (11), Tue P6, P7 (14, 15), Thu P5 (29)
csbs_slots = [6, 7, 11, 14, 15, 29]
for idx, slot in enumerate(csbs_slots):
    key = f"inst_std_evt_Y4_B.Tech-CSBS-Sec-A_21CSE421T_Y4_B.Tech-CSBS_Sec_A_occ_{idx}"
    saved[key] = {
        "start_slot": slot,
        "end_slot": slot + 1,
        "room_id": "BW207_Y4"
    }
print("Added CSBS BI keys.")

# 3. Update BDA PE-VIII (21CSE424T) occ_1 from slot 6 to slot 1 (Monday P2)
key_pe8 = "inst_std_evt_Y4_B.Tech-BDA-Sec-A_21CSE424T_Y4_B.Tech-BDA_Sec_A_occ_1"
if key_pe8 in saved:
    saved[key_pe8]["start_slot"] = 1
    saved[key_pe8]["end_slot"] = 2
    print("Moved BDA PE-VIII occ_1 to slot 1 (Monday P2).")

# Write updated saved_assignments.json
with open(saved_path, "w", encoding="utf-8") as f:
    json.dump(saved, f, indent=2)

print("[+] Overwrote saved_assignments.json successfully.")
