"""Links that carry a draft ID, so a visit can be traced to a draft without identifying a person."""
from __future__ import annotations

from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from gtm.config import settings


def tag(url: str, src: str, draft_id: str) -> str:
    parts = urlsplit(url)
    query = [(k, v) for k, v in parse_qsl(parts.query) if k not in {"src", "d"}]
    return urlunsplit(parts._replace(query=urlencode([*query, ("src", src), ("d", draft_id)])))


def safe_soultied_url(value: Any) -> str | None:
    """Accept only plain https links on Soultied's own domain."""
    if not isinstance(value, str) or any(c.isspace() or c in "{}\\" for c in value):
        return None
    try:
        parts = urlsplit(value)
        ok = parts.scheme == "https" and parts.netloc == settings()["links"]["host"]
    except ValueError:
        return None
    return value if ok else None
