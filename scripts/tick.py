"""Ask the running API to do one scan. Run it every hour, for example from cron."""
from __future__ import annotations

import os

import httpx

from gtm.config import load_env


def main() -> None:
    load_env()
    token = os.environ.get("INGEST_TOKEN", "")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    reply = httpx.post(os.environ.get("GTM_API", "http://127.0.0.1:8000") + "/tick", headers=headers, timeout=600)
    reply.raise_for_status()
    print(reply.json())


if __name__ == "__main__":
    main()
