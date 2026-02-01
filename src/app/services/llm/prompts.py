QUOTE_SCHEMA_TEXT = (
    "{\n"
    '  "ticker": string | null,\n'
    '  "price": number | null,\n'
    '  "currency": string | null,\n'
    '  "as_of": string (YYYY-MM-DD) | null,\n'
    '  "notes": string | null,\n'
    '  "sources": string[],\n'
    '  "grounded": boolean,\n'
    '  "abstain_reason": "NO_SOURCE_PROVIDED" | "NON_JSON_OUTPUT" | "SCHEMA_VIOLATION" | '
    '"INSUFFICIENT_CONTEXT" | "UNSUPPORTED_REQUEST" | null,\n'
    '  "missing_fields": string[]\n'
    "}\n"
)

BASE_RULES = (
    "Return JSON only (no markdown) that matches this schema:\n"
    f"{QUOTE_SCHEMA_TEXT}"
    "Rules:\n"
    "- If grounded=true: ticker, currency, as_of, price must be set; sources must be non-empty; "
    "abstain_reason must be null; missing_fields must be empty.\n"
    "- If grounded=false: price must be null; sources must be empty; abstain_reason must be set; "
    "missing_fields must be non-empty for most abstentions.\n"
    "- Never invent prices or sources. If uncertain, abstain.\n"
    "- Sources must be real URLs or IDs like doc_123, file_abc, chunk_456, or doc_123#chunk_7.\n"
)

def build_quote_prompt(user_request: str) -> str:
    return BASE_RULES + "\nUser request:\n" + user_request
