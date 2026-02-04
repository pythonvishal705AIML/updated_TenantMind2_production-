import json
from datetime import datetime

LOG_FILE = "intent_logs.jsonl"

def save_intent_log(query: str, intent: str, tool: str):
    log_entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "query": query,
        "intent": intent,
        "tool": tool
    }

    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(log_entry) + "\n")

    return log_entry
