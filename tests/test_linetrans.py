"""Line translation (linetrans.py): the Game, Screen and Clipboard tabs' lines put into a language of Sluka's, game by
game, before the floating subtitles show them -- Google Translate's, asked of Sluka's engine (stood in for here)."""

from __future__ import annotations

import json
import threading
import time
from types import SimpleNamespace

import fakes  # noqa: F401  (puts the app on the path)
from sluka_desktop import ankicards, bar as barmod, gamesound, gametext, linetrans
from test_gametext import FakeBar, FakeClipboard, ask, wait_for
from test_karaoke import Player
from test_speech import Procs


class Store:
    """chrome.storage.local, as Sluka keeps its settings: Japanese learnt, Korean ticked too."""

    def __init__(self, active="ja", studied=("ja", "ko")):
        self.settings = {"activeLang": active, "activeLanguages": list(studied)}

    def get(self, area, keys):
        return {"settings": json.dumps(self.settings)}


class XlateBar(FakeBar):
    """The floating subtitles, Sluka's engine behind them translating: ``said`` its answers, ``slow`` how long each
    takes, ``broken`` an answer that is not one."""

    def __init__(self):
        super().__init__()
        self.asked = []
        self.langs = []
        self.told = []
        self.slow = 0.0
        self.broken = ""
        self.said = {"Good morning.": "おはようございます。", "Let's go!": "行こう！", "One.": "一。", "Two.": "二。",
                     "Three.": "三。"}

    def inject(self, text, lang=None, heard=False):
        self.lines.append(text)
        self.langs.append(lang)
        return {"ok": True}

    def to_page(self, message):
        self.told.append(message)
        return True

    def translate_line(self, text, to, timeout=12.0):
        self.asked.append((text, to))
        time.sleep(self.slow)
        if self.broken:
            return {"ok": False, "text": "", "error": self.broken}
        said = self.said.get(text, "")
        return {"ok": bool(said), "text": f"{said}" if to == "ja" else f"[{to}] {said}", "error": "" if said else "no translation"}


def build(tmp_path, store=None):
    Player.made = []
    config = SimpleNamespace(data_dir=tmp_path / "data", log_dir=tmp_path / "data" / "logs", network_mode="direct",
                             socks="127.0.0.1:9050", engine_dir=tmp_path / "engine", root=tmp_path)
    cards = ankicards.Cards(None, sound=gamesound.GameSound(factory=Player))
    host = SimpleNamespace(bar=XlateBar(), store=store if store is not None else Store())
    gt = gametext.GameText(config, host, procs=Procs(), clipboard_factory=FakeClipboard, popup=lambda t, x: None,
                           cards=cards, audio={"here": True})
    cards.g = gt
    gt.start()
    ask(gt, "mode", {"mode": "clipboard"})
    gt.procs.foreground = 4242  # FINAL FANTASY VII REBIRTH, in front
    return gt


def test_a_game_s_lines_translated_into_the_language_chosen_for_it(tmp_path):
    gt = build(tmp_path)
    bar = gt.host.bar
    try:
        wait_for(lambda: gt.translate.game() == "ff7rebirth.exe", timeout=5)
        state = ask(gt, "state")["translate"]
        assert state["game"] == "ff7rebirth.exe" and state["lang"] == ""
        assert state["langs"] == [{"id": "ja", "name": "Japanese", "sluka": True}, {"id": "ko", "name": "Korean", "sluka": False}]
        # Not asked for: shown as it came.
        gt._deliver("clipboard", "Good morning.")
        assert bar.lines == ["Good morning."] and bar.asked == []
        # Asked for, for this game: into Japanese, the translation alone shown -- in Japanese, as the bar is told.
        assert ask(gt, "translate-game", {"lang": "ja"}) == {"ok": True, "game": "ff7rebirth.exe", "lang": "ja"}
        assert gt.settings["translate_games"] == {"ff7rebirth.exe": "ja"} and gt.settings["translate_lang"] == "ja"
        gt._deliver("clipboard", "Let's go!")
        wait_for(lambda: len(bar.lines) == 2, timeout=5)
        assert bar.asked == [("Let's go!", "ja")] and bar.lines[-1] == "行こう！" and bar.langs[-1] == "ja"
        assert gt.last_line["text"] == "行こう！" and gt.last_line["translated"] == "ja"
        assert ask(gt, "state")["translate"]["last"]["ok"] is True
        # Korean, another of yours: the bar told the line is in Korean.
        ask(gt, "translate-game", {"lang": "ko"})
        gt._deliver("clipboard", "Good morning.")
        wait_for(lambda: len(bar.lines) == 3, timeout=5)
        assert bar.lines[-1] == "[ko] おはようございます。" and bar.langs[-1] == "ko"
        # Another game in front: as it comes -- the bar told once that the line is in Sluka's own language again.
        gt.procs.running[77] = ("C:\\Games\\Other\\other.exe", 64, "Other")
        gt.procs.foreground = 77
        gt._deliver("clipboard", "Three.")
        gt._deliver("clipboard", "Two.")
        assert bar.lines[-2:] == ["Three.", "Two."] and bar.langs[-2:] == ["", None]
        # Turned off for the first game: as it comes there too.
        gt.procs.foreground = 4242
        assert ask(gt, "translate-game", {"lang": ""})["ok"]
        assert gt.settings["translate_games"] == {}
        gt._deliver("clipboard", "One.")
        assert bar.lines[-1] == "One."
    finally:
        gt.close()


def test_translated_lines_in_turn_the_newest_shown_none_held_up(tmp_path):
    gt = build(tmp_path)
    bar = gt.host.bar
    try:
        wait_for(lambda: gt.translate.game() == "ff7rebirth.exe", timeout=5)
        ask(gt, "translate-game", {"lang": "ja"})
        bar.slow = 0.4
        started = time.monotonic()
        for line in ("One.", "Two.", "Three."):
            gt._deliver("clipboard", line)
        assert time.monotonic() - started < 0.2  # (the game's text is never held up)
        wait_for(lambda: bar.lines and bar.lines[-1] == "三。", timeout=5)
        time.sleep(0.6)
        # "One." was being translated as the others came; "Two." was no longer the newest by its turn.
        assert ("Two.", "ja") not in bar.asked and "二。" not in bar.lines and bar.lines[-1] == "三。"
        assert bar.lines.index("三。") == len(bar.lines) - 1
    finally:
        gt.close()


def test_a_line_not_translated_is_shown_as_it_came(tmp_path):
    gt = build(tmp_path)
    bar = gt.host.bar
    try:
        wait_for(lambda: gt.translate.game() == "ff7rebirth.exe", timeout=5)
        ask(gt, "translate-game", {"lang": "ja"})
        bar.broken = "Google Translate did not answer in time"
        gt._deliver("clipboard", "Good morning.")
        wait_for(lambda: bar.lines == ["Good morning."], timeout=5)
        assert bar.langs == [None]
        last = ask(gt, "state")["translate"]["last"]
        assert last["ok"] is False and last["error"] == "Google Translate did not answer in time"
    finally:
        gt.close()


def test_karaoke_does_not_follow_a_translated_line(tmp_path):
    gt = build(tmp_path)
    bar = gt.host.bar
    try:
        wait_for(lambda: gt.translate.game() == "ff7rebirth.exe", timeout=5)
        gt._deliver("clipboard", "Good morning.")
        assert [m for m in bar.told if m.get("t") == "kara" and m.get("text") == "Good morning."]
        assert gt.karaoke._line is not None
        ask(gt, "translate-game", {"lang": "ja"})
        gt._deliver("clipboard", "Let's go!")
        wait_for(lambda: bar.lines[-1] == "行こう！", timeout=5)
        assert gt.karaoke._line is None
        assert not [m for m in bar.told if m.get("t") == "kara" and m.get("text") in ("行こう！", "Let's go!")]
    finally:
        gt.close()


def test_the_languages_offered_and_the_settings_kept(tmp_path):
    gt = build(tmp_path, Store(active="custom-1", studied=("custom-1", "custom-2", "zh")))
    try:
        assert [l["id"] for l in gt.translate.languages()] == ["custom-1", "zh"]  # (another custom one: not readable)
        # A language that is not one of Sluka's now: not translated.
        gt.update({"translate_games": {"FF7Rebirth.EXE": "ja", "C:\\x\\b.exe": "zh", "bad": 3, "": "ja", "c.exe": "j a"}})
        assert gt.settings["translate_games"] == {"ff7rebirth.exe": "ja", "b.exe": "zh"}
        assert gt.translate.target("clipboard", "ff7rebirth.exe") == "" and gt.translate.target("clipboard", "B.exe") == "zh"
        assert ask(gt, "translate-game", {"game": "z.exe", "lang": "no such!"})["ok"] is False
    finally:
        gt.close()
    # Kept between starts.
    gt = build(tmp_path)
    try:
        assert gt.settings["translate_games"] == {"ff7rebirth.exe": "ja", "b.exe": "zh"}
    finally:
        gt.close()


def test_the_bar_asks_the_engine_and_takes_its_answer(tmp_path):
    """bar.py: the translation asked of the engine as the bar's own message, its answer kept from the page."""
    told = []

    class Engine:
        def add_player(self, player):
            pass

        def incoming(self, player, message):
            told.append(message)
            if message["t"] == "xlate":
                threading.Timer(0.05, lambda: player.send({"t": "xlated", "id": message["id"], "ok": True,
                                                           "text": "おはよう", "error": ""})).start()

    config = SimpleNamespace(data_dir=tmp_path, bar_button="bottom-left")
    host = SimpleNamespace(mpv=Engine())
    b = barmod.Bar(config, host)
    assert b.translate_line("Morning", "ja")["ok"] is False  # (no page yet)
    player = b._player()
    player.said_hello = True
    page = len(b._queue)
    assert b.translate_line("Morning", "ja") == {"ok": True, "text": "おはよう", "error": ""}
    assert told[-1] == {"t": "xlate", "id": 2, "text": "Morning", "to": "ja"}
    assert len(b._queue) == page  # (the answer is the app's, not the page's)
    # No answer: not waited for long.
    host.mpv.incoming = lambda p, m: None
    started = time.monotonic()
    assert b.translate_line("Morning", "ja", timeout=0.3)["error"] == "Google Translate did not answer in time"
    assert time.monotonic() - started < 1
    # A line said in Sluka's own language again: told so.
    b.inject("x", "")
    assert b._queue[-1]["lang"] == ""
