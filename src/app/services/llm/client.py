import time
import uuid
import hashlib
from typing import List, Optional, Tuple, Dict, Any
from openai import OpenAI
from app.core.logging import jlog

class LLMClient:
    def __init__(self, api_key: str):
        self.client = OpenAI(api_key=api_key)

    def chat(
        self,
        *,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float,
        run_id: str,
        mode: str,
        repair_of_request_id: Optional[str],
    ) -> Tuple[str, Optional[str], Dict[str, Any]]:
        t0 = time.perf_counter()
        resp = self.client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
        )
        latency_ms = int((time.perf_counter() - t0) * 1000)

        text = resp.choices[0].message.content or ""
        usage = resp.usage
        prompt_text = "".join(m.get("content", "") for m in messages if m.get("content"))
        prompt_sha256 = hashlib.sha256(prompt_text.encode("utf-8")).hexdigest()

        meta = {
            "provider": "openai",
            "run_id": run_id,
            "call_id": str(uuid.uuid4()),
            "mode": mode,
            "repair_of_request_id": repair_of_request_id,
            "model": model,
            "temperature": temperature,
            "latency_ms": latency_ms,
            "prompt_chars": len(prompt_text),
            "output_chars": len(text),
            "prompt_sha256": prompt_sha256,
            "input_tokens": getattr(usage, "prompt_tokens", None),
            "output_tokens": getattr(usage, "completion_tokens", None),
            "total_tokens": getattr(usage, "total_tokens", None),
            "finish_reason": resp.choices[0].finish_reason,
            "request_id": getattr(resp, "id", None),
        }

        jlog("llm_call", **meta)
        return text, meta["request_id"], meta
