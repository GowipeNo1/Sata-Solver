# Backward compatibility shim.
# Re-exports all configuration parameters from backend.config.config.
from backend.config.config import (
    BASE_DIR,
    DATA_DIR,
    EXCEL_PATH,
    PORT,
    HOST,
    SOLVER_TIMEOUT,
    SOLVER_WORKERS,
    STORAGE_PROVIDER,
    DATABASE_URL,
    get_saved_assignments_path,
    get_academic_profile_path,
    get_timetable_data_path,
)
