import os
from pathlib import Path

# Base directory of the project
BASE_DIR = Path(__file__).resolve().parents[2]

# Configurable directories and paths (stored as strings for backward compatibility)
DATA_DIR = os.environ.get("DATA_DIR", str(BASE_DIR / "timetables"))
EXCEL_PATH = os.environ.get("EXCEL_PATH", str(BASE_DIR / "Faculty Subject (1) (1).xlsx"))

# Network configuration
PORT = int(os.environ.get("PORT", "8000"))
HOST = os.environ.get("HOST", "0.0.0.0")

# Optimization solver configuration
# Cap workers to 2 to prevent OOM errors on Render's 512MB free tier
SOLVER_TIMEOUT = float(os.environ.get("SOLVER_TIMEOUT", "60.0"))
SOLVER_WORKERS = int(os.environ.get("SOLVER_WORKERS", "2"))

# Storage Configuration
STORAGE_PROVIDER = os.environ.get("STORAGE_PROVIDER", "json")
DATABASE_URL = os.environ.get("DATABASE_URL", "")

def get_saved_assignments_path() -> str:
    return os.path.join(DATA_DIR, "saved_assignments.json")

def get_academic_profile_path() -> str:
    return os.path.join(DATA_DIR, "academic_profile.json")

def get_timetable_data_path() -> str:
    return os.path.join(DATA_DIR, "timetable_data.json")
