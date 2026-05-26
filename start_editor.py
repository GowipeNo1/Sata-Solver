import os
import sys
import json
import subprocess
import webbrowser
import socket
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

PORT = 8000

class TimetableEditorHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        clean_path = self.path.split('?')[0]
        if clean_path == "/api/profile":
            try:
                profile_path = os.path.join(os.path.dirname(__file__), "timetables", "academic_profile.json")
                if not os.path.exists(profile_path):
                    self.send_response(404)
                    self.end_headers()
                    return
                with open(profile_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(data).encode('utf-8'))
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"status": "error", "message": str(e)}).encode('utf-8'))
        else:
            super().do_GET()

    def do_POST(self):
        clean_path = self.path.split('?')[0]
        if clean_path == "/api/save":
            try:
                # Read content length and data
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                assignments = json.loads(post_data.decode('utf-8'))
                
                # Path to save assignments
                saved_path = os.path.join(os.path.dirname(__file__), "timetables", "saved_assignments.json")
                os.makedirs(os.path.dirname(saved_path), exist_ok=True)
                
                # Write to disk
                with open(saved_path, "w", encoding="utf-8") as f:
                    json.dump(assignments, f, indent=2)
                
                print("[SERVER] Saved assignments to disk. Running pipeline to regenerate files...")
                
                # Run render_project_timetables.py via subprocess to rebuild HTML and PDF timetables
                script_path = os.path.join(os.path.dirname(__file__), "render_project_timetables.py")
                result = subprocess.run(
                    [sys.executable, script_path],
                    capture_output=True,
                    text=True,
                    cwd=os.path.dirname(__file__)
                )
                
                if result.returncode == 0:
                    print("[SERVER] Pipeline executed successfully.")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(json.dumps({"status": "success"}).encode('utf-8'))
                else:
                    stderr = result.stderr or result.stdout or ""
                    print(f"[SERVER ERROR] Pipeline failed with code {result.returncode}.\nOutput: {stderr}")
 
                    # Parse PipelineCommitError to extract conflicting instance IDs
                    conflict_instances = []
                    import re
                    # Pattern: between event 'INST_A' and event 'INST_B'
                    match = re.search(
                        r"between event '([^']+)' and event '([^']+)'",
                        stderr
                    )
                    if match:
                        conflict_instances = [match.group(1), match.group(2)]
 
                    # Also extract slot number if present
                    conflict_slot = None
                    slot_match = re.search(r"double booked at slot (\d+)", stderr)
                    if slot_match:
                        conflict_slot = int(slot_match.group(1))
 
                    self.send_response(500)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(json.dumps({
                        "status": "error",
                        "message": "Pipeline generation failed.",
                        "details": stderr,
                        "conflict_instances": conflict_instances,
                        "conflict_slot": conflict_slot
                    }).encode('utf-8'))
            except Exception as e:
                print(f"[SERVER ERROR] Error processing save request: {e}")
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"status": "error", "message": str(e)}).encode('utf-8'))
        elif clean_path == "/api/profile":
            try:
                # Read content length and data
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                profile = json.loads(post_data.decode('utf-8'))
                
                # Path to save profile
                profile_path = os.path.join(os.path.dirname(__file__), "timetables", "academic_profile.json")
                os.makedirs(os.path.dirname(profile_path), exist_ok=True)
                
                # Write to disk
                with open(profile_path, "w", encoding="utf-8") as f:
                    json.dump(profile, f, indent=2)
                
                # Delete saved_assignments.json to force a fresh re-solve
                saved_path = os.path.join(os.path.dirname(__file__), "timetables", "saved_assignments.json")
                if os.path.exists(saved_path):
                    try:
                        os.remove(saved_path)
                        print("[SERVER] Deleted saved_assignments.json to force a fresh re-solve.")
                    except Exception as e:
                        print(f"[SERVER WARN] Could not delete saved_assignments.json: {e}")
                
                print("[SERVER] Saved profile to disk. Running pipeline to regenerate files...")
                
                # Run render_project_timetables.py via subprocess to rebuild HTML and PDF timetables
                script_path = os.path.join(os.path.dirname(__file__), "render_project_timetables.py")
                result = subprocess.run(
                    [sys.executable, script_path],
                    capture_output=True,
                    text=True,
                    cwd=os.path.dirname(__file__)
                )
                
                if result.returncode == 0:
                    print("[SERVER] Pipeline executed successfully.")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(json.dumps({"status": "success"}).encode('utf-8'))
                else:
                    stderr = result.stderr or result.stdout or ""
                    print(f"[SERVER ERROR] Pipeline failed with code {result.returncode}.\nOutput: {stderr}")
                    self.send_response(500)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(json.dumps({
                        "status": "error",
                        "message": "Solver pipeline failed.",
                        "details": stderr
                    }).encode('utf-8'))
            except Exception as e:
                print(f"[SERVER ERROR] Error processing profile save request: {e}")
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"status": "error", "message": str(e)}).encode('utf-8'))
        else:
            self.send_response(404)
            self.end_headers()

def is_port_in_use(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('localhost', port)) == 0

def run_server():
    global PORT
    # Find next available port if PORT is in use
    while is_port_in_use(PORT):
        print(f"[SERVER] Port {PORT} in use, trying next port...")
        PORT += 1
        
    server_address = ('', PORT)
    httpd = ThreadingHTTPServer(server_address, TimetableEditorHandler)
    
    # Save the selected port to a file so visual test scripts can access it automatically
    port_file_path = os.path.join(os.path.dirname(__file__), "timetables", "server_port.txt")
    try:
        with open(port_file_path, "w") as pf:
            pf.write(str(PORT))
    except Exception as e:
        print(f"[SERVER WARN] Could not write port file: {e}")
    
    editor_url = f"http://localhost:{PORT}/timetables/editor.html"
    print(f"\n=======================================================")
    print(f"  TIMETABLE INTERACTIVE EDITOR SERVER RUNNING")
    print(f"  URL: {editor_url}")
    print(f"=======================================================\n")
    
    # Auto-open browser
    webbrowser.open(editor_url)
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[SERVER] Shutting down.")
        httpd.server_close()

if __name__ == "__main__":
    run_server()
