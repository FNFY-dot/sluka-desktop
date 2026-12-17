# SPDX-License-Identifier: LicenseRef-Sluka
# Copyright (c) 2026 Sluka. Part of Sluka Desktop; see LICENSE.txt.
"""Sluka companion: a character of your own in the side panel, above its buttons (Windows, 0.23.0).

A panel pack (``panel.json``, ``"kind": "sluka-panel"``, and her frames and voices), as Sluka Theme Studio's Panel
view exports it or as made by hand, chosen in Settings -> Appearance -> Sluka companion (deskcompanion.js), its
folder or the folder zipped.  It is checked as a theme pack is (themes.py: names, sizes, kinds of file, no scripts),
its panel.json read into a clean one of known fields only, and copied under data/companion/pack-<rev>/.  The side
panel (dock.js) plays her with its own code.

panel.json (format 1)::

    {"kind": "sluka-panel", "format": 1, "name": "…", "figure": {"width": 733, "height": 900},
     "animations": {"idle": {"fps": 24, "frames": ["idle/0001.webp"]}, "leave": {…}, "talk": {…},
                    "enter": {…}, "interact": {…}, "interactHold": {…}},
     "moods": {"angry": {"animations": {"idle": {…}, "leave": {…}, "talk": {…}}}},
     "interact": {"hold_ms": 2000, "back_fps": 36},
     "rules": {"fast_s": 4, "quick_s": 3, "calm_s": 30, "cooldown_s": 60},
     "languages": ["en", "ja"],
     "lines": {"greetings": [{"text": "…", "voice": "voice/hello.mp3", "texts": {"ja": "…", "es": "…"},
                              "voices": {"ja": "voice/hello-ja.mp3"}, "vol": 100}],
               "angry": […], "sulk": […], "forgive": […], "interact": […], "leave": […], "angryLeave": […]},
     "look": {"volume": 100, "bubble": {"paper": "#ffffff", "ink": "#000000", "edge": "#000000", "accent": "#e60f23"}}}
"""

from __future__ import annotations

import json
import logging
import os
import re
import secrets
import shutil
import threading
import time
from pathlib import Path
from typing import Callable, Optional

from .host import Request, Response, error_response, json_response
from .themes import MAX_FILE, MAX_JSON, MAX_TOTAL, MAX_ZIP, PackError, _kind, _parts, _Source

log = logging.getLogger(__name__)

#: (interactHold: looped while she holds her interact pose -- talking in it, say -- before playing it back)
ANIMS = ("idle", "enter", "talk", "leave", "interact", "interactHold")
MOOD_ANIMS = ("idle", "talk", "leave")
MOODS = ("angry",)
#: (leave, angryLeave: said as the panel closes -- her voice alone, cutting off whatever she was saying)
#: (idle, angryIdle: said every rules.idle_s while she is looked at in the open panel, calm or angry, in turn;
#: motivate, taunt: her out-of-panel notifications, every rules.nudge_s, in turn -- a motivating line may say
#: "when": "goalUnmet" (today's goal not reached), "notStarted" (nothing done today yet) or "started")
LINE_KINDS = ("greetings", "angry", "sulk", "forgive", "interact", "leave", "angryLeave", "idle", "angryIdle",
              "motivate", "taunt")
WHENS = ("goalUnmet", "notStarted", "started")
#: A language's code, as BCP 47 has it short: "en", "ja", "es", "pt-BR", "zh-Hant".
LANG = re.compile(r"^[a-z]{2,3}(-[A-Za-z0-9]{2,8})?$")
MAX_LANGS = 30
MAX_FRAMES = 2000
MAX_LINES = 200
COLOUR = re.compile(r"^#[0-9a-fA-F]{6}$")
#: fast_s: opened again this soon after closing, and quick_s: having been open no longer than this -- a quick close
#: and open, which crosses her; calm_s: closed this long, she is calm again; cooldown_s: how long she sulks.
#: idle_s: her idle lines' interval while you look at her; nudge_s: her out-of-panel notifications' (5 minutes).
DEFAULT_RULES = {"fast_s": 4.0, "quick_s": 3.0, "calm_s": 30.0, "cooldown_s": 60.0, "idle_s": 90.0, "nudge_s": 300.0}


def _num(value, low, high, default):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value:
        return default
    return max(low, min(high, value))


def _text(value, most=600) -> str:
    return value.strip()[:most] if isinstance(value, str) else ""


class Companions:
    """The panel pack put in, if any (one at a time), under data/companion/; and whether she is shown."""

    def __init__(self, data_dir: Path, picker=None):
        self.folder = Path(data_dir) / "companion"
        self.picker = picker
        self._lock = threading.Lock()
        self._busy = False
        self._about: dict = {}
        self._shown = True
        self._notify = False
        self._lang = "en"
        self._load()

    # ---- what there is

    def _load(self) -> None:
        try:
            settings = json.loads((self.folder / "settings.json").read_text(encoding="utf-8"))
            self._shown = settings.get("shown", True) is not False
            self._notify = settings.get("notify", False) is True
            lang = settings.get("lang")
            self._lang = lang if isinstance(lang, str) and LANG.match(lang) else "en"
        except (OSError, ValueError, AttributeError):
            self._shown = True
            self._notify = False
            self._lang = "en"
        try:
            about = json.loads((self.folder / "companion.json").read_text(encoding="utf-8"))
            rev = str(about.get("rev", ""))
            if re.fullmatch(r"[0-9a-f]{12}", rev) and (self.folder / f"pack-{rev}" / "panel.json").is_file():
                self._about = about
                return
        except (OSError, ValueError, AttributeError):
            pass
        self._about = {}

    def state(self) -> dict:
        about = self._about
        if not about:
            return {"on": False, "busy": self._busy, "shown": self._shown, "notify": self._notify, "lang": self._lang}
        rev = about["rev"]
        return {"on": True, "busy": self._busy, "shown": self._shown, "notify": self._notify, "lang": self._lang,
                "name": about.get("name", ""), "rev": rev,
                "base": f"/__sluka__/companion/{rev}/", "pictures": about.get("pictures", 0),
                "voices": about.get("voices", 0), "bytes": about.get("bytes", 0),
                "moods": about.get("moods", []), "languages": about.get("languages", ["en"]),
                "from": about.get("from", ""), "when": about.get("when", 0)}

    def show(self, shown: bool, notify: Optional[bool] = None, lang: Optional[str] = None) -> dict:
        """She is shown in the side panel (or not); her out-of-panel notifications are on (or not); her lines are in
        whichever of her pack's languages ("en", "ja", "es", ...)."""
        self._shown = bool(shown)
        if notify is not None:
            self._notify = bool(notify)
        if isinstance(lang, str) and LANG.match(lang):
            self._lang = lang
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            temp = self.folder / "settings.json.tmp"
            temp.write_text(json.dumps({"shown": self._shown, "notify": self._notify, "lang": self._lang}),
                            encoding="utf-8")
            os.replace(temp, self.folder / "settings.json")
        except OSError as err:
            log.warning("whether the companion is shown could not be kept: %s", err)
        return self.state()

    # ---- putting one in, taking it away

    def put_folder(self, path: str) -> dict:
        source = _Source.folder(path, "panel.json")
        return self._put(source, os.path.basename(getattr(source, "where", path).rstrip("\\/")))

    def put_zip(self, data: bytes, name: str = "") -> dict:
        if len(data) > MAX_ZIP:
            raise PackError("That zip is too large.")
        return self._put(_Source.zipped(data, "panel.json"), name)

    @staticmethod
    def clean(panel: dict, has: Callable[[str], str]) -> dict:
        """panel.json as it is kept: the fields known, checked; every path one of the pack's files, of its kind.

        `has(rel)` gives the kind of file at `rel` ("" for none)."""
        if not isinstance(panel, dict) or panel.get("kind") != "sluka-panel":
            raise PackError("Its panel.json is not a panel pack's (\"kind\": \"sluka-panel\").")
        fmt = panel.get("format")
        if not isinstance(fmt, int) or isinstance(fmt, bool) or fmt < 1:
            raise PackError("Its panel.json has no format.")
        if fmt > 1:
            log.info("a panel pack of format %s (this app knows 1): what it knows of it is used", fmt)

        def anim(value, where):
            if not isinstance(value, dict):
                return None
            frames = value.get("frames")
            if not isinstance(frames, list) or not frames:
                return None
            if len(frames) > MAX_FRAMES:
                raise PackError(f"{where} has too many frames (at most {MAX_FRAMES}).")
            out = []
            for rel in frames:
                if not isinstance(rel, str) or _parts(rel) is None or not has(rel).startswith("image/"):
                    raise PackError(f"{where}: a frame is not one of the pack's pictures ({str(rel)[:80]}).")
                out.append(rel)
            return {"fps": _num(value.get("fps"), 1, 60, 24), "frames": out}

        def anims(value, names, where):
            out = {}
            for name in names:
                got = anim((value or {}).get(name) if isinstance(value, dict) else None, f"{where}{name}")
                if got:
                    out[name] = got
            return out

        animations = anims(panel.get("animations"), ANIMS, "")
        if "idle" not in animations:
            raise PackError("It has no idle animation: she needs at least one picture to stand in.")
        moods = {}
        for mood in MOODS:
            entry = (panel.get("moods") or {}).get(mood) if isinstance(panel.get("moods"), dict) else None
            got = anims(entry.get("animations") if isinstance(entry, dict) else None, MOOD_ANIMS, f"{mood} ")
            if got:
                moods[mood] = {"animations": got}

        def voice(rel):
            if not isinstance(rel, str) or not rel:
                return ""
            for full in (rel, f"voice/{rel}"):
                if _parts(full) is not None and has(full).startswith("audio/"):
                    return full
            raise PackError(f"A line's voice is not one of the pack's sound files ({rel[:80]}).")

        # her languages: the pack's own first ("text"), then any others its lines have
        langs_in = panel.get("languages") if isinstance(panel.get("languages"), list) else []
        langs_in = [c for c in langs_in if isinstance(c, str) and LANG.match(c)]
        main = langs_in[0] if langs_in else "en"
        seen = set()
        lines = {}
        raw = panel.get("lines") if isinstance(panel.get("lines"), dict) else {}
        for kind in LINE_KINDS:
            got = []
            for line in (raw.get(kind) or [])[:MAX_LINES] if isinstance(raw.get(kind), list) else []:
                if isinstance(line, str):
                    line = {"text": line}
                if not isinstance(line, dict):
                    continue
                # (the pack's own language in "text" / "voice"; others by their code in "texts" / "voices" --
                # "textJa" / "voiceJa", as packs first had them, being Japanese's)
                texts, voices = {}, {}
                for code, value in (line.get("texts") or {}).items() if isinstance(line.get("texts"), dict) else []:
                    if isinstance(code, str) and LANG.match(code) and code != main and _text(value):
                        texts[code] = _text(value)
                for code, value in (line.get("voices") or {}).items() if isinstance(line.get("voices"), dict) else []:
                    if isinstance(code, str) and LANG.match(code) and code != main and voice(value):
                        voices[code] = voice(value)
                if main != "ja":
                    if _text(line.get("textJa")) and "ja" not in texts:
                        texts["ja"] = _text(line.get("textJa"))
                    if voice(line.get("voiceJa")) and "ja" not in voices:
                        voices["ja"] = voice(line.get("voiceJa"))
                texts = dict(list(texts.items())[:MAX_LANGS])
                voices = {code: v for code, v in voices.items() if code in texts or code == main}
                text = _text(line.get("text"))
                if not text and not texts:
                    continue
                seen.update(texts)
                entry = {"text": text, "voice": voice(line.get("voice")), "texts": texts, "voices": voices,
                         "vol": _num(line.get("vol"), 0, 200, 100)}
                if kind == "motivate" and line.get("when") in WHENS:
                    entry["when"] = line["when"]
                got.append(entry)
            if got:
                lines[kind] = got

        look = panel.get("look") if isinstance(panel.get("look"), dict) else {}
        bubble_in = look.get("bubble") if isinstance(look.get("bubble"), dict) else {}
        bubble = {key: bubble_in[key] for key in ("paper", "ink", "edge", "accent")
                  if isinstance(bubble_in.get(key), str) and COLOUR.match(bubble_in[key])}
        figure = panel.get("figure") if isinstance(panel.get("figure"), dict) else {}
        rules_in = panel.get("rules") if isinstance(panel.get("rules"), dict) else {}
        inter = panel.get("interact") if isinstance(panel.get("interact"), dict) else {}
        return {
            "kind": "sluka-panel", "format": 1, "name": _text(panel.get("name"), 120),
            "figure": {"width": int(_num(figure.get("width"), 1, 8000, 900)),
                       "height": int(_num(figure.get("height"), 1, 8000, 1125))},
            "animations": animations, "moods": moods,
            "interact": {"hold_ms": int(_num(inter.get("hold_ms"), 0, 20000, 2000)),
                         "back_fps": _num(inter.get("back_fps"), 1, 60, 36)},
            "rules": {"fast_s": _num(rules_in.get("fast_s"), 0.5, 60, DEFAULT_RULES["fast_s"]),
                      "quick_s": _num(rules_in.get("quick_s"), 0.5, 60, DEFAULT_RULES["quick_s"]),
                      "calm_s": _num(rules_in.get("calm_s"), 1, 3600, DEFAULT_RULES["calm_s"]),
                      "cooldown_s": _num(rules_in.get("cooldown_s"), 1, 3600, DEFAULT_RULES["cooldown_s"]),
                      "idle_s": _num(rules_in.get("idle_s"), 3, 3600, DEFAULT_RULES["idle_s"]),
                      "nudge_s": _num(rules_in.get("nudge_s"), 3, 86400, DEFAULT_RULES["nudge_s"])},
            "lines": lines,
            "languages": ([main] + [c for c in langs_in[1:] if c in seen] + sorted(seen - set(langs_in)))[:MAX_LANGS],
            "look": {"volume": _num(look.get("volume"), 0, 200, 100), "bubble": bubble},
        }

    def _put(self, source: _Source, origin: str) -> dict:
        try:
            panel = json.loads(source.read("panel.json", MAX_JSON).decode("utf-8-sig"))
        except (UnicodeDecodeError, ValueError) as err:
            raise PackError(f"Its panel.json is not JSON ({err}).") from None
        files = [rel for rel in source.sizes if _kind(rel)]
        kinds = {rel: _kind(rel) for rel in files}
        clean = self.clean(panel, lambda rel: kinds.get(rel, ""))
        used = set()
        for anims in [clean["animations"]] + [m["animations"] for m in clean["moods"].values()]:
            for a in anims.values():
                used.update(a["frames"])
        for kind in clean["lines"].values():
            for line in kind:
                used.update(v for v in [line["voice"], *line["voices"].values()] if v)
        files = sorted(used)
        total = sum(source.sizes[rel] for rel in files)
        if total > MAX_TOTAL:
            raise PackError(f"The pack is too large ({total // (1024 * 1024)} MB; at most {MAX_TOTAL // (1024 * 1024)}).")
        with self._lock:
            if self._busy:
                raise PackError("A pack is being put in already.")
            self._busy = True
        rev = secrets.token_hex(6)
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            part = self.folder / f"pack-{rev}.part"
            shutil.rmtree(part, ignore_errors=True)
            part.mkdir()
            pictures = voices = 0
            for rel in files:
                data = source.read(rel, MAX_FILE)
                target = part.joinpath(*rel.split("/"))
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                if kinds[rel].startswith("image/"):
                    pictures += 1
                else:
                    voices += 1
            (part / "panel.json").write_text(json.dumps(clean, ensure_ascii=False), encoding="utf-8")
            os.replace(part, self.folder / f"pack-{rev}")
            name = (clean["name"] or str(origin or "").strip() or "Companion")[:120]
            about = {"rev": rev, "name": name, "pictures": pictures, "voices": voices, "bytes": total,
                     "languages": clean["languages"],
                     "moods": sorted(clean["moods"]), "from": str(origin)[:200], "when": int(time.time())}
            temp = self.folder / "companion.json.tmp"
            temp.write_text(json.dumps(about, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(temp, self.folder / "companion.json")
            self._about = about
        except OSError as err:
            shutil.rmtree(self.folder / f"pack-{rev}.part", ignore_errors=True)
            raise PackError(f"It could not be copied here: {err}") from None
        finally:
            with self._lock:
                self._busy = False
        self._sweep(keep=rev)
        log.info("companion put in: %s (%d pictures, %d voices, %d KB)", name, pictures, voices, total // 1024)
        return self.show(True)

    def remove(self) -> dict:
        with self._lock:
            if self._busy:
                raise PackError("A pack is being put in.")
            self._about = {}
            try:
                (self.folder / "companion.json").unlink()
            except OSError:
                pass
        self._sweep(keep="")
        log.info("companion taken away")
        return self.state()

    def _sweep(self, keep: str) -> None:
        try:
            for entry in os.scandir(self.folder):
                if entry.is_dir(follow_symlinks=False) and entry.name.startswith("pack-") and entry.name != f"pack-{keep}":
                    shutil.rmtree(entry.path, ignore_errors=True)
        except OSError:
            pass

    # ---- its files

    def serve(self, rest: str, req: Request) -> Response:
        """/__sluka__/companion/<rev>/<path>: her panel.json, pictures and voices, nothing else."""
        not_found = Response(status=404, content_type="text/plain; charset=utf-8", body=b"Not found")
        rev, _, rel = rest.partition("/")
        if not self._about or rev != self._about.get("rev") or _parts(rel) is None:
            return not_found
        kind = "application/json; charset=utf-8" if rel == "panel.json" else _kind(rel)
        if not kind:
            return not_found
        full = self.folder.joinpath(f"pack-{rev}", *rel.split("/"))
        try:
            real = os.path.realpath(full)
            inside = os.path.realpath(self.folder / f"pack-{rev}")
            if not real.startswith(inside + os.sep) or not os.path.isfile(real):
                return not_found
            size = os.path.getsize(real)
        except OSError:
            return not_found
        headers = {"Cache-Control": "private, max-age=31536000, immutable", "X-Content-Type-Options": "nosniff",
                   "Content-Security-Policy": "default-src 'none'"}
        return Response(status=200, content_type=kind, headers=headers, file=(real, 0, size))

    # ---- the calls (the Sluka companion card's, the side panel's)

    def api(self, name: str, req: Request, respond) -> None:
        site = str(req.headers.get("sec-fetch-site", "") or "").lower()
        if site and site not in ("same-origin", "none"):
            respond(error_response(403, "not from Sluka's own pages"))
            return
        if name == "state":
            respond(json_response(self.state()))
            return
        if req.method != "POST":
            respond(error_response(405, "ask with POST"))
            return
        if name == "show":
            try:
                args = json.loads((req.body or b"{}").decode("utf-8"))
            except (UnicodeDecodeError, ValueError):
                args = {}
            shown = args.get("shown", self._shown) if isinstance(args, dict) else None
            notify = args.get("notify") if isinstance(args, dict) else None
            lang = args.get("lang") if isinstance(args, dict) else None
            if (not isinstance(shown, bool) or (notify is not None and not isinstance(notify, bool))
                    or (lang is not None and not (isinstance(lang, str) and LANG.match(lang)))):
                respond(error_response(400, "shown, notify: true or false; lang: a language's code"))
                return
            respond(json_response({"ok": True, **self.show(shown, notify, lang)}))
            return
        if name == "remove":
            try:
                respond(json_response({"ok": True, **self.remove()}))
            except PackError as err:
                respond(json_response({"ok": False, "error": str(err), **self.state()}))
            return
        if name == "zip":
            data = req.body or b""
            label = re.sub(r"\.zip$", "", str(req.headers.get("x-sluka-name", "") or "")[:200], flags=re.IGNORECASE)

            def put_zip() -> None:
                try:
                    respond(json_response({"ok": True, **self.put_zip(data, label)}))
                except PackError as err:
                    respond(json_response({"ok": False, "error": str(err), **self.state()}))
                except Exception as err:  # a pack must never take the app down
                    log.exception("a companion could not be put in")
                    respond(json_response({"ok": False, "error": f"{type(err).__name__}: {err}", **self.state()}))

            threading.Thread(target=put_zip, name="companion-zip", daemon=True).start()
            return
        if name == "pick":
            if not self.picker:
                respond(json_response({"ok": False, "error": "This window cannot ask for a folder.", **self.state()}))
                return

            def pick() -> None:
                try:
                    path = self.picker("Choose a panel pack's folder", "companion-pack")
                    if not path:
                        respond(json_response({"ok": False, "cancelled": True, **self.state()}))
                        return
                    respond(json_response({"ok": True, **self.put_folder(path)}))
                except PackError as err:
                    respond(json_response({"ok": False, "error": str(err), **self.state()}))
                except Exception as err:
                    log.exception("a companion could not be put in")
                    respond(json_response({"ok": False, "error": f"{type(err).__name__}: {err}", **self.state()}))

            threading.Thread(target=pick, name="companion-pick", daemon=True).start()
            return
        respond(error_response(404, "no such companion call"))
