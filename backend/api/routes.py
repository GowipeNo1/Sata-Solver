import os
import re
from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import Dict, Any

from backend.config import config
from backend.services.storage import get_storage_provider
from backend.utils.pipeline import run_solver_pipeline

router = APIRouter()
storage = get_storage_provider()

@router.get("/api/health")
def health_check():
    """Service health verification and configuration reporting."""
    return {
        "status": "healthy",
        "environment": "production" if os.environ.get("PORT") else "development",
        "storage": config.STORAGE_PROVIDER,
        "solver": {
            "timeout": config.SOLVER_TIMEOUT,
            "workers": config.SOLVER_WORKERS
        }
    }

@router.get("/api/schedule")
def get_schedule():
    """Retrieve full compiled timetable data from storage."""
    try:
        data = storage.load_timetable_data()
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to read timetable data: {str(e)}")

@router.get("/api/profile")
def get_profile():
    """Retrieve active SRM academic workload profile configs."""
    try:
        data = storage.load_academic_profile()
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to read academic profile: {str(e)}")

@router.post("/api/profile")
async def save_profile(profile_data: Dict[str, Any], background_tasks: BackgroundTasks):
    """Update SRM academic profile and run optimization solve from scratch."""
    try:
        # 1. Update academic profile config in storage
        storage.save_academic_profile(profile_data)
        
        # 2. Invalidate saved manual assignments to force clean solve
        saved_path = config.get_saved_assignments_path()
        if os.path.exists(saved_path):
            try:
                os.remove(saved_path)
                print("[API Routes] Invalidated saved_assignments.json to force a fresh re-solve.")
            except Exception as e:
                print(f"[API Routes WARN] Could not remove saved_assignments.json: {e}")
                
        # 3. Trigger solver pipeline rebuild (Fast synchronous pass)
        status, response = run_solver_pipeline(skip_pdf=True)
        if not status:
            raise HTTPException(status_code=500, detail=response.get("details", "Solver pipeline failed."))
            
        # 4. Trigger full PDF render in the background
        background_tasks.add_task(run_solver_pipeline, skip_pdf=False)
            
        return {"status": "success", "message": "Profile saved and timetable generated successfully."}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error saving academic profile: {str(e)}")

@router.post("/api/save")
async def save_schedule(assignments: Dict[str, Any], background_tasks: BackgroundTasks):
    """Commit manual layout assignment overrides and compile static timetables."""
    try:
        # 1. Save assignments to storage
        storage.save_assignments(assignments)
        print("[API Routes] Saved manual assignments to storage. Rebuilding static timetables...")
        
        # 2. Trigger renderer pipeline subprocess (Fast synchronous pass)
        status, response = run_solver_pipeline(skip_pdf=True)
        if not status:
            details_text = response.get("details", "")
            # Parse PipelineCommitError to extract conflicting instance IDs
            conflict_instances = []
            match = re.search(
                r"between event '([^']+)' and event '([^']+)'",
                details_text
            )
            if match:
                conflict_instances = [match.group(1), match.group(2)]

            # Extract slot number if present
            conflict_slot = None
            slot_match = re.search(r"double booked at slot (\d+)", details_text)
            if slot_match:
                conflict_slot = int(slot_match.group(1))
                
            return {
                "status": "error",
                "message": "Pipeline generation failed due to scheduling conflicts.",
                "details": details_text,
                "conflict_instances": conflict_instances,
                "conflict_slot": conflict_slot
            }
            
        # 3. Trigger full PDF render in the background
        background_tasks.add_task(run_solver_pipeline, skip_pdf=False)
            
        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing save request: {str(e)}")


HOME_DEPARTMENT = "CSE-ETECH"


@router.post("/api/profile/faculty-limit")
async def update_faculty_limit(body: Dict[str, Any], background_tasks: BackgroundTasks):
    """
    Adjust the maximum number of other-department faculty slots.
    Accepts: { "max_other_dept_faculty": N }
    Trims TBD_ placeholder faculty from non-home departments to respect the limit,
    then re-runs the solver pipeline.
    """
    try:
        max_limit = int(body.get("max_other_dept_faculty", -1))
        if max_limit < 0:
            raise HTTPException(status_code=400, detail="max_other_dept_faculty must be a non-negative integer.")

        # 1. Load current profile
        profile = storage.load_academic_profile()
        faculties = profile.get("faculties", [])
        teachings = profile.get("teachings", [])

        # 2. Identify other-dept TBD faculty IDs currently used in teachings
        other_dept_faculty_ids = {
            f["faculty_id"] for f in faculties
            if f.get("department", "") != HOME_DEPARTMENT
        }
        # Count how many TBD_ other-dept faculty are actively assigned
        tbd_other_dept_in_use = set()
        for t in teachings:
            for fid in t.get("assigned_faculty_ids", []):
                if fid.startswith("TBD_") and fid in other_dept_faculty_ids:
                    tbd_other_dept_in_use.add(fid)

        # Real (non-TBD) other-dept faculty are always kept
        real_other_dept = {
            f["faculty_id"] for f in faculties
            if f.get("department", "") != HOME_DEPARTMENT and not f["faculty_id"].startswith("TBD_")
        }
        real_count = len(real_other_dept)

        # The limit applies to TBD slots only (real faculty are always kept)
        max_tbd_allowed = max(0, max_limit - real_count)
        tbd_sorted = sorted(tbd_other_dept_in_use)

        if len(tbd_sorted) > max_tbd_allowed:
            # Remove excess TBD faculty
            to_remove = set(tbd_sorted[max_tbd_allowed:])

            # Remove from teachings: replace removed TBD with a generic CSE-ETECH placeholder
            home_faculties = [f["faculty_id"] for f in faculties if f.get("department", "") == HOME_DEPARTMENT]
            fallback_fac = home_faculties[0] if home_faculties else "TBD_CSE_GENERAL"

            for t in teachings:
                new_fids = []
                for fid in t.get("assigned_faculty_ids", []):
                    if fid in to_remove:
                        new_fids.append(fallback_fac)
                    else:
                        new_fids.append(fid)
                t["assigned_faculty_ids"] = new_fids

            # Remove faculty entries
            profile["faculties"] = [f for f in faculties if f["faculty_id"] not in to_remove]

        # 3. Save updated profile
        profile["teachings"] = teachings
        storage.save_academic_profile(profile)

        # 4. Invalidate saved manual assignments
        saved_path = config.get_saved_assignments_path()
        if os.path.exists(saved_path):
            try:
                os.remove(saved_path)
            except Exception:
                pass

        # 5. Trigger solver pipeline
        status, response = run_solver_pipeline(skip_pdf=True)
        if not status:
            raise HTTPException(status_code=500, detail=response.get("details", "Solver pipeline failed."))

        # 6. Background PDF render
        background_tasks.add_task(run_solver_pipeline, skip_pdf=False)

        # 7. Return updated counts
        updated_profile = storage.load_academic_profile()
        updated_faculties = updated_profile.get("faculties", [])
        other_count = sum(1 for f in updated_faculties if f.get("department", "") != HOME_DEPARTMENT)

        return {
            "status": "success",
            "message": f"Faculty limit applied. {other_count} other-dept faculty remaining.",
            "other_dept_count": other_count,
            "total_faculty": len(updated_faculties)
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating faculty limit: {str(e)}")


@router.post("/api/profile/teachings")
async def update_teachings(body: Dict[str, Any], background_tasks: BackgroundTasks):
    """
    Update faculty-to-subject assignments in the academic profile.
    Accepts: { "teachings": [ { "cohort_id": ..., "course_code": ..., "assigned_faculty_ids": [...] }, ... ] }
    Saves the updated teachings and re-runs the solver pipeline.
    """
    try:
        new_teachings = body.get("teachings")
        if new_teachings is None or not isinstance(new_teachings, list):
            raise HTTPException(status_code=400, detail="Request body must include a 'teachings' array.")

        # 1. Load and update profile
        profile = storage.load_academic_profile()
        faculty_ids_set = {f["faculty_id"] for f in profile.get("faculties", [])}

        # Validate faculty IDs exist
        for t in new_teachings:
            for fid in t.get("assigned_faculty_ids", []):
                if fid not in faculty_ids_set:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Faculty ID '{fid}' not found in the academic profile."
                    )

        profile["teachings"] = new_teachings
        storage.save_academic_profile(profile)

        # 2. Invalidate saved manual assignments
        saved_path = config.get_saved_assignments_path()
        if os.path.exists(saved_path):
            try:
                os.remove(saved_path)
            except Exception:
                pass

        # 3. Trigger solver pipeline
        status, response = run_solver_pipeline(skip_pdf=True)
        if not status:
            raise HTTPException(status_code=500, detail=response.get("details", "Solver pipeline failed."))

        # 4. Background PDF render
        background_tasks.add_task(run_solver_pipeline, skip_pdf=False)

        return {"status": "success", "message": "Faculty assignments updated and timetable regenerated."}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating teachings: {str(e)}")

