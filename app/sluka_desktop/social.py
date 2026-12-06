# SPDX-License-Identifier: LicenseRef-Sluka
# Copyright (c) 2026 Sluka. Part of Sluka Desktop; see LICENSE.txt.
"""
Sluka game & social: your profile -- a level, achievements and your numbers --
in the side panel (web/dock.js), once Sluka game & social is turned on.

The numbers are Sluka's own, as its Progress page counts them: every
language you learn, every device's days put together, worked out by Sluka's
code in the app's hidden page (mpv-engine.js socialStats, asked through
mpvbridge.py ask).  Nothing here counts anything itself, and in this
version nothing leaves this PC: the profile is a preview of what Sluka
social's server will hold, kept here (data\\social.json) until there is one.

The level is one for every language together (EXP):

    each word read          25 EXP
    each second listened     1 EXP   (60 a minute)
    each Anki review        50 EXP   (as Sluka's goals count them)
    each word known        100 EXP

and a level costs 1000 EXP from 0 to 1, 13.8% more each level after, until
a level costs 480 000; from there each costs 200 more than the one before
(``level_cost``): a casual learner's year is about level 50, a dedicated
one's about 100, and level 1000 a few years of hours a day in several
languages.  No top: past 99 the colours go round again, with a prestige --
I at 100, II at 200 -- shown beside the name.

Achievements: four milestones -- words read, hours listened, Anki reviews,
words known -- each in nine gems, bronze to ruby.

Each number on the profile is shown to others or not, one by one, all
hidden as it comes -- but your milestones, shown until you hide them; the
level always is.  And whether you are on the level ranking at all.
"""

from __future__ import annotations

import json
import re
import logging
import threading
import time
from pathlib import Path

from .host import Request, error_response, json_response
from .rival import Rival
from .socialpreview import Preview

log = logging.getLogger(__name__)

# ---------------------------------------------------------------- EXP and levels

#: EXP for each thing done.
EXP = {"read": 25, "listen_s": 1, "anki": 50, "known": 100}
#: The first level's cost, how much more each next one costs, until a level costs PLATEAU; then STEP more each --
#: and from level TOP_FROM, only TOP_STEP more each (the top a little easier to climb: level 1000 about a tenth sooner).
FIRST, GROWTH, PLATEAU, STEP = 1000.0, 1.138, 480_000.0, 200.0
TOP_FROM, TOP_STEP = 100, 40.0

#: A level's colour by its tens (0-9 gray ... 90-99 red), round again from 100.
TIERS = ("gray", "green", "cyan", "blue", "purple", "magenta", "pink", "yellow", "orange", "red")

_costs: list[float] = []


def level_cost(level: int) -> float:
    """The EXP from ``level`` to the next."""
    while len(_costs) <= level:
        if not _costs:
            _costs.append(FIRST)
        else:
            last = _costs[-1]
            step = STEP if len(_costs) < TOP_FROM else TOP_STEP
            _costs.append(last * GROWTH if last * GROWTH < PLATEAU else max(last, PLATEAU) + step)
    return _costs[level]


def level_of(exp: float) -> dict:
    """The level ``exp`` EXP is: {"level", "into" (EXP into it), "need" (its cost), "total" (EXP to reach it)}."""
    exp = max(0.0, float(exp or 0))
    level, total = 0, 0.0
    # (a million levels at most: far beyond any EXP there is)
    while level < 1_000_000:
        cost = level_cost(level)
        if total + cost > exp:
            break
        total += cost
        level += 1
    return {"level": level, "into": round(exp - total), "need": round(level_cost(level)), "total": round(total)}


def roman(n: int) -> str:
    """``n`` in Roman numerals (I, IV, X, XL, C...): a prestige.  Past 3999, more M's."""
    out = []
    for value, letters in ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"),
                           (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= value:
            out.append(letters)
            n -= value
    return "".join(out)


def badge(level: int) -> dict:
    """How a level is shown: its colour, and its prestige (0: none) in Roman numerals."""
    prestige = level // 100
    return {"tier": TIERS[(level % 100) // 10], "prestige": prestige, "roman": roman(prestige) if prestige else ""}


def exp_of(totals: dict) -> int:
    return int(totals.get("read", 0) * EXP["read"] + totals.get("listen_ms", 0) / 1000 * EXP["listen_s"]
               + totals.get("anki", 0) * EXP["anki"] + totals.get("known", 0) * EXP["known"])


# ---------------------------------------------------------------- achievements

#: The nine gems, lowest first.
GEMS = ("bronze", "silver", "gold", "emerald", "diamond", "amethyst", "sapphire", "opal", "ruby")
#: Each milestone: its name, what it counts (in totals), how it is said, and the nine marks, a gem each.
ACHIEVEMENTS = (
    ("read", "Words read", "words", (10_000, 50_000, 100_000, 250_000, 500_000, 1_000_000, 2_500_000, 5_000_000, 10_000_000)),
    ("listen", "Hours listened", "hours", (10, 50, 100, 250, 500, 1_000, 2_500, 5_000, 10_000)),
    # (Anki's, half the rest's scale: 0.19.2)
    ("anki", "Anki reviews", "reviews", (500, 2_500, 5_000, 12_500, 25_000, 50_000, 125_000, 250_000, 500_000)),
    ("known", "Words known", "words", (500, 1_000, 2_500, 5_000, 10_000, 20_000, 35_000, 50_000, 75_000)),
)


#: One-off achievements ("milestones"): done once, kept; each with the title it gives, to show under your name if you
#: like.  (key, title, what it takes, kind -- streak, read, listen, anki, special -- and the test, on ``bests``.)
MILESTONES = (
    ("streak-7", "Steady Learner", "A 7-day streak", "streak", lambda b: b["streak"] >= 7),
    ("streak-30", "Sluka Regular", "A 30-day streak", "streak", lambda b: b["streak"] >= 30),
    ("streak-100", "Sluka Enthusiast", "A 100-day streak", "streak", lambda b: b["streak"] >= 100),
    ("streak-365", "Unbreakable", "A 365-day streak", "streak", lambda b: b["streak"] >= 365),
    ("read-1k", "Book Club Member", "1,000 words read in a day", "read", lambda b: b["read"] >= 1_000),
    ("read-5k", "Bookworm", "5,000 words read in a day", "read", lambda b: b["read"] >= 5_000),
    ("read-20k", "Page Devourer", "20,000 words read in a day", "read", lambda b: b["read"] >= 20_000),
    ("listen-1h", "Good Listener", "An hour listened in a day", "listen", lambda b: b["listen_ms"] >= 3_600_000),
    ("listen-3h", "Audiophile", "3 hours listened in a day", "listen", lambda b: b["listen_ms"] >= 3 * 3_600_000),
    ("listen-8h", "All Ears", "8 hours listened in a day", "listen", lambda b: b["listen_ms"] >= 8 * 3_600_000),
    # (Halved in 0.19.2: 50, 250, 500 -- their keys kept as they were, for the titles already chosen.)
    ("anki-100", "Anki Enjoyer", "50 Anki reviews in a day", "anki", lambda b: b["anki"] >= 50),
    ("anki-500", "Card Shark", "250 Anki reviews in a day", "anki", lambda b: b["anki"] >= 250),
    ("anki-1000", "Anki Machine", "500 Anki reviews in a day", "anki", lambda b: b["anki"] >= 500),
    ("level-10", "Rising Star", "Reached level 10", "special", lambda b: b["level"] >= 10),
    ("exp-500k", "Half a Million", "500,000 EXP earned", "special", lambda b: b["exp"] >= 500_000),
    ("exp-1m", "Millionaire", "1,000,000 EXP earned", "special", lambda b: b["exp"] >= 1_000_000),
    ("play-1h", "Press Start", "An hour of games played with Sluka", "play", lambda b: b["played_h"] >= 1),
    ("play-5h", "Side Quester", "5 hours of games played with Sluka", "play", lambda b: b["played_h"] >= 5),
    ("play-10h", "Adventurer", "10 hours of games played with Sluka", "play", lambda b: b["played_h"] >= 10),
    ("play-50h", "Seasoned Hero", "50 hours of games played with Sluka", "play", lambda b: b["played_h"] >= 50),
    ("play-100h", "Living Legend", "100 hours of games played with Sluka", "play", lambda b: b["played_h"] >= 100),
    ("balance-bronze", "All-Rounder", "Bronze or better in all four achievements", "balance", lambda b: b["balance"] >= 1),
    ("balance-gold", "Well Balanced", "Gold or better in all four achievements", "balance", lambda b: b["balance"] >= 3),
    ("balance-diamond", "Perfect Harmony", "Diamond or better in all four achievements", "balance", lambda b: b["balance"] >= 5),
    ("balance-ruby", "Grand Master", "Ruby in all four achievements", "balance", lambda b: b["balance"] >= 9),
    ("days-100", "Centurion", "Learned on 100 different days", "special", lambda b: b["days"] >= 100),
    ("polyglot", "Polyglot", "Learning two languages or more", "special", lambda b: b["languages"] >= 2),
    ("rival-1", "Rival Hunter", "Conquered a secret rival", "special", lambda b: b["rivals"] >= 1),
    ("rival-10", "Nemesis", "Conquered 10 secret rivals", "special", lambda b: b["rivals"] >= 10),
    ("prestige-1", "Prestigious", "Reached prestige I (level 100)", "special", lambda b: b["level"] >= 100),
    # (0.20.6) Coming back, a day of records, the third rival line; and a place in a day's EXP ranking (its 1 Day span,
    # as the day ended: ``daily_rank``, your best place in one, 0 never on it).
    ("comeback", "Welcome Back", "Learned again after 30 days or more away", "special", lambda b: b.get("comeback", 0) >= 30),
    ("frenzy", "Sluka Frenzy", "After 30 days of learning, your best day ever for reading and for listening, both on one day",
     "special", lambda b: b.get("frenzy", 0) >= 1),
    ("rival-25", "Arch-Nemesis", "Conquered 25 secret rivals", "special", lambda b: b["rivals"] >= 25),
    ("top-25", "Contender", "In the top 25 of a day's EXP ranking", "rank", lambda b: 0 < b.get("daily_rank", 0) <= 25),
    ("top-10", "Top Ten", "In the top 10 of a day's EXP ranking", "rank", lambda b: 0 < b.get("daily_rank", 0) <= 10),
    ("top-5", "High Flyer", "In the top 5 of a day's EXP ranking", "rank", lambda b: 0 < b.get("daily_rank", 0) <= 5),
    ("top-3", "On the Podium", "In the top 3 of a day's EXP ranking", "rank", lambda b: 0 < b.get("daily_rank", 0) <= 3),
    ("top-1", "Champion of the Day", "First in a day's EXP ranking", "rank", lambda b: b.get("daily_rank", 0) == 1),
)


#: Secret milestones (0.20.9; seven from 0.20.11): never shown until found, never said how -- only, once found, a hint
#: of what it was.  Once found, kept for good.  Each: (key, title, its hint).
#:   detective:          someone else's profile looked at 5 days in a row;
#:   old:                in Sluka social from its first month after its official launch (Sluka social's server knows
#:                       when; in the preview, everyone);
#:   card-whisperer:     a word looked up with Sluka on an Anki card;
#:   projectionist:      a word clicked in a subtitle in mpv;
#:   midnight-showing:   watching in mpv with Sluka between midnight and 5 am;
#:   night-owl:          learning with Sluka between 2 and 4 am (a word looked up, a line of subtitles);
#:   interior-designer:  three frame styles tried (Orbit, the one everyone starts with, counted).
SECRETS = (
    ("detective", "Detective", "Kept an eye on others..."),
    ("old", "As old as Time", "Was there when it all began."),
    ("card-whisperer", "Card Whisperer", "Heard what the cards were whispering."),
    ("projectionist", "Projectionist", "Stopped the film for a single word."),
    ("midnight-showing", "Midnight Showing", "Caught the late show."),
    ("night-owl", "Night Owl", "Studied while the world was asleep..."),
    ("interior-designer", "Interior Designer", "Could not settle on just one look."),
)
SECRET_KEYS = tuple(m[0] for m in SECRETS)
#: The days kept on which you looked at others' profiles (only the days, not whose): Detective needs 5 in a row.
VIEWED_DAYS_KEPT = 7
DETECTIVE_DAYS = 5
#: What a page may say happened (a moment), and the secret milestone it may find: "learn" (a word looked up, a line
#: of subtitles) is Night Owl's, at its hours; the hours are the app's own clock's, never the page's.
MOMENTS = ("anki-lookup", "mpv-lookup", "mpv-watch", "learn")
NIGHT_OWL_HOURS = (2, 4)          # (from 2:00 to 3:59)
MIDNIGHT_HOURS = (0, 5)           # (from midnight to 4:59)
FRAMES_TRIED_FOR = 3


def secrets(found) -> list[dict]:
    """The secret milestones found -- and only those (the rest are never sent, not even their names), in their order."""
    have = set(found or ())
    return [{"key": key, "title": title, "what": what, "kind": "secret", "tier": "secret", "got": True}
            for key, title, what in SECRETS if key in have]


def days_in_a_row(days) -> int:
    """The longest run of days one after another among ``days`` (YYYY-MM-DD)."""
    import datetime as _dt
    got = sorted({_dt.date.fromisoformat(d) for d in days or () if isinstance(d, str) and len(d) == 10})
    best = run = 0
    for i, d in enumerate(got):
        run = run + 1 if i and (d - got[i - 1]).days == 1 else 1
        best = max(best, run)
    return best


def daily_exp(days: dict, now: float, span: int = 30) -> list[dict]:
    """The EXP each of the last ``span`` days brought (days: "YYYY-MM-DD" -> [ms, read, ms listened, Anki, new known])."""
    from datetime import datetime, timedelta

    today = datetime.fromtimestamp(now).date()
    out = []
    for n in range(span - 1, -1, -1):
        day = (today - timedelta(days=n)).isoformat()
        row = days.get(day) or [0.0] * 5
        out.append({"day": day, "exp": int(row[1] * EXP["read"] + row[2] / 1000 * EXP["listen_s"] + row[3] * EXP["anki"]
                                          + row[4] * EXP["known"]),
                    # (and the day's words read and hours listened: a group's charts)
                    "read": int(row[1]), "listen_h": round(row[2] / 3_600_000, 2), "learn_h": round(row[0] / 3_600_000, 2)})
    return out


def weeks_and_months(langs: list[dict]) -> dict:
    """Every week (by its Monday) and every month since the first day, all languages together: each one's words read,
    hours listened and EXP (a group's charts: week by week, month by month, since the beginning)."""
    out = {}
    for name in ("weeks", "months"):
        together: dict[str, list] = {}
        for lang in langs:
            for key, row in (lang.get(name) or {}).items():
                have = together.setdefault(key, [0.0] * 5)
                for n in range(len(row)):
                    have[n] += row[n]
        out[name] = [{"day": key, "read": int(r[0]), "listen_h": round(r[1] / 3_600_000, 2), "learn_h": round(r[4] / 3_600_000, 2),
                      "exp": int(r[0] * EXP["read"] + r[1] / 1000 * EXP["listen_s"] + r[2] * EXP["anki"] + r[3] * EXP["known"])}
                     for key, r in sorted(together.items())]
    return out


#: How hard each milestone is (0.20.10): 1 common, 2 uncommon, 3 rare, 4 epic, 5 legendary -- its colour, its group.
DIFFICULTY = {
    "streak-7": 1, "streak-30": 2, "streak-100": 4, "streak-365": 5,
    "read-1k": 1, "read-5k": 2, "read-20k": 4, "listen-1h": 1, "listen-3h": 2, "listen-8h": 4,
    "anki-100": 1, "anki-500": 2, "anki-1000": 3, "level-10": 1, "exp-500k": 2, "exp-1m": 3,
    "play-1h": 1, "play-5h": 2, "play-10h": 2, "play-50h": 3, "play-100h": 4,
    "balance-bronze": 2, "balance-gold": 3, "balance-diamond": 4, "balance-ruby": 5,
    "days-100": 3, "polyglot": 2, "rival-1": 2, "rival-10": 3, "prestige-1": 4,
    "comeback": 2, "frenzy": 3, "rival-25": 4, "top-25": 2, "top-10": 3, "top-5": 3, "top-3": 4, "top-1": 5,
}


def milestones(bests: dict) -> list[dict]:
    return [{"key": key, "title": title, "what": what, "kind": kind, "tier": DIFFICULTY[key], "got": bool(test(bests))}
            for key, title, what, kind, test in MILESTONES]


def achievements(totals: dict) -> list[dict]:
    have = {"read": totals.get("read", 0), "listen": totals.get("listen_ms", 0) / 3_600_000,
            "anki": totals.get("anki", 0), "known": totals.get("known", 0)}
    out = []
    for key, name, unit, marks in ACHIEVEMENTS:
        value = have[key]
        reached = sum(1 for m in marks if value >= m)
        out.append({"key": key, "name": name, "unit": unit, "value": round(value, 1) if key == "listen" else int(value),
                    "gem": GEMS[reached - 1] if reached else "", "reached": reached, "marks": list(marks),
                    "next": marks[reached] if reached < len(marks) else None,
                    "next_gem": GEMS[reached] if reached < len(GEMS) else ""})
    return out


# ---------------------------------------------------------------- the profile

#: The numbers a profile shows, each shown to others or not.
STATS = ("read", "listen", "anki", "known", "learn", "ratio", "achievements", "milestones", "languages")
#: Shown to others as it comes (until you hide them): your milestones.  Every other number: hidden as it comes.
SHOWN_AS_IT_COMES = frozenset({"milestones"})
#: The frames a picture may have: the orbit of your prestige ("crystal", its old name, kept for the settings already
#: saved; the stone hung under it), a plain ring in a gem
#: you have unlocked, or none.
FRAME_STYLES = ("crystal", "gem", "none")


def check_frame(found) -> dict:
    found = found if isinstance(found, dict) else {}
    style = found.get("style") if found.get("style") in FRAME_STYLES else "crystal"
    return {"style": style, "gem": found.get("gem") if found.get("gem") in GEMS else ""}


#: The colours of your profile you may choose: your level bar, your EXP per day chart, your numbers' icons ("" each:
#: as it comes -- your level's colour; the icons, each its own).
COLOUR_PARTS = ("bar", "chart", "icons")


def check_colours(found) -> dict:
    found = found if isinstance(found, dict) else {}
    return {part: found[part].lower() if isinstance(found.get(part), str) and re.fullmatch(r"#[0-9a-fA-F]{6}", found[part]) else ""
            for part in COLOUR_PARTS}
#: The pictures a profile may have, and how big at most (the panel makes them 256 pixels square).
PICTURE_TYPES = {"image/webp": "webp", "image/jpeg": "jpg", "image/png": "png"}
PICTURE_MOST = 200 * 1024
#: A banner across the top of a profile: as a picture, but wider and bigger (the panel makes it 1600 pixels wide at
#: most); how it sits in its frame -- its point kept in view (x, y in per cent) and how far zoomed in (1 to 3).
BANNER_MOST = 500 * 1024
#: A new picture or banner: once every 24 hours each (moved and zoomed, or taken away, any time) -- Sluka social's
#: server kept light.
CHANGE_EVERY_S = 24 * 3600
#: Once Sluka social is online, how often the app sends it your numbers: every two hours; and when the app starts,
#: when Sluka social is opened (no more than once in half an hour) and when the app closes.
SYNC_EVERY_S, SYNC_SOONEST_S = 2 * 3600, 30 * 60
BANNER_FIT = {"x": 50.0, "y": 50.0, "zoom": 1.0}


def check_fit(fit) -> dict:
    """A banner's fit, each part kept within its bounds (and what is not a number: as it comes)."""
    fit = fit if isinstance(fit, dict) else {}
    out = dict(BANNER_FIT)
    for key, low, high in (("x", 0.0, 100.0), ("y", 0.0, 100.0), ("zoom", 1.0, 3.0)):
        value = fit.get(key)
        if isinstance(value, (int, float)) and not isinstance(value, bool) and value == value:
            out[key] = round(min(high, max(low, float(value))), 2)
    return out


def check_picture(data: str, most: int = PICTURE_MOST) -> tuple[str, bytes] | str:
    """A picture sent as a data: URL: (its type, its bytes), or why it is not one to keep."""
    import base64

    head, _, body = str(data or "").partition(",")
    kind = head[5:].split(";")[0] if head.startswith("data:") and head.endswith(";base64") else ""
    if kind not in PICTURE_TYPES:
        return "a PNG, JPEG or WebP picture"
    try:
        raw = base64.b64decode(body, validate=True)
    except ValueError:
        return "not a picture"
    if len(raw) > most:
        return f"at most {most // 1024} KB"
    if not _looks_like(kind, raw):
        return "not a picture"
    return kind, raw


def _looks_like(kind: str, raw: bytes) -> bool:
    """Whether ``raw`` begins as a picture of ``kind`` does."""
    if kind == "image/png":
        return raw.startswith(b"\x89PNG\r\n\x1a\n")
    if kind == "image/jpeg":
        return raw.startswith(b"\xff\xd8\xff")
    return raw[:4] == b"RIFF" and raw[8:12] == b"WEBP"


#: How long Sluka's numbers are kept before they are asked for again.
FRESH_S = 30.0


#: Sluka social's own texts, shipped with the app (app/docs): the community guidelines and the privacy policy.
DOCS = {"community-guidelines": "community-guidelines.txt", "privacy-policy": "privacy-policy.txt"}


def read_doc(name: str) -> dict:
    """One of Sluka social's texts: {"ok", "text"} -- plain text, its headings marked with #, its lists with -."""
    file = DOCS.get(name)
    if file is None:
        return {"ok": False, "error": "no such text"}
    try:
        return {"ok": True, "text": (Path(__file__).resolve().parent.parent / "docs" / file).read_text(encoding="utf-8")}
    except OSError as err:
        return {"ok": False, "error": str(err)}


def terms_version() -> str:
    """The guidelines and the policy as they are now, as a short fingerprint of both: what an acceptance was of (either
    changed: asked again)."""
    import hashlib

    digest = hashlib.sha256()
    for name in sorted(DOCS):
        digest.update(name.encode("ascii") + b"\0" + str(read_doc(name).get("text") or "").encode("utf-8") + b"\0")
    return digest.hexdigest()[:16]


#: The groups' calls, as Sluka social's server answers them (socialpreview.py, for now).
GROUP_CALLS = ("groups", "group", "public-groups", "group-lookup", "group-create", "group-join", "group-cancel", "group-leave",
               "group-answer", "group-remove", "group-change", "preview-reset", "person", "ranking", "report", "group-picture",
               "group-tags", "tag-presets",
               # moderation: your standing and appeal; the moderators' queue, decisions and key; the preview's own try
               "find-groups", "group-banner", "mod-make-key", "mod-review",
               "standing", "mod-state", "appeal", "mod-redeem", "mod-queue", "mod-act", "mod-appeal", "preview-standing")
#: What a suspended or banned account may still do in Sluka social: see why, appeal, read its texts (and, in the preview,
#: let itself back).
WHILE_AWAY = ("profile", "doc", "accept", "standing", "mod-state", "appeal", "preview-standing", "moment")


def _text(args: dict, key: str) -> str:
    value = args.get(key)
    return value if isinstance(value, str) else ""


class Social:
    def __init__(self, config, host, clock=time.time):
        self.config = config
        self.host = host
        self.clock = clock
        self.file = Path(config.data_dir) / "social.json"
        self._lock = threading.Lock()
        self.kept = self._load()
        self._numbers: tuple[float, dict] | None = None
        #: Sluka social's server, stood in for here until there is one (socialpreview.py).
        self.server = Preview(config.data_dir, me=self._me)

    # -------------------------------------------------------------- kept between starts

    def _load(self) -> dict:
        try:
            found = json.loads(self.file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            found = {}
        found = found if isinstance(found, dict) else {}
        public = found.get("public") if isinstance(found.get("public"), dict) else {}
        return {
            "since": float(found["since"]) if isinstance(found.get("since"), (int, float)) else 0.0,
            # Every number hidden from others as it comes: each is shown only where you say so.
            "public": {k: (public.get(k) is not False) if k in SHOWN_AS_IT_COMES else public.get(k) is True for k in STATS},
            "ranked": found.get("ranked") is not False,
            "picture_at": float(found["picture_at"]) if isinstance(found.get("picture_at"), (int, float)) else 0.0,
            "banner_at": float(found["banner_at"]) if isinstance(found.get("banner_at"), (int, float)) else 0.0,
            # The stone set under your picture (one of the gems you have unlocked), and your secret rival.
            "stone": found.get("stone") if found.get("stone") in GEMS else "",
            "rival": found.get("rival") if isinstance(found.get("rival"), dict) else {},
            # The title shown under your name: one of your milestones' ("" none).
            "title": found.get("title") if found.get("title") in {m[0] for m in MILESTONES} | set(SECRET_KEYS) else "",
            # The secret milestones found, and when (kept for good); the frame styles tried (Interior Designer's).
            "secrets": {k: float(v) for k, v in (found.get("secrets") or {}).items() if k in SECRET_KEYS and isinstance(v, (int, float))},
            "frames_tried": sorted({str(f) for f in found.get("frames_tried") or ["crystal"] if str(f) in FRAME_STYLES}),
            # The days you looked at someone else's profile (YYYY-MM-DD, only the days): Detective's.
            "viewed_days": sorted({d for d in found.get("viewed_days") or [] if isinstance(d, str) and len(d) == 10})[-VIEWED_DAYS_KEPT:],
            # Games played with Sluka reading them (playclock.py), in all.
            "played_ms": float(found["played_ms"]) if isinstance(found.get("played_ms"), (int, float)) else 0.0,
            # How your picture and your banner sit in their frames; the colours you chose.
            "picture_fit": check_fit(found.get("picture_fit")),
            "banner_fit": check_fit(found.get("banner_fit")),
            "colours": check_colours(found.get("colours")),
            "frame": check_frame(found.get("frame")),
            # Your acceptance of the guidelines and the policy: of which (their fingerprint), when, and 16 or older said.
            "accepted": found["accepted"] if isinstance(found.get("accepted"), dict) and isinstance(found["accepted"].get("terms"), str)
            else {},
        }

    def _save(self) -> None:
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.file.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.kept, indent=1), encoding="utf-8")
            tmp.replace(self.file)
        except OSError:
            log.exception("social: its settings could not be kept")

    def turned_on(self) -> None:
        """Sluka game & social turned on: from when you are a member, the first time."""
        with self._lock:
            if self.kept["since"]:
                return
            self.kept["since"] = time.time()
        self._save()

    # -------------------------------------------------------------- Sluka's numbers

    def numbers(self, fresh: bool = False) -> dict:
        """Sluka's numbers, as Progress counts them: {"ok", "langs", "name"} or {"ok": False, "error"}."""
        now = time.monotonic()
        with self._lock:
            kept = self._numbers
        if kept and not fresh and now - kept[0] < FRESH_S:
            return kept[1]
        engine = getattr(self.host, "mpv", None)
        if engine is None or not hasattr(engine, "ask"):
            return {"ok": False, "error": "Sluka’s engine is not running here"}
        answer = engine.ask({"t": "social-stats"}, timeout=20.0)
        if answer is None:
            return {"ok": False, "error": "Sluka’s engine did not answer: it may still be starting"}
        if not answer.get("ok"):
            return {"ok": False, "error": str(answer.get("error") or "Sluka’s numbers could not be read")}
        langs = []
        for item in answer.get("langs") or ():
            if not isinstance(item, dict) or not isinstance(item.get("id"), str):
                continue
            recent = {}
            for day, row in (item.get("recent") or {}).items() if isinstance(item.get("recent"), dict) else ():
                if isinstance(day, str) and len(day) == 10 and isinstance(row, list) and 3 <= len(row) <= 5:
                    try:
                        recent[day] = [max(0.0, float(v)) for v in row] + [0.0] * (5 - len(row))
                    except (TypeError, ValueError):
                        continue
            spans = {}
            for name, size in (("weeks", 10), ("months", 7)):
                kept = {}
                found = item.get(name)
                for key, row in found.items() if isinstance(found, dict) else ():
                    if isinstance(key, str) and len(key) == size and isinstance(row, list) and 4 <= len(row) <= 5:
                        try:
                            kept[key] = [max(0.0, float(v)) for v in row] + [0.0] * (5 - len(row))
                        except (TypeError, ValueError):
                            continue
                spans[name] = kept
            langs.append({"id": item["id"], "label": str(item.get("label") or item["id"]), "recent": recent, **spans,
                          **{k: max(0.0, float(item.get(k) or 0)) for k in ("bestRead", "bestListenMs", "bestAnki", "daysActive",
                                                                             "streak", "bestStreak", "comeback", "frenzy")},
                          **{k: max(0.0, float(item.get(k) or 0)) for k in ("read", "listenedMs", "anki", "known", "learnMs", "readMs")},
                          "first": str(item.get("first") or "")})
        got = {"ok": True, "langs": langs, "name": str(answer.get("name") or "")[:40], "licensed": answer.get("licensed") is True}
        with self._lock:
            self._numbers = (now, got)
        return got

    def profile(self, fresh: bool = False) -> dict:
        got = self.numbers(fresh)
        with self._lock:
            kept = json.loads(json.dumps(self.kept))
        terms = terms_version()
        out = {"ok": got.get("ok", False), "preview": True, "since": kept["since"], "public": kept["public"],
               "ranked": kept["ranked"], "stats": list(STATS),
               # Sluka social only once its guidelines and policy are accepted, as they are now (changed: again).
               "accepted": kept["accepted"].get("terms") == terms,
               "terms_changed": bool(kept["accepted"].get("terms")) and kept["accepted"].get("terms") != terms,
               # Your standing (suspended or banned: Sluka social locked, in red), and whether you are a moderator.
               "standing": self.server.standing(self.server.ME), "moderator": self.server.is_moderator(), "lead": self.server.is_lead()}
        if not got.get("ok"):
            out["error"] = got.get("error", "")
            return out
        langs = got["langs"]
        totals = {"read": sum(l["read"] for l in langs), "listen_ms": sum(l["listenedMs"] for l in langs),
                  "anki": sum(l["anki"] for l in langs), "known": sum(l["known"] for l in langs),
                  "learn_ms": sum(l["learnMs"] for l in langs), "read_ms": sum(l.get("readMs", 0) for l in langs)}
        base = exp_of(totals)
        # The secret rival: this week and today, from every language's days; and the EXP its boost brought.
        days: dict[str, list] = {}
        for lang in langs:
            for day, row in lang.get("recent", {}).items():
                have = days.setdefault(day, [0.0] * 5)
                for n in range(5):
                    have[n] += row[n]
        with self._lock:
            rival = Rival(self.kept["rival"], clock=self.clock).update(days, base)
        self._save()
        exp = base + rival["bonus_exp"] + rival["boost"]["now"]
        level = level_of(exp)
        with self._lock:
            history = list((self.kept["rival"] or {}).get("history") or [])
        bests = {"streak": max((l["bestStreak"] for l in langs), default=0), "read": max((l["bestRead"] for l in langs), default=0),
                 "listen_ms": max((l["bestListenMs"] for l in langs), default=0), "anki": max((l["bestAnki"] for l in langs), default=0),
                 # (days learned: the most in one language -- a day in two languages counts once)
                 "days": max((l["daysActive"] for l in langs), default=0),
                 "languages": sum(1 for l in langs if l["daysActive"] > 0),
                 "rivals": sum(1 for h in history if h.get("conquered")) + (1 if rival["conquered"] else 0),
                 # (0.20.6: the longest time away you came back from, in days; a day of both records, after 30 days)
                 "comeback": max((l.get("comeback", 0) for l in langs), default=0),
                 "frenzy": max((l.get("frenzy", 0) for l in langs), default=0),
                 # (your best place in a day's EXP ranking, as the day ended: Sluka social's to say -- the preview's for now)
                 "daily_rank": self.server.best_daily_place(daily_exp(days, self.clock())) if kept["ranked"] else 0,
                 "level": level["level"], "exp": exp, "played_h": kept["played_ms"] / 3_600_000,
                 # (how far all four achievements have gone together: the lowest gem of the four)
                 "balance": min((a["reached"] for a in achievements(totals)), default=0)}
        done = milestones(bests)
        # The secret ones found (the preview: in its first month, as everyone trying it is).
        # (the preview: everyone is in its first month)
        found = secrets(set(kept["secrets"]) | {"old"})
        reached = max((a["reached"] for a in achievements(totals)), default=0)
        out.update({
            "name": got["name"],
            "exp": exp,
            "level": {**level, **badge(level["level"])},
            "totals": {"read": int(totals["read"]), "listen_h": round(totals["listen_ms"] / 3_600_000, 1),
                       "anki": int(totals["anki"]), "known": int(totals["known"]),
                       "learn_h": round(totals["learn_ms"] / 3_600_000, 1)},
            "langs": [{"id": l["id"], "label": l["label"]} for l in langs],
            "first": min((l["first"] for l in langs if l["first"]), default=""),
            "achievements": achievements(totals),
            # Listening against reading, as time spent (Sluka's reading clock: books and its reader) and as EXP.
            "ratio": {"listen_h": round(totals["listen_ms"] / 3_600_000, 1), "read_h": round(totals["read_ms"] / 3_600_000, 1),
                      "listen_exp": int(totals["listen_ms"] / 1000 * EXP["listen_s"]), "read_exp": int(totals["read"] * EXP["read"])},
            "licensed": got.get("licensed", False),
            # (each one's check, first: refused, taken down)
            "picture_review": self._review("picture"), "banner_review": self._review("banner"),
            "picture": self.picture_url(),
            "picture_fit": dict(kept["picture_fit"]),
            "picture_next": kept["picture_at"] + CHANGE_EVERY_S if kept["picture_at"] + CHANGE_EVERY_S > self.clock() else 0,
            "banner_next": kept["banner_at"] + CHANGE_EVERY_S if kept["banner_at"] + CHANGE_EVERY_S > self.clock() else 0,
            "banner": self.banner_url(),
            "banner_fit": dict(kept["banner_fit"]),
            "colours": dict(kept["colours"]),
            # Your picture's frame: a gem ring only in a gem you have unlocked (else, the orbit).
            "frame": kept["frame"] if kept["frame"]["style"] != "gem" or kept["frame"]["gem"] in GEMS[:reached]
            else {"style": "crystal", "gem": ""},
            "exp_base": base,
            "rival": rival,
            # The stone under your picture: one of the gems unlocked in any achievement (ruby in one: any of them).
            "stone": kept["stone"] if kept["stone"] in GEMS[:reached] else "",
            "stones": list(GEMS[:reached]),
            "milestones": done,
            "played_h": round(kept["played_ms"] / 3_600_000, 1),
            # The EXP of each of the last 30 days (others see it while you are on the level ranking).
            "daily_exp": daily_exp(days, self.clock()),
            "history": weeks_and_months(langs),
            "streak": int(max((l["streak"] for l in langs), default=0)),
            "secrets": found,
            "title": kept["title"] if any(m["key"] == kept["title"] and m["got"] for m in done + found) else "",
            "title_text": next((m["title"] for m in done + found if m["key"] == kept["title"] and m["got"]), ""),
        })
        return out

    # -------------------------------------------------------------- your picture (a licence's; kept on this PC for now)

    def _picture_file(self, stem: str = "social-picture") -> Path | None:
        for ext in PICTURE_TYPES.values():
            path = self.file.parent / f"{stem}.{ext}"
            if path.is_file():
                return path
        return None

    def picture_url(self, stem: str = "social-picture") -> str:
        """Your picture (or banner), as a data: URL for the panel ("" where there is none)."""
        import base64

        path = self._picture_file(stem)
        if path is None:
            return ""
        kind = next(k for k, v in PICTURE_TYPES.items() if v == path.suffix[1:])
        try:
            return f"data:{kind};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"
        except OSError:
            return ""

    def set_picture(self, data: str, adult: bool, fit=None) -> dict:
        """A picture for your profile: a licence's, from someone of 18 or more (who says so); small, an image; and how
        it sits in its circle.  Kept on this PC: in Sluka social a moderator says yes to it before others see it."""
        import base64

        numbers = self.numbers()
        if not numbers.get("licensed"):
            return {"ok": False, "error": "a profile picture is for licence holders"}
        if not adult:
            return {"ok": False, "error": "say that you are 18 or older"}
        wait = self._wait("picture")
        if wait:
            return wait
        checked = check_picture(data)
        if isinstance(checked, str):
            return {"ok": False, "error": checked}
        kind, raw = checked
        old = self._picture_file()
        if old is not None:
            old.unlink(missing_ok=True)
        path = self.file.parent / f"social-picture.{PICTURE_TYPES[kind]}"
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        except OSError as err:
            return {"ok": False, "error": str(err)}
        with self._lock:
            self.kept["picture_at"] = self.clock()
            self.kept["picture_fit"] = check_fit(fit)
        self._save()
        self.server.submit("picture", self.server.ME, data=self.picture_url())
        return {"ok": True, "picture": self.picture_url(), "picture_fit": dict(self.kept["picture_fit"]), "review": "open",
                "picture_next": self.kept["picture_at"] + CHANGE_EVERY_S}

    def _wait(self, what: str) -> dict | None:
        """A new picture or banner too soon (once every 24 hours each): when it may be, said."""
        at = self.kept.get(f"{what}_at") or 0
        left = at + CHANGE_EVERY_S - self.clock()
        if at and left > 0:
            hours = max(1, int(-(-left // 3600)))
            return {"ok": False, "error": f"a new {what} once every 24 hours: again in {'an hour' if hours == 1 else f'{hours} hours'}",
                    "next": at + CHANGE_EVERY_S}
        return None

    def _review(self, what: str) -> dict:
        """Your picture's (or banner's) check: waiting, let through, or refused -- refused, it is taken down here too."""
        state = self.server.item_state(what)
        if state and state["status"] == "refused" and self.kept.get(f"{what}_at", 0) <= state["at"]:
            path = self._picture_file(f"social-{what}")
            if path is not None:
                path.unlink(missing_ok=True)
        if not state or not self._picture_file(f"social-{what}") and state["status"] != "refused":
            return {"status": "", "reason": ""}
        return {"status": state["status"], "reason": state["reason"]}

    def set_picture_fit(self, fit) -> dict:
        """How your picture sits in its circle: the point kept in view, how far zoomed in."""
        if self._picture_file() is None:
            return {"ok": False, "error": "there is no picture"}
        with self._lock:
            self.kept["picture_fit"] = check_fit(fit)
        self._save()
        return {"ok": True, "picture_fit": dict(self.kept["picture_fit"])}

    def remove_picture(self) -> dict:
        old = self._picture_file()
        if old is not None:
            old.unlink(missing_ok=True)
        self.server.withdraw("picture", self.server.ME)
        with self._lock:
            self.kept["picture_fit"] = dict(BANNER_FIT)
        self._save()
        return {"ok": True, "picture": ""}

    # -------------------------------------------------------------- your banner (as your picture: a licence's, 18+)

    def banner_url(self) -> str:
        return self.picture_url("social-banner")

    def set_banner(self, data: str, adult: bool, fit=None) -> dict:
        """A banner across the top of your profile: a licence's, from someone of 18 or more (who says so), an image of
        1 MB at most; and how it sits in its frame.  Kept on this PC: in Sluka social a moderator says yes to it
        before others see it."""
        numbers = self.numbers()
        if not numbers.get("licensed"):
            return {"ok": False, "error": "a banner is for licence holders"}
        if not adult:
            return {"ok": False, "error": "say that you are 18 or older"}
        wait = self._wait("banner")
        if wait:
            return wait
        checked = check_picture(data, BANNER_MOST)
        if isinstance(checked, str):
            return {"ok": False, "error": checked}
        kind, raw = checked
        old = self._picture_file("social-banner")
        if old is not None:
            old.unlink(missing_ok=True)
        path = self.file.parent / f"social-banner.{PICTURE_TYPES[kind]}"
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        except OSError as err:
            return {"ok": False, "error": str(err)}
        with self._lock:
            self.kept["banner_fit"] = check_fit(fit)
            self.kept["banner_at"] = self.clock()
        self._save()
        self.server.submit("banner", self.server.ME, data=self.banner_url())
        return {"ok": True, "banner": self.banner_url(), "banner_fit": dict(self.kept["banner_fit"]), "review": "open",
                "banner_next": self.kept["banner_at"] + CHANGE_EVERY_S}

    def set_banner_fit(self, fit) -> dict:
        """How your banner sits in its frame: the point kept in view, how far zoomed in."""
        if self._picture_file("social-banner") is None:
            return {"ok": False, "error": "there is no banner"}
        with self._lock:
            self.kept["banner_fit"] = check_fit(fit)
        self._save()
        return {"ok": True, "banner_fit": dict(self.kept["banner_fit"])}

    def remove_banner(self) -> dict:
        old = self._picture_file("social-banner")
        if old is not None:
            old.unlink(missing_ok=True)
        self.server.withdraw("banner", self.server.ME)
        with self._lock:
            self.kept["banner_fit"] = dict(BANNER_FIT)
        self._save()
        return {"ok": True, "banner": "", "banner_fit": dict(BANNER_FIT)}

    def _me(self) -> dict:
        """You, as the groups' members see you: your name, level and numbers (shown to a group's members only where
        the group asks for that, and you said yes on joining it)."""
        p = self.profile()
        if not p.get("ok"):
            return {"name": "You", "level": 0, "exp": 0, "stats": {}, "ranked": p.get("ranked", True)}
        t = p["totals"]
        return {"name": p.get("name") or "You", "level": p["level"]["level"], "exp": p["exp"], "ranked": p["ranked"],
                "title": p.get("title_text", ""), "stone": p.get("stone", ""), "picture": p.get("picture", ""),
                "picture_fit": p.get("picture_fit", dict(BANNER_FIT)),
                "frame": p.get("frame", {"style": "crystal", "gem": ""}),
                "daily_exp": p.get("daily_exp", []), "history": p.get("history") or {"weeks": [], "months": []},
                "stats": {"read": t["read"], "listen_h": t["listen_h"], "anki": t["anki"], "known": t["known"]}}

    def set_public(self, stat: str, public: bool) -> dict:
        if stat not in STATS:
            return {"ok": False, "error": "no such number"}
        with self._lock:
            self.kept["public"][stat] = bool(public)
        self._save()
        return {"ok": True, "public": dict(self.kept["public"])}

    def set_colour(self, part: str, colour: str) -> dict:
        """One of your profile's colours: "#rrggbb", or "" for as it comes."""
        if part not in COLOUR_PARTS:
            return {"ok": False, "error": "no such part"}
        if colour and not re.fullmatch(r"#[0-9a-fA-F]{6}", colour):
            return {"ok": False, "error": "a colour as #rrggbb"}
        with self._lock:
            self.kept["colours"][part] = colour.lower()
        self._save()
        return {"ok": True, "colours": dict(self.kept["colours"])}

    def accept_terms(self, accept: bool, age16: bool) -> dict:
        """The community guidelines and the privacy policy read and accepted, by someone of 16 or older (who says so):
        kept with when, and which texts they were."""
        if not accept:
            return {"ok": False, "error": "accept the privacy policy and the community guidelines to use Sluka social"}
        if not age16:
            return {"ok": False, "error": "Sluka social is for people aged 16 or older"}
        with self._lock:
            self.kept["accepted"] = {"terms": terms_version(), "at": time.time(), "age16": True}
        self._save()
        return {"ok": True, "accepted": True}

    def set_frame(self, style: str, gem: str = "") -> dict:
        """Your picture's frame: "crystal" (the orbit of your prestige, the stone under it), "gem" (a plain ring in ``gem``, one you
        have unlocked -- none named: the highest), or "none"."""
        if style not in FRAME_STYLES:
            return {"ok": False, "error": "no such frame"}
        if style == "gem":
            stones = self.profile().get("stones", [])
            if not stones:
                return {"ok": False, "error": "a gem you have unlocked"}
            gem = gem or stones[-1]
            if gem not in stones:
                return {"ok": False, "error": "a gem you have unlocked"}
        else:
            gem = gem if gem in GEMS else self.kept["frame"].get("gem", "")
        with self._lock:
            self.kept["frame"] = {"style": style, "gem": gem}
            self.kept["frames_tried"] = sorted(set(self.kept["frames_tried"]) | {style})
            if len(self.kept["frames_tried"]) >= FRAMES_TRIED_FOR:
                self.kept["secrets"].setdefault("interior-designer", self.clock())
        self._save()
        return {"ok": True, "frame": dict(self.kept["frame"])}

    def set_stone(self, gem: str) -> dict:
        """The stone set under your picture: none, or a gem you have unlocked."""
        if gem:
            p = self.profile()
            if gem not in p.get("stones", []):
                return {"ok": False, "error": "a stone you have unlocked"}
        with self._lock:
            self.kept["stone"] = gem
        self._save()
        return {"ok": True, "stone": gem}

    def add_played(self, ms: float) -> None:
        """Time a game was played with Sluka reading it (playclock.py): for the milestones of games played."""
        if not ms or ms <= 0:
            return
        with self._lock:
            self.kept["played_ms"] = float(self.kept.get("played_ms") or 0) + min(float(ms), 10 * 60_000)
        self._save()

    def set_title(self, key: str) -> dict:
        """The title shown under your name: none, or one of the milestones you have."""
        if key:
            p = self.profile()
            if not any(m["key"] == key and m["got"] for m in p.get("milestones", []) + p.get("secrets", [])):
                return {"ok": False, "error": "a title you have earned"}
        with self._lock:
            self.kept["title"] = key
        self._save()
        return {"ok": True, "title": key}

    def viewed_profile(self) -> None:
        """Someone else's profile looked at, today: the day kept (only the day) -- Detective's."""
        day = time.strftime("%Y-%m-%d", time.localtime(self.clock()))
        with self._lock:
            if day in self.kept["viewed_days"]:
                return
            self.kept["viewed_days"] = sorted(set(self.kept["viewed_days"]) | {day})[-VIEWED_DAYS_KEPT:]
            if days_in_a_row(self.kept["viewed_days"]) >= DETECTIVE_DAYS:
                self.kept["secrets"].setdefault("detective", self.clock())
        self._save()

    def moment(self, name: str) -> dict:
        """Something a page says happened just now (``MOMENTS``): a secret milestone found, where it is one -- the hours by
        this app's own clock.  Says nothing of what was found (the page never learns it); nothing kept before Sluka social
        is first turned on."""
        if name not in MOMENTS:
            return {"ok": False, "error": "no such moment"}
        if not self.kept["since"]:
            return {"ok": True}           # (Sluka social never turned on: nothing kept)
        hour = time.localtime(self.clock()).tm_hour
        found = []
        if name == "anki-lookup":
            found.append("card-whisperer")
        if name == "mpv-lookup":
            found.append("projectionist")
        if name in ("mpv-lookup", "mpv-watch") and MIDNIGHT_HOURS[0] <= hour < MIDNIGHT_HOURS[1]:
            found.append("midnight-showing")
        if NIGHT_OWL_HOURS[0] <= hour < NIGHT_OWL_HOURS[1]:
            found.append("night-owl")
        new = [k for k in found if k not in self.kept["secrets"]]
        if new:
            with self._lock:
                for key in new:
                    self.kept["secrets"].setdefault(key, self.clock())
            self._save()
        return {"ok": True}

    def set_ranked(self, ranked: bool) -> dict:
        with self._lock:
            self.kept["ranked"] = bool(ranked)
        self._save()
        return {"ok": True, "ranked": self.kept["ranked"]}

    def _group_call(self, name: str, args: dict) -> dict:
        server = self.server
        gid = _text(args, "id")
        if name not in WHILE_AWAY and server.standing(server.ME)["state"] != "ok":
            return {"ok": False, "error": "Sluka social is suspended or banned for this account", "away": True}
        if name == "standing":
            return server.standing(server.ME)
        if name == "mod-state":
            return {"ok": True, "standing": server.standing(server.ME), "moderator": server.is_moderator(), "lead": server.is_lead()}
        if name == "mod-review":
            return server.review(_text(args, "id"), args.get("ok") is True, _text(args, "reason"))
        if name == "mod-make-key":
            return server.make_key()
        if name == "find-groups":
            tags = args.get("tags")
            return server.find_groups(_text(args, "query"), tags if isinstance(tags, list) else [], _text(args, "sort"))
        if name == "group-banner":
            data = _text(args, "data")
            if data:
                # A group's banner: its maker's licence's, from someone of 18 or more -- as its picture.
                if not self.numbers().get("licensed"):
                    return {"ok": False, "error": "a group banner is for licence holders"}
                if args.get("adult") is not True:
                    return {"ok": False, "error": "say that you are 18 or older"}
                checked = check_picture(data, BANNER_MOST)
                if isinstance(checked, str):
                    return {"ok": False, "error": checked}
            return server.set_banner(gid, data)
        if name == "appeal":
            return server.appeal(_text(args, "text"))
        if name == "mod-redeem":
            return server.redeem(_text(args, "key"))
        if name == "mod-queue":
            return server.queue()
        if name == "mod-act":
            return server.act(_text(args, "target"), _text(args, "action"), _text(args, "reason"), args.get("days"), _text(args, "report"))
        if name == "mod-appeal":
            return server.answer_appeal(_text(args, "id"), args.get("lift") is True, _text(args, "answer"))
        if name == "preview-standing":
            return server.preview_standing(_text(args, "kind"), args.get("days"), _text(args, "reason"))
        if name == "groups":
            return server.groups()
        if name == "group":
            return server.group(gid)
        if name == "public-groups":
            return server.public_groups()
        if name == "group-lookup":
            return server.lookup(_text(args, "code"))
        if name == "group-create":
            tags = args.get("tags")
            return server.create(_text(args, "name"), args.get("public") is True, _text(args, "join"), args.get("size"),
                                 args.get("share") is True, tags if isinstance(tags, list) else [])
        if name == "group-join":
            return server.join(gid, _text(args, "code"), args.get("shares") is True)
        if name == "group-cancel":
            return server.cancel(gid)
        if name == "group-leave":
            return server.leave(gid)
        if name == "group-answer":
            return server.answer(gid, _text(args, "user"), args.get("yes") is True)
        if name == "group-remove":
            return server.remove(gid, _text(args, "user"))
        if name == "person":
            got = server.person(_text(args, "id"))
            if got.get("ok"):
                self.viewed_profile()
            return got
        if name == "ranking":
            return server.ranking(_text(args, "period") or "all")
        if name == "report":
            # (who may report -- a licence holder -- is the server's to know once there are accounts: 0.18.3)
            return server.report(_text(args, "id"), _text(args, "reason"))
        if name == "tag-presets":
            return server.tag_presets()
        if name == "group-tags":
            tags = args.get("tags")
            return server.set_tags(gid, tags if isinstance(tags, list) else [])
        if name == "group-picture":
            data = _text(args, "data")
            if data:
                # A group's picture is its maker's licence's, from someone of 18 or more: as a profile's.
                if not self.numbers().get("licensed"):
                    return {"ok": False, "error": "a group picture is for licence holders"}
                if args.get("adult") is not True:
                    return {"ok": False, "error": "say that you are 18 or older"}
                checked = check_picture(data)
                if isinstance(checked, str):
                    return {"ok": False, "error": checked}
            return server.set_picture(gid, data)
        if name == "group-change":
            return server.change(gid, args.get("size"), args.get("join") if isinstance(args.get("join"), str) else None)
        return server.reset()


    # -------------------------------------------------------------- the app's calls (social/...)

    def api(self, name: str, req: Request, respond) -> None:
        try:
            args = json.loads(req.body or b"{}") if req.method == "POST" else {}
        except ValueError:
            respond(error_response(400, "not JSON"))
            return
        args = args if isinstance(args, dict) else {}
        if name not in WHILE_AWAY and name not in GROUP_CALLS and self.server.standing(self.server.ME)["state"] != "ok":
            respond(json_response({"ok": False, "error": "Sluka social is suspended or banned for this account", "away": True}))
            return
        if name == "profile":
            self.turned_on()
            result = self.profile(fresh=bool(args.get("fresh")))
        elif name == "public":
            result = self.set_public(str(args.get("stat") or ""), args.get("public") is True)
        elif name == "ranked":
            result = self.set_ranked(args.get("ranked") is True)
        elif name == "stone":
            gem = args.get("gem") if isinstance(args.get("gem"), str) else ""
            result = self.set_stone(gem if gem in GEMS or not gem else "?")
        elif name == "doc":
            result = read_doc(_text(args, "name"))
        elif name == "moment":
            result = self.moment(_text(args, "name"))
        elif name == "title":
            result = self.set_title(args.get("key") if isinstance(args.get("key"), str) else "")
        elif name == "picture":
            result = self.set_picture(args.get("data") if isinstance(args.get("data"), str) else "", args.get("adult") is True,
                                      args.get("fit"))
        elif name == "picture-fit":
            result = self.set_picture_fit(args.get("fit"))
        elif name == "picture-remove":
            result = self.remove_picture()
        elif name == "banner":
            result = self.set_banner(args.get("data") if isinstance(args.get("data"), str) else "", args.get("adult") is True,
                                     args.get("fit"))
        elif name == "banner-fit":
            result = self.set_banner_fit(args.get("fit"))
        elif name == "banner-remove":
            result = self.remove_banner()
        elif name == "accept":
            result = self.accept_terms(args.get("accept") is True, args.get("age16") is True)
        elif name == "frame":
            result = self.set_frame(_text(args, "style"), _text(args, "gem"))
        elif name == "colours":
            result = self.set_colour(_text(args, "part"), _text(args, "colour"))
        elif name in GROUP_CALLS:
            result = self._group_call(name, args)
        else:
            respond(error_response(404, "no such social call"))
            return
        respond(json_response(result))

