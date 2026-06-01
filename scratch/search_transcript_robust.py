import os
import json
import sys

# Set standard output encoding to utf-8
sys.stdout.reconfigure(encoding='utf-8')

transcript_path = r"C:\Users\Prabh\.gemini\antigravity-ide\brain\fd0f1cab-d8f5-4dd1-b293-0a98f81b9737\.system_generated\logs\transcript.jsonl"

if os.path.exists(transcript_path):
    print("Found transcript.")
    steps = []
    with open(transcript_path, 'r', encoding='utf-8', errors='replace') as f:
        for idx, line in enumerate(f):
            try:
                step = json.loads(line)
                steps.append((idx, step))
            except Exception as e:
                pass
                
    # Search for "gpt" in content or tool_calls
    for i, (idx, step) in enumerate(steps):
        content = step.get("content") or ""
        tool_calls = json.dumps(step.get("tool_calls")) if step.get("tool_calls") else ""
        
        if "gpt" in content.lower() or "gpt" in tool_calls.lower():
            # Print steps from i-2 to i+2
            start = max(0, i - 1)
            end = min(len(steps), i + 2)
            print(f"\n=================== MATCH AT STEP {idx} ===================")
            for j in range(start, end):
                step_idx, s = steps[j]
                source = s.get("source")
                stype = s.get("type")
                scontent = s.get("content") or ""
                print(f"[{step_idx}] {source} | {stype}")
                print(scontent[:1000])
                print("-" * 40)
else:
    print("Transcript not found at", transcript_path)
