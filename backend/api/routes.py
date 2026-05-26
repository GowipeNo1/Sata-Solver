import os
import re
from fastapi import APIRouter, HTTPException
from typing import Dict, Any

from backend.config import config
from backend.services.storage import get_storage_provider
from backend.utils.pipeline import run_solver_pipeline

router = APIRouter()
storage = get_storage_provider()

@router.get("/")
def read_root():
    """Root endpoint returning basic API metadata."""
    return {
        "message": "SATA Timetable Hub API Backend is active.",
        "docs": "/docs",
        "health": "/api/health"
    }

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
async def save_profile(profile_data: Dict[str, Any]):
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
                
        # 3. Trigger solver pipeline rebuild
        status, response = run_solver_pipeline()
        if not status:
            raise HTTPException(status_code=500, detail=response.get("details", "Solver pipeline failed."))
            
        return {"status": "success", "message": "Profile saved and timetable generated successfully."}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error saving academic profile: {str(e)}")

@router.post("/api/save")
async def save_schedule(assignments: Dict[str, Any]):
    """Commit manual layout assignment overrides and compile static timetables."""
    try:
        # 1. Save assignments to storage
        storage.save_assignments(assignments)
        print("[API Routes] Saved manual assignments to storage. Rebuilding static timetables...")
        
        # 2. Trigger renderer pipeline subprocess
        status, response = run_solver_pipeline()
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
            
        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing save request: {str(e)}")
