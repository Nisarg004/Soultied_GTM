"""Gap finder: search queries (mocked Search Console data) that no existing page answers."""
from __future__ import annotations

import csv
import re
from collections import defaultdict
from pathlib import Path

from pydantic import BaseModel

from find.score import find_config
from find.write import templates
from gtm.config import ROOT, settings

FIXTURE = ROOT / "find" / "fixtures" / "gsc_queries.csv"


class Query(BaseModel):
    query: str
    impressions: int
    clicks: int
    position: float


class Gap(BaseModel):
    service: str | None
    modifier: str
    queries: list[str]
    impressions: int
    missed: int   # impressions that didn't become a click


class Brief(BaseModel):
    title: str
    sections: list[str]
    honest_note: str


class GapBrief(BaseModel):
    draft_id: str
    gap: Gap
    brief: Brief
    made_by: str

    def full_text(self) -> str:
        return "\n".join([self.brief.title, *self.brief.sections, self.brief.honest_note])


def load_queries(path: Path = FIXTURE) -> list[Query]:
    with path.open(encoding="utf-8") as file:
        return [Query.model_validate(row) for row in csv.DictReader(file)]


def _first_match(text: str, patterns: dict[str, str]) -> str | None:
    return next((key for key, p in patterns.items() if re.search(rf"\b(?:{p})", text, re.IGNORECASE)), None)


def find_gaps(queries: list[Query]) -> list[Gap]:
    """Group queries by (service, need). "<service> watch party" has no need, so its existing page covers it."""
    cfg = find_config()
    services = {slug: s["match"] for slug, s in cfg["services"].items()}
    groups: dict[tuple[str | None, str], list[Query]] = defaultdict(list)
    for q in queries:
        modifier = _first_match(q.query, cfg["modifiers"])
        if modifier is not None:
            groups[(_first_match(q.query, services), modifier)].append(q)
    gaps = [
        Gap(service=service, modifier=modifier, queries=[q.query for q in rows],
            impressions=sum(q.impressions for q in rows), missed=sum(q.impressions - q.clicks for q in rows))
        for (service, modifier), rows in groups.items()
    ]
    return sorted(gaps, key=lambda g: (-g.missed, g.modifier))[:settings()["find"]["gap_briefs"]]


def template_brief(gap: Gap) -> Brief:
    name = find_config()["services"][gap.service]["name"] if gap.service else "a show"
    raw = templates()["briefs"][gap.modifier]
    return Brief(title=raw["title"].format(service=name),
                 sections=[s.format(service=name) for s in raw["sections"]],
                 honest_note=raw["honest_note"].format(service=name))
