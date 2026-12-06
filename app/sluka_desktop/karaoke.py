# SPDX-License-Identifier: LicenseRef-Sluka
# Copyright (c) 2026 Sluka. Part of Sluka Desktop; see LICENSE.txt.
"""Karaoke: the words of a line on the floating subtitles lit up as the game's voice says them -- live, with nothing
downloaded and no model, for the Game, Screen and Clipboard tabs of the game text menu.

Every syllable said -- every mora of Japanese (か, き, ん, っ) -- is a small rise and fall of the voice's loudness,
its vowel.  As a line is shown, the game's own sound (gamesound.py: that program's alone, as its Anki cards take it)
is listened to from just before the line came, and each of those beats is told to the floating subtitles' page as it
is heard (BeatDetector: how loud the voice is, 100 times a second, in the band speech is loudest in).  The page knows
the line's words and how each is read (the engine's readings), so how many beats each takes: each beat lights the next
one, live; the voice pausing holds the light, and at the pause after a phrase (、。) it is set on the next one, so
that a beat missed or one too many is put right where the speaker breathes (bar.js, its karaoke).

After the line, how many beats were heard against how many syllables it has tunes the pace for the next lines of that
game.  Where you ask for it (Audio settings) and a speech engine and model are downloaded, the speech model then checks,
after the line, that the voice did say it (speech.py), so that a line said otherwise -- a grunt, a line not voiced --
does not tune the pace: the model is used after the fact, never to light the words.

Nothing of the sound is written to disk or sent anywhere: only how many beats were heard goes to the page.
"""

from __future__ import annotations

import array
import collections
import difflib
import logging
import math
import os
import sys
import threading
import unicodedata

from . import gamesound, winproc

log = logging.getLogger("sluka.karaoke")

#: The tabs whose lines are lit (Audio's lines come after they are said; Sluka Vision's are not on the bar).
MODES = ("game", "screen", "clipboard")
FRAME = 0.01
#: How much louder than what is under it (the game's music, its quiet) the voice is to be heard, in dB.
VOICE_DB = 8.0
#: The quietest a voice is (dBFS, in its band).
VOICE_LEAST = -50.0
#: How far the voice falls between two syllables at least (dB), and how close two are at most (seconds).
DIP_DB = 2.5
BEAT_GAP = 0.075
#: How long the voice is to stop for a pause (a breath, a comma), and for the line to rest (said, or waiting).
PAUSE = 0.15
REST = 1.0
#: From how long before a line came its voice is listened for (a hook's line comes as it is drawn; a copied one later).
LEAD = {"game": 0.3, "screen": 0.5, "clipboard": 0.7}
#: How long a line is followed at most, and how long its voice is waited for.
LINE_MOST = 30.0
VOICE_WAIT = 8.0
#: How often the page is told, at most (but every beat is told).
TELL_EVERY = 0.03
#: How long the sound is kept back for a check by the speech model, at most.
CHECK_MOST = 30.0


def _db(energy: float) -> float:
    return 10.0 * math.log10(energy / 1073741824.0 + 1e-10)


class BeatDetector:
    """A voice's syllables, heard as they come: ``feed`` it the game's sound (16-bit, one channel, at ``rate``) with
    the time it began, and read ``events`` -- ("voice", t) as the voice starts, ("beat", t) at each syllable, ("pause",
    t) as it stops for a breath, ("rest", t) as it has stopped for a while -- and the counts kept of them."""

    def __init__(self, rate: int = gamesound.RATE):
        self.rate = int(rate)
        self.frame = max(1, int(self.rate * FRAME))
        self.step = max(1, self.rate // 8000)  # (about 8 kHz is enough to hear vowels by)
        # A high-pass of about 250 Hz at that rate: the drums and the bass of the game's music left out.
        rc, dt = 1.0 / (2 * math.pi * 250.0), self.step / self.rate
        self._a = rc / (rc + dt)
        self._x = self._y = 0.0
        self._left = array.array("h")
        self.t: float | None = None
        self._levels: collections.deque = collections.deque(maxlen=int(6.0 / FRAME))
        self._count = 0
        self.floor = VOICE_LEAST - VOICE_DB
        self._smooth: collections.deque = collections.deque(maxlen=3)
        self._p1: tuple | None = None   # the smoothed level a frame ago, and its time
        self._p2: float | None = None   # ... and two
        self._dip = math.inf
        self._last_beat = -math.inf
        self.voice = False
        self.quiet = 0.0
        self.rest = False
        self.beats = 0
        self.pauses = 0
        self.voiced = 0.0
        self._beats_at_pause = 0
        self.events: list[tuple[str, float]] = []

    # -------------------------------------------------------------- the sound

    def _samples(self, pcm: bytes) -> array.array:
        samples = array.array("h")
        samples.frombytes(bytes(pcm[: len(pcm) - len(pcm) % 2]))
        if sys.byteorder != "little":
            samples.byteswap()
        return samples

    def _energy(self, samples) -> float:
        a, x0, y0 = self._a, self._x, self._y
        step = self.step
        total = 0.0
        n = 0
        for i in range(0, len(samples) - step + 1, step):
            x = sum(samples[i:i + step]) / step if step > 1 else samples[i]
            y = a * (y0 + x - x0)
            x0, y0 = x, y
            total += y * y
            n += 1
        self._x, self._y = x0, y0
        return total / n if n else 0.0

    def warm(self, pcm: bytes) -> None:
        """The sound before the line: heard only to know how loud the game is under its voices."""
        samples = self._samples(pcm)
        for i in range(0, len(samples) - self.frame + 1, self.frame):
            level = _db(self._energy(samples[i:i + self.frame]))
            self._levels.append(level)
        self._floor_now()

    def feed(self, at: float, pcm: bytes) -> None:
        if self.t is None:
            self.t = float(at)
        self._left.extend(self._samples(pcm))
        frame = self.frame
        while len(self._left) >= frame:
            chunk = self._left[:frame]
            del self._left[:frame]
            self._frame(chunk)
            self.t += frame / self.rate

    def silence(self, seconds: float) -> None:
        """Nothing came for ``seconds`` (the game was silent, Windows handing nothing over): heard as quiet."""
        for _ in range(int(seconds / FRAME)):
            self._frame(None)
            self.t = (self.t or 0.0) + FRAME

    # -------------------------------------------------------------- what is heard

    def _floor_now(self) -> None:
        if self._levels:
            ordered = sorted(self._levels)
            self.floor = ordered[int(len(ordered) * 0.1)]

    def _frame(self, samples) -> None:
        t = self.t or 0.0
        level = _db(self._energy(samples)) if samples is not None else -100.0
        self._levels.append(level)
        self._count += 1
        if self._count <= 50 or self._count % 20 == 0:
            self._floor_now()
        self._smooth.append(level)
        s = sum(self._smooth) / len(self._smooth)
        on = max(VOICE_LEAST, self.floor + VOICE_DB)
        voiced = s >= (on - 3.0 if self.voice else on)
        # A syllable: the voice at its loudest a frame ago, having fallen enough since the last one.
        if self._p1 is not None and self._p2 is not None:
            p1, t1, v1 = self._p1
            if v1 and p1 >= self._p2 and p1 > s and p1 - self._dip >= DIP_DB and t1 - self._last_beat >= BEAT_GAP:
                self.beats += 1
                self._last_beat = t1
                self._dip = p1
                self.events.append(("beat", t1))
        self._dip = min(self._dip, s)
        self._p2 = self._p1[0] if self._p1 is not None else None
        self._p1 = (s, t, voiced)
        if voiced:
            self.voiced += FRAME
            self.quiet = 0.0
            if not self.voice:
                self.voice = True
                self.events.append(("voice", t))
            if self.rest:
                self.rest = False
        else:
            self.quiet += FRAME
            if self.voice and self.quiet >= PAUSE:
                self.voice = False
                if self.beats > self._beats_at_pause:
                    self.pauses += 1
                    self._beats_at_pause = self.beats
                    self.events.append(("pause", t))
            if not self.rest and self.beats and self.quiet >= REST:
                self.rest = True
                self.events.append(("rest", t))


# ---------------------------------------------------------------- after the line: did the voice say it?

def _plain(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "").lower()
    out = []
    for ch in text:
        if "ァ" <= ch <= "ヶ":  # katakana as hiragana
            ch = chr(ord(ch) - 0x60)
        if unicodedata.category(ch)[0] in "LN":
            out.append(ch)
    return "".join(out)


def alike(said: str, shown: str) -> float:
    """How alike what the speech model heard and the line shown are (0 to 1), letters alone, kana as one."""
    a, b = _plain(said), _plain(shown)
    if not a or not b:
        return 0.0
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


# ---------------------------------------------------------------- the tabs' karaoke

class Karaoke:
    """Karaoke for the floating subtitles: which program's voice is listened to, each line followed as it is said,
    and its beats told to the bar's page."""

    def __init__(self, owner, clock=None):
        self.g = owner
        self.clock = clock or gamesound.now
        self._lock = threading.RLock()
        self._pid = 0
        self._exe = ""
        self._n = 0
        self._line: dict | None = None
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._next = 0.0
        self.last: dict = {}
        self.lines = 0

    # -------------------------------------------------------------- whose voice

    def wanted(self) -> bool:
        s = self.g.settings
        return bool(s.get("karaoke", True)) and s.get("mode") in MODES

    def pid(self) -> int:
        with self._lock:
            return self._pid if self.wanted() else 0

    def _front(self) -> int:
        """The program in front, where it is not Sluka's own (nor a program that is no game)."""
        try:
            pid = int(self.g.procs.foreground_pid() or 0)
        except Exception:
            return 0
        if not pid:
            return 0
        try:
            mine = self.g.screen._mine()
        except Exception:
            mine = {os.getpid()}
        if pid in mine:
            return 0
        path = ""
        try:
            path = self.g.procs.exe(pid) or ""
        except Exception:
            pass
        if os.path.basename(path.replace("\\", "/")).lower() in winproc.NOT_GAMES:
            return 0
        return pid

    def _which(self) -> int:
        mode = self.g.settings.get("mode")
        game = self.g._card_game()
        hooked = int(game["pid"]) if game and game.get("pid") else 0
        if mode == "game":
            return hooked
        if mode == "screen":
            target = getattr(self.g.screen, "target", None)
            pid = int((target or {}).get("pid") or 0)
            return pid or self._front() or self._pid
        if mode == "clipboard":
            return hooked or self._front() or self._pid
        return 0

    def tick(self, now: float) -> None:
        if now < self._next:
            return
        self._next = now + 0.5
        wanted = self.wanted()
        pid = self._which() if wanted else 0
        changed = False
        with self._lock:
            if pid != self._pid:
                self._pid, changed = pid, True
                exe = ""
                if pid:
                    try:
                        exe = os.path.basename((self.g.procs.exe(pid) or "").replace("\\", "/"))
                    except Exception:
                        exe = ""
                self._exe = exe
            if not wanted:
                self._line = None
            running = self._thread is not None and self._thread.is_alive()
        if changed:
            self.g._follow_sound()
        if wanted and not running:
            self._stop = threading.Event()
            self._thread = threading.Thread(target=self._run, args=(self._stop,), name="sluka-karaoke", daemon=True)
            self._thread.start()
        elif not wanted and running:
            self._stop.set()
            stop_checker = getattr(getattr(self.g, "audio", None), "stop_checker", None)
            if stop_checker is not None:
                stop_checker()

    # -------------------------------------------------------------- a line

    def line(self, source: str, text: str, at: float | None = None) -> None:
        """A line shown on the floating subtitles (gametext._deliver): its voice listened for, from just before it."""
        if source not in MODES or not self.wanted():
            return
        text = str(text or "").replace("\r\n", "\n").replace("\r", "\n").strip()
        if not text:
            return
        with self._lock:
            pid = self._pid or self._which()
            self._n += 1
            n = self._n
            at = float(at) if at is not None else self.clock()
            self._line = {"n": n, "text": text, "at": at, "start": at - LEAD.get(source, 0.4), "pid": pid,
                          "det": None, "cursor": None, "sent": {}, "told": 0.0, "pcm": bytearray(), "rate": 0,
                          "voice": False, "done": False, "checked": False}
            exe = self._exe
        checks = False
        if self.g.settings.get("karaoke_check"):
            audio = getattr(self.g, "audio", None)
            try:
                checks = bool(audio is not None and audio.here and audio.engine()[0] and audio.model()[0])
            except Exception:
                checks = False
        self._tell({"t": "kara", "n": n, "text": text, "game": exe or "", "beats": 0, "pauses": 0, "on": False,
                    "rest": False, "checks": checks})

    def _tell(self, message: dict) -> None:
        bar = getattr(self.g.host, "bar", None)
        to_page = getattr(bar, "to_page", None)
        if to_page is None:
            return
        try:
            to_page(message)
        except Exception:
            log.exception("karaoke: the floating subtitles could not be told")

    def _run(self, stop: threading.Event) -> None:
        while not stop.wait(0.025):
            with self._lock:
                line = self._line
            if line is None or line["done"]:
                continue
            try:
                self._follow(line)
            except Exception:
                log.exception("karaoke: a line could not be followed")
                line["done"] = True

    def _follow(self, line: dict) -> None:
        now = self.clock()
        if now - line["at"] > LINE_MOST:
            self._end(line)
            return
        pid = line["pid"]
        sound = getattr(self.g.cards, "sound", None)
        ring = sound.ring(pid) if pid and sound is not None else None
        if ring is None:
            if now - line["at"] > VOICE_WAIT:
                self._end(line)
            return
        det = line["det"]
        if det is None:
            det = line["det"] = BeatDetector(ring.rate)
            line["rate"] = ring.rate
            span = ring.span()
            if span is not None and span[0] < line["start"]:
                det.warm(ring.cut(max(span[0], line["start"] - 3.0), line["start"]))
            line["cursor"] = line["start"]
            det.t = line["start"]
        span = ring.span()
        end = span[1] if span is not None else line["cursor"]
        if end > line["cursor"] + 0.001:
            pcm = ring.cut(line["cursor"], end)
            det.feed(line["cursor"], pcm)
            if len(line["pcm"]) < CHECK_MOST * ring.rate * 2:
                line["pcm"] += pcm
            line["cursor"] = end
        elif now - line["cursor"] > 0.3:
            # Nothing came (the game is silent, and Windows hands nothing over): quiet, up to a little before now.
            gap = now - 0.25 - line["cursor"]
            det.silence(gap)
            line["cursor"] += int(gap / FRAME) * FRAME
        if det.events:
            det.events.clear()
        state = {"beats": det.beats, "pauses": det.pauses, "on": det.voice, "rest": det.rest}
        if state != line["sent"] and (now - line["told"] >= TELL_EVERY or state["rest"] != line["sent"].get("rest")
                                      or state["beats"] != line["sent"].get("beats")):
            line["sent"] = state
            line["told"] = now
            self._tell({"t": "kara", "n": line["n"], **state, "voiced": round(det.voiced, 2)})
        if not det.beats and now - line["at"] > VOICE_WAIT:
            self._end(line)  # (a line not voiced)
        elif det.rest and det.beats >= 4 and not line["checked"]:
            line["checked"] = True
            self._check(line)

    def _end(self, line: dict) -> None:
        line["done"] = True
        det = line["det"]
        with self._lock:
            if det is not None and det.beats:
                self.lines += 1
                self.last = {"beats": det.beats, "pauses": det.pauses, "voiced": round(det.voiced, 2), "game": self._exe}

    # -------------------------------------------------------------- after the line

    def _check(self, line: dict) -> None:
        """Where asked (Audio settings) and a speech engine and model are downloaded: whether the voice said the line,
        by the speech model, after it -- for the page to tune its pace by that line or not."""
        if not self.g.settings.get("karaoke_check"):
            return
        audio = getattr(self.g, "audio", None)
        if audio is None or not hasattr(audio, "heard_text"):
            return
        pcm, rate, text, n = bytes(line["pcm"]), line["rate"], line["text"], line["n"]

        def run():
            said = audio.heard_text(pcm, rate)
            if said is None:
                return
            score = round(alike(said, text), 2)
            log.info("karaoke: line %d checked by the speech model: %.2f alike", n, score)
            self._tell({"t": "kara", "n": n, "check": score})

        threading.Thread(target=run, name="sluka-karaoke-check", daemon=True).start()

    def skip(self) -> None:
        """A line shown that is not followed (one translated, linetrans.py: its voice says another language): the
        line before it is followed no more."""
        with self._lock:
            self._line = None

    def reset(self) -> dict:
        """karaoke's pace started again (the side panel's karaoke menu): the game's whose voice is listened to, or
        every game's where none is."""
        with self._lock:
            game = self._exe if self.wanted() else ""
        self._tell({"t": "kara", "reset": game})
        return {"ok": True, "game": game}

    # -------------------------------------------------------------- the app

    def state(self) -> dict:
        with self._lock:
            line = self._line
            det = line["det"] if line else None
            return {"on": self.wanted(), "pid": self._pid if self.wanted() else 0, "game": self._exe, "lines": self.lines,
                    "last": dict(self.last),
                    "now": {"n": line["n"], "beats": det.beats if det else 0, "voice": det.voice if det else False}
                    if line else None}

    def close(self) -> None:
        self._stop.set()
        with self._lock:
            self._line = None
