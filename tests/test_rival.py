"""The secret rival (rival.py): chosen a little above you, caught or not, kept, stronger or weaker by the week; the
boost for catching up; the hints, in per cent only."""

from __future__ import annotations

from datetime import date, datetime, timedelta

import pytest

import fakes  # noqa: F401  (puts the app on the path)
from sluka_desktop import rival
from sluka_desktop.rival import HOUR_MS, Rival

H = HOUR_MS


class Clock:
    def __init__(self, when):
        self.now = when.timestamp()

    def __call__(self):
        return self.now

    def at(self, when):
        self.now = when.timestamp()


def week(monday: date, per_day_ms: float, read=1000, listen_ms=0.0) -> dict:
    return {(monday + timedelta(n)).isoformat(): [per_day_ms, read, listen_ms] for n in range(7)}


MON = date(2026, 11, 30)  # (a Monday: week 2026-W49)


def test_a_first_rival_a_little_above_your_last_two_weeks():
    days = {**week(MON - timedelta(14), H), **week(MON - timedelta(7), 2 * H)}  # 7 h, then 14 h
    clock = Clock(datetime(2026, 12, 2, 12))
    state = {}
    got = Rival(state, clock).update(days, 1000)
    assert state["week"] == "2026-W49" and got["rival"] == 1 and not got["conquered"]
    assert state["target_ms"] == pytest.approx(10.5 * H * rival.ABOVE)
    # Nothing to go by: two hours at least.
    fresh = {}
    Rival(fresh, clock).update({}, 0)
    assert fresh["target_ms"] == rival.FLOOR_MS


def test_catching_up_conquers_and_boosts_20_percent_for_a_day_once_a_week():
    clock = Clock(datetime(2026, 12, 2, 12))
    state = {}
    r = Rival(state, clock)
    days = {}
    got = r.update(days, 10_000)
    target = state["target_ms"]
    # This week as much as their whole week: caught.
    days = {MON.isoformat(): [target / 2, 500, 0], (MON + timedelta(1)).isoformat(): [target / 2, 500, 0]}
    got = r.update(days, 10_000)
    assert got["conquered"] and got["caught"] == 100 and got["boost"]["active"]
    assert got["boost"]["until"] == pytest.approx(clock.now + 86400)
    # While it lasts: 20% of what is earned since.
    clock.now += 3600
    got = r.update(days, 15_000)
    assert got["boost"]["now"] == 1000 and got["bonus_exp"] == 0
    # Over: what it earned is kept for good, once; no second boost the same week.
    clock.now += 86400
    got = r.update(days, 20_000)
    assert got["boost"]["active"] is False and got["bonus_exp"] == 1000 and got["boost"]["now"] == 0
    got = r.update(days, 25_000)
    assert got["bonus_exp"] == 1000 and state.get("boost") is None


def test_week_by_week_stronger_the_same_or_weaker():
    clock = Clock(datetime(2026, 12, 2, 12))
    state = {}
    r = Rival(state, clock)
    r.update({}, 0)
    first = state["target_ms"]
    # Caught: next week a stronger one, 15% above the stronger of you two.
    days = week(MON, first / 6)
    r.update(days, 0)
    assert state["conquered"]
    clock.at(datetime(2026, 12, 8, 9))  # (the Tuesday after)
    got = r.update(days, 0)
    assert got["rival"] == 2 and not got["conquered"] and state["target_ms"] == pytest.approx(first * 7 / 6 * rival.STRONGER)
    assert state["history"][-1]["conquered"] is True
    second = state["target_ms"]
    # Not caught, as busy as before: the same rival.
    days.update(week(MON + timedelta(7), first * 7 / 6 / 7))
    clock.at(datetime(2026, 12, 15, 9))
    got = r.update(days, 0)
    assert got["rival"] == 2 and state["target_ms"] == pytest.approx(second)
    # Less busy (under 85% of the week before): a weaker one.
    days.update(week(MON + timedelta(14), first * 7 / 6 / 7 * 0.5))
    clock.at(datetime(2026, 12, 22, 9))
    got = r.update(days, 0)
    assert got["rival"] == 3 and state["target_ms"] == pytest.approx(max(rival.FLOOR_MS, first * 7 / 6 * 0.5 * rival.ABOVE))


def test_the_hints_in_per_cent_only():
    assert rival._lead(100, 115) == {"who": "rival", "pct": 15}
    assert rival._lead(128, 100) == {"who": "you", "pct": 28}
    assert rival._lead(0, 50) == {"who": "rival", "pct": None}
    assert rival._lead(0, 0) == {"who": "none", "pct": None}
    clock = Clock(datetime(2026, 12, 2, 18))
    days = {**week(MON - timedelta(7), 2 * H, read=3000, listen_ms=H), "2026-12-02": [3 * H, 2000, 1.5 * H]}
    got = Rival({}, clock).update(days, 0)
    for key in ("read", "listen", "week_lead"):
        assert got[key]["who"] in ("you", "rival", "even") and isinstance(got[key]["pct"], int)
    # Nothing in the view says who the rival is, or their numbers: only who leads, and by how many per cent.
    assert set(got) == {"week", "rival", "conquered", "conquered_at", "week_lead", "caught", "read", "listen", "boost", "bonus_exp"}
