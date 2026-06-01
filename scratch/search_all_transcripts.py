import os
import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

brain_dir = r"C:\Users\Prabh\.gemini\antigravity-ide\brain"
print("Scanning brain directory:", brain_dir)

if os.path.exists(brain_dir):
    for entry in os.listdir(brain_dir):
        entry_path = os.path.join(brain_dir, entry)
        if os.path.isdir(entry_path):
            transcript_path = os.path.join(entry_path, ".system_generated", "logs", "transcript.jsonl")
            if os.path.exists(transcript_path):
                with open(transcript_path, 'r', encoding='utf-8', errors='replace') as f:
                    for idx, line in enumerate(f):
                        try:
                            step = json.loads(line)
                            content = step.get("content") or ""
                            tool_calls = json.dumps(step.get("tool_calls")) if step.get("tool_calls") else ""
                            
                            # Search for references to the final year pdf or its subjects
                            if "timetable_v1_final year_ft" in content.lower() or "deep learning techniques" in content.lower() or "behavioral psychology" in content.lower() or "21gnh401t" in content.lower():
                                print(f"\n=================== FOUND IN CONVERSATION: {entry} | STEP {idx} ===================")
                                print(content[:1500])
                                if len(content) > 1500:
                                    print("... TRUNCATED ...")
                        except Exception as e:
                            pass
else:
    print("Brain directory does not exist.")
