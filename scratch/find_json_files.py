import os

software_path = r"F:\Desktop\Attendance SRM\software"
if os.path.exists(software_path):
    print("Found software path.")
    for root, dirs, files in os.walk(software_path):
        # Skip node_modules etc if any
        dirs[:] = [d for d in dirs if d not in ["node_modules", ".git"]]
        for file in files:
            if file.endswith('.json'):
                print(os.path.relpath(os.path.join(root, file), software_path))
else:
    print("software path not found")
