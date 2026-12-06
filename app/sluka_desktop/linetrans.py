# SPDX-License-Identifier: LicenseRef-Sluka
# Copyright (c) 2026 Sluka. Part of Sluka Desktop; see LICENSE.txt.
"""
A game's lines translated, for the floating subtitles to show in the
language you learn: a game in English, say, its lines shown in Japanese,
to be read, clicked and carded as any Japanese line is.  As LunaTranslator
translates a game's text, the other way round.

For the Game, Screen and Clipboard tabs, game by game: each game is
translated or not, into the language chosen for it (one of Sluka's), as
the game text menu says (``translate_games`` in game text's settings:
the game's program name -> the language).  The translation is Google
Translate's, asked of Sluka's engine as its word panel's Translate asks
it (bar.py translate_line, mpv-engine.js xlateLine), the language a line
is in found by Google.  Only the translation is shown: the original is
the game's own, on the screen already.

Lines are translated one at a time, in the order they came, by a thread
of this module's own, so that a game's text is never held up: a line that
comes while one is being translated waits, and one that is no longer the
newest by the time its turn comes is dropped.  A line that cannot be
translated is shown as it came, and the menu says why.
"""

from __future__ import annotations

import logging
import os
import queue
import re
import threading
import time

log = logging.getLogger(__name__)

#: The tabs whose lines are translated.
MODES = ("game", "screen", "clipboard")
#: A language of Sluka's, as its settings name one (lib/languages.js ids; custom-... for one of your own).
LANG_ID = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,40}$")
#: The most games kept.
GAMES_MOST = 300
#: How long a line's translation is waited for.
TIMEOUT = 12.0


def game_key(exe: str) -> str:
    """A game as its translation is kept: its program's name, in small letters ("sakura.exe")."""
    return os.path.basename(str(exe or "").replace("\\", "/")).strip().lower()[:120]


def clean_games(value) -> dict | None:
    """``translate_games`` as it may be kept: {program name: language id}, or None where it is not one."""
    if not isinstance(value, dict):
        return None
    out = {}
    for exe, lang in value.items():
        key = game_key(exe) if isinstance(exe, str) else ""
        if key and isinstance(lang, str) and LANG_ID.match(lang) and len(out) < GAMES_MOST:
            out[key] = lang
    return out


class LineTranslate:
    def __init__(self, g):
        self.g = g
        self._lock = threading.Lock()
        self._queue: queue.Queue = queue.Queue()
        self._newest = 0
        self._n = 0
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        #: The last line translated, or not: {"ok", "error", "ms", "game", "lang", "at"}.
        self.last: dict = {}
        #: The language the floating subtitles were last told a line is in ("": the one Sluka is set to).
        self._bar_lang = ""
        self._exes: dict[int, str] = {}

    # -------------------------------------------------------------- which game, which language

    def languages(self) -> list[dict]:
        """The languages a line may be put into: Sluka's own and those ticked under Languages I'm learning --
        the floating subtitles read a line in those alone.  [{"id", "name", "sluka"}]."""
        try:
            langs = self.g.audio.languages()
        except Exception:
            langs = {"active": "", "studied": []}
        try:
            from .speech import WHISPER_LANGS
        except Exception:
            WHISPER_LANGS = {}
        active = langs.get("active") or ""
        out = []
        for item in [{"id": active, "code": langs.get("active_code") or ""}] + list(langs.get("studied") or []):
            lang_id = str(item.get("id") or "")
            if not lang_id or any(o["id"] == lang_id for o in out) or not LANG_ID.match(lang_id):
                continue
            # A language of your own (custom-...) is read only where it is the one Sluka is set to.
            if lang_id.startswith("custom") and lang_id != active:
                continue
            code = str(item.get("code") or "")
            name = WHISPER_LANGS.get(code) or WHISPER_LANGS.get(lang_id) or lang_id
            out.append({"id": lang_id, "name": name, "sluka": lang_id == active})
        return out

    def _exe(self, pid: int) -> str:
        if not pid:
            return ""
        with self._lock:
            known = self._exes.get(pid)
        if known is not None:
            return known
        try:
            exe = os.path.basename((self.g.procs.exe(pid) or "").replace("\\", "/"))
        except Exception:
            exe = ""
        with self._lock:
            if len(self._exes) > 200:
                self._exes.clear()
            self._exes[pid] = exe
        return exe

    def game(self, mode: str | None = None) -> str:
        """The game whose lines the tab takes now, by its program's name ("" where there is none): the game hooked
        (Game), the one whose box is read (Screen), the one hooked or in front (Clipboard)."""
        mode = mode or self.g.settings.get("mode")
        if mode not in MODES:
            return ""
        hooked = self.g._card_game() if mode in ("game", "clipboard") else None
        if mode == "game":
            return str((hooked or {}).get("exe") or "")
        if mode == "screen":
            target = getattr(self.g.screen, "target", None) or {}
            return str(target.get("exe") or "") or self._exe(int(target.get("pid") or 0))
        if hooked and hooked.get("exe"):
            return str(hooked["exe"])
        try:
            return self._exe(self.g.karaoke._front())
        except Exception:
            return ""

    def target(self, mode: str | None = None, exe: str | None = None) -> str:
        """The language the tab's lines are put into now, or "" where they are shown as they come."""
        key = game_key(self.game(mode) if exe is None else exe)
        if not key:
            return ""
        lang = (self.g.settings.get("translate_games") or {}).get(key, "")
        return lang if lang and any(l["id"] == lang for l in self.languages()) else ""

    def set_game(self, exe: str, lang: str) -> dict:
        """The game translated into ``lang``, or not translated ("")."""
        key = game_key(exe)
        if not key:
            return {"ok": False, "error": "no game"}
        if lang and not LANG_ID.match(lang):
            return {"ok": False, "error": "no such language"}
        games = dict(self.g.settings.get("translate_games") or {})
        if lang:
            games[key] = lang
        else:
            games.pop(key, None)
        changes = {"translate_games": games}
        if lang:
            changes["translate_lang"] = lang
        self.g.update(changes)
        return {"ok": True, "game": key, "lang": lang}

    # -------------------------------------------------------------- the lines

    def bar_lang(self, lang: str) -> str | None:
        """The language to tell the floating subtitles a line is in: ``lang`` for a translated line; "" (Sluka's own
        again) for the first line shown as it came after one; None where nothing changes."""
        with self._lock:
            if lang:
                self._bar_lang = lang
                return lang
            if self._bar_lang:
                self._bar_lang = ""
                return ""
            return None

    def take(self, source: str, text: str, lang: str, show) -> None:
        """A line to translate into ``lang``, then ``show(translated or as it came, lang or "")`` -- in turn."""
        with self._lock:
            self._n += 1
            self._newest = self._n
            n = self._n
            if self._thread is None or not self._thread.is_alive():
                self._stop.clear()
                self._thread = threading.Thread(target=self._run, name="sluka-line-translate", daemon=True)
                self._thread.start()
        self._queue.put((n, source, text, lang, show))

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                item = self._queue.get(timeout=1.0)
            except queue.Empty:
                continue
            if item is None:
                return
            n, source, text, lang, show = item
            with self._lock:
                stale = n != self._newest
            if stale:
                continue  # (a newer line came while it waited: that one is shown)
            started = time.monotonic()
            bar = getattr(self.g.host, "bar", None)
            try:
                answer = bar.translate_line(text, lang, timeout=TIMEOUT) if bar is not None else \
                    {"ok": False, "error": "there are no floating subtitles here"}
            except Exception as err:
                log.exception("a line could not be translated")
                answer = {"ok": False, "error": str(err)}
            ms = int((time.monotonic() - started) * 1000)
            ok = bool(answer.get("ok"))
            self.last = {"ok": ok, "error": "" if ok else str(answer.get("error") or "no translation"), "ms": ms,
                         "lang": lang, "at": time.time()}
            if not ok:
                log.info("line translation: %s (the line shown as it came)", self.last["error"])
            with self._lock:
                stale = n != self._newest
            if stale:
                continue
            try:
                show(answer["text"] if ok else text, lang if ok else "")
            except Exception:
                log.exception("a translated line could not be shown")
            try:
                self.g._changed()
            except Exception:
                pass

    def state(self) -> dict:
        mode = self.g.settings.get("mode")
        exe = self.game(mode) if mode in MODES else ""
        key = game_key(exe)
        langs = self.languages()
        return {"game": exe, "key": key, "lang": self.target(mode, exe) if key else "",
                "chosen": (self.g.settings.get("translate_games") or {}).get(key, "") if key else "",
                "langs": langs, "last": dict(self.last)}

    def close(self) -> None:
        self._stop.set()
        self._queue.put(None)
