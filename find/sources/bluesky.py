"""Bluesky search through its official API. Read-only: this module never writes to Bluesky."""
from __future__ import annotations

import logging
import os
import re

import httpx

from find.sources.post import Post
from gtm.config import CONFIG, load_yaml, settings

PUBLIC = "https://public.api.bsky.app"
LOGGED_IN = "https://bsky.social"
POST_URI = re.compile(r"^at://(did:[a-z0-9]+:[A-Za-z0-9._:-]+)/app\.bsky\.feed\.post/([A-Za-z0-9]+)$")
log = logging.getLogger(__name__)


def search(queries: list[str], client: httpx.Client, handle: str = "", app_password: str = "") -> list[Post]:
    """Search each query. On any error, keep what we already have rather than crash."""
    found: dict[str, Post] = {}
    try:
        base, headers = PUBLIC, {}
        if handle and app_password:
            login = client.post(f"{LOGGED_IN}/xrpc/com.atproto.server.createSession",
                                json={"identifier": handle, "password": app_password})
            login.raise_for_status()
            base, headers = LOGGED_IN, {"Authorization": f"Bearer {login.json()['accessJwt']}"}
        for query in queries:
            params: dict[str, str | int] = {
                "q": query, "limit": settings()["find"]["default_queries_limit"], "sort": "latest"}
            reply = client.get(f"{base}/xrpc/app.bsky.feed.searchPosts", params=params, headers=headers)
            reply.raise_for_status()
            for item in reply.json().get("posts", []):
                match = POST_URI.match(item.get("uri", ""))
                text = item.get("record", {}).get("text", "")
                if match and text:
                    url = f"https://bsky.app/profile/{match[1]}/post/{match[2]}"
                    found[url] = Post(source="bluesky", url=url, text=text, promo_allowed=True)
    except (httpx.HTTPError, ValueError, KeyError) as exc:
        log.warning("Bluesky search stopped: %s", type(exc).__name__)
    return list(found.values())


def search_live() -> list[Post]:
    queries = load_yaml(CONFIG / "find_queries.yaml")["bluesky_queries"]
    with httpx.Client(timeout=settings()["llm"]["timeout_seconds"]) as client:
        return search(queries, client, os.environ.get("BLUESKY_HANDLE", ""), os.environ.get("BLUESKY_APP_PASSWORD", ""))
