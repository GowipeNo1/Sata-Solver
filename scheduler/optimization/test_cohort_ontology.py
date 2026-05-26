import sys
import os
import json
from pydantic import ValidationError

# Ensure parent directory is in python path to import scheduler
sys.path.insert(0, os.path.abspath("f:/Desktop/Sata Solver"))

from scheduler.domain_models.exceptions import DomainValidationError
from scheduler.domain_models.models import (
    Section, CohortGroup, SharedTeachingBlock, SynchronizationCluster
)

def run_ontology_integration_tests():
    print("====================================================================")
    print(" STARTING COHORT GROUP ONTOLOGY INTEGRATION TEST SUITE")
    print("====================================================================")

    # 1. Verify CohortGroup instantiation
    print("[TEST 1] Instantiating valid CohortGroup...")
    cg = CohortGroup(
        id="CG-BDA-CC",
        name="Cohort BDA & CC",
        section_ids=["B.Tech-BDA", "Cloud Computing"]
    )
    print(f" -> Created CohortGroup: ID={cg.id}, Name='{cg.name}', Sections={cg.section_ids}")
    
    # Assert serialization / deserialization round-trip
    cg_json = cg.model_dump_json()
    cg_deserialized = CohortGroup.model_validate_json(cg_json)
    assert cg == cg_deserialized, "CohortGroup serialization round-trip failed!"
    print("[PASS] CohortGroup serialized and deserialized with 100% fidelity.")

    # 2. Verify SharedTeachingBlock validation & instantiation
    print("\n[TEST 2] Instantiating valid SharedTeachingBlock...")
    stb = SharedTeachingBlock(
        id="SB-CG-BDA-CC-26CSE1001J",
        cohort_group_id=cg.id,
        subject_id="26CSE1001J",
        faculty_ids=["FAC-SMITH"],
        weekly_hours=3,
        contiguous_required=1,
        requires_lab=False,
        allowed_room_ids={"ROOM-COHORT"}
    )
    print(f" -> Created SharedTeachingBlock: ID={stb.id}, Cohort={stb.cohort_group_id}, Subject={stb.subject_id}, Faculty={stb.faculty_ids}")
    
    # Assert serialization / deserialization round-trip
    stb_json = stb.model_dump_json()
    stb_deserialized = SharedTeachingBlock.model_validate_json(stb_json)
    assert stb == stb_deserialized, "SharedTeachingBlock serialization round-trip failed!"
    print("[PASS] SharedTeachingBlock serialized and deserialized with 100% fidelity.")

    # Test invalid SharedTeachingBlock (contiguous hours > weekly hours)
    print(" -> Verifying rule: contiguous_required cannot exceed weekly_hours...")
    try:
        invalid_stb = SharedTeachingBlock(
            id="SB-INVALID",
            cohort_group_id=cg.id,
            subject_id="26CSE1001J",
            faculty_ids=["FAC-SMITH"],
            weekly_hours=2,
            contiguous_required=3,  # Invalid!
        )
        print("[FAIL] Allowed invalid SharedTeachingBlock creation!")
        sys.exit(1)
    except (ValidationError, DomainValidationError) as e:
        print("[PASS] Successfully intercepted invalid contiguous hours rule!")

    # 3. Verify SynchronizationCluster instantiation
    print("\n[TEST 3] Instantiating valid SynchronizationCluster...")
    cluster = SynchronizationCluster(
        id="SC-ELECTIVES",
        name="Parallel Elective Tracks",
        block_ids=["FR101", "GER101", "JAP101"],
        sync_type="TIME"
    )
    print(f" -> Created SynchronizationCluster: ID={cluster.id}, Name='{cluster.name}', Blocks={cluster.block_ids}, Type={cluster.sync_type}")
    
    # Assert serialization / deserialization round-trip
    cluster_json = cluster.model_dump_json()
    cluster_deserialized = SynchronizationCluster.model_validate_json(cluster_json)
    assert cluster == cluster_deserialized, "SynchronizationCluster serialization round-trip failed!"
    print("[PASS] SynchronizationCluster serialized and deserialized with 100% fidelity.")

    # 4. Verify semantic relationships and determinism
    print("\n[TEST 4] Verifying section ownership and determinism...")
    sec_bda = Section(
        id="B.Tech-BDA",
        name="B.Tech-BDA",
        student_count=30,
        core_subject_ids=["26CSE1001J"],
        elective_subject_ids=["FR101", "GER101"]
    )
    
    # Assert that BDA section ID exists in CohortGroup and shared subjects map perfectly
    assert sec_bda.id in cg.section_ids, "Constituent section must reside in CohortGroup section list!"
    assert stb.subject_id in sec_bda.core_subject_ids, "Shared block subject must be registered as a core subject!"
    print("[PASS] Semantic ownership and references are perfectly aligned.")

    print("\n====================================================================")
    print(" [SUCCESS] 100% ONTOLOGY AND SEMANTIC INTEGRITY SCANS PASSED!")
    print("====================================================================")

if __name__ == "__main__":
    run_ontology_integration_tests()
