"""Sluka game & social (social.py): levels, prestige, achievements and your profile, from Sluka's numbers (the engine
stood in for); and the app's own questions to the engine (mpvbridge.py ask)."""

from __future__ import annotations

import json
import threading
import time
from types import SimpleNamespace

import pytest

import fakes  # noqa: F401  (puts the app on the path)
from sluka_desktop import mpvbridge, social
from sluka_desktop.host import Request


def test_the_level_curve_lands_where_it_was_meant_to():
    # 1000 EXP from 0 to 1, 13.8% more each, until a level costs 480 000, then 200 more each -- and from level 100, only
    # 40 more each (0.18.9: the top a little easier).
    assert social.level_cost(0) == 1000 and social.level_cost(1) == pytest.approx(1138)
    assert social.level_of(999)["level"] == 0 and social.level_of(1000)["level"] == 1
    costs = [social.level_cost(n) for n in range(1, 1200)]
    assert all(b > a for a, b in zip(costs, costs[1:]))  # (always a little more)
    plateau = next(n for n in range(200) if social.level_cost(n) >= 480_000)
    assert 45 <= plateau <= 50
    assert social.level_cost(plateau + 10) - social.level_cost(plateau + 9) == pytest.approx(200)
    # A casual learner's year (150 000 words read, 100 h listened, 5000 reviews, 3000 known): about 50.
    casual = social.exp_of({"read": 150_000, "listen_ms": 100 * 3_600_000, "anki": 5000, "known": 3000})
    dedicated = social.exp_of({"read": 1_000_000, "listen_ms": 500 * 3_600_000, "anki": 20_000, "known": 10_000})
    assert casual == 4_660_000 and dedicated == 28_800_000
    assert 48 <= social.level_of(casual)["level"] <= 52
    assert 98 <= social.level_of(dedicated)["level"] <= 102
    # Level 1000: 5 years at about four times a dedicated year -- reachable, no top; and about a tenth sooner than
    # with 200 more each all the way (551 million EXP).
    assert social.level_of(5 * 4 * dedicated)["level"] >= 1100
    assert social.level_cost(110) - social.level_cost(109) == pytest.approx(40)
    to_1000 = sum(social.level_cost(n) for n in range(1000))
    assert 470_000_000 < to_1000 < 500_000_000
    got = social.level_of(1_000_000)
    assert got["total"] + got["into"] == 1_000_000 and got["into"] < got["need"]


def test_a_level_s_colour_and_its_prestige():
    assert social.badge(0) == {"tier": "gray", "prestige": 0, "roman": ""}
    assert [social.badge(n)["tier"] for n in (9, 10, 25, 35, 45, 55, 65, 75, 85, 99)] == \
        ["gray", "green", "cyan", "blue", "purple", "magenta", "pink", "yellow", "orange", "red"]
    assert social.badge(100) == {"tier": "gray", "prestige": 1, "roman": "I"}
    assert social.badge(215)["tier"] == "green" and social.badge(215)["roman"] == "II"
    assert [social.roman(n) for n in (4, 9, 14, 40, 49, 90, 400, 1000, 1999)] == \
        ["IV", "IX", "XIV", "XL", "XLIX", "XC", "CD", "M", "MCMXCIX"]


def test_achievements_bronze_to_ruby():
    got = {a["key"]: a for a in social.achievements({"read": 120_000, "listen_ms": 9 * 3_600_000, "anki": 1_000_000,
                                                      "known": 2500})}
    assert got["read"]["gem"] == "gold" and got["read"]["next"] == 250_000 and got["read"]["next_gem"] == "emerald"
    assert got["listen"]["gem"] == "" and got["listen"]["value"] == 9 and got["listen"]["next"] == 10
    assert got["anki"]["gem"] == "ruby" and got["anki"]["next"] is None and got["anki"]["reached"] == 9
    assert got["known"]["gem"] == "gold"
    assert social.GEMS == ("bronze", "silver", "gold", "emerald", "diamond", "amethyst", "sapphire", "opal", "ruby")


class Engine:
    def __init__(self, answer):
        self.answer = answer
        self.asked = 0

    def ask(self, message, timeout=15.0):
        assert message == {"t": "social-stats"}
        self.asked += 1
        return self.answer


ANSWER = {"ok": True, "name": "Akira", "langs": [
    {"id": "ja", "label": "Japanese", "read": 100_000, "listenedMs": 36_000_000, "anki": 2000, "known": 1500,
     "learnMs": 72_000_000, "first": "2026-03-02"},
    {"id": "ko", "label": "Korean", "read": 20_000, "listenedMs": 0, "anki": 0, "known": 500, "learnMs": 3_600_000,
     "first": "2026-01-15"},
]}


def call(s, name, body=None):
    got = []
    s.api(name, Request("POST", f"/__sluka__/api/social/{name}", headers={}, body=json.dumps(body or {}).encode()), got.append)
    return json.loads(got[0].body)


def test_your_profile_from_sluka_s_numbers(tmp_path):
    engine = Engine(ANSWER)
    s = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=engine))
    p = call(s, "profile")
    assert p["ok"] and p["preview"] is True and p["name"] == "Akira"
    assert p["totals"] == {"read": 120_000, "listen_h": 10.0, "anki": 2000, "known": 2000, "learn_h": 21.0}
    assert p["exp"] == 120_000 * 25 + 36_000 + 2000 * 50 + 2000 * 100
    assert p["level"]["level"] == social.level_of(p["exp"])["level"] and p["level"]["tier"] in social.TIERS
    assert [l["label"] for l in p["langs"]] == ["Japanese", "Korean"] and p["first"] == "2026-01-15"
    # Everything hidden as it comes -- but your milestones (0.20.6); on the ranking unless you say otherwise; a member
    # from the first time.
    assert p["public"] == {k: k == "milestones" for k in social.STATS} and p["ranked"] is True
    assert time.time() - p["since"] < 5
    since = p["since"]
    # Asked once in a while: Sluka's numbers kept for half a minute.
    call(s, "profile")
    assert engine.asked == 1
    call(s, "profile", {"fresh": True})
    assert engine.asked == 2
    # Shown or hidden one by one; off the ranking; kept between starts.
    assert call(s, "public", {"stat": "read", "public": True})["public"]["read"] is True
    assert call(s, "public", {"stat": "nonsense", "public": True})["ok"] is False
    assert call(s, "ranked", {"ranked": False}) == {"ok": True, "ranked": False}
    again = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=engine))
    p = call(again, "profile")
    assert p["public"]["read"] is True and p["public"]["anki"] is False and p["ranked"] is False and p["since"] == since


def test_when_sluka_s_numbers_cannot_be_had(tmp_path):
    s = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=None))
    assert call(s, "profile")["error"] == "Sluka’s engine is not running here"
    s = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine(None)))
    assert "did not answer" in call(s, "profile")["error"]
    s = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine({"ok": False, "error": "boom"})))
    p = call(s, "profile")
    assert p["ok"] is False and p["error"] == "boom" and "level" not in p


def test_the_app_asks_the_engine_and_takes_its_answer(tmp_path):
    config = SimpleNamespace(mpv_socket_dir=str(tmp_path), mpv_dir=tmp_path)
    bridge = mpvbridge.MpvBridge(config, players=False)
    assert bridge.ask({"t": "social-stats"}) is None  # (no engine yet)
    bridge._engine_seen, bridge._last_poll = True, time.time()

    def engine():
        # The engine's page: takes the question, and answers it as the app's (mpv/reply, player "app").
        for _ in range(50):
            if bridge._queue:
                break
            time.sleep(0.02)
        item = bridge._queue.popleft()
        assert item["player"] == "app" and item["msg"]["t"] == "social-stats"
        bridge._reply({"player": "app", "msg": {"id": item["msg"]["id"], "ok": True, "langs": []}})

    threading.Thread(target=engine, daemon=True).start()
    assert bridge.ask({"t": "social-stats"}, timeout=3) == {"id": 1, "ok": True, "langs": []}
    # Not answered: not waited for long.
    started = time.monotonic()
    assert bridge.ask({"t": "social-stats"}, timeout=0.2) is None and time.monotonic() - started < 1


def test_the_groups_calls_go_to_sluka_social_s_server(tmp_path):
    s = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine(ANSWER)))
    assert call(s, "groups") == {"ok": True, "groups": [], "most": 20, "preview": True}
    made = call(s, "group-create", {"name": "Readers", "public": False, "size": 4, "share": True})
    assert made["ok"] and made["group"]["join"] == "code"
    # You, in your group, as your profile has you: your name, level and numbers (the group shares them).
    me = made["group"]["members"][0]
    assert me["name"] == "Akira" and me["level"] == social.level_of(call(s, "profile")["exp"])["level"]
    assert me["stats"] == {"read": 120_000, "listen_h": 10.0, "anki": 2000, "known": 2000}
    assert call(s, "group-join", {"code": "KANJ-1DAY"})["joined"] is True
    assert [g["name"] for g in call(s, "groups")["groups"]] == ["Kanji a day", "Readers"]
    assert call(s, "group-leave", {"id": made["group"]["id"]})["gone"] is True
    assert call(s, "preview-reset") == {"ok": True} and call(s, "groups")["groups"] == []


PNG = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000"
                    "1f15c4890000000d49444154789c6360000002000001e221bc330000000049454e44ae426082")


def test_a_picture_is_a_licence_s_from_someone_of_18(tmp_path):
    import base64

    answer = dict(ANSWER, licensed=False)
    s = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine(answer)))
    data = "data:image/png;base64," + base64.b64encode(PNG).decode()
    assert call(s, "picture", {"data": data, "adult": True})["error"] == "a profile picture is for licence holders"
    answer["licensed"] = True
    s = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine(answer)))
    assert call(s, "picture", {"data": data, "adult": False})["error"] == "say that you are 18 or older"
    assert call(s, "picture", {"data": "data:image/gif;base64,R0lGOD", "adult": True})["error"] == "a PNG, JPEG or WebP picture"
    fake = "data:image/png;base64," + base64.b64encode(b"<svg onload=x>").decode()
    assert call(s, "picture", {"data": fake, "adult": True})["error"] == "not a picture"
    big = "data:image/png;base64," + base64.b64encode(PNG + b"0" * (201 * 1024)).decode()
    assert call(s, "picture", {"data": big, "adult": True})["error"] == "at most 200 KB"
    got = call(s, "picture", {"data": data, "adult": True})
    assert got["ok"] and got["picture"] == data and (tmp_path / "social-picture.png").read_bytes() == PNG
    p = call(s, "profile")
    assert p["picture"] == data and p["licensed"] is True
    # How it sits in its circle (0.19.1): kept within bounds, as a banner's.
    assert got["picture_fit"] == {"x": 50.0, "y": 50.0, "zoom": 1.0}
    assert call(s, "picture-fit", {"fit": {"x": 80, "y": 120, "zoom": 2.5}})["picture_fit"] == {"x": 80.0, "y": 100.0, "zoom": 2.5}
    assert call(s, "profile")["picture_fit"] == {"x": 80.0, "y": 100.0, "zoom": 2.5}
    assert next(r for r in call(s, "ranking")["rows"] if r.get("you"))["picture_fit"]["zoom"] == 2.5
    assert call(s, "picture-remove") == {"ok": True, "picture": ""}
    assert call(s, "profile", {"fresh": True})["picture"] == "" and not (tmp_path / "social-picture.png").exists()
    assert call(s, "profile")["picture_fit"] == {"x": 50.0, "y": 50.0, "zoom": 1.0}
    assert call(s, "picture-fit", {"fit": {"x": 10}})["error"] == "there is no picture"


def test_a_banner_is_a_licence_s_from_someone_of_18_and_sits_as_chosen(tmp_path):
    """A banner across the top of your profile (0.19.0): as a picture -- a licence's, 18 or older said, an image -- but
    up to 1 MB; and how it sits in its frame (the point kept in view, the zoom), kept within bounds."""
    import base64

    answer = dict(ANSWER, licensed=False)
    s = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine(answer)))
    data = "data:image/png;base64," + base64.b64encode(PNG).decode()
    assert call(s, "banner", {"data": data, "adult": True})["error"] == "a banner is for licence holders"
    answer["licensed"] = True
    now = [1_800_000_000.0]
    s = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine(answer)), clock=lambda: now[0])
    assert call(s, "banner", {"data": data, "adult": False})["error"] == "say that you are 18 or older"
    assert call(s, "banner-fit", {"fit": {"x": 10}})["error"] == "there is no banner"
    fake = "data:image/png;base64," + base64.b64encode(b"<svg onload=x>").decode()
    assert call(s, "banner", {"data": fake, "adult": True})["error"] == "not a picture"
    # Bigger than a picture may be (200 KB), up to 500 KB (0.20.3).
    big = "data:image/png;base64," + base64.b64encode(PNG + b"0" * (501 * 1024)).decode()
    assert call(s, "banner", {"data": big, "adult": True})["error"] == "at most 500 KB"
    roomy = "data:image/png;base64," + base64.b64encode(PNG + b"0" * (450 * 1024)).decode()
    assert call(s, "banner", {"data": roomy, "adult": True})["ok"]
    # A new one once every 24 hours (0.20.3).
    got = call(s, "banner", {"data": data, "adult": True})
    assert got["ok"] is False and got["error"] == "a new banner once every 24 hours: again in 24 hours" and got["next"] == now[0] + 86400
    assert call(s, "profile")["banner_next"] == now[0] + 86400
    now[0] += 23 * 3600 + 1
    assert call(s, "banner", {"data": data, "adult": True})["error"].endswith("again in an hour")
    now[0] += 3600
    got = call(s, "banner", {"data": data, "adult": True, "fit": {"x": 130, "y": -4, "zoom": 9, "evil": 1}})
    assert got["ok"] and got["banner"] == data and got["banner_fit"] == {"x": 100.0, "y": 0.0, "zoom": 3.0}
    assert (tmp_path / "social-banner.png").read_bytes() == PNG and (tmp_path / "social-picture.png").exists() is False
    assert call(s, "banner-fit", {"fit": {"x": 25.556, "y": "top", "zoom": True}})["banner_fit"] == {"x": 25.56, "y": 50.0, "zoom": 1.0}
    p = call(s, "profile")
    assert p["banner"] == data and p["banner_fit"] == {"x": 25.56, "y": 50.0, "zoom": 1.0}
    # Kept over a restart.
    again = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine(answer)), clock=lambda: now[0])
    assert call(again, "profile")["banner_fit"]["x"] == 25.56
    assert call(again, "banner-remove") == {"ok": True, "banner": "", "banner_fit": {"x": 50.0, "y": 50.0, "zoom": 1.0}}
    assert call(again, "profile", {"fresh": True})["banner"] == "" and not (tmp_path / "social-banner.png").exists()


def test_your_colours_and_showing_your_ratio(tmp_path):
    """Your level bar's, EXP per day chart's and numbers' icons' colours (0.19.0): #rrggbb, or "" for as it comes; and
    reading against listening, shown to others only where you say so, as every number."""
    s = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine(ANSWER)))
    assert call(s, "profile")["colours"] == {"bar": "", "chart": "", "icons": ""}
    assert call(s, "colours", {"part": "bar", "colour": "#2F6FDB"}) == {"ok": True, "colours": {"bar": "#2f6fdb", "chart": "", "icons": ""}}
    assert call(s, "colours", {"part": "chart", "colour": "orange"})["error"] == "a colour as #rrggbb"
    assert call(s, "colours", {"part": "chart", "colour": "#e8822a;}"})["error"] == "a colour as #rrggbb"
    assert call(s, "colours", {"part": "background", "colour": "#000000"})["error"] == "no such part"
    assert call(s, "colours", {"part": "icons", "colour": "#123456"})["ok"]
    assert call(s, "colours", {"part": "bar", "colour": ""})["colours"] == {"bar": "", "chart": "", "icons": "#123456"}
    again = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine(ANSWER)))
    assert call(again, "profile")["colours"] == {"bar": "", "chart": "", "icons": "#123456"}
    # A hand-edited file: what is not a colour, as it comes.
    data = json.loads((tmp_path / "social.json").read_text())
    data["colours"] = {"bar": "red", "chart": "#00ff00", "icons": 5}
    (tmp_path / "social.json").write_text(json.dumps(data))
    third = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine(ANSWER)))
    assert call(third, "profile")["colours"] == {"bar": "", "chart": "#00ff00", "icons": ""}
    # The ratio: hidden as it comes, shown where you say so.
    assert call(third, "profile")["public"]["ratio"] is False
    assert call(third, "public", {"stat": "ratio", "public": True})["public"]["ratio"] is True


def test_your_frame_crystal_gem_or_none(tmp_path):
    """Your picture's frame (0.19.0): the crystals as it comes; a gem ring only in a gem you have unlocked (none named:
    the highest); none; kept."""
    s = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine(ANSWER)))
    assert call(s, "profile")["frame"] == {"style": "crystal", "gem": ""}
    assert call(s, "frame", {"style": "spikes"})["error"] == "no such frame"
    # Gold in words read: bronze, silver, gold unlocked.
    assert call(s, "frame", {"style": "gem", "gem": "ruby"})["error"] == "a gem you have unlocked"
    assert call(s, "frame", {"style": "gem"}) == {"ok": True, "frame": {"style": "gem", "gem": "gold"}}
    assert call(s, "frame", {"style": "gem", "gem": "bronze"})["frame"] == {"style": "gem", "gem": "bronze"}
    assert call(s, "profile")["frame"] == {"style": "gem", "gem": "bronze"}
    assert call(s, "frame", {"style": "none"})["frame"]["style"] == "none"
    again = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine(ANSWER)))
    assert call(again, "profile")["frame"]["style"] == "none"
    # In the ranking, with you.
    assert next(r for r in call(again, "ranking")["rows"] if r.get("you"))["frame"]["style"] == "none"
    # Nothing unlocked yet: no gem ring.
    fresh = dict(ANSWER["langs"][0], read=10, listenedMs=0, anki=0, known=0)
    poor = social.Social(SimpleNamespace(data_dir=tmp_path / "p"), SimpleNamespace(mpv=Engine({"ok": True, "name": "B", "langs": [fresh]})))
    assert call(poor, "frame", {"style": "gem"})["error"] == "a gem you have unlocked"


def test_its_rules_accepted_and_asked_again_when_they_change(tmp_path, monkeypatch):
    """Sluka social's guidelines and policy (0.19.0): accepted by someone of 16 or older, kept with when and which
    texts; either text changed, not accepted any more until accepted again."""
    s = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine(ANSWER)))
    p = call(s, "profile")
    assert p["accepted"] is False and p["terms_changed"] is False
    assert call(s, "accept", {"accept": False, "age16": True})["error"] == "accept the privacy policy and the community guidelines to use Sluka social"
    assert call(s, "accept", {"accept": True, "age16": False})["error"] == "Sluka social is for people aged 16 or older"
    assert call(s, "accept", {"accept": "yes", "age16": True})["ok"] is False
    before = time.time()
    assert call(s, "accept", {"accept": True, "age16": True}) == {"ok": True, "accepted": True}
    kept = json.loads((tmp_path / "social.json").read_text())["accepted"]
    assert kept["terms"] == social.terms_version() and kept["at"] >= before and kept["age16"] is True
    assert call(s, "profile")["accepted"] is True
    # Kept over a restart -- even when the engine does not answer.
    again = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine({"ok": False, "error": "starting"})))
    assert call(again, "profile")["accepted"] is True
    # A text changed: asked again.
    real = social.read_doc
    monkeypatch.setattr(social, "read_doc", lambda name: dict(real(name), text=real(name)["text"] + ("\nNew." if name == "privacy-policy" else "")))
    assert social.terms_version() != kept["terms"]
    p = call(again, "profile")
    assert p["accepted"] is False and p["terms_changed"] is True
    assert call(again, "accept", {"accept": True, "age16": True})["ok"] and call(again, "profile")["accepted"] is True


def test_anki_s_goals_are_half_the_rest_s():
    """0.19.2: Anki's achievement and its day's milestones at half their old goals (the other three as they were)."""
    marks = {key: m for key, _, _, m in social.ACHIEVEMENTS}
    assert marks["anki"] == (500, 2_500, 5_000, 12_500, 25_000, 50_000, 125_000, 250_000, 500_000)
    assert marks["read"][0] == 10_000 and marks["listen"][0] == 10 and marks["known"][0] == 500
    got = {a["key"]: a for a in social.achievements({"read": 0, "listen_ms": 0, "anki": 6_210, "known": 0})}
    assert got["anki"]["gem"] == "gold" and got["anki"]["next"] == 12_500
    bests = {"streak": 0, "read": 0, "listen_ms": 0, "days": 0, "languages": 1, "rivals": 0, "level": 0, "exp": 0, "played_h": 0, "balance": 0}
    day = lambda n: {m["key"] for m in social.milestones(dict(bests, anki=n)) if m["got"] and m["kind"] == "anki"}  # noqa: E731
    assert day(49) == set() and day(50) == {"anki-100"} and day(250) == {"anki-100", "anki-500"}
    assert day(500) == {"anki-100", "anki-500", "anki-1000"}
    assert next(m for m in social.milestones(dict(bests, anki=0)) if m["key"] == "anki-1000")["what"] == "500 Anki reviews in a day"


def test_listening_against_reading(tmp_path):
    answer = {"ok": True, "name": "A", "langs": [dict(ANSWER["langs"][0], readMs=5_400_000)]}
    s = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine(answer)))
    assert call(s, "profile")["ratio"] == {"listen_h": 10.0, "read_h": 1.5, "listen_exp": 36_000, "read_exp": 2_500_000}


def test_your_stone_from_the_gems_you_have_unlocked(tmp_path):
    s = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine(ANSWER)))
    p = call(s, "profile")
    # Gold in words read (120 000): bronze, silver and gold, whichever achievement.
    assert p["stones"] == ["bronze", "silver", "gold"] and p["stone"] == ""
    assert call(s, "stone", {"gem": "ruby"})["error"] == "a stone you have unlocked"
    assert call(s, "stone", {"gem": "nonsense"})["ok"] is False
    assert call(s, "stone", {"gem": "gold"}) == {"ok": True, "stone": "gold"}
    assert call(s, "profile")["stone"] == "gold"
    again = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine(ANSWER)))
    assert call(again, "profile")["stone"] == "gold"
    assert call(again, "stone", {"gem": ""}) == {"ok": True, "stone": ""}


def test_your_secret_rival_in_your_profile(tmp_path):
    from datetime import date, timedelta

    today = date.today()
    recent = {(today - timedelta(n)).isoformat(): [3_600_000, 400, 1_200_000] for n in range(21)}
    answer = {"ok": True, "name": "A", "langs": [dict(ANSWER["langs"][0], recent=recent)]}
    s = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine(answer)))
    p = call(s, "profile")
    r = p["rival"]
    assert r["rival"] == 1 and r["read"]["who"] in ("you", "rival", "even") and r["boost"]["active"] in (True, False)
    assert p["exp"] == p["exp_base"] + r["bonus_exp"] + r["boost"]["now"]
    # Kept between starts.
    again = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine(answer)))
    assert call(again, "profile")["rival"]["week"] == r["week"]


def test_milestones_and_your_title(tmp_path):
    lang = dict(ANSWER["langs"][0], bestRead=6_000, bestListenMs=4 * 3_600_000, bestAnki=120, daysActive=150, streak=12, bestStreak=40)
    other = dict(ANSWER["langs"][1], daysActive=3)
    s = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine({"ok": True, "name": "A", "langs": [lang, other]})))
    p = call(s, "profile")
    got = {m["key"] for m in p["milestones"] if m["got"]}
    assert got == {"streak-7", "streak-30", "read-1k", "read-5k", "listen-1h", "listen-3h", "anki-100", "days-100", "polyglot",
                   # (0.18.9: level 10 and more, 500,000 EXP and more -- 3,336,000 -- and bronze or more in all four)
                   "level-10", "exp-500k", "exp-1m", "balance-bronze"}
    assert p["streak"] == 12 and p["title"] == "" and p["title_text"] == ""
    assert call(s, "title", {"key": "read-20k"})["error"] == "a title you have earned"
    assert call(s, "title", {"key": "read-5k"}) == {"ok": True, "title": "read-5k"}
    p = call(s, "profile")
    assert p["title_text"] == "Bookworm"
    # In your groups and the ranking, the title is shown with you.
    assert any(r.get("you") and r["title"] == "Bookworm" for r in call(s, "ranking")["rows"])
    assert call(s, "title", {"key": ""}) == {"ok": True, "title": ""}


def test_games_played_with_sluka_count_towards_their_milestones(tmp_path):
    """Time a game was played with Sluka reading it (playclock.py tells it): kept, and its milestones -- 1, 5, 10, 50 and
    100 hours."""
    s = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine(ANSWER)))
    p = call(s, "profile")
    plays = [m for m in p["milestones"] if m["kind"] == "play"]
    assert [m["key"] for m in plays] == ["play-1h", "play-5h", "play-10h", "play-50h", "play-100h"] and not any(m["got"] for m in plays)
    assert p["played_h"] == 0
    for _ in range(90):
        s.add_played(60_000)  # (a minute at a time, as playclock.py tells it)
    s.add_played(-5)
    s.add_played(10 ** 9)  # (no more than ten minutes at once: a clock that jumped)
    p = call(s, "profile")
    assert p["played_h"] == round((90 + 10) / 60, 1)
    assert {m["key"] for m in p["milestones"] if m["got"] and m["kind"] == "play"} == {"play-1h"}
    # Kept: a new start still has it.
    again = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine(ANSWER)))
    assert call(again, "profile")["played_h"] == p["played_h"]


def test_balance_milestones_follow_the_lowest_of_the_four_achievements(tmp_path):
    def keys(langs):
        where = tmp_path / str(len(list(tmp_path.iterdir())))
        where.mkdir()
        s = social.Social(SimpleNamespace(data_dir=where),
                          SimpleNamespace(mpv=Engine({"ok": True, "name": "A", "langs": langs})))
        return {m["key"] for m in call(s, "profile")["milestones"] if m["got"] and m["kind"] == "balance"}

    lang = dict(ANSWER["langs"][0])
    # Words known still under bronze (500): none -- however far the other three have gone.
    assert keys([dict(lang, read=5_000_000, listenedMs=600 * 3_600_000, anki=600_000, known=400)]) == set()
    # Gold or better in all four (100,000 read, 100 h, 10,000 reviews, 2,500 known).
    assert keys([dict(lang, read=100_000, listenedMs=100 * 3_600_000, anki=10_000, known=2_500)]) == {"balance-bronze", "balance-gold"}
    # Ruby in all four.
    assert keys([dict(lang, read=10_000_000, listenedMs=10_000 * 3_600_000, anki=1_000_000, known=75_000)]) == {
        "balance-bronze", "balance-gold", "balance-diamond", "balance-ruby"}


def test_the_exp_of_each_of_the_last_30_days(tmp_path):
    from datetime import date, datetime, timedelta

    now = datetime(2026, 12, 5, 15).timestamp()
    today = date(2026, 12, 5)
    day = lambda n: (today - timedelta(n)).isoformat()  # noqa: E731
    # Two languages the same day add up; an older row of three values (before 0.18.9) still reads; a day of nothing is 0.
    ja = dict(ANSWER["langs"][0], recent={day(0): [3_600_000, 400, 1_200_000, 30, 5], day(3): [0, 100, 0]})
    ko = dict(ANSWER["langs"][1], recent={day(0): [0, 40, 0, 0, 1]})
    s = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine({"ok": True, "name": "A", "langs": [ja, ko]})),
                      clock=lambda: now)
    days = call(s, "profile")["daily_exp"]
    assert len(days) == 30 and days[0]["day"] == day(29) and days[-1]["day"] == day(0)
    assert days[-1]["exp"] == 440 * 25 + 1200 + 30 * 50 + 6 * 100
    assert days[-4]["exp"] == 100 * 25 and days[-2]["exp"] == 0


def test_a_group_picture_needs_a_licence_and_18_and_a_picture(tmp_path):
    import base64

    data = "data:image/png;base64," + base64.b64encode(PNG).decode()
    s = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine(dict(ANSWER, licensed=False))))
    gid = call(s, "group-create", {"name": "Readers", "public": True, "size": 4})["group"]["id"]
    assert call(s, "group-picture", {"id": gid, "data": data, "adult": True})["error"] == "a group picture is for licence holders"
    s = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine(dict(ANSWER, licensed=True))))
    assert call(s, "group-picture", {"id": gid, "data": data})["error"] == "say that you are 18 or older"
    assert call(s, "group-picture", {"id": gid, "data": "data:image/png;base64,PHN2Zz4=", "adult": True})["error"] == "not a picture"
    assert call(s, "group-picture", {"id": gid, "data": data, "adult": True})["group"]["picture"] == data
    assert call(s, "group-picture", {"id": gid, "data": ""})["group"]["picture"] == ""
    assert call(s, "tag-presets")["most"] == 5


def test_the_guidelines_and_the_privacy_policy_ship_with_the_app():
    for name in ("community-guidelines", "privacy-policy"):
        got = social.read_doc(name)
        assert got["ok"] and got["text"].startswith("# Sluka")
    assert social.read_doc("../../etc/passwd") == {"ok": False, "error": "no such text"}


def test_every_week_and_month_since_the_first_day():
    """0.20.2: the weeks and months the engine gives, every language together, as words read, hours listened, EXP."""
    langs = [{"weeks": {"2026-11-16": [100, 3_600_000, 2, 1, 7_200_000]}, "months": {"2026-11": [100, 3_600_000, 2, 1, 7_200_000]}},
             {"weeks": {"2026-11-16": [50, 0, 0, 0], "2026-11-23": [10, 0, 0, 0]}, "months": {"2026-11": [60, 0, 0, 0], "2025-01": [5, 0, 0, 0]}}]
    h = social.weeks_and_months(langs)
    # (and the time spent learning, a fifth value, 0.20.2)
    assert h["weeks"] == [{"day": "2026-11-16", "read": 150, "listen_h": 1.0, "learn_h": 2.0, "exp": 150 * 25 + 3600 + 2 * 50 + 100},
                          {"day": "2026-11-23", "read": 10, "listen_h": 0.0, "learn_h": 0.0, "exp": 250}]
    assert [m["day"] for m in h["months"]] == ["2025-01", "2026-11"] and h["months"][1]["read"] == 160


def test_milestones_shown_as_they_come_and_their_new_lines():
    """0.20.6: milestones shown to others as it comes (every other number hidden); coming back, a day of both records,
    25 rivals, and a place in a day's EXP ranking -- top 25, 10, 5, 3, 1."""
    keys = [m[0] for m in social.MILESTONES]
    assert len(keys) == len(set(keys))
    assert keys[-8:] == ["comeback", "frenzy", "rival-25", "top-25", "top-10", "top-5", "top-3", "top-1"]
    base = {"streak": 0, "read": 0, "listen_ms": 0, "anki": 0, "days": 0, "languages": 1, "rivals": 0, "level": 0, "exp": 0,
            "played_h": 0, "balance": 0}

    def got(**more):
        return {m["key"] for m in social.milestones({**base, **more}) if m["got"]}
    assert got() == set()
    assert got(comeback=29) == set() and got(comeback=30) == {"comeback"}
    assert got(frenzy=1) == {"frenzy"} and got(rivals=25) == {"rival-1", "rival-10", "rival-25"}
    assert got(daily_rank=0) == set()
    assert got(daily_rank=7) == {"top-25", "top-10"} and got(daily_rank=3) == {"top-25", "top-10", "top-5", "top-3"}
    assert got(daily_rank=1) == {"top-25", "top-10", "top-5", "top-3", "top-1"} and got(daily_rank=26) == set()
    assert {m[3] for m in social.MILESTONES if m[0].startswith("top-")} == {"rank"}


def test_milestones_public_as_it_comes(tmp_path):
    lang = dict(ANSWER["langs"][0], listenedMs=5 * 3_600_000, bestRead=6_000, bestListenMs=4 * 3_600_000, bestAnki=120, daysActive=150,
                streak=12, bestStreak=40, comeback=45, frenzy=1)
    s = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine({"ok": True, "name": "A", "langs": [lang]})))
    p = call(s, "profile")
    assert p["public"]["milestones"] is True and p["public"]["achievements"] is False and "milestones" in p["stats"]
    have = {m["key"] for m in p["milestones"] if m["got"]}
    assert {"comeback", "frenzy"} <= have
    # Hidden by hand: kept so, across starts.
    assert call(s, "public", {"stat": "milestones", "public": False})["public"]["milestones"] is False
    again = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine({"ok": True, "name": "A", "langs": [lang]})))
    assert call(again, "profile")["public"]["milestones"] is False
    assert "favourite" not in call(s, "profile")


def test_your_best_place_in_a_day_s_ranking_from_the_preview(tmp_path):
    """Your best place in a day's EXP ranking (1 Day), as each day ended -- the preview's made-up people's days against
    yours; off the ranking, none."""
    from sluka_desktop import socialpreview

    pv = socialpreview.Preview(tmp_path, me=lambda: {"name": "You", "ranked": True})
    now = time.time()
    theirs = [socialpreview._made_up_days(uid, socialpreview._numbers(p["stats"])["exp"], p["days"], now) for uid, p in socialpreview.PEOPLE.items()]
    day = theirs[0][-3]["day"]
    top = max(t[-3]["exp"] for t in theirs)
    assert pv.best_daily_place([{"day": day, "exp": top + 1}]) == 1
    assert pv.best_daily_place([{"day": day, "exp": 0}]) == 0
    second = sorted((t[-3]["exp"] for t in theirs), reverse=True)[1]
    assert pv.best_daily_place([{"day": day, "exp": second + 1}, {"day": theirs[0][-2]["day"], "exp": 1}]) == 2


def test_secret_milestones_found_only_and_detective_s_five_days_in_a_row(tmp_path):
    """0.20.9, 0.20.11: secret milestones sent only once found (the others never, not even their names); Detective:
    someone else's profile looked at 5 days in a row (0.20.11; before, any 7 days); As old as Time: the preview's,
    everyone's; a secret one may be your title.  Once found, kept for good."""
    assert [m[0] for m in social.SECRETS] == ["detective", "old", "card-whisperer", "projectionist", "midnight-showing", "night-owl",
                                             "interior-designer"]
    assert dict((m[0], m[2]) for m in social.SECRETS)["detective"] == "Kept an eye on others..."
    assert social.secrets(set()) == [] and [m["key"] for m in social.secrets({"old", "detective", "nonsense"})] == ["detective", "old"]
    assert social.days_in_a_row(["2026-12-01", "2026-12-02", "2026-12-04", "2026-12-05", "2026-12-06", "2026-12-07"]) == 4
    assert social.days_in_a_row(["2026-12-30", "2026-12-31", "2027-01-01"]) == 3 and social.days_in_a_row([]) == 0
    clock = [1_780_000_000.0]
    s = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine(ANSWER)), clock=lambda: clock[0])
    p = call(s, "profile")
    assert [m["key"] for m in p["secrets"]] == ["old"] and "Detective" not in json.dumps(p)
    # Days apart: never, however many.
    for day in range(8):
        clock[0] = 1_780_000_000.0 + day * 86400 * 2
        assert call(s, "person", {"id": "u-lena"})["ok"]
    assert "detective" not in [m["key"] for m in call(s, "profile")["secrets"]]
    # Then five in a row (a day missed starting again), the same day counted once.
    start = clock[0] + 86400 * 10
    for n, day in enumerate([0, 1, 2, 4, 5, 6, 7, 8]):
        clock[0] = start + day * 86400
        for _ in range(3 if n == 0 else 1):
            assert call(s, "person", {"id": "u-lena"})["ok"]
        got = [m["key"] for m in call(s, "profile")["secrets"]]
        assert ("detective" in got) is (day >= 8), (day, got)
    assert call(s, "person", {"id": "nobody"})["ok"] is False
    kept = json.loads((tmp_path / "social.json").read_text())
    assert len(kept["viewed_days"]) == social.VIEWED_DAYS_KEPT and all(len(d) == 10 for d in kept["viewed_days"])
    assert "u-lena" not in json.dumps(kept["viewed_days"])          # (only the days, never whose)
    assert call(s, "title", {"key": "detective"}) == {"ok": True, "title": "detective"}
    assert call(s, "profile")["title_text"] == "Detective"
    # Kept for good: the days moving on do not take it back.
    s2 = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine(ANSWER)), clock=lambda: clock[0] + 86400 * 90)
    assert "detective" in [m["key"] for m in call(s2, "profile")["secrets"]]


def test_secret_milestones_found_by_moments_and_frames(tmp_path):
    """0.20.11: Card Whisperer (a word looked up on an Anki card), Projectionist (a word clicked in mpv), Midnight Showing
    (mpv between midnight and 5), Night Owl (learning between 2 and 4) -- the hours the app's own clock's -- and Interior
    Designer (three frame styles tried).  A page learns nothing of what it found; only the known moments taken."""
    import time as _time
    def at(hour):
        t = _time.mktime((2026, 12, 6, hour, 30, 0, 0, 0, -1))
        return t
    clock = [at(14)]
    s = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine(ANSWER)), clock=lambda: clock[0])
    assert call(s, "moment", {"name": "anki-lookup"}) == {"ok": True} and s.kept["secrets"] == {}      # (social never turned on)
    found = lambda: [m["key"] for m in call(s, "profile")["secrets"]]
    assert call(s, "moment", {"name": "nonsense"})["ok"] is False and found() == ["old"]
    assert call(s, "moment", {"name": "learn"}) == {"ok": True} and found() == ["old"]            # (the afternoon)
    assert call(s, "moment", {"name": "mpv-watch"}) == {"ok": True} and found() == ["old"]
    assert call(s, "moment", {"name": "anki-lookup"}) == {"ok": True} and found() == ["old", "card-whisperer"]
    assert call(s, "moment", {"name": "mpv-lookup"}) == {"ok": True} and found() == ["old", "card-whisperer", "projectionist"]
    clock[0] = at(1)
    call(s, "moment", {"name": "learn"})
    assert "midnight-showing" not in found() and "night-owl" not in found()        # (learning at 1: neither)
    call(s, "moment", {"name": "mpv-watch"})
    assert "midnight-showing" in found() and "night-owl" not in found()
    clock[0] = at(4)
    call(s, "moment", {"name": "learn"})
    assert "night-owl" not in found()                                              # (4:30: past it)
    clock[0] = at(3)
    call(s, "moment", {"name": "anki-lookup"})
    assert "night-owl" in found()
    # Interior Designer: Orbit to start with, then two more.
    assert "interior-designer" not in found()
    assert call(s, "frame", {"style": "none"})["ok"] and "interior-designer" not in found()
    assert call(s, "frame", {"style": "crystal"})["ok"] and "interior-designer" not in found()
    kept = json.loads((tmp_path / "social.json").read_text())
    assert kept["frames_tried"] == ["crystal", "none"]
    kept["frames_tried"] = ["crystal", "none", "gem"]
    (tmp_path / "social.json").write_text(json.dumps(kept))
    s = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine(ANSWER)), clock=lambda: clock[0])
    assert call(s, "frame", {"style": "none"})["ok"] and "interior-designer" in found()
    kept = json.loads((tmp_path / "social.json").read_text())
    assert set(kept["secrets"]) == {"card-whisperer", "projectionist", "midnight-showing", "night-owl", "interior-designer"}


def test_every_milestone_has_its_difficulty():
    """0.20.10: each milestone a difficulty, 1 (common) to 5 (legendary) -- its colour and its group; the secret ones apart."""
    assert set(social.DIFFICULTY) == {m[0] for m in social.MILESTONES} and set(social.DIFFICULTY.values()) == {1, 2, 3, 4, 5}
    got = {m["key"]: m["tier"] for m in social.milestones({k: 0 for k in ("streak", "read", "listen_ms", "anki", "days", "languages",
                                                                             "rivals", "level", "exp", "played_h", "balance")})}
    assert got["streak-7"] == 1 and got["streak-30"] == 2 and got["streak-100"] == 4 and got["streak-365"] == 5
    assert got["balance-ruby"] == 5 and got["top-1"] == 5 and got["frenzy"] == 3
    assert all(m["tier"] == "secret" for m in social.secrets(set(social.SECRET_KEYS)))
