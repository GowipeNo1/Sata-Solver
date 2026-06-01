import json

profile_path = r"timetables/academic_profile.json"

with open(profile_path, "r", encoding="utf-8") as f:
    profile = json.load(f)

# 1. Add 21GNH401TA if missing
subjects = profile.setdefault("subjects", [])
has_ta = any(s.get("course_code") == "21GNH401TA" for s in subjects)
if not has_ta:
    subjects.append({
        "course_code": "21GNH401TA",
        "course_name": "Behavioral Psychology",
        "type": "THEORY",
        "weekly_hours": 5
    })
    print("[+] Added 21GNH401TA to subjects list.")

# 2. Overwrite teachings for Y4 with correct single faculty
new_y4_teachings = [
    # Y4 AIML Sec A
    {
        "cohort_id": "Y4_B.Tech-AIML-Sec-A",
        "course_code": "21CSC401J",
        "assigned_faculty_ids": ["Ms. A. Vishnu Priya"]
    },
    {
        "cohort_id": "Y4_B.Tech-AIML-Sec-A",
        "course_code": "21CSC402P",
        "assigned_faculty_ids": ["Dr. Theresa Cenate C F"]
    },
    {
        "cohort_id": "Y4_B.Tech-AIML-Sec-A",
        "course_code": "21CSE414T",
        "assigned_faculty_ids": ["Ms. S. Dhivya"]
    },
    {
        "cohort_id": "Y4_B.Tech-AIML-Sec-A",
        "course_code": "21CSE415T",
        "assigned_faculty_ids": ["Dr. B. Dhiyanesh"]
    },
    {
        "cohort_id": "Y4_B.Tech-AIML-Sec-A",
        "course_code": "21CSE421T",
        "assigned_faculty_ids": ["Ms. R. Praba"]
    },
    {
        "cohort_id": "Y4_B.Tech-AIML-Sec-A",
        "course_code": "21CSE454T",
        "assigned_faculty_ids": ["Ullagammi"]
    },
    {
        "cohort_id": "Y4_B.Tech-AIML-Sec-A",
        "course_code": "21GNH401T",
        "assigned_faculty_ids": ["Dr. R. Dayana"]
    },
    {
        "cohort_id": "Y4_B.Tech-AIML-Sec-A",
        "course_code": "21MEO110T",
        "assigned_faculty_ids": ["TBD_MECH_21MEO110T_Y4_B.Tech-AIML_Sec_A"]
    },

    # Y4 AIML Sec B
    {
        "cohort_id": "Y4_B.Tech-AIML-Sec-B",
        "course_code": "21CSC401J",
        "assigned_faculty_ids": ["Dr. R. Preetha"]
    },
    {
        "cohort_id": "Y4_B.Tech-AIML-Sec-B",
        "course_code": "21CSC402P",
        "assigned_faculty_ids": ["Dr. Neelam Sanjeev Kumar"]
    },
    {
        "cohort_id": "Y4_B.Tech-AIML-Sec-B",
        "course_code": "21CSE414T",
        "assigned_faculty_ids": ["Ms. S. Dhivya"]
    },
    {
        "cohort_id": "Y4_B.Tech-AIML-Sec-B",
        "course_code": "21CSE415T",
        "assigned_faculty_ids": ["Dr. B. Dhiyanesh"]
    },
    {
        "cohort_id": "Y4_B.Tech-AIML-Sec-B",
        "course_code": "21CSE421T",
        "assigned_faculty_ids": ["Ms. R. Praba"]
    },
    {
        "cohort_id": "Y4_B.Tech-AIML-Sec-B",
        "course_code": "21CSE454T",
        "assigned_faculty_ids": ["Dr. N. Bharathi Gopalsamy"]  # Updated to Dr. N. Bharathi Gopalsamy
    },
    {
        "cohort_id": "Y4_B.Tech-AIML-Sec-B",
        "course_code": "21GNH401T",
        "assigned_faculty_ids": ["Ms. J. Nivitha"]
    },
    {
        "cohort_id": "Y4_B.Tech-AIML-Sec-B",
        "course_code": "21MEO110T",
        "assigned_faculty_ids": ["TBD_MECH_21MEO110T_Y4_B.Tech-AIML_Sec_B"]
    },

    # Y4 BDA Sec A
    {
        "cohort_id": "Y4_B.Tech-BDA-Sec-A",
        "course_code": "21CSE295T",
        "assigned_faculty_ids": ["TBD_CSE-ETECH_21CSE295T_Y4_B.Tech-BDA_Sec_A"]
    },
    {
        "cohort_id": "Y4_B.Tech-BDA-Sec-A",
        "course_code": "21CSE421T",
        "assigned_faculty_ids": ["mba"]
    },
    {
        "cohort_id": "Y4_B.Tech-BDA-Sec-A",
        "course_code": "21CSE423T",
        "assigned_faculty_ids": ["Dr. R. Gayathri"]
    },
    {
        "cohort_id": "Y4_B.Tech-BDA-Sec-A",
        "course_code": "21CSE424T",
        "assigned_faculty_ids": ["Dr. P. Jayanthi"]
    },
    {
        "cohort_id": "Y4_B.Tech-BDA-Sec-A",
        "course_code": "21GNH401T",
        "assigned_faculty_ids": ["Mr. M. Rajavel"]
    },
    {
        "cohort_id": "Y4_B.Tech-BDA-Sec-A",
        "course_code": "21MEO110T",
        "assigned_faculty_ids": ["TBD_MECH_21MEO110T_Y4_B.Tech-BDA_Sec_A"]
    },

    # Y4 CSBS Sec A
    {
        "cohort_id": "Y4_B.Tech-CSBS-Sec-A",
        "course_code": "21CSE419T",
        "assigned_faculty_ids": ["Dr. Jessy Sujana G"]
    },
    {
        "cohort_id": "Y4_B.Tech-CSBS-Sec-A",
        "course_code": "21CSE420T",
        "assigned_faculty_ids": ["Dr. J. Arun Nehru"]
    },
    {
        "cohort_id": "Y4_B.Tech-CSBS-Sec-A",
        "course_code": "21CSE421T",
        "assigned_faculty_ids": ["mba"]
    },
    {
        "cohort_id": "Y4_B.Tech-CSBS-Sec-A",
        "course_code": "21CSE424T",
        "assigned_faculty_ids": ["Dr. Jayalakshmi S"]
    },
    {
        "cohort_id": "Y4_B.Tech-CSBS-Sec-A",
        "course_code": "21GNH401TA",
        "assigned_faculty_ids": ["Ms. J. Nivitha"]
    },
    {
        "cohort_id": "Y4_B.Tech-CSBS-Sec-A",
        "course_code": "21MGH401T",
        "assigned_faculty_ids": ["TBD_MBA_21MGH401T_Y4_B.Tech-CSBS_Sec_A"]
    },
    {
        "cohort_id": "Y4_B.Tech-CSBS-Sec-A",
        "course_code": "21MGH402T",
        "assigned_faculty_ids": ["TBD_MBA_21MGH402T_Y4_B.Tech-CSBS_Sec_A"]
    }
]

# Filter out old Y4 teachings
teachings = profile.get("teachings", [])
filtered_teachings = [t for t in teachings if "Y4" not in t.get("cohort_id", "")]
# Append new Y4 teachings
filtered_teachings.extend(new_y4_teachings)
profile["teachings"] = filtered_teachings

with open(profile_path, "w", encoding="utf-8") as f:
    json.dump(profile, f, indent=2)

print("[+] Overwritten teachings in academic_profile.json.")
