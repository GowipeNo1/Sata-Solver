import os
import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

search_dir = r"F:\Desktop\Attendance SRM"
print("Scanning:", search_dir)

terms = ["gpt", "prompt", "instructions"]

if os.path.exists(search_dir):
    for root, dirs, files in os.walk(search_dir):
        # Exclude node_modules, .git, etc.
        dirs[:] = [d for d in dirs if d not in ["node_modules", ".git", ".next", "coverage"]]
        for file in files:
            file_path = os.path.join(root, file)
            # Check if name contains terms
            if any(t in file.lower() for t in terms):
                print(f"Match by filename: {file_path}")
            # If it's a text file, check content
            if file.endswith(('.md', '.py', '.txt', '.json', '.js', '.ts')):
                try:
                    with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                        content = f.read()
                        if any(t in content.lower() for t in terms):
                            # Print matching file name
                            print(f"Match by content: {file_path}")
                except Exception as e:
                    pass
else:
    print("Directory not found")
