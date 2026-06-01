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
    Adjust the maximum number of faculty slots allowed for a particular other-department subject.
    Accepts: { "subject_limits": { "COURSE_CODE": limit, ... } }
    Consolidates excess TBD placeholders of that subject into consolidated slots, then re-runs the solver pipeline.
    """
    try:
        subject_limits = body.get("subject_limits")
        if not subject_limits or not isinstance(subject_limits, dict):
            raise HTTPException(status_code=400, detail="Request body must contain a 'subject_limits' dictionary.")

        profile = storage.load_academic_profile()
        faculties = profile.get("faculties", [])
        teachings = profile.get("teachings", [])

        home_faculties = [f["faculty_id"] for f in faculties if f.get("department", "") == HOME_DEPARTMENT]
        fallback_fac = home_faculties[0] if home_faculties else "TBD_CSE_GENERAL"

        # Create a set to track old faculties to remove
        old_faculties_to_remove = set()
        new_faculties_to_add = []

        for course_code, limit_val in subject_limits.items():
            limit_val = int(limit_val)
            if limit_val <= 0:
                continue

            # Find all teaching entries for this course code
            subject_teachings = [t for t in teachings if t.get("course_code") == course_code]
            if not subject_teachings:
                continue

            # Get all unique faculty IDs currently assigned to this subject
            fids_in_use = set()
            for t in subject_teachings:
                for fid in t.get("assigned_faculty_ids", []):
                    fids_in_use.add(fid)

            # Filter only other-department TBD faculty IDs
            dept_name = None
            other_dept_tbd_fids = []
            for fid in fids_in_use:
                if fid.startswith("TBD_"):
                    # Find its department from faculties list
                    found_fac = next((f for f in faculties if f["faculty_id"] == fid), None)
                    if found_fac and found_fac.get("department", "") != HOME_DEPARTMENT:
                        other_dept_tbd_fids.append(fid)
                        dept_name = found_fac.get("department", "")

            # If no department was resolved, try to parse it from the TBD ID
            if not dept_name and other_dept_tbd_fids:
                parts = other_dept_tbd_fids[0].split("_")
                if len(parts) > 1:
                    dept_name = parts[1]

            if not dept_name:
                dept_name = "GENERAL"

            if not other_dept_tbd_fids:
                continue

            # Mark old unconsolidated placeholder faculties for removal
            old_faculties_to_remove.update(other_dept_tbd_fids)

            # Create consolidated faculty IDs
            consolidated_fids = [
                f"TBD_{dept_name}_{course_code}_Slot_{i+1}"
                for i in range(limit_val)
            ]

            # Add consolidated faculties to our add list
            for fid in consolidated_fids:
                new_faculties_to_add.append({
                    "faculty_id": fid,
                    "name": f"TBD {dept_name} {course_code} Slot {fid.split('_')[-1]}",
                    "department": dept_name
                })

            # Distribute the teaching sections among consolidated faculties round-robin
            for idx, t in enumerate(subject_teachings):
                new_fids = []
                for fid in t.get("assigned_faculty_ids", []):
                    if fid in other_dept_tbd_fids:
                        new_fid = consolidated_fids[idx % len(consolidated_fids)]
                        new_fids.append(new_fid)
                    else:
                        new_fids.append(fid)
                t["assigned_faculty_ids"] = new_fids

        # Update faculties list: remove old and add new consolidated ones
        faculties = [f for f in faculties if f["faculty_id"] not in old_faculties_to_remove]
        faculties.extend(new_faculties_to_add)

        # 3. Save updated profile
        profile["faculties"] = faculties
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

        return {
            "status": "success",
            "message": f"Subject-wise faculty limits applied. {len(new_faculties_to_add)} consolidated faculty slots created.",
            "total_faculty": len(faculties)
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

