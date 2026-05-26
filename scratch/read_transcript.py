import json
import os

log_path = r"C:\Users\Prabh\.gemini\antigravity-ide\brain\fd0f1cab-d8f5-4dd1-b293-0a98f81b9737\.system_generated\logs\transcript.jsonl"

if os.path.exists(log_path):
    print("Found transcript log!")
    with open(log_path, 'r', encoding='utf-8') as f:
        for idx, line in enumerate(f):
            try:
                step = json.loads(line)
                source = step.get("source")
                step_type = step.get("type")
                content = step.get("content")
                if source == "USER_EXPLICIT" or step_type == "USER_INPUT":
                    print(f"\n[USER STEP {idx}]: {content}")
            except Exception as e:
                print(f"Error parsing line {idx}: {e}")
else:
    print(f"Log path does not exist: {log_path}")
