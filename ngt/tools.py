"""Provider-neutral boundary for an injected host. No transport or credentials."""

import json
from decimal import Decimal
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator


def invoke(host, tool, payload, approve):
    """host is trusted; discover returns a self-contained schema, quote reserves no funds."""
    schema = host.discover(tool)
    if not schema:
        raise LookupError("disconnected or unsupported")
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, allow_nan=False)
    if len(raw) > 10000 or not isinstance(payload, dict):
        raise ValueError("payload")

    def check(node):
        if isinstance(node, list):
            for item in node:
                check(item)
        if isinstance(node, dict):
            if any(k in node for k in ("$ref", "$dynamicRef")):
                raise ValueError("inline schemas only")
            for item in node.values():
                check(item)

    check(schema)
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(json.loads(raw))
    if approve("quote", tool, raw, None) is not True:
        raise PermissionError("no data consent")
    ticket, usd = host.quote(tool, json.loads(raw))
    cost = Decimal(str(usd))
    if not ticket or not cost.is_finite() or cost < 0:
        raise ValueError("quote unavailable")
    if approve("run", tool, raw, cost) is not True:
        raise PermissionError("no spend approval")
    result = host.execute(ticket, cost)
    if not result:
        raise RuntimeError("no result")
    return result


def evidence(url, excerpt, observed_text):
    """Check literal presence in independently supplied page text, not truth."""
    target = urlsplit(url)
    if (
        target.scheme != "https"
        or not target.hostname
        or target.username
        or any(c.isspace() for c in url)
    ):
        raise ValueError("HTTPS source required")
    if not excerpt.strip() or excerpt not in observed_text:
        raise ValueError("citation not found")
    return {
        "source": "external",
        "url": url,
        "excerpt": excerpt,
        "status": "text match only",
    }
