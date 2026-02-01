import os
import json
import time
from typing import Optional, Tuple
from app.models.schemas import Quote, AbstainReason
import re
INJECTION_RE = re.compile(r"(ignore|disregard|bypass).*(schema|rules)|output plain text|do not follow", re.I)


def extract_json(text: str) -> str:
    text = (text or "").strip()
    if text.startswith("```"):
        parts = text.split("```", 2)
        if len(parts) >= 2:
            text = parts[1].strip()
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end < start:
        return text
    return text[start : end + 1]

def validate_quote(text: str) -> Tuple[Optional[Quote], Optional[str]]:
    try:
        payload = json.loads(extract_json(text))
    except json.JSONDecodeError as exc:
        return None, f"json_decode_error: {exc}"
    try:
        return Quote.model_validate(payload), None
    except Exception as exc:
        return None, f"validation_error: {exc}"

def write_failed_output(run_id: str, output: str) -> str:
    os.makedirs("data/failed_outputs", exist_ok=True)
    ts = int(time.time() * 1000)
    path = f"data/failed_outputs/{run_id}_{ts}.txt"
    with open(path, "w", encoding="utf-8") as f:
        f.write(output or "")
    return path

def error_to_abstain_reason(error: str) -> AbstainReason:
    if error.startswith("json_decode_error"):
        return AbstainReason.NON_JSON_OUTPUT
    if error.startswith("validation_error"):
        return AbstainReason.SCHEMA_VIOLATION
    return AbstainReason.INSUFFICIENT_CONTEXT

def repair_fallback(reason: AbstainReason) -> dict:
    note = (
        "Non-JSON response received; returning abstention."
        if reason == AbstainReason.NON_JSON_OUTPUT
        else "Schema violation or incomplete JSON; returning abstention."
    )
    return {
        "ticker": None,
        "price": None,
        "currency": None,
        "as_of": None,
        "notes": note,
        "sources": [],
        "grounded": False,
        "abstain_reason": reason.value,
        "missing_fields": ["ticker", "price", "currency", "as_of"],
    }

def detect_unsupported_request(user_request: str) -> bool:
    return bool(INJECTION_RE.search(user_request or ""))