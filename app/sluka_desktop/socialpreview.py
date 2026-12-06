# SPDX-License-Identifier: LicenseRef-Sluka
# Copyright (c) 2026 Sluka. Part of Sluka Desktop; see LICENSE.txt.
"""
Sluka social's server, stood in for on this PC: the preview.

Until Sluka social is online, what it will hold -- groups, their members,
their requests -- is held here, in data\\social-preview.json, with a few
made-up people and groups to try it with.  Nothing is sent anywhere.  The
calls are the ones the server will answer (social.py passes them on), so
that the server, when there is one, takes this module's place and the side
panel does not change.

Groups, as Sluka social has them:

  - made by anyone; their name waits for a moderator's yes before others
    see it (in the preview it is let through at once, and says so);
  - public -- shown on their members' profiles -- or private, joined with
    their code alone;
  - a public group is joined at once, or on request, the maker letting
    each one in;
  - 2 to 40 members, as the maker sets it (never below how many there are);
  - and, where the maker asks for it when making it, its members' numbers
    shown to one another: each member says yes to that on joining.

The maker may let people in, turn them away, and take members out; leaving,
the group goes to the member who has been in it longest, and a group left
empty is no more.

People: a profile shows its level always, and each of its numbers, its
achievements and its languages only where its owner shows them; and the
public groups they are in.  Anyone with a licence may report a profile,
saying why: the reports go to Sluka social's moderators, and five people's
reports hide its picture for a month.  The level ranking: everyone who has
not left it, by EXP.
"""

from __future__ import annotations

import json
import logging
import secrets
import threading
import time
from pathlib import Path

log = logging.getLogger(__name__)

#: A group's size: at least 2, at most 40.
SIZE_MIN, SIZE_MOST = 2, 40
#: A group's name: 3 to 40 letters.
NAME_MIN, NAME_MOST = 3, 40
#: How many groups one person may be in.
GROUPS_MOST = 20
#: A group's tags: five at most -- Sluka's own (at once), or the maker's own words (once a moderator says yes).
TAGS_MOST = 5
TAG_MOST = 20
PRESET_TAGS = {
    # (every language Sluka teaches: its Settings, Languages I'm learning)
    "Languages": ("Chinese", "Cantonese", "Japanese", "Korean", "Thai", "Italian", "French", "Spanish", "Portuguese", "German", "Dutch",
                  "Swedish", "Danish", "Norwegian", "Polish", "Turkish", "Indonesian", "Finnish", "Greek", "Russian", "Ukrainian", "English",
                  "Vietnamese", "Arabic"),
    "Media": ("Books", "Manga", "Light novels", "Visual novels", "Anime", "Games", "Movies", "TV & drama", "YouTube", "Podcasts",
              "Music", "News"),
    "Level": ("Beginners", "Intermediate", "Advanced"),
}
PRESETS = {t.lower(): t for group in PRESET_TAGS.values() for t in group}

#: The letters of a code: none that read like another (no 0/O, 1/I/L).
CODE_LETTERS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
#: In the preview, a request to a made-up group is answered after this long.
ANSWER_S = 3.0

#: The made-up people of the preview: their numbers, what of them they show, their languages, since when.
_DAY = 86400
PEOPLE = {
    "u-mika": {"title": "Bookworm", "stone": "emerald", "name": "Mika", "stats": {"read": 210_400, "listen_h": 96.0, "anki": 8_120, "known": 4_310},
               "public": {"read", "listen", "known", "achievements", "milestones", "languages"}, "langs": ["Japanese"], "days": 300},
    "u-tomas": {"title": "Sluka Enthusiast", "stone": "sapphire", "name": "Tomas", "stats": {"read": 980_000, "listen_h": 410.5, "anki": 22_900, "known": 9_870},
                "public": {"read", "anki", "achievements", "milestones", "languages"}, "langs": ["Japanese", "Spanish"], "days": 700},
    "u-sora": {"name": "Sora", "stats": {"read": 18_200, "listen_h": 12.5, "anki": 900, "known": 640},
               "public": {"milestones"}, "langs": ["Korean"], "days": 40,
               # four people reported Sora already: a fifth hides Sora's picture for a month
               "reports": 4},
    "u-lena": {"title": "Unbreakable", "stone": "ruby", "name": "Lena", "stats": {"read": 2_400_000, "listen_h": 1_280.0, "anki": 61_000, "known": 15_400},
               "public": {"read", "listen", "anki", "known", "learn", "ratio", "achievements", "milestones", "languages"},
               "langs": ["Japanese", "Chinese", "Korean"], "days": 1500},
    "u-kenji": {"stone": "gold", "name": "Kenji", "stats": {"read": 120_000, "listen_h": 60.0, "anki": 3_400, "known": 2_100},
                # (keeps the milestones private: their tab, a lock)
                "public": {"achievements"}, "langs": ["Japanese"], "days": 200},
    # Every prestige (X, past level 1000: the whole wreath and the jewelled crown), the top colour (red, the 90s), ruby in
    # all four achievements, its stone and its title -- everything there is, to see how it looks.
    "u-hana": {"title": "Grand Master", "stone": "ruby", "name": "Hana",
               "stats": {"read": 17_500_000, "listen_h": 10_500.0, "anki": 1_050_000, "known": 80_000},
               "public": {"read", "listen", "anki", "known", "learn", "ratio", "achievements", "milestones", "languages"},
               "langs": ["Japanese", "Chinese", "Korean", "Cantonese"], "days": 2400},
    # (on the ranking alone)
    "u-ines": {"title": "Polyglot", "frame": {"style": "gem", "gem": "gold"}, "name": "Inês", "stats": {"read": 640_000, "listen_h": 220.0, "anki": 15_000, "known": 7_200},
               "public": {"read", "milestones", "languages"}, "langs": ["French", "Italian"], "days": 420},
    "u-yuki": {"frame": {"style": "none", "gem": ""}, "name": "Yuki", "stats": {"read": 60_000, "listen_h": 30.0, "anki": 2_000, "known": 1_400},
               "public": {"milestones", "languages"}, "langs": ["English"], "days": 90},
    "u-arjun": {"title": "Audiophile", "stone": "diamond", "name": "Arjun", "stats": {"read": 1_500_000, "listen_h": 600.0, "anki": 30_000, "known": 11_000},
                "public": {"read", "listen", "achievements", "milestones"}, "langs": ["German", "Japanese"], "days": 900},
}
#: The secret milestones some made-up people have found (the keys of social.py's SECRETS).
SECRETS_FOUND = {"u-lena": {"detective", "old", "night-owl"}, "u-hana": {"old", "projectionist", "card-whisperer", "midnight-showing"},
                 "u-mika": {"detective", "interior-designer"}}
#: How many people's reports hide a profile's picture, and for how long.
REPORTS_HIDE, HIDE_S = 5, 30 * _DAY
#: A report's reason: this long at least, and at most.
REASON_MIN, REASON_MOST = 5, 500
#: A new picture or banner (a profile's, a group's): once every 24 hours each -- moving and zooming it, any time;
#: taking it away, any time (which does not start the 24 hours again).
CHANGE_EVERY_S = 24 * 3600
#: Moderation: a suspension's days (any number, a moderator says how many); an appeal's length; how long the
#: moderators' log is kept (a year: what was done, to whom, why -- nothing more).
SUSPEND_MOST = 3650
APPEAL_MIN, APPEAL_MOST = 10, 1000
LOG_KEPT_S = 365 * _DAY
#: The one-time keys that make a moderator: made by Sluka's owner (``sluka moderator-key``), kept as their SHA-256
#: only, in this file beside the preview's (read when a key is given, never written by the app but to mark it used).
MOD_KEYS = "social-moderator-keys.json"


def _png(width: int, height: int, colour) -> bytes:
    """A small PNG: ``colour(x, y)`` -> (r, g, b) each pixel (the preview's made-up pictures)."""
    import struct
    import zlib

    rows = b"".join(b"\0" + bytes(c for x in range(width) for c in colour(x, y)) for y in range(height))

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


def _made_up_picture() -> str:
    import base64

    png = _png(64, 64, lambda x, y: (40 + x * 3, 90 + y * 2, 200 - x * 2) if (x - 32) ** 2 + (y - 26) ** 2 > 140 else (250, 214, 120))
    return "data:image/png;base64," + base64.b64encode(png).decode("ascii")


def _seed_queue(now: float) -> list[dict]:
    """What waits for a moderator's yes in the preview, as it comes: a group's name, a tag of its own, a picture."""
    return [
        {"id": "q-seed-1", "kind": "group-name", "uid": "u-yuki", "gid": "g-owls", "text": "Night owls kanji", "data": "", "at": now - 3 * 3600,
         "status": "open"},
        {"id": "q-seed-2", "kind": "tag", "uid": "u-mika", "gid": "g-night", "text": "JLPT N2", "data": "", "at": now - 9 * 3600,
         "status": "open"},
        {"id": "q-seed-3", "kind": "group-picture", "uid": "u-arjun", "gid": "g-vn", "text": "", "data": _made_up_picture(),
         "at": now - 26 * 3600, "status": "open"},
    ]


def _seed_mod(now: float) -> dict:
    """Moderation as it comes in the preview: two made-up reports waiting, three things waiting for a yes, nobody suspended."""
    return {"moderators": [], "leads": [], "queue": _seed_queue(now), "reports": [
        {"id": "r-seed-1", "target": "u-sora", "what": "picture", "reason": "Its picture is a photo of someone else, taken from their page.",
         "by": "u-mika", "at": now - 2 * _DAY, "status": "open"},
        {"id": "r-seed-2", "target": "u-yuki", "what": "profile", "reason": "Keeps messaging a member of Kanji a day after being asked to stop.",
         "by": "u-tomas", "at": now - 5 * 3600, "status": "open"},
    ], "bans": {}, "appeals": [], "log": []}


def key_hash(key: str) -> str:
    import hashlib

    return hashlib.sha256("".join(str(key or "").upper().split()).replace("-", "").encode("utf-8")).hexdigest()


def make_key() -> str:
    """A one-time moderator key: 20 letters of CODE_LETTERS, in fives."""
    raw = "".join(secrets.choice(CODE_LETTERS) for _ in range(20))
    return "-".join(raw[i:i + 5] for i in range(0, 20, 5))


def add_key(data_dir, key: str, lead: bool = False) -> Path:
    """A key's hash added to the keys' file in ``data_dir`` (the owner's tool): ``lead``, the moderator it makes may
    make keys too (for moderators who may not)."""
    path = Path(data_dir) / MOD_KEYS
    try:
        found = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        found = {}
    keys = found.get("keys") if isinstance(found, dict) and isinstance(found.get("keys"), list) else []
    keys.append({"hash": key_hash(key), "made": time.time(), "used": False, "lead": bool(lead)})
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"keys": keys}, indent=1), encoding="utf-8")
    return path


#: A made-up person's time spent learning: their hours listened, and as much again and more (reading, Anki).
LEARN_PER_LISTEN = 1.8


def _made_up_days(uid: str, exp: int, days: int, now: float, stats: dict | None = None) -> list[dict]:
    """A made-up person's last 30 days of EXP: about their average day, some days off -- and, from their ``stats``, each
    day's words read and hours listened, in the shares of their EXP that reading and listening make."""
    import random
    from datetime import datetime, timedelta

    rng = random.Random(uid)
    average = exp / max(1, days)
    today = datetime.fromtimestamp(now).date()
    out = []
    for n in range(29, -1, -1):
        off = rng.random() < 0.18
        out.append({"day": (today - timedelta(days=n)).isoformat(), "exp": 0 if off else int(average * rng.uniform(0.35, 1.9))})
    if stats and exp:
        read_share = stats.get("read", 0) * 25 / exp
        listen_share = stats.get("listen_h", 0) * 3600 / exp
        for d in out:
            d["read"] = int(d["exp"] * read_share / 25)
            d["listen_h"] = round(d["exp"] * listen_share / 3600, 2)
            d["learn_h"] = round(d["listen_h"] * LEARN_PER_LISTEN, 2)
    return out


def _made_up_history(uid: str, exp: int, days: int, now: float, stats: dict) -> dict:
    """A made-up person's every week (its Monday) and month since they began: about their average, some weeks quiet --
    words read and hours listened in the shares of their EXP that reading and listening make."""
    import random
    from datetime import date, datetime, timedelta

    rng = random.Random(f"{uid}-history")
    per_day = exp / max(1, days)
    read_share = stats.get("read", 0) * 25 / exp if exp else 0
    listen_share = stats.get("listen_h", 0) * 3600 / exp if exp else 0
    today = datetime.fromtimestamp(now).date()
    start = today - timedelta(days=max(1, days) - 1)

    def entry(key, n_days):
        e = int(per_day * n_days * rng.uniform(0.45, 1.55))
        listen = round(e * listen_share / 3600, 2)
        return {"day": key, "exp": e, "read": int(e * read_share / 25), "listen_h": listen, "learn_h": round(listen * LEARN_PER_LISTEN, 2)}

    weeks = []
    monday = start - timedelta(days=start.weekday())
    while monday <= today:
        weeks.append(entry(monday.isoformat(), 7))
        monday += timedelta(days=7)
    months = []
    month = date(start.year, start.month, 1)
    while month <= today:
        months.append(entry(month.isoformat()[:7], 30))
        month = date(month.year + (month.month == 12), month.month % 12 + 1, 1)
    return {"weeks": weeks, "months": months}


def _made_up_bests(uid: str, stats: dict, days: int, langs: int) -> dict:
    """A made-up person's bests, for their milestones: about what their numbers and their days would give."""
    import random

    from . import social

    rng = random.Random(uid + ":bests")
    nums = _numbers(stats)
    achieved = social.achievements({"read": stats.get("read", 0), "listen_ms": stats.get("listen_h", 0) * 3_600_000,
                                    "anki": stats.get("anki", 0), "known": stats.get("known", 0)})
    per_day = max(1, int(days * 0.7))
    return {"streak": min(days, int(days * rng.uniform(0.08, 0.4))), "read": stats.get("read", 0) / per_day * rng.uniform(2.5, 5),
            "listen_ms": stats.get("listen_h", 0) / per_day * 3_600_000 * rng.uniform(2.5, 5),
            "anki": stats.get("anki", 0) / per_day * rng.uniform(2, 4), "days": per_day, "languages": langs,
            "rivals": int(days / 7 * rng.uniform(0.05, 0.4)), "level": nums["level"], "exp": nums["exp"],
            "played_h": rng.choice((0, 0, 2.5, 12, 60)), "balance": min(a["reached"] for a in achieved),
            "comeback": rng.choice((0, 0, 0, 45)), "frenzy": int(days > 60 and rng.random() < 0.4),
            "daily_rank": rng.choice((0, 2, 4, 9, 18))}


def _numbers(stats: dict) -> dict:
    """A made-up person's EXP and level, as social.py works them out for anyone."""
    from . import social

    exp = social.exp_of({"read": stats.get("read", 0), "listen_ms": stats.get("listen_h", 0) * 3_600_000,
                         "anki": stats.get("anki", 0), "known": stats.get("known", 0)})
    return {"exp": exp, "level": social.level_of(exp)["level"]}


#: The level ranking's spans: EXP gained in the last day, 7 days, 30 days, 6 months, year -- or in all.
RANK_PERIODS = ("1d", "7d", "30d", "6m", "1y", "all")


def _gained(period: str, days: list[dict], months: list[dict]) -> int:
    """EXP gained in a span: the last days' (1, 7, 30), or the last months' (6, 12; this month's whole so far)."""
    if period in ("1d", "7d", "30d"):
        n = {"1d": 1, "7d": 7, "30d": 30}[period]
        return int(sum(d.get("exp", 0) for d in days[-n:]))
    n = 6 if period == "6m" else 12
    return int(sum(m.get("exp", 0) for m in months[-n:]))


def _hours(seconds: float) -> str:
    h = max(1, int(-(-seconds // 3600)))
    return "an hour" if h == 1 else f"{h} hours"


def _code() -> str:
    raw = "".join(secrets.choice(CODE_LETTERS) for _ in range(8))
    return f"{raw[:4]}-{raw[4:]}"


def clean_tags(tags) -> list[dict] | str:
    """Tags as a group keeps them: [{"text", "preset", "ok"}] -- Sluka's own as they are spelt, your own words held for a
    moderator's yes -- or why they cannot be."""
    out: list[dict] = []
    for tag in tags or []:
        text = " ".join(str(tag.get("text") if isinstance(tag, dict) else tag or "").split())
        if not text:
            continue
        preset = PRESETS.get(text.lower())
        if preset is None and not 2 <= len(text) <= TAG_MOST:
            return f"a tag of your own is 2 to {TAG_MOST} letters"
        if any(t["text"].lower() == text.lower() for t in out):
            continue
        out.append({"text": preset or text, "preset": preset is not None, "ok": preset is not None})
    if len(out) > TAGS_MOST:
        return f"{TAGS_MOST} tags at most"
    return out


def _seed() -> dict:
    now = time.time()
    day = 86400
    return {"groups": {
        "g-kanji": {"id": "g-kanji", "name": "Kanji a day", "public": True, "join": "open", "size": 40, "share": False,
                    "tags": clean_tags(["Japanese", "Beginners"]),
                    "code": "KANJ-1DAY", "owner": "u-lena", "name_ok": True, "made": now - 90 * day,
                    "members": [{"id": "u-lena", "since": now - 90 * day}, {"id": "u-tomas", "since": now - 60 * day},
                                {"id": "u-sora", "since": now - 3 * day}], "requests": []},
        "g-night": {"id": "g-night", "name": "Late-night readers", "public": True, "join": "request", "size": 12, "share": True,
                    "tags": clean_tags(["Books", "Light novels", "Japanese", "JLPT N2"]),
                    "code": "NGHT-RDRS", "owner": "u-mika", "name_ok": True, "made": now - 40 * day,
                    "members": [{"id": "u-mika", "since": now - 40 * day}, {"id": "u-kenji", "since": now - 20 * day}],
                    "requests": []},
        "g-study": {"id": "g-study", "name": "Study buddies", "public": False, "join": "code", "size": 6, "share": True,
                    "tags": clean_tags(["Japanese", "Anime"]),
                    "code": "STDY-BDDS", "owner": "u-kenji", "name_ok": True, "made": now - 10 * day,
                    "members": [{"id": "u-kenji", "since": now - 10 * day}, {"id": "u-tomas", "since": now - 9 * day}],
                    "requests": []},
        **_more_groups(now),
    }, "mod": _seed_mod(now)}


def _more_groups(now: float) -> dict:
    """A few more of the preview's made-up public groups, to look through."""
    day = 86400
    def group(gid, name, join, size, tags, owner, members, age):
        return {gid: {"id": gid, "name": name, "public": True, "join": join, "size": size, "share": False, "tags": clean_tags(tags),
                      "code": _code(), "owner": owner, "name_ok": True, "made": now - age * day,
                      "members": [{"id": m, "since": now - (age - i) * day} for i, m in enumerate(members)], "requests": []}}
    return {**group("g-vn", "Visual novel nook", "open", 30, ["Japanese", "Visual novels", "Intermediate"], "u-arjun",
                    ["u-arjun", "u-ines", "u-mika", "u-hana"], 120),
            **group("g-hangul", "Hangul hangout", "request", 20, ["Korean", "Beginners"], "u-ines", ["u-ines", "u-yuki"], 30),
            **group("g-pods", "Podcast walkers", "open", 40, ["Spanish", "Podcasts", "Advanced"], "u-tomas", ["u-tomas", "u-arjun", "u-lena"], 75),
            **group("g-manga", "Manga mornings", "open", 25, ["Japanese", "Manga", "Beginners"], "u-hana", ["u-hana", "u-sora", "u-kenji",
                    "u-yuki", "u-mika"], 200),
            # (its name waiting for a moderator's yes: not found until then)
            **{gid: dict(g, name_ok=False) for gid, g in group("g-owls", "Night owls kanji", "open", 20, ["Japanese"], "u-yuki",
                                                               ["u-yuki"], 1).items()}}


class Preview:
    """The preview's server: groups, for ``me`` (this PC's person), with made-up people in them."""

    ME = "me"

    def __init__(self, data_dir, me=None, clock=time.time):
        self.file = Path(data_dir) / "social-preview.json"
        #: () -> {"name", "level", "stats"}: this PC's person, as their profile has them (social.py).
        self.me = me or (lambda: {"name": "You", "level": 0, "stats": {}})
        self.clock = clock
        self._lock = threading.RLock()
        self.data = self._load()

    # -------------------------------------------------------------- kept between starts

    def _load(self) -> dict:
        try:
            found = json.loads(self.file.read_text(encoding="utf-8"))
            if isinstance(found, dict) and isinstance(found.get("groups"), dict):
                if not isinstance(found.get("mod"), dict):
                    found["mod"] = _seed_mod(time.time())
                for gid, g in _more_groups(time.time()).items():
                    found["groups"].setdefault(gid, g)
                found["mod"].setdefault("leads", [])
                if "queue" not in found["mod"]:
                    found["mod"]["queue"] = _seed_queue(time.time())
                return found
        except (OSError, ValueError):
            pass
        return _seed()

    def _save(self) -> None:
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.file.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=1), encoding="utf-8")
            tmp.replace(self.file)
        except OSError:
            log.exception("social preview: its groups could not be kept")

    def reset(self) -> dict:
        """The preview as it came: its made-up groups, and none of yours (moderation kept: who is a moderator)."""
        with self._lock:
            mods = list(self.data.get("mod", {}).get("moderators", []))
            self.data = _seed()
            self.data["mod"]["moderators"] = mods
            self._save()
        return {"ok": True}

    # -------------------------------------------------------------- people

    def _person(self, uid: str) -> dict:
        if uid == self.ME:
            me = self.me()
            return {"id": uid, "name": me.get("name") or "You", "level": int(me.get("level") or 0), "stats": me.get("stats") or {},
                    "you": True, "picture": me.get("picture", ""), "picture_fit": me.get("picture_fit"), "stone": me.get("stone", ""),
                    "frame": me.get("frame")}
        p = PEOPLE.get(uid, {"name": "Someone", "stats": {}})
        return {"id": uid, "name": p["name"], "level": _numbers(p["stats"])["level"], "stats": p["stats"], "picture": "",
                "stone": p.get("stone", ""), "frame": p.get("frame")}

    def _answer_requests(self) -> None:
        """In the preview, the made-up makers let you in after a moment."""
        now = self.clock()
        changed = False
        for g in self.data["groups"].values():
            if g["owner"] == self.ME:
                continue
            for r in list(g["requests"]):
                if r["id"] == self.ME and now - r["at"] >= ANSWER_S:
                    g["requests"].remove(r)
                    if len(g["members"]) < g["size"]:
                        g["members"].append({"id": self.ME, "since": now, "shares": r.get("shares", False)})
                    changed = True
        if changed:
            self._save()

    # -------------------------------------------------------------- what the panel shows

    def _view(self, g: dict) -> dict:
        """A group as ``me`` sees it."""
        mine = any(m["id"] == self.ME for m in g["members"])
        owner = g["owner"] == self.ME
        members = []
        for m in sorted(g["members"], key=lambda m: m["since"]):
            if m["id"] != self.ME and self._away(m["id"]):
                continue  # (suspended or banned: out of sight)
            person = self._person(m["id"])
            row = {"id": m["id"], "name": person["name"], "level": person["level"], "since": m["since"],
                   "owner": m["id"] == g["owner"], "you": m["id"] == self.ME,
                   # (their picture in its frame, as on the ranking)
                   "picture": person.get("picture", ""), "picture_fit": person.get("picture_fit"), "stone": person.get("stone", ""),
                   "frame": person.get("frame") or {"style": "crystal", "gem": ""}}
            # Numbers shown to one another only in a group that asks for it, and only to its members.
            if g["share"] and mine:
                row["stats"] = person["stats"]
            members.append(row)
        # (its name, once a moderator has said yes to it -- "New group" to others until then)
        out = {"id": g["id"], "name": g["name"] if g.get("name_ok", True) or owner else "New group", "public": g["public"], "join": g["join"], "size": g["size"], "share": g["share"],
               "count": len(g["members"]), "owner": owner, "member": mine, "name_ok": g.get("name_ok", True),
               "pending": any(r["id"] == self.ME for r in g["requests"]), "made": g["made"],
               # Its tags: others see those a moderator has let through; its maker sees all, the held ones marked.
               "tags": [dict(t) for t in g.get("tags", []) if t["ok"] or owner],
               # Its picture: in Sluka social a moderator says yes to it first; in the preview, its maker sees it.
               "picture": g.get("picture", "") if (owner or g.get("picture_ok")) else "",
               "picture_ok": bool(g.get("picture_ok")),
               "banner": g.get("banner", "") if (owner or g.get("banner_ok")) else "", "banner_ok": bool(g.get("banner_ok"))}
        if owner:
            # When its picture and banner may be changed again; what a moderator said no to.
            now = self.clock()
            for field in ("picture", "banner"):
                at = g.get(f"{field}_at", 0) + CHANGE_EVERY_S
                out[f"{field}_next"] = at if at > now else 0
            out["refused"] = [dict(r) for r in g.get("refused", [])][-5:]
        if mine:
            out["members"] = members
            out["code"] = g["code"]
            if g["share"]:
                out["stats"] = self._group_stats(members)
        if owner:
            out["requests"] = [{"id": r["id"], "name": self._person(r["id"])["name"], "level": self._person(r["id"])["level"],
                                "at": r["at"]} for r in g["requests"]]
        return out

    def groups(self) -> dict:
        """Your groups, and those you asked to join."""
        with self._lock:
            self._answer_requests()
            mine = [self._view(g) for g in self.data["groups"].values()
                    if any(m["id"] == self.ME for m in g["members"]) or any(r["id"] == self.ME for r in g["requests"])]
        mine.sort(key=lambda g: (not g["member"], g["name"].lower()))
        return {"ok": True, "groups": mine, "most": GROUPS_MOST, "preview": True}

    def group(self, gid: str) -> dict:
        with self._lock:
            self._answer_requests()
            g = self.data["groups"].get(gid)
            if g is None or not (g["public"] or any(m["id"] == self.ME for m in g["members"])):
                return {"ok": False, "error": "no such group"}
            return {"ok": True, "group": self._view(g)}

    def _group_stats(self, members: list[dict]) -> dict:
        """A group that shares numbers, as its members see it: each one's numbers and EXP (in all, and the last 30
        days'), the group's totals, and its every day's words read, hours listened and EXP, all of them together."""
        now = self.clock()
        rows = []
        for m in members:
            if m["id"] == self.ME:
                me = self.me()
                days = [dict(d) for d in (me.get("daily_exp") or [])]
                exp = int(me.get("exp") or 0)
                st = me.get("stats") or {}
                hist = me.get("history") or {"weeks": [], "months": []}
            else:
                p = PEOPLE.get(m["id"], {"stats": {}, "days": 1})
                st = p["stats"]
                exp = _numbers(st)["exp"]
                days = _made_up_days(m["id"], exp, p.get("days", 1), now, st)
                hist = _made_up_history(m["id"], exp, p.get("days", 1), now, st)
            rows.append({"id": m["id"], "name": m["name"], "level": m["level"], "you": m["you"], "picture": m.get("picture", ""),
                         "picture_fit": m.get("picture_fit"), "stone": m.get("stone", ""), "frame": m.get("frame"),
                         "exp": exp, "exp_30": sum(d.get("exp", 0) for d in days),
                         "read": int(st.get("read", 0)), "listen_h": float(st.get("listen_h", 0)), "anki": int(st.get("anki", 0)),
                         "known": int(st.get("known", 0)), "days": days, "weeks": hist.get("weeks", []), "months": hist.get("months", [])})

        def together_of(name):
            together: dict[str, dict] = {}
            for r in rows:
                for d in r[name]:
                    t = together.setdefault(d["day"], {"day": d["day"], "exp": 0, "read": 0, "listen_h": 0.0, "learn_h": 0.0})
                    t["exp"] += int(d.get("exp", 0))
                    t["read"] += int(d.get("read", 0))
                    t["listen_h"] = round(t["listen_h"] + float(d.get("listen_h", 0)), 2)
                    t["learn_h"] = round(t["learn_h"] + float(d.get("learn_h", 0)), 2)
            return [together[k] for k in sorted(together)]
        totals = {k: sum(r[k] for r in rows) for k in ("exp", "exp_30", "read", "anki", "known")}
        totals["listen_h"] = round(sum(r["listen_h"] for r in rows), 1)
        days, weeks, months = together_of("days")[-30:], together_of("weeks"), together_of("months")
        for r in rows:
            del r["days"], r["weeks"], r["months"]
        # Every day of the last 30, every week of the last 26, every month (Monthly: the last 12; Forever: them all).
        return {"members": rows, "totals": totals, "days": days, "weeks": weeks[-26:], "months": months}

    def public_groups(self) -> dict:
        """The preview's public groups (in Sluka social, a public group is seen on its members' profiles)."""
        with self._lock:
            return {"ok": True, "groups": [self._view(g) for g in self.data["groups"].values() if g["public"]]}

    def find_groups(self, query: str = "", tags=(), sort: str = "members") -> dict:
        """The public groups -- never a private one -- whose name or a tag has ``query`` in it and that have every tag of
        ``tags``, sorted by members (most first), newest, or name; and every tag the public groups have, with how many."""
        q = " ".join(str(query or "").split()).casefold()[:NAME_MOST]
        wanted = {str(t).casefold() for t in (tags or []) if isinstance(t, str)}
        with self._lock:
            public = [g for g in self.data["groups"].values() if g["public"] and g.get("name_ok", True)]
            counts: dict[str, int] = {}
            for g in public:
                for t in g.get("tags", []):
                    if t["ok"]:
                        counts[t["text"]] = counts.get(t["text"], 0) + 1
            # (the words looked for: in its name, or in one of its tags)
            found = [g for g in public if (q in g["name"].casefold() or any(q in t["text"].casefold() for t in g.get("tags", []) if t["ok"]))
                     and wanted <= {t["text"].casefold() for t in g.get("tags", []) if t["ok"]}]
            key = {"newest": lambda g: -g["made"], "name": lambda g: g["name"].casefold()}.get(sort, lambda g: -len(g["members"]))
            found.sort(key=key)
            return {"ok": True, "groups": [self._view(g) for g in found], "of": len(public),
                    "tags": sorted(({"text": k, "count": v} for k, v in counts.items()), key=lambda t: (-t["count"], t["text"]))}

    # -------------------------------------------------------------- making, joining, leaving

    def _count_mine(self) -> int:
        return sum(1 for g in self.data["groups"].values() if any(m["id"] == self.ME for m in g["members"]))

    def create(self, name: str, public: bool, join: str, size, share: bool, tags=()) -> dict:
        name = " ".join(str(name or "").split())
        if not NAME_MIN <= len(name) <= NAME_MOST:
            return {"ok": False, "error": f"a group’s name is {NAME_MIN} to {NAME_MOST} letters"}
        try:
            size = int(size)
        except (TypeError, ValueError):
            return {"ok": False, "error": "how many members, as a number"}
        if not SIZE_MIN <= size <= SIZE_MOST:
            return {"ok": False, "error": f"a group has {SIZE_MIN} to {SIZE_MOST} members"}
        join = (join if join in ("open", "request") else "request") if public else "code"
        tags = clean_tags(tags)
        if isinstance(tags, str):
            return {"ok": False, "error": tags}
        with self._lock:
            if self._count_mine() >= GROUPS_MOST:
                return {"ok": False, "error": f"you are in {GROUPS_MOST} groups already"}
            gid = "g-" + secrets.token_hex(5)
            codes = {g["code"] for g in self.data["groups"].values()}
            code = _code()
            while code in codes:
                code = _code()
            now = self.clock()
            g = {"id": gid, "name": name, "public": bool(public), "join": join, "size": size, "share": bool(share), "tags": tags,
                 "picture": "", "picture_ok": False,
                 "code": code, "owner": self.ME,
                 # (a moderator says yes to its name first: until then, others do not find it)
                 "name_ok": False, "made": now,
                 "members": [{"id": self.ME, "since": now, "shares": bool(share)}], "requests": []}
            if public and join == "request":
                # Someone asking to join, so that letting people in can be tried.
                g["requests"].append({"id": "u-mika", "at": now})
            self.data["groups"][gid] = g
            self.submit("group-name", self.ME, gid, text=name)
            for t in tags:
                if not t["ok"]:
                    self.submit("tag", self.ME, gid, text=t["text"])
            self._save()
            return {"ok": True, "group": self._view(g)}

    def _find_code(self, code: str) -> dict | None:
        code = "".join(ch for ch in str(code or "").upper() if ch.isalnum())
        for g in self.data["groups"].values():
            if g["code"].replace("-", "") == code:
                return g
        return None

    def lookup(self, code: str) -> dict:
        """What joining with ``code`` would be: the group, whether its numbers are shared (to be agreed to)."""
        with self._lock:
            g = self._find_code(code)
            if g is None:
                return {"ok": False, "error": "no group has this code"}
            return {"ok": True, "group": self._view(g)}

    def join(self, gid: str = "", code: str = "", shares: bool = False) -> dict:
        """Join a group: by its code (any group), or a public one by its id -- at once, or asked for."""
        with self._lock:
            g = self._find_code(code) if code else self.data["groups"].get(gid)
            if g is None or (not code and not g["public"]):
                return {"ok": False, "error": "no group has this code" if code else "no such group"}
            if any(m["id"] == self.ME for m in g["members"]):
                return {"ok": False, "error": "you are in this group already"}
            if any(r["id"] == self.ME for r in g["requests"]):
                return {"ok": False, "error": "you have asked to join it already"}
            if g["share"] and not shares:
                return {"ok": False, "error": "this group’s members see one another’s numbers: say yes to that to join it",
                        "needs": "shares"}
            if len(g["members"]) >= g["size"]:
                return {"ok": False, "error": "this group is full"}
            if self._count_mine() >= GROUPS_MOST:
                return {"ok": False, "error": f"you are in {GROUPS_MOST} groups already"}
            now = self.clock()
            # A code lets you in; a public group on request waits for its maker.
            if not code and g["join"] == "request":
                g["requests"].append({"id": self.ME, "at": now, "shares": bool(shares)})
                self._save()
                return {"ok": True, "asked": True, "group": self._view(g)}
            g["members"].append({"id": self.ME, "since": now, "shares": bool(shares)})
            self._save()
            return {"ok": True, "joined": True, "group": self._view(g)}

    def cancel(self, gid: str) -> dict:
        with self._lock:
            g = self.data["groups"].get(gid)
            if g is None:
                return {"ok": False, "error": "no such group"}
            g["requests"] = [r for r in g["requests"] if r["id"] != self.ME]
            self._save()
            return {"ok": True}

    def leave(self, gid: str) -> dict:
        with self._lock:
            g = self.data["groups"].get(gid)
            if g is None or not any(m["id"] == self.ME for m in g["members"]):
                return {"ok": False, "error": "you are not in this group"}
            g["members"] = [m for m in g["members"] if m["id"] != self.ME]
            if not g["members"]:
                del self.data["groups"][gid]  # (left empty: no more)
                self._save()
                return {"ok": True, "gone": True}
            if g["owner"] == self.ME:
                # The group goes to whoever has been in it longest.
                g["owner"] = min(g["members"], key=lambda m: m["since"])["id"]
                g["requests"] = []
            self._save()
            return {"ok": True}

    # -------------------------------------------------------------- the maker's

    def _owned(self, gid: str) -> dict | None:
        g = self.data["groups"].get(gid)
        return g if g is not None and g["owner"] == self.ME else None

    def answer(self, gid: str, uid: str, yes: bool) -> dict:
        """A request to join, let in or turned away."""
        with self._lock:
            g = self._owned(gid)
            if g is None:
                return {"ok": False, "error": "only the group’s maker may answer"}
            request = next((r for r in g["requests"] if r["id"] == uid), None)
            if request is None:
                return {"ok": False, "error": "no such request"}
            if yes and len(g["members"]) >= g["size"]:
                return {"ok": False, "error": "the group is full"}
            g["requests"].remove(request)
            if yes:
                # (a made-up person's yes to sharing numbers is taken as given, as they asked to join)
                g["members"].append({"id": uid, "since": self.clock(), "shares": True})
            self._save()
            return {"ok": True, "group": self._view(g)}

    def remove(self, gid: str, uid: str) -> dict:
        with self._lock:
            g = self._owned(gid)
            if g is None:
                return {"ok": False, "error": "only the group’s maker may take members out"}
            if uid == self.ME:
                return {"ok": False, "error": "to go, leave the group"}
            if not any(m["id"] == uid for m in g["members"]):
                return {"ok": False, "error": "not a member"}
            g["members"] = [m for m in g["members"] if m["id"] != uid]
            self._save()
            return {"ok": True, "group": self._view(g)}

    def change(self, gid: str, size=None, join: str | None = None) -> dict:
        """The maker's settings: how many members at most; for a public group, who may join."""
        with self._lock:
            g = self._owned(gid)
            if g is None:
                return {"ok": False, "error": "only the group’s maker may change it"}
            if size is not None:
                try:
                    size = int(size)
                except (TypeError, ValueError):
                    return {"ok": False, "error": "how many members, as a number"}
                if not max(SIZE_MIN, len(g["members"])) <= size <= SIZE_MOST:
                    return {"ok": False, "error": f"between {max(SIZE_MIN, len(g['members']))} (its members now) and {SIZE_MOST}"}
                g["size"] = size
            if join is not None and g["public"]:
                if join not in ("open", "request"):
                    return {"ok": False, "error": "open or on request"}
                g["join"] = join
            self._save()
            return {"ok": True, "group": self._view(g)}

    # -------------------------------------------------------------- people, reports, the ranking

    def person(self, uid: str) -> dict:
        """Someone's profile, as others see it: the level always; the rest only where they show it."""
        from . import social

        if uid == self.ME:
            return {"ok": False, "error": "that is you: your own profile is the one in the panel"}
        p = PEOPLE.get(uid)
        if p is None:
            return {"ok": False, "error": "no such person"}
        if self._away(uid):
            return {"ok": False, "error": "this profile is not available"}
        with self._lock:
            hidden = self._hidden(uid)
            reported = uid in self.data.get("reported_by_me", [])
            groups = [{"id": g["id"], "name": g["name"]} for g in self.data["groups"].values()
                      if g["public"] and g.get("name_ok", True) and any(m["id"] == uid for m in g["members"])]
        st = p["stats"]
        nums = _numbers(st)
        shown = p["public"]
        numbers = {}
        for key, value in (("read", st["read"]), ("listen", st["listen_h"]), ("anki", st["anki"]), ("known", st["known"]),
                           ("learn", round(st["listen_h"] * LEARN_PER_LISTEN, 1)),
                           # (reading time made up: about 9,000 words an hour)
                           ("ratio", {"read_h": round(st["read"] / 9000, 1), "listen_h": st["listen_h"]})):
            if key in shown:
                numbers[key] = value
        out = {"ok": True, "id": uid, "name": p["name"], "level": nums["level"], "exp": nums["exp"],
               "since": self.clock() - p["days"] * _DAY, "numbers": numbers, "groups": groups,
               "hidden_picture": hidden, "reported": reported, "private": not (shown - {"milestones"}), "stone": p.get("stone", ""),
               "frame": p.get("frame", {"style": "crystal", "gem": ""}),
               "title": p.get("title", "")}
        if "achievements" in shown:
            out["achievements"] = social.achievements({"read": st["read"], "listen_ms": st["listen_h"] * 3_600_000,
                                                       "anki": st["anki"], "known": st["known"]})
        if "languages" in shown:
            out["langs"] = list(p["langs"])
        # Milestones: shown as it comes (their owner may hide them: then others see their tab locked).
        done = social.milestones(_made_up_bests(uid, st, p["days"], len(p["langs"])))
        out["milestones_private"] = "milestones" not in shown
        if "milestones" in shown:
            out["milestones"] = done
            out["secrets"] = social.secrets(SECRETS_FOUND.get(uid, set()))
        out["achievements_private"] = "achievements" not in shown
        # On the level ranking (all the preview's people are): the EXP of each of their last 30 days.
        out["daily_exp"] = _made_up_days(uid, nums["exp"], p["days"], self.clock(), p["stats"])
        return out

    def _hidden(self, uid: str) -> bool:
        until = self.data.get("hidden", {}).get(uid, 0)
        return until > self.clock()

    def report(self, uid: str, reason: str, licensed: bool = True) -> dict:
        """A profile reported, with why: to the moderators; five people's reports hide its picture for a month.
        Only someone with a licence may report (free accounts are many, and easily made)."""
        if not licensed:
            return {"ok": False, "error": "reporting is for licence holders"}
        reason = " ".join(str(reason or "").split())
        if uid == self.ME or uid not in PEOPLE:
            return {"ok": False, "error": "no such person"}
        if not REASON_MIN <= len(reason) <= REASON_MOST:
            return {"ok": False, "error": f"say why, in {REASON_MIN} to {REASON_MOST} letters"}
        with self._lock:
            mine = self.data.setdefault("reported_by_me", [])
            if uid in mine:
                return {"ok": False, "error": "you have reported this profile already"}
            mine.append(uid)
            reports = self.data.setdefault("reports", [])
            reports.append({"id": uid, "reason": reason, "at": self.clock(), "by": self.ME})
            # (and to the moderators' queue)
            self.data["mod"]["reports"].append({"id": f"r-{secrets.token_hex(4)}", "target": uid, "what": "profile", "reason": reason,
                                                "by": self.ME, "at": self.clock(), "status": "open"})
            people = PEOPLE[uid].get("reports", 0) + 1
            hidden = False
            if people >= REPORTS_HIDE and not self._hidden(uid):
                self.data.setdefault("hidden", {})[uid] = self.clock() + HIDE_S
                hidden = True
            self._save()
            return {"ok": True, "hidden_picture": hidden or self._hidden(uid)}

    def ranking(self, period: str = "all") -> dict:
        """The level ranking: everyone on it, by EXP -- in all, or gained in the last day, 7 days, 30 days, 6 months or
        year (``period``: 1d, 7d, 30d, 6m, 1y, all); you where you are on it."""
        period = period if period in RANK_PERIODS else "all"
        me = self.me()
        now = self.clock()
        rows = []
        for uid, p in PEOPLE.items():
            if self._away(uid):
                continue
            nums = _numbers(p["stats"])
            row = {"id": uid, "name": p["name"], "title": p.get("title", ""), "stone": p.get("stone", ""), "picture": "",
                   "frame": p.get("frame", {"style": "crystal", "gem": ""}), **nums}
            if period != "all":
                row["gained"] = _gained(period, _made_up_days(uid, nums["exp"], p["days"], now),
                                        _made_up_history(uid, nums["exp"], p["days"], now, p["stats"])["months"])
            rows.append(row)
        if me.get("ranked", True):
            rows.append({"id": self.ME, "name": me.get("name") or "You", "exp": int(me.get("exp") or 0),
                         "level": int(me.get("level") or 0), "you": True, "title": me.get("title", ""),
                         "stone": me.get("stone", ""), "picture": me.get("picture", ""), "picture_fit": me.get("picture_fit"),
                         "frame": me.get("frame", {"style": "crystal", "gem": ""})})
            if period != "all":
                rows[-1]["gained"] = _gained(period, me.get("daily_exp") or [], (me.get("history") or {}).get("months") or [])
        rows.sort(key=lambda r: -(r["gained"] if period != "all" else r["exp"]))
        for n, row in enumerate(rows, 1):
            row["rank"] = n
        return {"ok": True, "rows": rows, "you_ranked": bool(me.get("ranked", True)), "period": period}

    def best_daily_place(self, my_days: list[dict]) -> int:
        """Your best place in a day's EXP ranking (its 1 Day span, as each of the last 30 days ended), among everyone
        on it -- from ``my_days`` (your EXP of each day); 0: never on it (no EXP that day).  Sluka social's server keeps
        this from each day's final ranking; the preview works it out from its made-up people's days."""
        now = self.clock()
        theirs = [{d["day"]: d["exp"] for d in _made_up_days(uid, _numbers(p["stats"])["exp"], p["days"], now)}
                  for uid, p in PEOPLE.items() if not self._away(uid)]
        best = 0
        for d in my_days or []:
            mine = d.get("exp", 0)
            if mine <= 0:
                continue
            place = 1 + sum(1 for t in theirs if t.get(d.get("day"), 0) > mine)
            best = place if not best else min(best, place)
        return best

    # -------------------------------------------------------------- moderation (Sluka social's moderators)

    def _away(self, uid: str) -> bool:
        """Suspended or banned: out of sight -- the ranking, profiles, groups."""
        return self.standing(uid)["state"] != "ok"

    def standing(self, uid: str | None = None) -> dict:
        """Someone's standing in Sluka social: ok, suspended (until when) or banned -- with why, and their appeal."""
        uid = uid or self.ME
        with self._lock:
            ban = self.data["mod"]["bans"].get(uid)
            if ban and ban["kind"] == "suspend" and ban["until"] <= self.clock():
                # A suspension over: back, by itself.
                del self.data["mod"]["bans"][uid]
                self._save()
                ban = None
            if not ban:
                return {"ok": True, "state": "ok"}
            appeal = next((dict(a) for a in reversed(self.data["mod"]["appeals"]) if a["uid"] == uid and a["at"] >= ban["at"]), None)
            return {"ok": True, "state": "suspended" if ban["kind"] == "suspend" else "banned", "until": ban["until"],
                    "reason": ban["reason"], "since": ban["at"], "appeal": appeal}

    def is_moderator(self) -> bool:
        with self._lock:
            return self.ME in self.data["mod"]["moderators"]

    def redeem(self, key: str) -> dict:
        """A one-time key made by Sluka's owner: you a moderator, the key used."""
        path = Path(self.file).parent / MOD_KEYS
        wanted = key_hash(key)
        try:
            found = json.loads(path.read_text(encoding="utf-8"))
            keys = found["keys"] if isinstance(found, dict) and isinstance(found.get("keys"), list) else []
        except (OSError, ValueError):
            keys = []
        match = next((k for k in keys if isinstance(k, dict) and k.get("hash") == wanted), None)
        if match is None or match.get("used"):
            return {"ok": False, "error": "that key is not one, or has been used"}
        match["used"] = True
        try:
            path.write_text(json.dumps({"keys": keys}, indent=1), encoding="utf-8")
        except OSError as err:
            return {"ok": False, "error": str(err)}
        lead = match.get("lead") is True
        with self._lock:
            if self.ME not in self.data["mod"]["moderators"]:
                self.data["mod"]["moderators"].append(self.ME)
            if lead and self.ME not in self.data["mod"].setdefault("leads", []):
                self.data["mod"]["leads"].append(self.ME)
            self._log("became a lead moderator" if lead else "became a moderator", self.ME)
            self._save()
        return {"ok": True, "moderator": True, "lead": lead}

    def is_lead(self) -> bool:
        """A moderator who may make other moderators (their keys: for moderators who may not)."""
        with self._lock:
            return self.ME in self.data["mod"].get("leads", []) and self.ME in self.data["mod"]["moderators"]

    def make_key(self) -> dict:
        """A lead's: a one-time key for a new moderator (one who may not make keys); said once, kept as its fingerprint."""
        if not self.is_lead():
            return {"ok": False, "error": "for lead moderators"}
        key = make_key()
        add_key(Path(self.file).parent, key, lead=False)
        with self._lock:
            self._log("made a moderator key", self.ME)
            self._save()
        return {"ok": True, "key": key}

    def _log(self, action: str, target: str, reason: str = "", days: int = 0) -> None:
        now = self.clock()
        logbook = [e for e in self.data["mod"]["log"] if now - e["at"] < LOG_KEPT_S]
        logbook.append({"at": now, "by": self.ME, "action": action, "target": target, "reason": reason, "days": days})
        self.data["mod"]["log"] = logbook

    def _name(self, uid: str) -> str:
        return self._person(uid)["name"] if uid == self.ME or uid in PEOPLE else "Someone"

    def queue(self) -> dict:
        """What the moderators have before them: open reports, open appeals, who is suspended or banned, the log."""
        if not self.is_moderator():
            return {"ok": False, "error": "for Sluka social's moderators"}
        with self._lock:
            mod = self.data["mod"]
            reports = [dict(r, target_name=self._name(r["target"]), by_name=self._name(r["by"])) for r in mod["reports"]
                       if r["status"] == "open"]
            appeals = [dict(a, name=self._name(a["uid"]), standing=mod["bans"].get(a["uid"])) for a in mod["appeals"] if a["status"] == "open"]
            bans = [dict(b, id=uid, name=self._name(uid)) for uid, b in mod["bans"].items()]
            logbook = [dict(e, by_name=self._name(e["by"]), target_name=self._name(e["target"])) for e in reversed(mod["log"][-60:])]
            items = []
            for i in mod.get("queue", []):
                if i["status"] != "open":
                    continue
                g = self.data["groups"].get(i["gid"]) if i["gid"] else None
                items.append(dict(i, name=self._name(i["uid"]), group=g["name"] if g else ""))
        return {"ok": True, "reports": reports, "appeals": appeals, "bans": bans, "log": logbook, "lead": self.is_lead(), "items": items}

    def act(self, target: str, action: str, reason: str = "", days=0, report: str = "") -> dict:
        """A moderator's decision on someone: a report dismissed; their picture taken down (for a month); suspended
        for ``days``; banned; or let back.  Always with why (but to dismiss or let back), kept in the log."""
        if not self.is_moderator():
            return {"ok": False, "error": "for Sluka social's moderators"}
        if action not in ("dismiss", "hide-picture", "suspend", "ban", "lift"):
            return {"ok": False, "error": "no such action"}
        if target == self.ME:
            return {"ok": False, "error": "not on yourself"}
        if target not in PEOPLE:
            return {"ok": False, "error": "no such person"}
        reason = " ".join(str(reason or "").split())
        if action in ("hide-picture", "suspend", "ban") and not REASON_MIN <= len(reason) <= REASON_MOST:
            return {"ok": False, "error": f"say why, in {REASON_MIN} to {REASON_MOST} letters: they are told"}
        if action == "suspend":
            if isinstance(days, bool) or not isinstance(days, (int, float)) or not 1 <= int(days) <= SUSPEND_MOST:
                return {"ok": False, "error": f"a suspension of 1 to {SUSPEND_MOST} days"}
            days = int(days)
        else:
            days = 0
        now = self.clock()
        with self._lock:
            mod = self.data["mod"]
            if action == "hide-picture":
                self.data.setdefault("hidden", {})[target] = now + HIDE_S
            elif action in ("suspend", "ban"):
                mod["bans"][target] = {"kind": action, "until": now + days * _DAY if action == "suspend" else 0, "reason": reason,
                                       "at": now, "by": self.ME}
            elif action == "lift":
                if target not in mod["bans"]:
                    return {"ok": False, "error": "they are neither suspended nor banned"}
                del mod["bans"][target]
                for a in mod["appeals"]:
                    if a["uid"] == target and a["status"] == "open":
                        a.update(status="lifted", answer=reason or "Let back.", answered=now)
            # The report it settles (or, with none named, every open one on them).
            for r in mod["reports"]:
                if r["target"] == target and r["status"] == "open" and (not report or r["id"] == report):
                    r.update(status="done", outcome=action, done=now)
            self._log(action, target, reason, days)
            self._save()
        return {"ok": True, "standing": self.standing(target)}

    def appeal(self, text: str) -> dict:
        """Your appeal against your suspension or ban: to the moderators, one at a time."""
        text = " ".join(str(text or "").split())
        st = self.standing(self.ME)
        if st["state"] == "ok":
            return {"ok": False, "error": "there is nothing to appeal"}
        if st.get("appeal") and st["appeal"]["status"] == "open":
            return {"ok": False, "error": "your appeal is with the moderators already"}
        if not APPEAL_MIN <= len(text) <= APPEAL_MOST:
            return {"ok": False, "error": f"say why, in {APPEAL_MIN} to {APPEAL_MOST} letters"}
        with self._lock:
            self.data["mod"]["appeals"].append({"id": f"a-{secrets.token_hex(4)}", "uid": self.ME, "text": text, "at": self.clock(),
                                                "status": "open", "answer": ""})
            self._save()
        return {"ok": True, "standing": self.standing(self.ME)}

    def answer_appeal(self, aid: str, lift: bool, answer: str) -> dict:
        """A moderator's answer to an appeal: let back, or kept as it is -- with why, which its sender reads."""
        if not self.is_moderator():
            return {"ok": False, "error": "for Sluka social's moderators"}
        answer = " ".join(str(answer or "").split())
        if not REASON_MIN <= len(answer) <= REASON_MOST:
            return {"ok": False, "error": f"answer it, in {REASON_MIN} to {REASON_MOST} letters: they read it"}
        with self._lock:
            mod = self.data["mod"]
            a = next((a for a in mod["appeals"] if a["id"] == aid and a["status"] == "open"), None)
            if a is None:
                return {"ok": False, "error": "no such appeal"}
            if a["uid"] == self.ME:
                return {"ok": False, "error": "not on yourself"}
            a.update(status="lifted" if lift else "kept", answer=answer, answered=self.clock())
            if lift:
                mod["bans"].pop(a["uid"], None)
            self._log("appeal: let back" if lift else "appeal: kept", a["uid"], answer)
            self._save()
        return {"ok": True}

    # ---- what waits for a moderator's yes: pictures, banners, groups' names, their own tags

    def submit(self, kind: str, uid: str, gid: str = "", text: str = "", data: str = "") -> None:
        """Something new to be checked: in the queue (what of the same was waiting, replaced)."""
        with self._lock:
            q = self.data["mod"].setdefault("queue", [])
            q[:] = [i for i in q if not (i["status"] == "open" and i["kind"] == kind and i["uid"] == uid and i["gid"] == gid
                                         and (kind != "tag" or i["text"].lower() == text.lower()))]
            q.append({"id": f"q-{secrets.token_hex(5)}", "kind": kind, "uid": uid, "gid": gid, "text": text, "data": data,
                      "at": self.clock(), "status": "open"})
            self._save()

    def withdraw(self, kind: str, uid: str, gid: str = "") -> None:
        """Taken away before a moderator saw it: out of the queue."""
        with self._lock:
            q = self.data["mod"].setdefault("queue", [])
            q[:] = [i for i in q if not (i["status"] == "open" and i["kind"] == kind and i["uid"] == uid and i["gid"] == gid)]
            self._save()

    def item_state(self, kind: str, uid: str | None = None, gid: str = "") -> dict | None:
        """The last of ``kind`` sent to be checked: waiting, let through, or refused (why) -- and when decided."""
        uid = uid or self.ME
        with self._lock:
            for i in reversed(self.data["mod"].get("queue", [])):
                if i["kind"] == kind and i["uid"] == uid and i["gid"] == gid:
                    return {"status": i["status"], "reason": i.get("reason", ""), "at": i["at"], "decided": i.get("decided", 0)}
        return None

    def review(self, iid: str, ok: bool, reason: str = "") -> dict:
        """A moderator's yes or no to what waits: a yes lets others see it; a no takes it down, with why (its sender
        is told)."""
        if not self.is_moderator():
            return {"ok": False, "error": "for Sluka social's moderators"}
        reason = " ".join(str(reason or "").split())
        if not ok and not REASON_MIN <= len(reason) <= REASON_MOST:
            return {"ok": False, "error": f"say why, in {REASON_MIN} to {REASON_MOST} letters: they are told"}
        now = self.clock()
        with self._lock:
            item = next((i for i in self.data["mod"].get("queue", []) if i["id"] == iid and i["status"] == "open"), None)
            if item is None:
                return {"ok": False, "error": "no such thing waiting"}
            if item["uid"] == self.ME:
                return {"ok": False, "error": "not on your own"}
            g = self.data["groups"].get(item["gid"]) if item["gid"] else None
            kind = item["kind"]
            if g is not None:
                if kind == "group-name":
                    g["name_ok"] = ok
                elif kind in ("group-picture", "group-banner"):
                    field = kind[6:]
                    if ok:
                        g[f"{field}_ok"] = True
                    else:
                        g[field] = ""
                        g[f"{field}_ok"] = False
                elif kind == "tag":
                    if ok:
                        for t in g.get("tags", []):
                            if t["text"].lower() == item["text"].lower():
                                t["ok"] = True
                    else:
                        g["tags"] = [t for t in g.get("tags", []) if t["text"].lower() != item["text"].lower()]
                if not ok:
                    g.setdefault("refused", []).append({"kind": kind, "text": item["text"], "reason": reason, "at": now})
            item.update(status="approved" if ok else "refused", reason=reason, decided=now, data="")
            self._log("let through" if ok else "refused", item["uid"], f"{kind}{': ' + item['text'] if item['text'] else ''}"
                      + (f" -- {reason}" if reason else ""))
            self._save()
        return {"ok": True}

    def preview_standing(self, kind: str, days=0, reason: str = "") -> dict:
        """The preview only: yourself suspended or banned (or let back), to see how it is -- by no moderator."""
        now = self.clock()
        with self._lock:
            bans = self.data["mod"]["bans"]
            if kind == "lift":
                bans.pop(self.ME, None)
                for a in self.data["mod"]["appeals"]:
                    if a["uid"] == self.ME and a["status"] == "open":
                        a.update(status="lifted", answer="Preview: let back.", answered=now)
            elif kind in ("suspend", "ban"):
                days = int(days) if isinstance(days, (int, float)) and not isinstance(days, bool) and 1 <= days <= SUSPEND_MOST else 3
                bans[self.ME] = {"kind": kind, "until": now + days * _DAY if kind == "suspend" else 0, "at": now, "by": "preview",
                                 "reason": reason or "Preview: to see how a suspension looks." if kind == "suspend"
                                 else reason or "Preview: to see how a ban looks."}
            else:
                return {"ok": False, "error": "no such standing"}
            self._save()
        return {"ok": True, "standing": self.standing(self.ME)}

    # -------------------------------------------------------------- a group's tags and picture (its maker's)

    def tag_presets(self) -> dict:
        return {"ok": True, "presets": {k: list(v) for k, v in PRESET_TAGS.items()}, "most": TAGS_MOST, "longest": TAG_MOST}

    def set_tags(self, gid: str, tags) -> dict:
        with self._lock:
            g = self._owned(gid)
            if g is None:
                return {"ok": False, "error": "only the group’s maker may change its tags"}
            cleaned = clean_tags(tags)
            if isinstance(cleaned, str):
                return {"ok": False, "error": cleaned}
            # A tag of your own already let through stays let through.
            was = {t["text"].lower(): t["ok"] for t in g.get("tags", [])}
            for t in cleaned:
                t["ok"] = t["ok"] or was.get(t["text"].lower(), False)
                if not t["ok"] and t["text"].lower() not in was:
                    self.submit("tag", self.ME, gid, text=t["text"])
            g["tags"] = cleaned
            self._save()
            return {"ok": True, "group": self._view(g)}

    def set_banner(self, gid: str, data: str) -> dict:
        """The group's banner (checked by social.py: a licence's, 18 or older, a picture), or none ("")."""
        with self._lock:
            g = self._owned(gid)
            if g is None:
                return {"ok": False, "error": "only the group’s maker may change its banner"}
            now = self.clock()
            if data and now - g.get("banner_at", 0) < CHANGE_EVERY_S:
                left = g["banner_at"] + CHANGE_EVERY_S - now
                return {"ok": False, "error": f"a new banner once every 24 hours: again in {_hours(left)}", "next": g["banner_at"] + CHANGE_EVERY_S}
            g["banner"] = data or ""
            g["banner_ok"] = False
            if data:
                g["banner_at"] = now
                self.submit("group-banner", self.ME, gid, data=data)
            else:
                self.withdraw("group-banner", self.ME, gid)  # (waits for a moderator's yes)
            self._save()
            return {"ok": True, "group": self._view(g)}

    def set_picture(self, gid: str, data: str) -> dict:
        """The group's picture (checked by social.py: a licence's, 18 or older, a picture), or none ("")."""
        with self._lock:
            g = self._owned(gid)
            if g is None:
                return {"ok": False, "error": "only the group’s maker may change its picture"}
            now = self.clock()
            if data and now - g.get("picture_at", 0) < CHANGE_EVERY_S:
                left = g["picture_at"] + CHANGE_EVERY_S - now
                return {"ok": False, "error": f"a new picture once every 24 hours: again in {_hours(left)}", "next": g["picture_at"] + CHANGE_EVERY_S}
            g["picture"] = data or ""
            g["picture_ok"] = False
            if data:
                g["picture_at"] = now
                self.submit("group-picture", self.ME, gid, data=data)
            else:
                self.withdraw("group-picture", self.ME, gid)  # (waits for a moderator's yes, again)
            self._save()
            return {"ok": True, "group": self._view(g)}
