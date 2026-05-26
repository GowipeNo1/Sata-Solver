import os
import json

brain_dir = r"C:\Users\Prabh\.gemini\antigravity-ide\brain"
print("Scanning directories in:", brain_dir)

if os.path.exists(brain_dir):
    for entry in os.listdir(brain_dir):
        entry_path = os.path.join(brain_dir, entry)
        if os.path.isdir(entry_path):
            transcript_path = os.path.join(entry_path, ".system_generated", "logs", "transcript.jsonl")
            if os.path.exists(transcript_path):
                print(f"\n--- Checking transcript in {entry} ---")
                with open(transcript_path, 'r', encoding='utf-8') as f:
                    for idx, line in enumerate(f):
                        try:
                            step = json.loads(line)
                            content = step.get("content")
                            if content and any(term in content.lower() for term in ["cohorant", "cohort"]):
                                source = step.get("source")
                                print(f"Line {idx} ({source}): {content[:300]}")
                        except:
                            pass
