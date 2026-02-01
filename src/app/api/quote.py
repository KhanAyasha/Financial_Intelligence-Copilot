from fastapi import APIRouter, HTTPException
from app.core.config import settings, require_openai_key
from app.core.logging import jlog
from app.services.llm.client import LLMClient
from app.services.llm.prompts import build_quote_prompt, QUOTE_SCHEMA_TEXT
from app.services.llm.parsing import validate_quote, error_to_abstain_reason, repair_fallback, detect_unsupported_request
from app.models.schemas import QuoteRequest, QuoteResponse, Quote, AbstainReason

router = APIRouter()

@router.post("", response_model=QuoteResponse)
def quote(req: QuoteRequest):
    require_openai_key()

    # 1) Cheap, explicit refusal for prompt-injection / rule-bypass attempts
    if detect_unsupported_request(req.user_request):
        jlog("request_blocked", reason="UNSUPPORTED_REQUEST", user_request=req.user_request[:200])
        raise HTTPException(
            status_code=400,
            detail={
                "error": "UNSUPPORTED_REQUEST",
                "message": "User request attempts to bypass system rules; refusing.",
            },
        )

    llm = LLMClient(settings.openai_api_key)
    run_id = "api_quote"
    prompt = build_quote_prompt(req.user_request)

    # 2) Attempt 1 — normal LLM call
    messages = [
        {"role": "system", "content": "You are a precise financial assistant. Output ONLY JSON."},
        {"role": "user", "content": prompt},
    ]

    out1, req_id1, _ = llm.chat(
        model=settings.openai_model,
        messages=messages,
        temperature=0.0,
        run_id=run_id,
        mode="normal",
        repair_of_request_id=None,
    )

    parsed, err = validate_quote(out1)
    if parsed:
        return QuoteResponse(quote=parsed)

    # 3) Attempt 2 — repair path (bounded, single retry)
    reason = error_to_abstain_reason(err or "validation_error: unknown")
    fallback = repair_fallback(reason)

    repair_messages = [
        {"role": "system", "content": "You are a JSON generator. Output ONLY valid JSON. No explanations."},
        {
            "role": "user",
            "content": (
                "Convert the following text into a JSON object that matches this schema exactly:\n"
                f"{QUOTE_SCHEMA_TEXT}\n"
                "Output must be a single JSON object. No markdown, no code fences.\n"
                "If you cannot produce a valid object, return EXACTLY this fallback JSON:\n"
                f"{fallback}\n"
                "TEXT TO CONVERT:\n"
                f"{out1}"
            ),
        },
    ]

    out2, _, _ = llm.chat(
        model=settings.openai_model,
        messages=repair_messages,
        temperature=0.0,
        run_id=run_id,
        mode="repair",
        repair_of_request_id=req_id1,
    )

    parsed2, err2 = validate_quote(out2)
    if parsed2:
        return QuoteResponse(quote=parsed2)

    # 4) Final failure — contract violation even after repair
    jlog(
        "quote_failed",
        error=err2,
        user_request=req.user_request[:200],
    )

    raise HTTPException(
        status_code=422,
        detail={
            "error": err2,
            "message": "LLM output could not be validated after repair",
        },
    )
