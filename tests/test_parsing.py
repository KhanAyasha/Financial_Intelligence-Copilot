from app.services.llm.parsing import validate_quote

def test_validate_quote_abstain():
    txt = '''
    {
      "ticker": "AAPL",
      "price": null,
      "currency": null,
      "as_of": "2022-10-15",
      "notes": null,
      "sources": [],
      "grounded": false,
      "abstain_reason": "INSUFFICIENT_CONTEXT",
      "missing_fields": ["price","currency"]
    }
    '''
    q, err = validate_quote(txt)
    assert q is not None
    assert err is None
    assert q.grounded is False
