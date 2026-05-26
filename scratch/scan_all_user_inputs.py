import os
import json

brain_dir = r"C:\Users\Prabh\.gemini\antigravity-ide\brain"

if os.path.exists(brain_dir):
    for entry in os.listdir(brain_dir):
        entry_path = os.path.join(brain_dir, entry)
        if os.path.isdir(entry_path):
            transcript_path = os.path.join(entry_path, ".system_generated", "logs", "transcript.jsonl")
            if os.path.exists(transcript_path):
                print(f"\n==========================================")
                print(f"CONVERSATION ID: {entry}")
                print(f"==========================================")
                with open(transcript_path, 'r', encoding='utf-8') as f:
                    for idx, line in enumerate(f):
                        try:
                            step = json.loads(line)
                            step_type = step.get("type")
                            source = step.get("source")
                            if step_type == "USER_INPUT" or source == "USER_EXPLICIT":
                                content = step.get("content")
                                print(f"  Step {idx}: {content}")
                        except:
                            pass
