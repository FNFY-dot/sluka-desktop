"""Karaoke (karaoke.py): a voice's syllables heard as they come -- one beat each, at any pace, over the game's music,
none in music alone -- and the floating subtitles told of them, live, for each line the Game, Screen and Clipboard
tabs show; the speech model checking a line after it, where asked.  The page's side (bar.js) is test_bar_page.py's.
"""

from __future__ import annotations

import math
import struct
import time
from types import SimpleNamespace

import fakes  # noqa: F401  (puts the app on the path)
from sluka_desktop import ankicards, gamesound, gametext, karaoke
from test_gametext import FakeBar, FakeClipboard, ask, wait_for
from test_speech import Player, Procs, audio, hf, install, log_of, site  # noqa: F401  (fixtures)

RATE = gamesound.RATE


def voice(syllables: int, rate: float = 7.5, loud: int = 7000, f0: float = 180.0) -> bytes:
    """A voice: ``syllables`` of them, ``rate`` a second, each a vowel's rise and fall (its pitch and harmonics)."""
    per = 1.0 / rate
    n = int(syllables * per * RATE)
    out = []
    for i in range(n):
        t = i / RATE
        env = 0.15 + 0.85 * math.sin(math.pi * ((t % per) / per)) ** 2
        x = sum(math.sin(2 * math.pi * f0 * k * t) / k for k in range(1, 6))
        out.append(int(loud * env * x / 2))
    return struct.pack(f"<{n}h", *out)


def music(seconds: float, loud: int = 1200) -> bytes:
    n = int(seconds * RATE)
    return struct.pack(f"<{n}h", *(int(loud * (math.sin(2 * math.pi * 110 * i / RATE) + 0.5 * math.sin(2 * math.pi * 660 * i / RATE)))
                                  for i in range(n)))


def hush(seconds: float) -> bytes:
    return bytes(int(seconds * RATE) * 2)


def mix(a: bytes, b: bytes) -> bytes:
    n = min(len(a), len(b)) // 2
    xs, ys = struct.unpack(f"<{n}h", a[: n * 2]), struct.unpack(f"<{n}h", b[: n * 2])
    return struct.pack(f"<{n}h", *(max(-32768, min(32767, x + y)) for x, y in zip(xs, ys)))


def heard(pcm: bytes, warm: bytes = b"", then_silent: float = 1.5) -> karaoke.BeatDetector:
    d = karaoke.BeatDetector(RATE)
    if warm:
        d.warm(warm)
    step = int(0.02 * RATE) * 2
    for i in range(0, len(pcm), step):
        d.feed(i / 2 / RATE, pcm[i:i + step])
    d.silence(then_silent)
    return d


def test_each_syllable_is_a_beat_at_any_pace():
    for pace in (5.0, 7.5, 10.0):
        d = heard(hush(0.3) + voice(12, pace) + hush(0.3))
        assert d.beats == 12, pace
        assert d.rest and d.pauses == 1
    # A breath between two phrases: a pause, and the beats of both.
    d = heard(hush(0.3) + voice(8, 8) + hush(0.35) + voice(10, 8) + hush(0.3))
    assert (d.beats, d.pauses) == (18, 2)
    kinds = [k for k, _t in d.events]
    assert kinds[0] == "voice" and kinds.count("beat") == 18 and kinds[-1] == "rest"
    # The beats' times: as they were said (the first within the first syllable).
    first = next(t for k, t in d.events if k == "beat")
    assert 0.3 <= first <= 0.3 + 1 / 8


def test_over_the_game_s_music_and_not_in_music_alone():
    said = hush(0.3) + voice(14, 8, loud=9000) + hush(0.3)
    under = music(len(said) / 2 / RATE)
    d = heard(mix(under, said), warm=music(3.0))
    assert d.beats == 14
    assert heard(music(4.0), warm=music(3.0)).beats == 0
    assert heard(hush(3.0)).beats == 0


def test_alike_is_letters_alone_kana_as_one():
    assert karaoke.alike("今日はいい天気ですね。", "今日は、いい天気ですね") == 1.0
    assert karaoke.alike("キョウハ", "きょうは") == 1.0
    assert karaoke.alike("全然違う", "今日はいい天気ですね") < 0.35
    assert karaoke.alike("", "x") == 0.0


class KaraBar(FakeBar):
    def __init__(self):
        super().__init__()
        self.told = []

    def to_page(self, message):
        self.told.append(message)
        return True


def kara(gt):
    return [m for m in gt.host.bar.told if m.get("t") == "kara"]


def build(tmp_path, procs=None, settings=None):
    Player.made = []
    config = SimpleNamespace(data_dir=tmp_path / "data", log_dir=tmp_path / "data" / "logs", network_mode="direct",
                             socks="127.0.0.1:9050", engine_dir=tmp_path / "engine", root=tmp_path)
    cards = ankicards.Cards(None, sound=gamesound.GameSound(factory=Player))
    gt = gametext.GameText(config, SimpleNamespace(bar=KaraBar()), procs=procs or Procs(), clipboard_factory=FakeClipboard,
                           popup=lambda t, x: None, cards=cards, audio={"here": True})
    cards.g = gt
    gt.start()
    if settings:
        gt.update(settings)
    return gt


def following(gt, pid=4242):
    wait_for(lambda: gt.karaoke.pid() == pid, timeout=5)
    wait_for(lambda: any(p.pid == pid and p.running for p in Player.made), timeout=5)
    return next(p for p in Player.made if p.pid == pid and p.running)


def test_a_line_s_voice_followed_and_its_beats_told_live(tmp_path):
    gt = build(tmp_path)
    try:
        assert ask(gt, "mode", {"mode": "clipboard"})["ok"]
        gt.procs.foreground = 4242  # the game in front
        game = following(gt)
        assert gt.cards.sound.status()["holders"].get("karaoke") == 4242
        gt._deliver("clipboard", "今日はいい天気ですね")
        first = kara(gt)[0]
        assert first == {"t": "kara", "n": 1, "text": "今日はいい天気ですね", "game": "ff7rebirth.exe", "beats": 0, "pauses": 0,
                         "on": False, "rest": False, "checks": False}
        game.play(voice(6, 8) + hush(0.35) + voice(6, 8) + hush(1.4), live=True)
        wait_for(lambda: any(m.get("rest") for m in kara(gt)), timeout=10)
        told = [m for m in kara(gt) if m.get("n") == 1 and "beats" in m]
        beats = [m["beats"] for m in told]
        # Told as they came, each beat in turn, to all 12; the breath between, and the rest at its end.
        assert beats == sorted(beats) and beats[-1] == 12 and len(set(beats)) >= 10
        assert told[-1]["pauses"] == 2 and told[-1]["rest"] is True
        assert gt.karaoke.state()["now"]["beats"] == 12
        # The next line: followed from its own start.
        gt._deliver("clipboard", "散歩に行こうか")
        assert kara(gt)[-1]["n"] == 2 and kara(gt)[-1]["text"] == "散歩に行こうか"
        game.play(voice(7, 8) + hush(1.4), live=True)
        wait_for(lambda: any(m.get("n") == 2 and m.get("rest") for m in kara(gt)), timeout=10)
        assert [m for m in kara(gt) if m.get("n") == 2][-1]["beats"] == 7
    finally:
        gt.close()


def test_a_voice_that_started_before_its_line_came(tmp_path):
    gt = build(tmp_path)
    try:
        ask(gt, "mode", {"mode": "clipboard"})
        gt.procs.foreground = 4242
        game = following(gt)
        # LunaTranslator copies the line a little after the game shows it: the voice has begun.
        game.play(hush(0.2) + voice(3, 8), live=True)
        gt._deliver("clipboard", "待って")
        game.play(voice(5, 8) + hush(1.4), live=True)
        wait_for(lambda: any(m.get("rest") for m in kara(gt)), timeout=10)
        assert kara(gt)[-1]["beats"] >= 7  # (the 3 before it came, but those more than 0.7 s before)
    finally:
        gt.close()


def test_whose_voice_is_listened_to(tmp_path):
    procs = Procs()
    procs.running[5151] = ("C:\\Emu\\emulator.exe", 64, "An emulator")
    gt = build(tmp_path, procs=procs)
    try:
        # The Screen tab: the program whose box is read.
        ask(gt, "mode", {"mode": "screen"})
        gt.screen.target = {"hwnd": 1, "pid": 5151, "title": "An emulator"}
        wait_for(lambda: gt.karaoke.pid() == 5151, timeout=5)
        # The Clipboard tab: the program in front -- not Sluka's own window, which keeps the one before.
        ask(gt, "mode", {"mode": "clipboard"})
        gt.procs.foreground = 4242
        wait_for(lambda: gt.karaoke.pid() == 4242, timeout=5)
        gt.procs.foreground = 1002
        time.sleep(1.2)
        assert gt.karaoke.pid() == 4242
        # Audio subtitles, Sluka Vision, off: no karaoke (their lines are not the bar's as said).
        ask(gt, "mode", {"mode": "audio"})
        wait_for(lambda: gt.karaoke.pid() == 0, timeout=5)
        wait_for(lambda: gt.cards.sound.status()["holders"].get("karaoke") is None, timeout=5)
        gt._deliver("audio", "一")
        assert not [m for m in kara(gt) if m.get("text") == "一"]
        # Turned off: none.
        ask(gt, "mode", {"mode": "clipboard"})
        ask(gt, "settings", {"settings": {"karaoke": False}})
        gt._deliver("clipboard", "二")
        assert not [m for m in kara(gt) if m.get("text") == "二"]
        assert ask(gt, "state")["karaoke"]["on"] is False
    finally:
        gt.close()


def test_the_speech_model_checks_a_line_after_it_where_asked(audio):
    gt = audio.build(answers=["今日はいい天気ですね。"])
    gt.host.bar = KaraBar()
    install(gt, "engine-cpu", "general")
    ask(gt, "settings", {"settings": {"karaoke_check": True}})
    ask(gt, "mode", {"mode": "clipboard"})
    gt.procs.foreground = 4242
    game = following(gt)
    gt._deliver("clipboard", "今日は、いい天気ですね")
    assert kara(gt)[0]["checks"] is True
    game.play(voice(10, 8) + hush(1.4), live=True)
    wait_for(lambda: any("check" in m for m in kara(gt)), timeout=20)
    check = next(m for m in kara(gt) if "check" in m)
    assert check == {"t": "kara", "n": 1, "check": 1.0}
    # The model heard the line's own sound, from just before it, in 16 kHz.
    asked = [e for e in log_of(gt.audio.downloads.target("general")) if "fields" in e]
    assert len(asked) == 1 and asked[0]["rate"] == 16000 and 1.2 <= asked[0]["seconds"] <= 3.5
    # Not asked: no check.
    ask(gt, "settings", {"settings": {"karaoke_check": False}})
    gt._deliver("clipboard", "散歩に行こうか")
    assert kara(gt)[-1]["checks"] is False
    game.play(voice(8, 8) + hush(1.4), live=True)
    wait_for(lambda: any(m.get("n") == 2 and m.get("rest") for m in kara(gt)), timeout=10)
    time.sleep(0.5)
    assert len([m for m in kara(gt) if "check" in m]) == 1
    # Leaving the tabs karaoke is in: its speech engine stops.
    checker = gt.audio._checker
    assert checker is not None and checker.alive
    ask(gt, "mode", {"mode": "off"})
    wait_for(lambda: not checker.alive, timeout=5)


def test_its_pace_started_again_for_the_game_listened_to(tmp_path):
    gt = build(tmp_path)
    try:
        ask(gt, "mode", {"mode": "clipboard"})
        gt.procs.foreground = 4242
        following(gt)
        assert ask(gt, "karaoke-reset", {}) == {"ok": True, "game": "ff7rebirth.exe"}
        assert kara(gt)[-1] == {"t": "kara", "reset": "ff7rebirth.exe"}
        # Karaoke off: every game's.
        gt.update({"karaoke": False})
        assert ask(gt, "karaoke-reset", {}) == {"ok": True, "game": ""}
        assert kara(gt)[-1] == {"t": "kara", "reset": ""}
    finally:
        gt.close()
