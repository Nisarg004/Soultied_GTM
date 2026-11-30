"""Tagged links for public replies: ?src=<channel>&d=<draft_id>."""
from __future__ import annotations

from gtm.config import settings
from gtm.links import tag


def reply_link(source: str, moment: str, draft_id: str) -> str:
    links = settings()["links"]
    return tag(links["watch"] if moment == "watch_together" else links["base"], source, draft_id)
