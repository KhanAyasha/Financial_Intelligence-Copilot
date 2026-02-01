import re
from enum import Enum
from datetime import date
from typing import List, Optional, Any
from pydantic import BaseModel

TICKER_RE = re.compile(r"^[A-Z]{1,5}$")

class AbstainReason(str, Enum):
    NO_SOURCE_PROVIDED = "NO_SOURCE_PROVIDED"
    NON_JSON_OUTPUT = "NON_JSON_OUTPUT"
    SCHEMA_VIOLATION = "SCHEMA_VIOLATION"
    INSUFFICIENT_CONTEXT = "INSUFFICIENT_CONTEXT"
    UNSUPPORTED_REQUEST = "UNSUPPORTED_REQUEST"

ALLOWED_CURRENCIES = {
    "USD","EUR","GBP","JPY","CHF","CAD","AUD","NZD","SEK","NOK","DKK"
}

class Quote(BaseModel):
    ticker: Optional[str] = None
    price: Optional[float] = None
    currency: Optional[str] = None
    as_of: Optional[str] = None
    notes: Optional[str] = None
    sources: List[str] = []
    grounded: bool

    abstain_reason: Optional[AbstainReason] = None
    missing_fields: List[str] = []

    @classmethod
    def _normalize(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        for k in ("ticker", "currency", "as_of", "notes"):
            if k in data and isinstance(data[k], str) and data[k].strip() == "":
                data[k] = None
        if data.get("sources") is None:
            data["sources"] = []
        if data.get("missing_fields") is None:
            data["missing_fields"] = []
        return data

    def _parse_iso_date(self, s: str) -> date:
        try:
            return date.fromisoformat(s)
        except ValueError as exc:
            raise ValueError("as_of must be ISO date (YYYY-MM-DD)") from exc

    def model_post_init(self, __context: Any) -> None:
        obj = self._normalize(self.model_dump())
        for k, v in obj.items():
            setattr(self, k, v)

        if self.ticker is not None and not TICKER_RE.match(self.ticker):
            raise ValueError("ticker must match ^[A-Z]{1,5}$ when provided")

        if self.currency is not None and self.currency not in ALLOWED_CURRENCIES:
            raise ValueError("currency must be supported ISO code (e.g., USD, EUR)")

        if self.as_of is not None:
            d = self._parse_iso_date(self.as_of)
            if d > date.today():
                raise ValueError("as_of must not be in the future")

        if self.grounded:
            if not self.ticker:
                raise ValueError("ticker is required when grounded is true")
            if not self.currency:
                raise ValueError("currency is required when grounded is true")
            if not self.as_of:
                raise ValueError("as_of is required when grounded is true")
            if self.price is None:
                raise ValueError("price is required when grounded is true")
            if self.price <= 0 or self.price >= 1_000_000:
                raise ValueError("price must be > 0 and < 1,000,000")
            if not self.sources:
                raise ValueError("sources must be non-empty when grounded is true")
            if self.abstain_reason is not None:
                raise ValueError("abstain_reason must be null when grounded is true")
            if self.missing_fields:
                raise ValueError("missing_fields must be empty when grounded is true")
        else:
            if self.price is not None:
                raise ValueError("price must be null when grounded is false")
            if self.sources:
                raise ValueError("sources must be empty when grounded is false")
            if self.abstain_reason is None:
                raise ValueError("abstain_reason is required when grounded is false")
            if self.abstain_reason in {
                AbstainReason.NO_SOURCE_PROVIDED,
                AbstainReason.NON_JSON_OUTPUT,
                AbstainReason.SCHEMA_VIOLATION,
                AbstainReason.INSUFFICIENT_CONTEXT,
            } and not self.missing_fields:
                raise ValueError("missing_fields must be non-empty for this abstain_reason")

class QuoteRequest(BaseModel):
    user_request: str

class QuoteResponse(BaseModel):
    quote: Quote
