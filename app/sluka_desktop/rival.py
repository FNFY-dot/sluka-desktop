# SPDX-License-Identifier: LicenseRef-Sluka
# Copyright (c) 2026 Sluka. Part of Sluka Desktop; see LICENSE.txt.
"""
Your secret rival (Sluka game & social): someone who puts in a little more
time than you each week -- never named, never shown, only hinted at.

Time is the week's time spent learning, as Sluka's Progress adds it up
(listening, reading in its books and reader, Anki), Monday to Sunday.  The
hints are about today, in per cent only: who read more, who listened more
(Anki is left out: not everybody uses it), and who is ahead this week.

A rival is chosen a little above you (12% more than your last two weeks).
Catch up with them -- this week's time as much as theirs for the whole week
-- and they are conquered: a green tick, and 20% more EXP for 24 hours (once
a week at most, never twice at once).  The week after, a stronger rival
(15% above the stronger of you two).  Not caught up, but as busy as before:
the same rival.  Less busy than the week before (under 85% of it): a weaker
one.

Until Sluka social is online the rival is made up here, from what you do:
their week a little more than yours, spread over its days, read and listened
in the proportions you do.  With Sluka social, the server picks a real
learner the same way and these hints come from their numbers.
"""

from __future__ import annotations

import random
import time
from datetime import date, datetime, timedelta

HOUR_MS = 3_600_000
#: A rival's week at least (so that a first week, or a quiet one, still has someone to beat).
FLOOR_MS = 2 * HOUR_MS
#: A first rival, and a weaker one: this much above you.
ABOVE = 1.12
#: After a conquered rival: this much above the stronger of you two.
STRONGER = 1.15
#: A week under this share of the week before is "less busy": a weaker rival.
DROPPED = 0.85
#: The prize for catching up: this much more EXP, for this long.
BOOST, BOOST_S = 0.20, 24 * 3600


def week_of(day: date) -> str:
    """A week's name, ISO's: Monday to Sunday ("2026-W49")."""
    y, w, _ = day.isocalendar()
    return f"{y}-W{w:02d}"


def monday_of(day: date) -> date:
    return day - timedelta(days=day.weekday())


def week_total(days: dict, monday: date) -> float:
    """The time spent learning in the week starting ``monday`` (days: "YYYY-MM-DD" -> [ms, words read, ms listened])."""
    return sum(float((days.get((monday + timedelta(n)).isoformat()) or (0, 0, 0))[0]) for n in range(7))


def _lead(mine: float, theirs: float) -> dict:
    """Who is ahead, and by how many per cent of the other (None where the other has nothing yet to compare with)."""
    if mine <= 0 and theirs <= 0:
        return {"who": "none", "pct": None}
    if theirs > mine:
        return {"who": "rival", "pct": round((theirs - mine) / mine * 100) if mine > 0 else None}
    if mine > theirs:
        return {"who": "you", "pct": round((mine - theirs) / theirs * 100) if theirs > 0 else None}
    return {"who": "even", "pct": 0}


class Rival:
    """The secret rival, kept in ``state`` (a dict the caller keeps between starts)."""

    def __init__(self, state: dict, clock=time.time):
        self.s = state
        self.clock = clock

    def _weights(self) -> list[float]:
        """How the rival's week is spread over its days: the same for a rival and a week, uneven as people are."""
        rng = random.Random(f"{self.s.get('n', 1)}:{self.s.get('week', '')}")
        raw = [rng.uniform(0.55, 1.45) for _ in range(7)]
        total = sum(raw)
        return [w / total for w in raw]

    def _new_week(self, days: dict, today: date) -> None:
        """A new week: last week's rival judged, and this week's chosen."""
        monday = monday_of(today)
        last = week_total(days, monday - timedelta(7))
        before = week_total(days, monday - timedelta(14))
        if not self.s.get("week"):
            # The first: a little above your last two weeks.
            reference = (last + before) / 2 if (last or before) else 0.0
            self.s.update(n=1, target_ms=max(FLOOR_MS, reference * ABOVE), history=[])
        else:
            target = float(self.s.get("target_ms") or FLOOR_MS)
            conquered = bool(self.s.get("conquered"))
            history = list(self.s.get("history") or [])[-11:]
            history.append({"week": self.s["week"], "mine": round(last), "target": round(target), "conquered": conquered})
            self.s["history"] = history
            if self.s["week"] != week_of(monday - timedelta(7)):
                # Weeks gone by without a look: judged on last week alone.
                conquered = last >= target
            if conquered:
                self.s.update(n=int(self.s.get("n", 1)) + 1, target_ms=max(last, target) * STRONGER)
            elif before and last < DROPPED * before:
                self.s.update(n=int(self.s.get("n", 1)) + 1, target_ms=max(FLOOR_MS, last * ABOVE))
            # (as busy as before, and not caught up: the same rival)
        self.s.update(week=week_of(today), conquered=False, conquered_at=0.0)

    def update(self, days: dict, exp: int) -> dict:
        """The rival as things are now, ``days`` the last weeks' (summed over every language) and ``exp`` your EXP before
        any boost; the state brought up to date (a new week, a rival caught, a boost begun or over)."""
        now = self.clock()
        today = datetime.fromtimestamp(now).date()
        if self.s.get("week") != week_of(today):
            self._new_week(days, today)
        target = float(self.s["target_ms"])
        monday = monday_of(today)
        mine_week = week_total(days, monday)
        # The rival's week so far: their days before today, and today as far as it has gone.
        weights = self._weights()
        midnight = datetime.combine(today, datetime.min.time()).timestamp()
        part = min(1.0, max(0.0, (now - midnight) / 86400))
        dow = today.weekday()
        rival_week = target * (sum(weights[:dow]) + weights[dow] * part)
        # Caught up: their whole week's time, in yours.
        if not self.s.get("conquered") and mine_week >= target:
            self.s.update(conquered=True, conquered_at=now)
            if self.s.get("boost_week") != self.s["week"] and not self._boosting(now):
                self.s["boost"] = {"start": now, "until": now + BOOST_S, "from_exp": int(exp), "last_exp": int(exp)}
                self.s["boost_week"] = self.s["week"]
        bonus_now = self._settle(now, exp)
        # Today: who read more, who listened more -- the rival read and listened as you do, give or take.
        mine_today = days.get(today.isoformat()) or (0, 0, 0)
        all_ms = sum(float(v[0]) for v in days.values()) or 1.0
        per_ms_read = sum(float(v[1]) for v in days.values()) / all_ms
        per_ms_listen = sum(float(v[2]) for v in days.values()) / all_ms
        if not per_ms_read and not per_ms_listen:
            per_ms_read, per_ms_listen = 15 / 60_000, 0.4  # (nothing to go by: 15 words a minute, listening 40% of the time)
        rng = random.Random(f"{self.s['n']}:{today.isoformat()}")
        rival_today_ms = target * weights[dow] * part
        rival_read = rival_today_ms * per_ms_read * rng.uniform(0.8, 1.25)
        rival_listen = rival_today_ms * per_ms_listen * rng.uniform(0.8, 1.25)
        boost = self.s.get("boost") or {}
        return {
            "week": self.s["week"], "rival": int(self.s["n"]), "conquered": bool(self.s.get("conquered")),
            "conquered_at": float(self.s.get("conquered_at") or 0),
            "week_lead": _lead(mine_week, rival_week),
            "caught": round(min(100.0, mine_week / target * 100)) if target else 0,
            "read": _lead(float(mine_today[1]), rival_read),
            "listen": _lead(float(mine_today[2]), rival_listen),
            "boost": {"active": self._boosting(now), "until": float(boost.get("until") or 0), "now": int(bonus_now)},
            "bonus_exp": int(self.s.get("bonus_exp") or 0),
        }

    def _boosting(self, now: float) -> bool:
        boost = self.s.get("boost")
        return bool(boost) and now < float(boost.get("until") or 0)

    def _settle(self, now: float, exp: int) -> float:
        """The boost's EXP: 20% of what was earned while it lasted -- counted as it goes, kept for good once it is
        over.  The EXP while it is on (to be added to yours); the kept part is ``bonus_exp``."""
        boost = self.s.get("boost")
        if not boost:
            return 0.0
        if now < float(boost["until"]):
            boost["last_exp"] = max(int(boost["last_exp"]), int(exp))
            return max(0, int(exp) - int(boost["from_exp"])) * BOOST
        # Over: what it earned (up to the last look while it was on) is kept, once.
        earned = max(0, int(boost["last_exp"]) - int(boost["from_exp"])) * BOOST
        self.s["bonus_exp"] = int(self.s.get("bonus_exp") or 0) + int(round(earned))
        self.s["boost"] = None
        return 0.0

    def bonus(self) -> int:
        return int(self.s.get("bonus_exp") or 0)
