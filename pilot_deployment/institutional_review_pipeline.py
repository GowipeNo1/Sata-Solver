from typing import Dict, Any, List

class InstitutionalReviewPipeline:
    """
    Coordinates departmental review processes. Allows HODs and coordinators to submit
    qualitative overrides and manual correction instructions before approving.
    """
    def __init__(self):
        self.reviews: Dict[str, Dict[str, Any]] = {}
        self.active_overrides: List[Dict[str, Any]] = []

    def submit_departmental_review(self, dept_id: str, reviewer: str, approved: bool, comments: str) -> None:
        """Saves a formal review statement from a Department Head (HOD)."""
        self.reviews[dept_id] = {
            "reviewer": reviewer,
            "approved": approved,
            "comments": comments
        }
        status_str = "APPROVED" if approved else "REJECTED WITH CORRECTIONS"
        print(f"[REVIEW-PIPELINE] Department '{dept_id}' review submitted by HOD {reviewer}: {status_str}.")

    def register_override(self, override_type: str, metadata: Dict[str, Any]) -> None:
        """
        Registers coordinator manual interventions (e.g. LOCK_PERIOD, LOCK_ROOM).
        These will be translated into hard solver constraints during reoptimization.
        """
        self.active_overrides.append({
            "type": override_type,
            "metadata": metadata
        })
        print(f"[REVIEW-PIPELINE] Override registered: {override_type} | Specs: {metadata}")

    def get_registered_overrides(self) -> List[Dict[str, Any]]:
        return self.active_overrides

    def clear_overrides(self) -> None:
        self.active_overrides.clear()

    def get_approval_summary(self) -> Dict[str, Any]:
        """Calculates current departmental approval stats."""
        total = len(self.reviews)
        if total == 0:
            return {"approval_rate": 0.0, "approved_count": 0, "total_departments": 0}
        approved = sum(1 for r in self.reviews.values() if r["approved"])
        return {
            "approval_rate": approved / total,
            "approved_count": approved,
            "total_departments": total
        }
