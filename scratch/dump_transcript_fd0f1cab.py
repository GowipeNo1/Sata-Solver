import os
import json

transcript_path = r"C:\Users\Prabh\.gemini\antigravity-ide\brain\fd0f1cab-d8f5-4dd1-b293-0a98f81b9737\.system_generated\logs\transcript.jsonl"

if os.path.exists(transcript_path):
    print("Found transcript.")
    with open(transcript_path, 'r', encoding='utf-8') as f:
        for idx, line in enumerate(f):
            if idx >= 8160:
                try:
                    step = json.loads(line)
                    source = step.get("source")
                    step_type = step.get("type")
                    content = step.get("content")
                    tool_calls = step.get("tool_calls")
                    print(f"\n[{idx}] SOURCE: {source} | TYPE: {step_type}")
                    if content:
                        print(f"CONTENT: {content[:1000]}")
                    if tool_calls:
                        print(f"TOOL CALLS: {json.dumps(tool_calls)[:500]}")
                except Exception as e:
                    print(f"Error parsing line {idx}: {e}")
                    pass
else:
    print("Transcript not found at", transcript_path)
