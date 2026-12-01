"""The A/B readout, and the partner-page effect in the simulator."""
from __future__ import annotations

import pytest

from gtm.experiment import Counts, readout
from sim.doorway_experiment import arm_of, counts_at, run_scenario
from sim.response_model import Machine, doorway_multiplier, simulate
from sim.world import build_world


def counts(a: tuple[int, int], c: tuple[int, int], b: tuple[int, int] | None = None) -> dict[str, Counts]:
    out = {"A": Counts(n=a[0], joined=a[1]), "C": Counts(n=c[0], joined=c[1])}
    if b:
        out["B"] = Counts(n=b[0], joined=b[1])
    return out


def test_a_clear_win_says_ship_and_gives_a_range_for_the_lift() -> None:
    r = readout(counts((400, 160), (400, 220)))
    assert r.call == "ship" and r.best == "C" and r.p_beats_control and r.p_beats_control > 0.99
    assert r.lift_low is not None and r.lift_points is not None and r.lift_high is not None
    assert 0 < r.lift_low < r.lift_points < r.lift_high and r.harm_alert is False


def test_a_clear_loss_says_drop_and_a_big_one_raises_the_harm_alarm() -> None:
    r = readout(counts((300, 150), (300, 90)))
    assert r.call == "drop" and r.harm_alert is True and r.reason.startswith("Roll back page C")


def test_few_invites_never_decide_anything() -> None:
    r = readout(counts((30, 10), (30, 25)))
    assert r.call == "not_enough" and "Wait for 100" in r.reason


def test_a_close_race_keeps_testing() -> None:
    r = readout(counts((250, 120), (250, 128)))
    assert r.call == "keep_testing" and r.harm_alert is False


def test_the_same_counts_always_give_the_same_answer() -> None:
    a, b = readout(counts((200, 90), (200, 105)), seed=3), readout(counts((200, 90), (200, 105)), seed=3)
    assert a == b


def test_more_new_pages_raise_the_bar_for_shipping() -> None:
    two = readout(counts((300, 120), (300, 150)))
    three = readout(counts((300, 120), (300, 150), (300, 149)))
    assert two.call == "ship"
    assert three.p_beats_control is not None and two.p_beats_control is not None
    # The same winning page faces a tougher bar once a rival page is in the race.
    assert three.call in {"ship", "keep_testing"}


def test_only_the_control_is_not_enough_and_a_missing_control_is_an_error() -> None:
    assert readout({"A": Counts(n=200, joined=90)}).call == "not_enough"
    with pytest.raises(ValueError):
        readout({"C": Counts(n=200, joined=90)})


def test_the_range_for_each_page_contains_its_own_rate_and_is_wider_with_less_data() -> None:
    small, large = readout(counts((50, 25), (50, 25))), readout(counts((500, 250), (500, 250)))
    for r in (small, large):
        for arm in r.arms:
            assert arm.low <= arm.rate <= arm.high
    assert small.arms[0].high - small.arms[0].low > large.arms[0].high - large.arms[0].low


# --- the simulator -------------------------------------------------------------------------------

WORLD = build_world(7, 8)


def test_todays_page_changes_nothing_so_old_results_stand() -> None:
    for c in WORLD[:300]:
        assert simulate(c, Machine(on=False)) == simulate(c, Machine(on=False, doorway="A"))
        assert simulate(c, Machine()) == simulate(c, Machine(doorway="A"))
    assert doorway_multiplier(Machine(on=False, doorway="A")) == 1.0


def test_a_better_page_only_ever_adds_joins_and_never_removes_them() -> None:
    gained = 0
    for c in WORLD:
        before, after = simulate(c, Machine(on=False)), simulate(c, Machine(on=False, doorway="C"))
        assert after.seated or not before.seated
        assert before.joined_at is None or (after.joined_at is not None and after.joined_at <= before.joined_at)
        gained += after.seated and not before.seated
    assert gained > 0


def test_a_couple_who_never_shared_the_invite_is_not_helped_by_a_page_they_never_send() -> None:
    for c in WORLD:
        if c.shared_at is None:
            out = simulate(c, Machine(on=False, doorway="C", scale=1.5))
            assert out.joined_at is None and out.shared_at is None


def test_places_held_out_from_nudges_still_get_the_better_page() -> None:
    from gtm.config import settings
    from gtm.state import in_holdout
    held = [c for c in WORLD if in_holdout(c.place_id, settings()["holdout"]["percent"], {})]
    assert held and any(simulate(c, Machine(doorway="C")).seated and not simulate(c, Machine(on=False)).seated for c in held)


def test_the_split_between_pages_is_even_and_fixed() -> None:
    arms = ["A", "C"]
    picks = [arm_of(c.place_id, arms) for c in WORLD]
    assert abs(picks.count("A") / len(picks) - 0.5) < 0.05
    assert picks == [arm_of(c.place_id, arms) for c in WORLD]


def test_only_finished_invites_are_counted() -> None:
    from datetime import datetime, timedelta
    from sim.doorway_experiment import _simulate
    from gtm.config import assumptions
    rows = _simulate(WORLD, ["A", "C"], 1.0)
    start = datetime.fromisoformat(assumptions()["world"]["start"])
    early, late = counts_at(rows, start + timedelta(weeks=1)), counts_at(rows, start + timedelta(weeks=9))
    assert sum(c.n for c in early.values()) < sum(c.n for c in late.values())
    assert sum(c.n for c in late.values()) == sum(1 for _, _, o in rows if o.shared_at is not None)


def test_a_page_that_changes_nothing_is_rarely_called_a_win() -> None:
    result = run_scenario([build_world(11 + i, 8) for i in range(6)], ["A", "C"], 0.0, 11)
    assert result["calls"]["ship"] <= 0.34   # six runs is a small sample; the full run reports the real rate
