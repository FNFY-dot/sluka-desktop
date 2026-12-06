"""Sluka social's groups, as the preview's stand-in server keeps them (socialpreview.py): the rules a group lives by."""

from __future__ import annotations

import fakes  # noqa: F401  (puts the app on the path)
from sluka_desktop import socialpreview
from sluka_desktop.socialpreview import Preview

ME = {"name": "Akira", "level": 57, "stats": {"read": 1, "listen_h": 2, "anki": 3, "known": 4}}


class Clock:
    def __init__(self):
        self.now = 1_800_000_000.0

    def __call__(self):
        return self.now


def make(tmp_path, clock=None):
    return Preview(tmp_path, me=lambda: dict(ME), clock=clock or Clock())


def test_making_a_group_and_what_it_may_be(tmp_path):
    p = make(tmp_path)
    assert p.groups()["groups"] == []
    assert p.create("ab", True, "open", 10, False)["error"] == "a group’s name is 3 to 40 letters"
    assert p.create("x" * 41, True, "open", 10, False)["ok"] is False
    assert p.create("Fine", True, "open", 1, False)["error"] == "a group has 2 to 40 members"
    assert p.create("Fine", True, "open", 41, False)["ok"] is False
    assert p.create("Fine", True, "open", "many", False)["ok"] is False
    g = p.create("  Manga   club ", False, "open", 6, True)["group"]
    # A private group is joined with its code alone, whatever was asked.
    assert g["name"] == "Manga club" and g["public"] is False and g["join"] == "code" and g["share"] is True
    assert g["owner"] and g["member"] and g["count"] == 1 and len(g["code"]) == 9
    assert [m["id"] for m in g["members"]] == ["me"] and g["members"][0]["stats"] == ME["stats"]
    # Kept between starts.
    again = make(tmp_path)
    assert [x["name"] for x in again.groups()["groups"]] == ["Manga club"]


def test_joining_by_code_and_the_numbers_a_group_shares(tmp_path):
    p = make(tmp_path)
    assert p.lookup("nope")["error"] == "no group has this code"
    found = p.lookup("stdy bdds")["group"]
    # Not a member: neither its members nor its code.
    assert found["name"] == "Study buddies" and "members" not in found and "code" not in found
    # A group whose members see one another's numbers: not without a yes to it.
    no = p.join(code="STDY-BDDS")
    assert no["ok"] is False and no["needs"] == "shares"
    yes = p.join(code="STDY-BDDS", shares=True)
    assert yes["joined"] is True
    members = {m["id"]: m for m in yes["group"]["members"]}
    assert members["u-tomas"]["stats"]["read"] == 980_000 and members["me"]["you"] is True
    assert p.join(code="STDY-BDDS", shares=True)["error"] == "you are in this group already"
    # A group that shares nothing shows no numbers.
    kanji = p.join(code="KANJ1DAY")["group"]
    assert all("stats" not in m for m in kanji["members"])
    # A private group is not to be had by its id.
    p2 = make(tmp_path / "b")
    assert p2.group("g-study")["ok"] is False and p2.join(gid="g-study")["ok"] is False


def test_asking_to_join_and_being_let_in(tmp_path):
    clock = Clock()
    p = make(tmp_path, clock)
    asked = p.join(gid="g-night", shares=True)
    assert asked["asked"] is True and asked["group"]["pending"] is True and not asked["group"]["member"]
    assert p.join(gid="g-night", shares=True)["error"] == "you have asked to join it already"
    # The preview's made-up maker lets you in after a moment.
    assert p.groups()["groups"][0]["pending"] is True
    clock.now += socialpreview.ANSWER_S
    g = p.groups()["groups"][0]
    assert g["member"] is True and g["pending"] is False
    # Taking a request back.
    p2 = make(tmp_path / "b", clock)
    p2.join(gid="g-night", shares=True)
    assert p2.cancel("g-night")["ok"] and p2.groups()["groups"] == []


def test_the_maker_lets_in_turns_away_and_takes_out(tmp_path):
    p = make(tmp_path)
    g = p.create("Readers", True, "request", 3, False)["group"]
    assert [r["name"] for r in g["requests"]] == ["Mika"]
    assert p.answer(g["id"], "u-nobody", True)["error"] == "no such request"
    g = p.answer(g["id"], "u-mika", True)["group"]
    assert g["count"] == 2 and g["requests"] == []
    assert p.remove(g["id"], "me")["error"] == "to go, leave the group"
    g = p.remove(g["id"], "u-mika")["group"]
    assert g["count"] == 1
    # Someone else's group: not yours to answer, change, or take out of.
    assert p.answer("g-night", "u-kenji", True)["ok"] is False
    assert p.change("g-night", size=3)["ok"] is False and p.remove("g-kanji", "u-sora")["ok"] is False


def test_a_group_s_size_and_who_may_join(tmp_path):
    p = make(tmp_path)
    g = p.create("Readers", True, "request", 5, False)["group"]
    p.answer(g["id"], "u-mika", True)
    assert p.change(g["id"], size=1)["ok"] is False
    assert p.change(g["id"], size=2)["group"]["size"] == 2
    assert p.change(g["id"], join="open")["group"]["join"] == "open"
    assert p.change(g["id"], join="anyone")["ok"] is False
    # Full: nobody more.
    other = make(tmp_path / "other")
    other.data["groups"][g["id"]] = p.data["groups"][g["id"]]
    other.ME = "someone"
    assert other.join(gid=g["id"])["error"] == "this group is full"


def test_leaving_passes_a_group_on_and_an_empty_one_is_no_more(tmp_path):
    clock = Clock()
    p = make(tmp_path, clock)
    g = p.create("Readers", True, "request", 5, False)["group"]
    clock.now += 10
    p.answer(g["id"], "u-mika", True)
    assert p.leave(g["id"]) == {"ok": True}
    assert p.data["groups"][g["id"]]["owner"] == "u-mika"
    solo = p.create("Alone", False, "code", 2, False)["group"]
    assert p.leave(solo["id"]) == {"ok": True, "gone": True} and solo["id"] not in p.data["groups"]
    assert p.leave(solo["id"])["ok"] is False


def test_twenty_groups_at_most_and_the_preview_reset(tmp_path):
    p = make(tmp_path)
    for n in range(socialpreview.GROUPS_MOST):
        assert p.create(f"Group {n}", False, "code", 2, False)["ok"]
    assert p.create("One more", False, "code", 2, False)["error"] == "you are in 20 groups already"
    assert p.join(code="KANJ-1DAY")["error"] == "you are in 20 groups already"
    p.reset()
    assert p.groups()["groups"] == [] and set(p.data["groups"]) == {"g-kanji", "g-night", "g-study", "g-vn", "g-hangul", "g-pods", "g-manga", "g-owls"}


def test_someone_s_profile_shows_only_what_they_show(tmp_path):
    p = make(tmp_path)
    lena = p.person("u-lena")
    assert lena["ok"] and lena["name"] == "Lena" and lena["private"] is False
    assert set(lena["numbers"]) == {"read", "listen", "anki", "known", "learn", "ratio"} and lena["langs"] == ["Japanese", "Chinese", "Korean"]
    # (her reading against listening, by hours: 0.19.0)
    assert lena["numbers"]["ratio"] == {"read_h": 266.7, "listen_h": 1280.0}
    assert lena["achievements"][0]["key"] == "read" and lena["level"] >= 100  # (a prestige)
    assert [g["name"] for g in lena["groups"]] == ["Kanji a day", "Podcast walkers"]  # (public groups only)
    kenji = p.person("u-kenji")
    assert kenji["numbers"] == {} and "langs" not in kenji and "achievements" in kenji
    assert [g["name"] for g in kenji["groups"]] == ["Late-night readers", "Manga mornings"]  # (not Study buddies: private)
    sora = p.person("u-sora")
    assert sora["private"] is True and sora["numbers"] == {} and "achievements" not in sora and "langs" not in sora
    assert isinstance(sora["level"], int)
    assert p.person("me")["ok"] is False and p.person("u-nobody")["ok"] is False


def test_reports_need_a_reason_and_five_people_hide_a_picture_for_a_month(tmp_path):
    clock = Clock()
    p = make(tmp_path, clock)
    assert p.report("u-sora", "bad")["error"] == "say why, in 5 to 500 letters"
    assert p.report("u-sora", "x" * 501)["ok"] is False
    assert p.report("u-sora", "An explicit picture.", licensed=False)["error"] == "reporting is for licence holders"
    assert p.report("me", "myself, why not")["ok"] is False
    # Sora was reported by four people: a fifth hides the picture.
    got = p.report("u-sora", "  An   explicit picture. ")
    assert got == {"ok": True, "hidden_picture": True}
    assert p.data["reports"][-1]["reason"] == "An explicit picture." and p.data["reports"][-1]["id"] == "u-sora"
    assert p.report("u-sora", "Again, the picture.")["error"] == "you have reported this profile already"
    assert p.person("u-sora")["hidden_picture"] is True and p.person("u-sora")["reported"] is True
    # Fewer than five: not hidden.
    assert p.report("u-mika", "Their name is rude.")["hidden_picture"] is False
    # A month later, the picture is back.
    clock.now += socialpreview.HIDE_S + 1
    assert p.person("u-sora")["hidden_picture"] is False


def test_the_level_ranking(tmp_path):
    me = {"name": "Akira", "level": 57, "exp": 6_000_000, "ranked": True, "stats": {}}
    p = Preview(tmp_path, me=lambda: dict(me), clock=Clock())
    rows = p.ranking()["rows"]
    assert [r["rank"] for r in rows] == list(range(1, len(rows) + 1))
    assert all(a["exp"] >= b["exp"] for a, b in zip(rows, rows[1:]))
    you = next(r for r in rows if r.get("you"))
    assert you["name"] == "Akira" and you["level"] == 57
    # Hana first: every prestige, ruby in all four, the top colour (0.18.9); then Lena.
    assert rows[0]["name"] == "Hana" and rows[0]["level"] >= 1090 and rows[0]["stone"] == "ruby" and rows[0]["title"] == "Grand Master"
    assert rows[1]["name"] == "Lena"
    # Everyone's stone and picture, for their frame in the ranking; yours too.
    assert all("stone" in r and "picture" in r for r in rows)
    me["ranked"] = False
    got = p.ranking()
    assert not any(r.get("you") for r in got["rows"]) and got["you_ranked"] is False


def test_a_group_s_tags(tmp_path):
    p = make(tmp_path)
    # Sluka's own tags: every language Sluka teaches (0.18.9: the 24 of its Settings), media, level.
    langs = p.tag_presets()["presets"]["Languages"]
    assert len(langs) == 24 and {"Cantonese", "Thai", "Dutch", "Swedish", "Danish", "Norwegian", "Polish", "Turkish", "Indonesian",
                                 "Finnish", "Greek", "Ukrainian", "Vietnamese", "Arabic"} <= set(langs)
    assert socialpreview.clean_tags(["japanese", "BOOKS", " my   club "]) == [
        {"text": "Japanese", "preset": True, "ok": True}, {"text": "Books", "preset": True, "ok": True},
        {"text": "my club", "preset": False, "ok": False}]
    assert socialpreview.clean_tags(["a"]) == "a tag of your own is 2 to 20 letters"
    assert socialpreview.clean_tags(["x" * 21]) == "a tag of your own is 2 to 20 letters"
    assert socialpreview.clean_tags(["Anime", "Manga", "Books", "Games", "Music", "News"]) == "5 tags at most"
    assert socialpreview.clean_tags(["Anime", "anime"]) == [{"text": "Anime", "preset": True, "ok": True}]
    g = p.create("Readers", True, "open", 5, False, ["Japanese", "isekai"])["group"]
    assert [t["text"] for t in g["tags"]] == ["Japanese", "isekai"] and g["tags"][1]["ok"] is False
    # Others see only the tags a moderator has let through.
    p.data["groups"][g["id"]]["owner"] = "u-mika"
    assert [t["text"] for t in p.group(g["id"])["group"]["tags"]] == ["Japanese"]
    p.data["groups"][g["id"]]["owner"] = "me"
    # Let through, a tag stays so when the tags are changed.
    p.data["groups"][g["id"]]["tags"][1]["ok"] = True
    got = p.set_tags(g["id"], ["isekai", "Books"])["group"]["tags"]
    assert got == [{"text": "isekai", "preset": False, "ok": True}, {"text": "Books", "preset": True, "ok": True}]
    assert p.set_tags("g-kanji", ["Books"])["ok"] is False
    assert [t["text"] for t in p.group("g-night")["group"]["tags"]] == ["Books", "Light novels", "Japanese"]


def test_a_group_s_picture_waits_for_a_moderator(tmp_path):
    p = make(tmp_path)
    g = p.create("Readers", True, "open", 5, False)["group"]
    got = p.set_picture(g["id"], "data:image/png;base64,AAAA")["group"]
    assert got["picture"] == "data:image/png;base64,AAAA" and got["picture_ok"] is False
    p.data["groups"][g["id"]]["owner"] = "u-mika"
    assert p.group(g["id"])["group"]["picture"] == ""  # (others: not before a moderator's yes)
    assert p.set_picture("g-kanji", "")["ok"] is False


# ---------------------------------------------------------------- moderation (0.20.0)

def test_a_moderator_from_a_one_time_key(tmp_path):
    p = make(tmp_path)
    assert p.is_moderator() is False and p.queue()["error"] == "for Sluka social's moderators"
    assert p.redeem("AAAAA-BBBBB-CCCCC-DDDDD")["error"] == "that key is not one, or has been used"
    key = socialpreview.make_key()
    assert len(key) == 23 and key.count("-") == 3 and not set(key.replace("-", "")) - set(socialpreview.CODE_LETTERS)
    path = socialpreview.add_key(tmp_path, key)
    # Kept as its fingerprint only.
    assert key not in path.read_text() and socialpreview.key_hash(key) in path.read_text()
    # As typed: small letters, spaces, no dashes.
    assert p.redeem(" " + key.lower().replace("-", " ")) == {"ok": True, "moderator": True, "lead": False}
    assert p.is_moderator() and make(tmp_path).is_moderator()
    # Once.
    assert p.redeem(key)["error"] == "that key is not one, or has been used"
    assert p.queue()["log"][0]["action"] == "became a moderator"


def moderator(tmp_path):
    p = make(tmp_path)
    key = socialpreview.make_key()
    socialpreview.add_key(tmp_path, key)
    p.redeem(key)
    return p


def test_reports_settled_suspensions_bans_and_letting_back(tmp_path):
    now = [1_800_000_000.0]
    p = moderator(tmp_path)
    p.clock = lambda: now[0]
    q = p.queue()
    assert [r["target"] for r in q["reports"]] == ["u-sora", "u-yuki"] and q["reports"][1]["by_name"] == "Tomas"
    # Your own report goes to the queue too.
    assert p.report("u-kenji", "Name mocks other learners.")["ok"]
    assert [r["target"] for r in p.queue()["reports"]][-1] == "u-kenji"
    # Why, always (but to dismiss or let back); never on yourself; days 1 to 3650.
    assert p.act("u-yuki", "suspend", "", 7)["error"].startswith("say why")
    assert p.act("me", "ban", "No reason at all here.")["error"] == "not on yourself"
    assert p.act("u-yuki", "suspend", "Harassing a member.", 0)["error"] == "a suspension of 1 to 3650 days"
    assert p.act("u-yuki", "suspend", "Harassing a member.", True)["error"] == "a suspension of 1 to 3650 days"
    assert p.act("u-yuki", "explode", "Harassing a member.")["error"] == "no such action"
    got = p.act("u-yuki", "suspend", "Harassing a member.", 10)
    assert got["ok"] and got["standing"]["state"] == "suspended" and got["standing"]["until"] == now[0] + 10 * 86400
    # Out of sight: the ranking, profiles, groups' members.
    assert all(r["id"] != "u-yuki" for r in p.ranking()["rows"])
    assert p.person("u-yuki")["error"] == "this profile is not available"
    # Its report settled; the log says what, to whom, why, how long.
    assert [r["target"] for r in p.queue()["reports"]] == ["u-sora", "u-kenji"]
    assert p.queue()["log"][0]["action"] == "suspend" and p.queue()["log"][0]["days"] == 10
    # A suspension over: back by itself.
    now[0] += 10 * 86400 + 1
    assert p.standing("u-yuki")["state"] == "ok" and any(r["id"] == "u-yuki" for r in p.ranking()["rows"])
    # A ban: for good, until let back.
    assert p.act("u-sora", "ban", "Someone else's photos, again.")["standing"]["state"] == "banned"
    now[0] += 3650 * 86400
    assert p.standing("u-sora")["state"] == "banned"
    assert p.act("u-sora", "lift")["standing"]["state"] == "ok"
    assert p.act("u-sora", "lift")["error"] == "they are neither suspended nor banned"
    # A picture taken down: hidden for a month.
    assert p.act("u-kenji", "hide-picture", "Not a picture for everyone.")["ok"] and p.person("u-kenji")["hidden_picture"] is True
    # Only for moderators.
    assert make(tmp_path / "other").act("u-kenji", "ban", "Not a moderator here.")["error"] == "for Sluka social's moderators"


def test_your_standing_your_appeal_and_its_answer(tmp_path):
    p = moderator(tmp_path)
    assert p.standing() == {"ok": True, "state": "ok"} and p.appeal("Please let me back now.")["error"] == "there is nothing to appeal"
    # (The preview: yourself suspended, to see it -- as a real account would be by a moderator.)
    st = p.preview_standing("suspend", 3)["standing"]
    assert st["state"] == "suspended" and st["reason"].startswith("Preview") and st["appeal"] is None
    assert p.appeal("short")["error"] == "say why, in 10 to 1000 letters"
    assert p.appeal("I was only trying the preview out.")["ok"]
    assert p.standing()["appeal"]["status"] == "open"
    assert p.appeal("Again, please, let me back.")["error"] == "your appeal is with the moderators already"
    # Not your own to answer.
    aid = p.standing()["appeal"]["id"]
    assert p.answer_appeal(aid, True, "Fine, let back.")["error"] == "not on yourself"
    # Someone else's appeal, answered: kept (they read why), or let back.
    p.act("u-yuki", "ban", "Harassing a member.")
    p.data["mod"]["appeals"].append({"id": "a-y", "uid": "u-yuki", "text": "It was a misunderstanding.", "at": p.clock(), "status": "open", "answer": ""})
    assert [a["id"] for a in p.queue()["appeals"]] == [aid, "a-y"]
    assert p.answer_appeal("a-y", False, "")["error"].startswith("answer it")
    assert p.answer_appeal("a-y", False, "The messages say otherwise.")["ok"]
    assert p.standing("u-yuki")["appeal"]["status"] == "kept" and p.standing("u-yuki")["state"] == "banned"
    p.data["mod"]["appeals"].append({"id": "a-y2", "uid": "u-yuki", "text": "I have apologised to her.", "at": p.clock(), "status": "open", "answer": ""})
    assert p.answer_appeal("a-y2", True, "Apology accepted.")["ok"] and p.standing("u-yuki")["state"] == "ok"
    p.preview_standing("lift")
    assert p.standing()["state"] == "ok"


def test_the_log_is_kept_a_year(tmp_path):
    now = [1_800_000_000.0]
    p = moderator(tmp_path)
    p.clock = lambda: now[0]
    p.act("u-yuki", "dismiss")
    now[0] += 366 * 86400
    p.act("u-sora", "dismiss")
    assert [e["target"] for e in p.queue()["log"]] == ["u-sora"]


def test_a_suspended_account_has_sluka_social_locked(tmp_path):
    """social.py: suspended or banned, only seeing why, appealing and reading the texts answer; the rest is refused."""
    from types import SimpleNamespace

    from sluka_desktop import social
    from test_social import ANSWER, Engine, call

    s = social.Social(SimpleNamespace(data_dir=tmp_path), SimpleNamespace(mpv=Engine(ANSWER)))
    assert call(s, "profile")["standing"]["state"] == "ok" and call(s, "groups")["ok"]
    call(s, "preview-standing", {"kind": "ban"})
    p = call(s, "profile")
    assert p["standing"]["state"] == "banned" and p["moderator"] is False
    for name in ("groups", "ranking", "person", "public", "stone", "colours", "mod-queue"):
        got = call(s, name, {"id": "u-lena"})
        assert got["ok"] is False and got.get("away") is True, name
    assert call(s, "doc", {"name": "privacy-policy"})["ok"]
    assert call(s, "appeal", {"text": "Trying the preview, let me back."})["ok"]
    assert call(s, "mod-state")["standing"]["appeal"]["status"] == "open"
    call(s, "preview-standing", {"kind": "lift"})
    assert call(s, "groups")["ok"]


# ---------------------------------------------------------------- 0.20.1

def test_lead_moderators_make_keys_for_moderators_who_cannot(tmp_path):
    p = make(tmp_path)
    assert p.make_key()["error"] == "for lead moderators"
    lead = socialpreview.make_key()
    socialpreview.add_key(tmp_path, lead, lead=True)
    assert p.redeem(lead) == {"ok": True, "moderator": True, "lead": True}
    assert p.is_lead() and p.queue()["lead"] is True
    made = p.make_key()
    assert made["ok"] and len(made["key"]) == 23
    # The key it made: a moderator who cannot make keys.
    other = make(tmp_path / "other")
    (tmp_path / "other").mkdir(exist_ok=True)
    (tmp_path / "other" / socialpreview.MOD_KEYS).write_text((tmp_path / socialpreview.MOD_KEYS).read_text())
    assert other.redeem(made["key"]) == {"ok": True, "moderator": True, "lead": False}
    assert other.make_key()["error"] == "for lead moderators"
    assert "made a moderator key" in [e["action"] for e in p.queue()["log"]]


def test_finding_public_groups_by_name_and_tags(tmp_path):
    p = make(tmp_path)
    found = p.find_groups()
    names = [g["name"] for g in found["groups"]]
    # Never a private group.
    assert "Study buddies" not in names and found["of"] == len(names) == 6
    # Most members first, as it comes.
    counts = [g["count"] for g in found["groups"]]
    assert counts == sorted(counts, reverse=True)
    # By words in the name, or in a tag; by tags (all of them).
    assert [g["name"] for g in p.find_groups("kanji")["groups"]] == ["Kanji a day"]
    assert {g["name"] for g in p.find_groups("podcast")["groups"]} == {"Podcast walkers"}
    assert {g["name"] for g in p.find_groups("", ["Japanese", "Beginners"])["groups"]} == {"Kanji a day", "Manga mornings"}
    assert p.find_groups("", ["japanese", "korean"])["groups"] == []
    assert [g["name"] for g in p.find_groups(sort="name")["groups"]][0] == "Hangul hangout"
    tags = {t["text"]: t["count"] for t in found["tags"]}
    assert tags["Japanese"] == 4 and "Anime" not in tags  # (Study buddies' tags: a private group's)


def test_a_group_s_banner_and_its_members_pictures(tmp_path):
    from types import SimpleNamespace

    from sluka_desktop import social

    p = make(tmp_path)
    made = p.create("Manga club", True, "open", 10, False)
    gid = made["group"]["id"]
    holder = SimpleNamespace(server=p, numbers=lambda: {"licensed": False})
    import base64
    png = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000"
                        "1f15c4890000000d49444154789c6360000002000001e221bc330000000049454e44ae426082")
    data = "data:image/png;base64," + base64.b64encode(png).decode()
    assert social.Social._group_call(holder, "group-banner", {"id": gid, "data": data, "adult": True})["error"] == "a group banner is for licence holders"
    holder.numbers = lambda: {"licensed": True}
    assert social.Social._group_call(holder, "group-banner", {"id": gid, "data": data})["error"] == "say that you are 18 or older"
    got = social.Social._group_call(holder, "group-banner", {"id": gid, "data": data, "adult": True})
    assert got["ok"] and got["group"]["banner"] == data and got["group"]["banner_ok"] is False
    assert social.Social._group_call(holder, "group-banner", {"id": "g-kanji", "data": data, "adult": True})["error"] == \
        "only the group’s maker may change its banner"
    # Others do not see it until a moderator has said yes.
    p.data["groups"][gid]["owner"] = "u-lena"
    assert p.group(gid)["group"]["banner"] == ""
    # Members: their picture in its frame.
    p.join("g-kanji")
    lena = next(m for m in p.group("g-kanji")["group"]["members"] if m["id"] == "u-lena")
    assert lena["stone"] == "ruby" and lena["frame"] == {"style": "crystal", "gem": ""} and lena["picture"] == ""
    ines = p.find_groups("hangul")["groups"][0]
    assert ines["name"] == "Hangul hangout"
    p.join("g-vn")
    assert next(m for m in p.group("g-vn")["group"]["members"] if m["id"] == "u-ines")["frame"] == {"style": "gem", "gem": "gold"}


def test_a_sharing_group_s_numbers_for_its_members(tmp_path):
    """0.20.2: a group that shares numbers, as its members see it: each member's numbers and EXP, the totals, and
    every day's words read, hours listened and EXP, all of them together; nobody else sees it."""
    p = make(tmp_path)
    assert "stats" not in p.lookup("STDY-BDDS")["group"]
    p.join(code="STDY-BDDS", shares=True)
    st = p.group("g-study")["group"]["stats"]
    assert {m["id"] for m in st["members"]} == {"u-kenji", "u-tomas", "me"}
    assert st["totals"]["read"] == sum(m["read"] for m in st["members"]) and len(st["days"]) == 30
    tomas = next(m for m in st["members"] if m["id"] == "u-tomas")
    assert tomas["exp_30"] == sum(d["exp"] for d in socialpreview._made_up_days("u-tomas", tomas["exp"], 400, p.clock(),
                                                                                 socialpreview.PEOPLE["u-tomas"]["stats"])) or tomas["exp_30"] > 0
    assert sum(d["exp"] for d in st["days"]) == sum(m["exp_30"] for m in st["members"])
    # Not in a group that does not share.
    p.join("g-kanji")
    assert "stats" not in p.group("g-kanji")["group"]


# ---------------------------------------------------------------- 0.20.3

def test_what_waits_for_a_moderators_yes(tmp_path):
    """Groups' names, their own tags, pictures and banners: each waits for a moderator's yes; a yes lets others see
    it, a no takes it down with why (its maker told); never your own; in the moderators' log."""
    now = [1_800_000_000.0]
    p = moderator(tmp_path)
    p.clock = lambda: now[0]
    q = p.queue()
    assert [i["kind"] for i in q["items"]] == ["group-name", "tag", "group-picture"] and q["items"][2]["data"].startswith("data:image/png")
    # A group's name: unseen ("New group") and not found until let through.
    assert "Night owls kanji" not in [g["name"] for g in p.find_groups()["groups"]]
    p.join("g-owls")
    assert p.group("g-owls")["group"]["name"] == "New group"
    assert p.review("q-seed-1", True)["ok"] and p.group("g-owls")["group"]["name"] == "Night owls kanji"
    assert "Night owls kanji" in [g["name"] for g in p.find_groups()["groups"]]
    # A tag of its own, refused: taken off; why, needed.
    assert p.review("q-seed-2", False, "")["error"].startswith("say why")
    assert p.review("q-seed-2", False, "Not a level Sluka uses.")["ok"]
    assert "JLPT N2" not in [t["text"] for t in p.data["groups"]["g-night"]["tags"]]
    assert p.data["groups"]["g-night"]["refused"][-1] == {"kind": "tag", "text": "JLPT N2", "reason": "Not a level Sluka uses.", "at": now[0]}
    # A group picture, let through: others see it.
    p.data["groups"]["g-vn"]["picture"] = p.data["mod"]["queue"][2]["data"]
    assert p.review("q-seed-3", True)["ok"] and p.data["groups"]["g-vn"]["picture_ok"] is True
    assert p.review("q-seed-3", True)["error"] == "no such thing waiting"
    assert [e["action"] for e in p.queue()["log"]][:3] == ["let through", "refused", "let through"]
    # Your own: in the queue, never yours to decide; your group's name and own tags too.
    made = p.create("Readers of the night", True, "open", 10, False, ["Japanese", "Isekai fans"])["group"]
    kinds = [(i["kind"], i["text"]) for i in p.queue()["items"]]
    assert ("group-name", "Readers of the night") in kinds and ("tag", "Isekai fans") in kinds
    mine = next(i for i in p.queue()["items"] if i["gid"] == made["id"])
    assert p.review(mine["id"], True)["error"] == "not on your own"
    # Only moderators decide.
    assert make(tmp_path / "x").review("q-seed-1", True)["error"] == "for Sluka social's moderators"


def test_a_group_s_picture_and_banner_once_every_24_hours(tmp_path):
    now = [1_800_000_000.0]
    p = make(tmp_path)
    p.clock = lambda: now[0]
    gid = p.create("Manga club", True, "open", 10, False)["group"]["id"]
    assert p.set_picture(gid, "data:image/png;base64,AAAA")["ok"]
    got = p.set_picture(gid, "data:image/png;base64,BBBB")
    assert got["error"] == "a new picture once every 24 hours: again in 24 hours" and got["next"] == now[0] + 86400
    assert p.group(gid)["group"]["picture_next"] == now[0] + 86400
    # Taken away, any time -- and the 24 hours not started again by it; the banner, its own 24 hours.
    assert p.set_picture(gid, "")["ok"] and p.set_picture(gid, "data:image/png;base64,BBBB")["ok"] is False
    assert p.set_banner(gid, "data:image/png;base64,AAAA")["ok"]
    now[0] += 86400
    assert p.set_picture(gid, "data:image/png;base64,BBBB")["ok"] and p.group(gid)["group"]["picture_next"] == now[0] + 86400
    # Waiting for a yes: in the queue (the one taken away, out of it).
    assert [i["kind"] for i in p.data["mod"]["queue"] if i["gid"] == gid and i["status"] == "open"] == ["group-name", "group-banner", "group-picture"]


def test_the_level_ranking_by_exp_gained(tmp_path):
    """0.20.3: by EXP gained in the last day, 7 days, 30 days, 6 months, year -- or in all, as it was."""
    p = make(tmp_path)
    everyone = p.ranking()
    assert everyone["period"] == "all" and all("gained" not in r for r in everyone["rows"])
    assert [r["exp"] for r in everyone["rows"]] == sorted((r["exp"] for r in everyone["rows"]), reverse=True)
    for period in ("1d", "7d", "30d", "6m", "1y"):
        got = p.ranking(period)
        gained = [r["gained"] for r in got["rows"]]
        assert got["period"] == period and gained == sorted(gained, reverse=True) and [r["rank"] for r in got["rows"]] == list(range(1, len(gained) + 1))
    lena = lambda period: next(r for r in p.ranking(period)["rows"] if r["id"] == "u-lena")["gained"]  # noqa: E731
    assert lena("1d") <= lena("7d") <= lena("30d") and lena("6m") <= lena("1y")
    assert p.ranking("forever")["period"] == "all"


def test_someone_s_milestones_as_others_see_them(tmp_path):
    """0.20.6: a made-up person's milestones -- shown as it comes, Kenji's kept private (their tab locked)."""
    p = make(tmp_path)
    lena = p.person("u-lena")
    assert lena["milestones_private"] is False and len(lena["milestones"]) == len(__import__("sluka_desktop.social").social.MILESTONES)
    assert any(m["got"] for m in lena["milestones"])
    kenji = p.person("u-kenji")
    assert kenji["milestones_private"] is True and "milestones" not in kenji
    assert kenji["achievements_private"] is False and kenji["achievements"]
    # Sora shows nothing but milestones: their numbers private still.
    sora = p.person("u-sora")
    assert sora["private"] is True and sora["numbers"] == {} and "milestones" in sora


def test_someone_s_secret_milestones_with_their_milestones(tmp_path):
    p = make(tmp_path)
    assert [m["key"] for m in p.person("u-lena")["secrets"]] == ["detective", "old", "night-owl"]
    assert p.person("u-tomas")["secrets"] == []
    assert "secrets" not in p.person("u-kenji")       # (milestones private: and so the secret ones)
