import os
import sys
import subprocess
from backend.config import config

def run_solver_pipeline(skip_pdf: bool = False) -> tuple[bool, dict]:
    """
    Spawns the scheduler solver and rendering pipeline in a safe, isolated subprocess.
    This prevents memory leaks and guards FastAPI process from CP-SAT failures or system exits.
    """
    script_path = os.path.join(config.BASE_DIR, "render_project_timetables.py")
    try:
        env = {**os.environ}
        if skip_pdf:
            env["SKIP_PDF"] = "true"
            
        result = subprocess.run(
            [sys.executable, script_path],
            capture_output=True,
            text=True,
            cwd=str(config.BASE_DIR),
            env=env
        )
        if result.returncode == 0:
            print(f"[Pipeline Utils] Solver pipeline executed successfully (skip_pdf={skip_pdf}).")
            return True, {"output": result.stdout}
        else:
            stderr = result.stderr or result.stdout or ""
            print(f"[Pipeline Utils ERROR] Solver pipeline failed (code {result.returncode}, skip_pdf={skip_pdf}).\nOutput: {stderr}")
            return False, {"message": "Pipeline execution failed.", "details": stderr}
    except Exception as e:
        print(f"[Pipeline Utils ERROR] Subprocess invocation failed: {str(e)}")
        return False, {"message": "Subprocess execution error.", "details": str(e)}
