import sys
import os
import json
from pydantic import ValidationError

# Ensure parent directory is in python path to import scheduler
sys.path.insert(0, os.path.abspath("f:/Desktop/Sata Solver"))

from scheduler.domain_models.exceptions import DomainValidationError
from scheduler.domain_models.models import (
    Section, ElectiveGroup
)

def run_elective_ontology_tests():
    print("====================================================================")
    print(" STARTING ELECTIVE GROUP ONTOLOGY INTEGRATION TEST SUITE")
    print("====================================================================")

    # 1. Verify ElectiveGroup instantiation with placeholder_mode and synchronized fields
    print("[TEST 1] Instantiating valid ElectiveGroup with placeholder settings...")
    eg = ElectiveGroup(
        id="LANG_GROUP_1",
        name="Language Elective Block",
        subject_ids=["FR101", "GER101", "JAP101"],
        weekly_hours=2,
        contiguous_required=1,
        placeholder_mode=True,
        synchronized=True
    )
    print(f" -> Created ElectiveGroup: ID={eg.id}, Name='{eg.name}', Subjects={eg.subject_ids}, Placeholder={eg.placeholder_mode}, Synchronized={eg.synchronized}")
    
    # Assert serialization / deserialization round-trip
    eg_json = eg.model_dump_json()
    eg_deserialized = ElectiveGroup.model_validate_json(eg_json)
    assert eg == eg_deserialized, "ElectiveGroup serialization round-trip failed!"
    print("[PASS] ElectiveGroup serialized and deserialized with 100% fidelity.")

    # 2. Test Pydantic validation (contiguous hours > weekly hours)
    print("\n[TEST 2] Verifying rule: contiguous_required cannot exceed weekly_hours...")
    try:
        invalid_eg = ElectiveGroup(
            id="LANG_INVALID",
            name="Invalid Elective",
            subject_ids=["FR101"],
            weekly_hours=2,
            contiguous_required=3,  # Invalid!
            placeholder_mode=True,
            synchronized=True
        )
        print("[FAIL] Allowed invalid ElectiveGroup creation!")
        sys.exit(1)
    except (ValidationError, DomainValidationError) as e:
        print("[PASS] Successfully intercepted invalid contiguous hours rule!")

    # 3. Verify Section integration and future-proofing hooks
    print("\n[TEST 3] Verifying Section elective mapping integration...")
    sec_a = Section(
        id="SEC-A",
        name="CSE Year 1 Section A",
        student_count=30,
        core_subject_ids=["MA101T"],
        elective_subject_ids=["FR101", "GER101", "JAP101"]
    )
    
    # Assert that all sub-subjects map cleanly to section elective_subject_ids list
    for sub_id in eg.subject_ids:
        assert sub_id in sec_a.elective_subject_ids, f"Sub-subject {sub_id} must be registered in section's elective courses!"
    print("[PASS] Sub-subjects map cleanly to section elective catalog.")

    print("\n====================================================================")
    print(" [SUCCESS] 100% ELECTIVE ONTOLOGY INTEGRITY SCANS PASSED!")
    print("====================================================================")

if __name__ == "__main__":
    run_elective_ontology_tests()
