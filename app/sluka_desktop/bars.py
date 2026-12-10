# SPDX-License-Identifier: LicenseRef-Sluka
# Copyright (c) 2026 Sluka. Part of Sluka Desktop; see LICENSE.txt.
"""
More than one floating subtitle bar (0.22.0): up to five, each its own
language, for reading a game in two (or more) of the languages you learn.

Bar 1 is the floating subtitles as they always were (bar.py): the game's own
line, from the Game, Screen, Clipboard and Audio tabs, with karaoke and the
Anki clip.  Bars 2 to 5 each show Bar 1's line put into another language you
learn, by the translator chosen for it -- Google Translate (as Sluka's word
panel asks it), DeepL or Microsoft Translator (translators.py, with the
user's own free key) -- and read, coloured, clicked, graded and carded in
that language as any line is: each is one more ``bar.Bar`` (``index`` 2 to
5), a player of the engine's of its own, its own window, place and size.

How many there are is chosen under the floating subtitles' ⋯ in the side
panel (``count``, 1 to 5), each one's language and translator under its tab
in Game text; kept in data/bars.json.  They are on while Bar 1 is.

Each bar translates in turn, on a thread of its own, so that no bar (and no
game) is held up by another: a line that comes while one is translated
waits, and one no longer the newest when its turn comes is left out.  A
line not translated is shown as it came, and the bar's tab says why.
"""

from __future__ import annotations

import json
import logging
import re
import threading
import time
from pathlib import Path

from . import translators
from .host import error_response, json_response

log = logging.getLogger(__name__)

MOST = 5
LANG_ID = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,40}$")
BODY_MOST = 16 * 1024
#: How long a bar just shown is waited for, for Google Translate (asked through its page).
PAGE_WAIT = 8.0


class _Worker:
    """One bar's translations, one at a time, the newest line only."""

    def __init__(self, bars: "Bars", n: int):
        self.bars = bars
        self.n = n
        self._cond = threading.Condition()
        self._next = None  # (text, lang, heard) waiting
        self._stop = False
        self._thread: threading.Thread | None = None

    def give(self, line) -> None:
        with self._cond:
            self._next = line
            if self._thread is None or not self._thread.is_alive():
                self._thread = threading.Thread(target=self._run, name=f"sluka-bar{self.n}", daemon=True)
                self._thread.start()
            self._cond.notify()

    def stop(self) -> None:
        with self._cond:
            self._stop = True
            self._next = None
            self._cond.notify()

    def _run(self) -> None:
        while True:
            with self._cond:
                while self._next is None and not self._stop:
                    if not self._cond.wait(60):
                        self._thread = None
                        return
                if self._stop:
                    return
                line, self._next = self._next, None
            try:
                self.bars._show(self.n, *line)
            except Exception:
                log.exception("bar %d: a line could not be shown", self.n)


class Bars:
    def __init__(self, config, host, first, make_bar=None):
        self.config = config
        self.host = host
        self.first = first
        self.file = Path(config.data_dir) / "bars.json"
        self.keys = translators.Keys(config.data_dir)
        self._lock = threading.RLock()
        settings = self._load()
        self.count = settings["count"]
        self.settings = settings["bars"]
        if make_bar is None:
            from .bar import Bar

            def make_bar(n):
                return Bar(config, host, index=n)

        #: Bars 2 to 5 (bar.Bar, index n), made now; their windows open only while counted and Bar 1 is on.
        self.extra = {n: make_bar(n) for n in range(2, MOST + 1)}
        for bar in [first, *self.extra.values()]:
            bar.count_of = lambda: self.count
        for n, bar in self.extra.items():
            bar.shell = getattr(first, "shell", None)
            # On while Bar 1 is and they are counted: never on by themselves, from one start to the next.
            bar.state["on"] = False
        self._workers = {n: _Worker(self, n) for n in self.extra}
        #: Each bar's last line: {"ok", "text", "from", "by", "ms", "error", "at"}.
        self.last: dict[int, dict] = {}
        self._line = None  # Bar 1's last (text, lang, heard)
        first.mirror = self.line
        first.on_changed = self._first_on

    # ------------------------------------------------------------ settings

    def _load(self) -> dict:
        try:
            found = json.loads(self.file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            found = {}
        out = {"count": 1, "bars": {n: {"lang": "", "translator": "google"} for n in range(2, MOST + 1)}}
        if not isinstance(found, dict):
            return out
        count = found.get("count")
        if isinstance(count, int) and not isinstance(count, bool) and 1 <= count <= MOST:
            out["count"] = count
        bars = found.get("bars") if isinstance(found.get("bars"), dict) else {}
        for key, value in bars.items():
            try:
                n = int(key)
            except (TypeError, ValueError):
                continue
            if n not in out["bars"] or not isinstance(value, dict):
                continue
            lang = value.get("lang")
            if isinstance(lang, str) and (lang == "" or LANG_ID.match(lang)):
                out["bars"][n]["lang"] = lang
            if value.get("translator") in translators.NAMES:
                out["bars"][n]["translator"] = value["translator"]
        return out

    def _save(self) -> None:
        with self._lock:
            keep = {"count": self.count, "bars": {str(n): dict(v) for n, v in self.settings.items()}}
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            partial = self.file.with_suffix(".json.new")
            partial.write_text(json.dumps(keep, indent=1), encoding="utf-8")
            partial.replace(self.file)
        except OSError as err:
            log.warning("the bars' settings could not be kept: %s", err)

    def most(self) -> int:
        """How many bars this app's windows can show (Windows' shell: five; elsewhere one)."""
        shell = getattr(self.first, "shell", None)
        return MOST if shell is not None and getattr(shell, "bars_most", 1) >= MOST else 1

    def shown(self) -> int:
        """How many bars are shown: as many as chosen, as this app can show."""
        return max(1, min(self.count, self.most()))

    # ------------------------------------------------------------ on, off, how many

    def start(self) -> None:
        for bar in self.extra.values():
            bar.start()

    def follow_first(self) -> None:
        """Bar 1 shown at the app's start: the others counted with it."""
        self._first_on(self.first.on)

    def _first_on(self, on: bool) -> None:
        """Bar 1 put on or off: the others with it, as many as are counted."""
        for n, bar in self.extra.items():
            want = on and n <= self.shown()
            if want != bar.on:
                bar.set_on(want)

    def set_count(self, count: int) -> int:
        count = max(1, min(MOST, int(count)))
        with self._lock:
            changed = count != self.count
            self.count = count
        if changed:
            self._save()
            log.info("%d floating subtitle bar%s", count, "" if count == 1 else "s")
        self._first_on(self.first.on)
        for bar in [self.first, *self.extra.values()]:
            bar.tell_count()
        # A bar newly shown has Bar 1's line at once.
        line = self._line
        if line is not None:
            for n in self.extra:
                if n <= self.shown():
                    self._workers[n].give(line)
        return self.count

    def set_bar(self, n: int, lang=None, translator=None) -> dict:
        if n not in self.settings:
            return {"ok": False, "error": "no such bar"}
        with self._lock:
            if lang is not None:
                if not isinstance(lang, str) or (lang and not LANG_ID.match(lang)):
                    return {"ok": False, "error": "not a language"}
                self.settings[n]["lang"] = lang
            if translator is not None:
                if translator not in translators.NAMES:
                    return {"ok": False, "error": "not a translator"}
                self.settings[n]["translator"] = translator
        self._save()
        line = self._line
        if line is not None and n <= self.shown():
            self._workers[n].give(line)  # (shown again, in its new language)
        return {"ok": True}

    # ------------------------------------------------------------ lines

    def line(self, text: str, lang, heard: bool) -> None:
        """Bar 1's line (bar.Bar.inject): to each other bar shown, to be put into its language."""
        line = (str(text or ""), lang if isinstance(lang, str) else None, bool(heard))
        self._line = line
        for n in self.extra:
            if n <= self.shown() and self.extra[n].on:
                self._workers[n].give(line)

    def _show(self, n: int, text: str, lang, heard: bool) -> None:
        bar = self.extra[n]
        if not text:
            bar.inject("")
            return
        with self._lock:
            want = dict(self.settings[n])
        to = want["lang"]
        by = want["translator"]
        if not to:
            self.last[n] = {"ok": False, "error": "Choose this bar's language, under its tab.", "at": time.time(), "by": by}
            bar.inject(text, lang) if lang else bar.inject(text)
            return
        if lang and lang == to:
            # Already in it.
            self.last[n] = {"ok": True, "text": text[:300], "from": text[:300], "by": "", "ms": 0, "at": time.time()}
            bar.inject(text, to, heard=heard) if heard else bar.inject(text, to)
            return
        began = time.monotonic()
        try:
            said = self.translate(bar, by, text, to)
            if not said:
                raise translators.TranslateError("The translation came back empty.")
        except translators.TranslateError as err:
            self.last[n] = {"ok": False, "error": str(err), "from": text[:300], "by": by, "at": time.time()}
            log.info("bar %d: a line was not translated: %s", n, err)
            bar.inject(text, lang) if lang else bar.inject(text)
            return
        ms = int((time.monotonic() - began) * 1000)
        self.last[n] = {"ok": True, "text": said[:300], "from": text[:300], "by": by, "ms": ms, "at": time.time()}
        if self._line is not None and self._line[0] != text:
            return  # (a newer line came meanwhile: it is on its way)
        bar.inject(said, to, heard=heard) if heard else bar.inject(said, to)

    def translate(self, bar, by: str, text: str, to: str) -> str:
        if by == "google":
            # Asked through the bar's own page and its engine: a bar just shown is waited for a moment.
            end = time.monotonic() + PAGE_WAIT
            while time.monotonic() < end and bar.on and not (bar.player is not None and bar.player.said_hello):
                time.sleep(0.1)
            answer = bar.translate_line(text, to, timeout=translators.TIMEOUT)
            if not answer.get("ok"):
                raise translators.TranslateError(answer.get("error") or "Google Translate gave no translation.")
            return answer["text"]
        from .dictionaries import opener_for

        try:
            opener = opener_for(self.config)
        except OSError as err:
            raise translators.TranslateError(str(err)) from None
        if by == "deepl":
            return translators.deepl(opener, self.keys.get("deepl"), text, to)
        return translators.microsoft(opener, self.keys.get("microsoft"), self.keys.get("microsoft_region"), text, to)

    # ------------------------------------------------------------ the side panel's calls

    def languages(self) -> list[dict]:
        games = getattr(self.host, "games", None)
        try:
            return games.translate.languages() if games is not None else []
        except Exception:
            return []

    def state(self) -> dict:
        with self._lock:
            settings = {n: dict(v) for n, v in self.settings.items()}
        return {
            "count": self.count, "shown": self.shown(), "most": self.most(), "on": self.first.on,
            "bars": [{"n": n, **settings[n], "on": self.extra[n].on, "last": self.last.get(n) or {}} for n in sorted(settings)],
            "langs": self.languages(), "keys": self.keys.told(),
        }

    def api(self, name: str, args: dict):
        if name == "state":
            return json_response(self.state())
        if name == "count":
            count = args.get("count")
            if not isinstance(count, int) or isinstance(count, bool):
                return error_response(400, "count: 1 to 5")
            self.set_count(count)
            return json_response(self.state())
        if name == "set":
            n = args.get("n")
            if not isinstance(n, int) or isinstance(n, bool):
                return error_response(400, "which bar")
            answer = self.set_bar(n, args.get("lang"), args.get("translator"))
            return json_response({**answer, **self.state()})
        if name == "keys":
            answer = self.keys.set({k: v for k, v in args.items() if k in ("deepl", "microsoft", "microsoft_region")})
            return json_response({**answer, **self.state()})
        return error_response(404, "no such call")

    def close(self) -> None:
        for worker in self._workers.values():
            worker.stop()
        for bar in self.extra.values():
            try:
                bar.close()
            except Exception:
                log.exception("bar %d could not be closed", bar.index)
