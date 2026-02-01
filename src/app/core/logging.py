import json
import time
import sys
from typing import Any, Dict

def jlog(event: str, **fields: Any) -> None:
    payload: Dict[str, Any] = {
        "event": event,
        "ts_ms": int(time.time() * 1000),
        **fields,
    }
    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    sys.stdout.flush()
