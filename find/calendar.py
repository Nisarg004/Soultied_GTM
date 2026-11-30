"""Content calendar: three posts a week for three weeks, tied to the moments couples go long-distance."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from pydantic import BaseModel

from find.write import templates
from gtm.config import CONFIG, load_yaml, settings

POST_WEEKDAYS = (1, 3, 5)   # Tuesday, Thursday and Saturday


class Slot(BaseModel):
    day: date
    content_id: str
    format: str
    moment_id: str | None
    moment_line: str


class PostCopy(BaseModel):
    title: str
    script: list[str]
    caption: str


class PostDraft(BaseModel):
    draft_id: str
    day: date
    format: str
    copy_: PostCopy
    label: str
    ai_label: bool
    made_by: str

    def full_text(self) -> str:
        return "\n".join([self.copy_.title, *self.copy_.script, self.copy_.caption, self.label])


def content_items() -> dict[str, dict[str, Any]]:
    return {item["id"]: item for item in templates()["posts"]["items"]}


def _moment_for(day: date) -> dict[str, Any] | None:
    """The nearest moment we should already be talking about on this day."""
    cfg = load_yaml(CONFIG / "moments.yaml")
    lead = timedelta(days=cfg["post_lead_days"])
    live = [m for m in cfg["moments"] if m["start"] - lead <= day <= m["end"]]
    return min(live, key=lambda m: abs((m["start"] - day).days), default=None)


def plan_calendar(today: date) -> list[Slot]:
    """Start next Monday, so the founder has time to review."""
    cfg = settings()["find"]
    monday = today + timedelta(days=7 - today.weekday())
    items = list(content_items().values())
    slots = []
    for i in range(cfg["calendar_weeks"] * cfg["posts_per_week"]):
        week, position = divmod(i, cfg["posts_per_week"])
        day = monday + timedelta(days=7 * week + POST_WEEKDAYS[position % len(POST_WEEKDAYS)])
        moment, item = _moment_for(day), items[i % len(items)]
        slots.append(Slot(day=day, content_id=item["id"], format=item["format"],
                          moment_id=moment["id"] if moment else None, moment_line=moment["line"] if moment else ""))
    return slots
