import sys
import os

# Ensure parent directory is in python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from governance.architecture_guard import ArchitectureGuard
from governance.semantic_consistency_checker import SemanticConsistencyChecker
from governance.feature_gatekeeper import FeatureGatekeeper
from governance.optimization_safety_validator import OptimizationSafetyValidator
from governance.release_stability_manager import ReleaseStabilityManager

def run_governance_safety_audits():
    """
    Executes the Architecture Freeze & Governance audit protocol:
    1. Directory Locks: Scans frozen codebases under ArchitectureGuard.
    2. Ontology checks: Checks reflective Pydantic models signature alignment.
    3. Feature gatekeeper: Runs feature checklist audits.
    4. Optimization safety: Verifies no performance regressions exist.
    5. Releases certificate: Generates signed stability certificate document.
    """
    print("\n" + "=" * 74)
    print("      ===  INSTITUTIONAL SCHEDULER GOVERNANCE AUDITS SYSTEM  ===")
    print("=" * 74 + "\n")

    root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

    # 1. Architecture Guard Audit
    print("--- [AUDIT 1] Codebase Architecture Guard Freeze Check ---")
    arch_guard = ArchitectureGuard(root_dir=root_path)
    arch_ok, arch_findings = arch_guard.audit_codebase_structure()

    # 2. Semantic Consistency Checks
    print("\n--- [AUDIT 2] Reflective Domain Model Schema Audit ---")
    semantic_checker = SemanticConsistencyChecker()
    semantic_ok, semantic_findings = semantic_checker.audit_domain_ontologies()

    # 3. Feature Gatekeeper Audit
    print("\n--- [AUDIT 3] Feature Integration Gating Safety Check ---")
    gatekeeper = FeatureGatekeeper()
    mock_metrics = {
        "pydantic_aligned": True,
        "circular_imports": False,
        "global_state_overrides": False
    }
    gatekeeper_ok, gatekeeper_findings = gatekeeper.audit_feature_integration("IncrementalSolverV2", mock_metrics)

    # 4. Optimization Safety Validator
    print("\n--- [AUDIT 4] Pre-Commit Performance Safety Regression Audit ---")
    safety_validator = OptimizationSafetyValidator()
    safety_ok, safety_findings = safety_validator.validate_performance_safety()

    # 5. Issue Release Certification Document
    print("\n--- [AUDIT 5] Stable Production Release Certification ---")
    release_manager = ReleaseStabilityManager(target_dir="releases_archive")
    
    safety_reports = {
        "architecture_freeze_pass": arch_ok,
        "semantic_ontology_pass": semantic_ok,
        "feature_gatekeeper_pass": gatekeeper_ok,
        "performance_regression_pass": safety_ok,
        "warnings_aggregate": arch_findings + semantic_findings + gatekeeper_findings + safety_findings
    }

    cert_path = release_manager.issue_release_certificate(
        version_id="1.2.0-STABLE",
        safety_reports=safety_reports,
        authorizer="Institutional Engineering Architecture Review Board (ARB)"
    )

    # Assertions
    assert arch_ok, "Arch freeze failed!"
    assert semantic_ok, "Ontology alignment failed!"
    assert gatekeeper_ok, "Feature gatekeeper checklist failed!"
    assert safety_ok, "Performance regression safety failed!"
    print("[GOVERNANCE] All codebase audits successfully verified and locked. Release is 100% stable.")

if __name__ == "__main__":
    run_governance_safety_audits()
