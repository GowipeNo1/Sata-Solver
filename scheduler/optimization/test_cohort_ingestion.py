import sys
import os
import shutil
from typing import List, Tuple, Dict, Any

# Ensure parent directory is in python path to import scheduler
sys.path.insert(0, os.path.abspath("f:/Desktop/Sata Solver"))

from scheduler.normalization.pipeline import IngestionPipeline
from scheduler.domain_models.models import (
    Subject, Faculty, Room, Lab, Section, CohortGroup, SharedTeachingBlock
)

def create_synthetic_csv_files(data_dir: str):
    """Writes synthetic CSV files to data_dir for parsing validation."""
    os.makedirs(data_dir, exist_ok=True)

    # 1. SUBJECT_LIST.csv
    # 26CSE1001J: Programming for Problem Solving (Joint/Theory)
    # BDA201: Big Data Elective (Elective)
    with open(os.path.join(data_dir, "SUBJECT_LIST.csv"), "w", encoding="utf-8") as f:
        f.write("SubjectCode,SubjectName,Type,WeeklyHours,ContiguousRequired,Faculty\n")
        f.write("26CSE1001J,Prog Problem Solving,THEORY,3,1,FAC-SMITH\n")
        f.write("BDA201,Big Data Elective,ELECTIVE,2,1,FAC-SMITH\n")

    # 2. class_incharge.csv
    # Declares combined section "B.Tech-BDA & Cloud Computing" with 60 students
    with open(os.path.join(data_dir, "class_incharge.csv"), "w", encoding="utf-8") as f:
        f.write("SectionID,ClassInchargeFacultyID,StudentCount\n")
        f.write("B.Tech-BDA & Cloud Computing,FAC-SMITH,60\n")

    # 3. WORKLOAD.csv
    # Maps the combined cohort to 26CSE1001J
    with open(os.path.join(data_dir, "WORKLOAD.csv"), "w", encoding="utf-8") as f:
        f.write("SectionID,SubjectCode,FacultyID,FacultyName,Department\n")
        f.write("B.Tech-BDA & Cloud Computing,26CSE1001J,FAC-SMITH,Dr. Smith,CS\n")
        f.write("B.Tech-BDA,BDA201,FAC-SMITH,Dr. Smith,CS\n")

    # 4. rooms.csv
    with open(os.path.join(data_dir, "rooms.csv"), "w", encoding="utf-8") as f:
        f.write("RoomID,RoomName,Type,Capacity,Building\n")
        f.write("ROOM-1,Lecture Hall 1,LECTURE_HALL,80,Main\n")

    # 5. LAB.csv
    with open(os.path.join(data_dir, "LAB.csv"), "w", encoding="utf-8") as f:
        f.write("LabID,RoomID,SpecializedCapacity\n")
        f.write("LAB-1,ROOM-1,40\n")

    # 6. Visiting.csv
    with open(os.path.join(data_dir, "Visiting.csv"), "w", encoding="utf-8") as f:
        f.write("FacultyID,Day,StartPeriod,EndPeriod\n")

def run_cohort_ingestion_test():
    # Define temporary test directory
    scratch_dir = "C:/Users/Prabh/.gemini/antigravity-ide/brain/fd0f1cab-d8f5-4dd1-b293-0a98f81b9737/scratch/test_ingestion_data"
    
    print(f"[TEST] Creating synthetic CSV data in: {scratch_dir}")
    create_synthetic_csv_files(scratch_dir)

    try:
        print("[TEST] Running Ingestion Pipeline...")
        pipeline = IngestionPipeline(scratch_dir)
        subjects, faculties, rooms, labs, sections, calendar, cohort_groups, shared_blocks = pipeline.run()

        print("\n--- Pipeline Normalization Verification Results ---")
        print(f"Total Subjects Parsed      : {len(subjects)}")
        print(f"Total Sections Parsed      : {len(sections)}")
        print(f"Total CohortGroups Parsed  : {len(cohort_groups)}")
        print(f"Total SharedBlocks Parsed  : {len(shared_blocks)}")

        # Print detailed models
        for sec in sections:
            print(f" -> Section: {sec.id} | Capacity: {sec.student_count} | Core subjects: {sec.core_subject_ids} | Electives: {sec.elective_subject_ids}")

        for cg in cohort_groups:
            print(f" -> CohortGroup: {cg.id} | Sections: {cg.section_ids}")

        for sb in shared_blocks:
            print(f" -> SharedTeachingBlock: {sb.id} | Cohort: {sb.cohort_group_id} | Subject: {sb.subject_id}")

        # ------------------------------------------------------------
        # STRICT ASSERTIONS
        # ------------------------------------------------------------
        
        # 1. Assert combined section name does not exist as Section model
        section_ids = [s.id for s in sections]
        assert "B.Tech-BDA & Cloud Computing" not in section_ids, \
            "Combined section string was incorrectly instantiated as a Section model!"
        print("[ASSERT] Combined Section string excluded correctly.")

        # 2. Assert constituent sections created and split student capacity
        assert "B.Tech-BDA" in section_ids, "B.Tech-BDA section was not created!"
        assert "Cloud Computing" in section_ids, "Cloud Computing section was not created!"
        bda_sec = next(s for s in sections if s.id == "B.Tech-BDA")
        cc_sec = next(s for s in sections if s.id == "Cloud Computing")
        assert bda_sec.student_count == 30, f"BDA student count split incorrect: {bda_sec.student_count}"
        assert cc_sec.student_count == 30, f"CC student count split incorrect: {cc_sec.student_count}"
        print("[ASSERT] Constituent sections successfully created and student capacities split evenly (60 -> 30 each).")

        # 3. Assert CohortGroup extraction
        assert len(cohort_groups) == 1, "Expected exactly 1 CohortGroup!"
        cg = cohort_groups[0]
        assert set(cg.section_ids) == {"B.Tech-BDA", "Cloud Computing"}, "CohortGroup section ids mismatch!"
        print("[ASSERT] CohortGroup successfully extracted: sections linked correctly.")

        # 4. Assert SharedTeachingBlock extraction
        assert len(shared_blocks) == 1, "Expected exactly 1 SharedTeachingBlock!"
        sb = shared_blocks[0]
        assert sb.subject_id == "26CSE1001J", f"Shared block subject ID mismatch: {sb.subject_id}"
        assert sb.cohort_group_id == cg.id, "Shared block cohort group link incorrect!"
        print("[ASSERT] SharedTeachingBlock successfully extracted: subject and cohort group linked correctly.")

        # 5. Assert dynamic core subject appending
        assert "26CSE1001J" in bda_sec.core_subject_ids, "26CSE1001J core subject mapping missing for BDA!"
        assert "26CSE1001J" in cc_sec.core_subject_ids, "26CSE1001J core subject mapping missing for CC!"
        print("[ASSERT] Shared subject correctly mapped as core subject for all constituent sections.")

        # 6. Assert Elective vs Core routing
        # BDA201 is of type ELECTIVE, so it must reside in elective_subject_ids for BDA!
        assert "BDA201" in bda_sec.elective_subject_ids, "BDA201 was not routed to BDA elective subject list!"
        assert "BDA201" not in bda_sec.core_subject_ids, "BDA201 was incorrectly placed in BDA core subject list!"
        print("[ASSERT] Elective subject routed correctly to elective_subject_ids.")

        print("\n[SUCCESS] 100% INGESTION & COHORT EXTRACTION INTEGRITY VERIFIED!")

    finally:
        # Clean up temporary test directory
        if os.path.exists(scratch_dir):
            shutil.rmtree(scratch_dir)
            print("[TEST] Cleaned up temporary directory.")

def main():
    print("====================================================================")
    print(" STARTING NORMALIZATION COHORT EXTRACTION validation suite")
    print("====================================================================")
    run_cohort_ingestion_test()

if __name__ == "__main__":
    main()
