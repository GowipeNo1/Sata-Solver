import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

software_path = r"F:\Desktop\Attendance SRM\software"
print("Scanning:", software_path)

terms = ["timetable.json", "schedule.json", "timetable_schedule", "timetable_data"]

if os.path.exists(software_path):
    for root, dirs, files in os.walk(software_path):
        dirs[:] = [d for d in dirs if d not in ["node_modules", ".git", "venv", "venv_gpu"]]
        for file in files:
            if file.endswith(('.py', '.js', '.ts', '.json')):
                file_path = os.path.join(root, file)
                try:
                    with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                        content = f.read()
                        matches = [t for t in terms if t in content.lower()]
                        if matches:
                            print(f"Found matches {matches} in: {file_path}")
                except Exception as e:
                    pass
else:
    print("software path not found")
