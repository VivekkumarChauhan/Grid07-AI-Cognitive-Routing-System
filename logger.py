import json
import os
from datetime import datetime
from config import LOG_FILE


def log_event(event_type: str, data: dict):
    entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "event": event_type,
        "data": data,
    }
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
