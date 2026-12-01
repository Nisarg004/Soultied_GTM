import csv
from datetime import datetime, timezone

import pytest

from sim.response_model import Machine, approval_time, simulate
from sim.run_experiment import COLUMNS, run, weeks_to_prove
from sim.world import build_world


@pytest.fixture(scope="module")
def world():
    return build_world(42, 8)


OFF = Machine(on=False)


def totals(world, machine):
    results = [simulate(c, machine) for c in world]
    return tuple(sum(getattr(r, f) for r in results) for f in ("seated", "whole", "plus"))


def test_machine_off_reproduces_the_baseline(world):
    assert totals(world, OFF) == (
        sum(c.seated() for c in world), sum(c.seated() and c.u_week2 < 0.439 for c in world), 20)


def test_zero_lift_changes_nothing(world):
    assert totals(world, Machine(scale=0.0))[0] == totals(world, OFF)[0]


def test_nobody_loses_a_partner_because_of_the_machine(world):
    for c in world:
        assert simulate(c, Machine()).seated >= simulate(c, OFF).seated


def test_holdout_couples_get_no_seat_nudges(world):
    for c in world:
        result = simulate(c, Machine())
        if result.holdout:
            assert result.nudges == 0 and result.seated == simulate(c, OFF).seated


def test_never_more_than_three_seat_nudges(world):
    counts = [simulate(c, Machine(instant_approval=True)).nudges for c in world]
    assert max(counts) == 3


def test_bigger_assumptions_give_bigger_results(world):
    low, mid, high = (totals(world, Machine(scale=s)) for s in (0.5, 1.0, 1.5))
    assert low[0] < mid[0] < high[0] and low[1] < mid[1] < high[1]


def test_faster_approval_seats_at_least_as_many_couples(world):
    assert totals(world, Machine(instant_approval=True))[0] > totals(world, Machine())[0]


def test_daily_approval_waits_for_9pm_in_india():
    due = datetime(2026, 11, 2, 15, 31, tzinfo=timezone.utc)   # 21:01 IST, just after the session
    assert approval_time(due, instant=False) == datetime(2026, 11, 3, 15, 30, tzinfo=timezone.utc)
    assert approval_time(due, instant=True) == due


def test_small_effects_take_longer_to_prove():
    assert weeks_to_prove(0.43, 0.03, 0.10, 183) > weeks_to_prove(0.43, 0.06, 0.10, 183)
    assert weeks_to_prove(0.43, 0.06, 0.50, 183) < weeks_to_prove(0.43, 0.06, 0.10, 183)


def test_the_experiment_writes_a_traceable_table(tmp_path):
    rows = run(seed=42, replications=2, out=tmp_path, charts=False)
    assert next(csv.reader((tmp_path / "impact.csv").open())) == COLUMNS
    assert [r["Scenario"] for r in rows][:2] == ["Baseline (machine off)", "Pessimistic"]
    assert len(rows) == 7
    assert [r["Scenario"] for r in rows][-2:] == ["Partner page C only", "Expected, plus partner page C"]
    page_only = rows[-2]
    assert page_only["Weeks to prove (10% holdout)"] == "-", "a page sends nothing, so there is no holdout to prove it with"
    assert page_only["Cost per whole couple (Rs)"] == "-"
