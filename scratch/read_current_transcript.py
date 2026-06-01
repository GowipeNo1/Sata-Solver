import os
import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

transcript_path = r"C:\Users\Prabh\.gemini\antigravity-ide\brain\73d4a3ae-6f30-46b0-a25a-7e097869e2ae\.system_generated\logs\transcript.jsonl"

if not os.path.exists(transcript_path):
    print("Transcript not found at:", transcript_path)
    sys.exit(1)

with open(transcript_path, 'r', encoding='utf-8', errors='replace') as f:
    for idx, line in enumerate(f):
        try:
            step = json.loads(line)
            content = step.get("content") or ""
            tool_calls = json.dumps(step.get("tool_calls")) if step.get("tool_calls") else ""
            
            # Look for indicators of OCR extraction, PDF content, or AIML/CSBS section timetable mappings
            if "aiml" in content.lower() or "csbs" in content.lower() or "deep learning" in content.lower() or "pdf" in content.lower():
                # Print only relevant parts to avoid flooding
                print(f"\n--- STEP {idx} ---")
                print(f"Source: {step.get('source')} | Type: {step.get('type')}")
                if len(content) > 1000:
                    print(content[:500] + "\n... TRUNCATED ...\n" + content[-500:])
                else:
                    print(content)
        except Exception as e:
            pass
