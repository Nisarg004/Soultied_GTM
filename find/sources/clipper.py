"""Clipper: the founder pastes a post they read themselves. Nothing is fetched (required for Reddit)."""
from __future__ import annotations

from urllib.parse import urlsplit, urlunsplit

from find.sources.post import Post

SITES = {"reddit.com": "reddit", "quora.com": "quora", "discord.com": "discord", "instagram.com": "instagram"}


def clip(url: str, text: str, promo_allowed: bool) -> Post:
    parts = urlsplit(url.strip())
    host = (parts.hostname or "").removeprefix("www.")
    if parts.scheme != "https" or "." not in host:
        raise ValueError("Paste the post's full link, starting with https://")
    if not text.strip():
        raise ValueError("Paste the post's text too")
    source = next((name for site, name in SITES.items() if host == site or host.endswith("." + site)), "clipped")
    clean = urlunsplit((parts.scheme, host, parts.path, "", ""))   # drops tracking codes and any login details
    return Post(source=source, url=clean, text=text.strip(), promo_allowed=promo_allowed)
