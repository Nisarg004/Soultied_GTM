from __future__ import annotations

from pydantic import BaseModel


class Post(BaseModel):
    """A public post. It has no author field on purpose."""

    source: str
    url: str
    text: str
    promo_allowed: bool = False   # has the founder checked that this space allows self-promotion?
