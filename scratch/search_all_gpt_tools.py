import os
import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

brain_dir = r"C:\Users\Prabh\.gemini\antigravity-ide\brain"
print("Scanning directories in:", brain_dir)

terms = ["gpt tools", "gpt tool", "chatgpt prompt", "prompt for chatgpt", "prompt template"]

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
                            step_type = step.get("type")
                            source = step.get("source")
                            content = step.get("content") or ""
                            tool_calls = json.dumps(step.get("tool_calls")) if step.get("tool_calls") else ""
                            
                            if any(term in content.lower() or term in tool_calls.lower() for term in terms):
                                print(f"\n--- Conversation: {entry} | Step: {idx} ---")
                                print(content[:500])
                                if tool_calls:
                                    print("Tool calls:", tool_calls[:300])
                        except Exception as e:
                            pass
