"""Keep & Grow results: renewals after a reminder, and couples who came from a referral."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from gtm.metrics import Arm
from gtm.schema import from_iso
from gtm.state import PlaceState

REFERRAL = "referral"


class Renewals(BaseModel):
    reminded: int = 0   # couples whose reminded end date has passed
    renewed: int = 0

    @property
    def rate(self) -> float | None:
        return self.renewed / self.reminded if self.reminded else None


def renewal_stats(states: list[PlaceState], now: datetime) -> Renewals:
    """Each K2's occurrence is the end date it was about. A later end date means they renewed."""
    result = Renewals()
    for state in states:
        for occurrence in {n.occurrence for n in state.nudges_sent if n.trigger == "K2"}:
            end = from_iso(occurrence)
            if end > now:
                continue
            result.reminded += 1
            result.renewed += state.plus_until is None or state.plus_until > end
    return result


def referral_stats(states: list[PlaceState]) -> Arm:
    referred = [s for s in states if s.source == REFERRAL and s.created_at]
    return Arm(n=len(referred), seated=sum(s.seated_in_window() for s in referred))
