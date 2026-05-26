import json

log_path = r"C:\Users\Prabh\.gemini\antigravity-ide\brain\fd0f1cab-d8f5-4dd1-b293-0a98f81b9737\.system_generated\logs\transcript.jsonl"

print("Searching transcript for user messages...")
with open(log_path, "r", encoding="utf-8") as f:
    for i, line in enumerate(f):
        try:
            data = json.loads(line)
            # Find USER_INPUT steps or steps where source is USER_EXPLICIT
            if data.get("source") == "USER_EXPLICIT" or data.get("type") == "USER_INPUT":
                content = data.get("content", "")
                if any(x in content.lower() for x in ["cohor", "cohant", "class", "seperate"]):
                    print(f"Step {data.get('step_index')}:")
                    print(content)
                    print("-" * 50)
        except Exception as e:
            pass
