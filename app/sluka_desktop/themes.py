# SPDX-License-Identifier: LicenseRef-Sluka
# Copyright (c) 2026 Sluka. Part of Sluka Desktop; see LICENSE.txt.
"""
Theme packs (0.23.0): a theme for the word panels of the floating subtitles
and Sluka Vision, with its pictures as files beside it -- the kind Sluka
Theme Studio exports ("Export a pack": out/packs/<theme>/, or that folder
zipped).

A pack is a folder with pack.json (what it is: its name, its format, which
file is its CSS; with format 2, its character's animations and her talk
display), its CSS, and its pictures (and voices).  It is put in only when
you choose one (Settings → Appearance → Desktop themes, deskthemes.js), and copied here, under
data/theme/; nothing of it is part of the app, and Remove takes it away.

What is taken from the folder, and nothing else: pack.json, the CSS it
names, pictures (AVIF, PNG, WebP, JPEG, GIF) and voices (MP3, Ogg, WAV,
M4A).  A pack's scripts (player.js, talk.js) and pages are left where they
are: never copied, never run.  The app plays a pack's animations and her talk display, from its
pack.json, with code of its own (web/theme-pack.js, theme-talk.js).  The CSS may name the
pack's own files and data: pictures, nothing else -- an address elsewhere,
or an @import, is taken out of it as it is copied, so a pack cannot reach
out of this computer (or say to anyone what is read).

The pages (bar.js, vision.js) ask for ``theme/state`` and are told when it
changes; the files are served at /__sluka__/theme/<rev>/..., ``rev`` new
with each pack put in, so that what a page keeps of a pack is never mixed
with another's.
"""

from __future__ import annotations

import io
import json
import logging
import os
import re
import secrets
import shutil
import stat
import threading
import time
import zipfile
from pathlib import Path
from typing import Callable, Optional

from .host import Request, Response, error_response, json_response

log = logging.getLogger(__name__)

PICTURES = {".avif": "image/avif", ".png": "image/png", ".webp": "image/webp", ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg", ".gif": "image/gif"}
VOICES = {".mp3": "audio/mpeg", ".ogg": "audio/ogg", ".opus": "audio/ogg", ".wav": "audio/wav", ".m4a": "audio/mp4"}
#: A part of a path in a pack: what the studio writes (img/main-enter-000.avif), and no more.
PART = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._ ()+-]{0,119}$")
MAX_FILES = 20000
MAX_FILE = 32 * 1024 * 1024
MAX_TOTAL = 512 * 1024 * 1024
MAX_CSS = 8 * 1024 * 1024
MAX_JSON = 16 * 1024 * 1024
MAX_DEPTH = 6
#: A zip sent from Settings → Appearance → Desktop themes (read whole: a pack of the studio's is some 15 MB).
MAX_ZIP = 256 * 1024 * 1024
URL = re.compile(r"""url\(\s*(?:"([^"\\\n]*)"|'([^'\\\n]*)'|([^)\s'"]*))\s*\)""", re.IGNORECASE)
IMPORT = re.compile(r"@import\b[^;]*;?", re.IGNORECASE)
NOWHERE = 'url("data:,")'
#: A page of this computer's own little servers (Anki's review screen): it may read a pack's pictures.
LOOPBACK = re.compile(r"http://(127\.0\.0\.1|localhost)(:\d{1,5})?")


class PackError(Exception):
    """Why a folder or a zip is not a pack this app takes."""


def _parts(rel: str) -> Optional[list[str]]:
    """``rel`` (a/b/c.avif) as its parts, or None where a part is not one a pack has."""
    parts = rel.replace("\\", "/").split("/")
    if not parts or len(parts) > MAX_DEPTH or any(not PART.fullmatch(p) or p in (".", "..") for p in parts):
        return None
    return parts


def _kind(rel: str) -> str:
    ext = os.path.splitext(rel)[1].lower()
    return PICTURES.get(ext) or VOICES.get(ext) or ""


class _Source:
    """A pack's files, from a folder or a zip: their paths (from the pack's own folder down) and sizes, and how to
    read each (never more than its size said)."""

    def __init__(self) -> None:
        self.sizes: dict[str, int] = {}
        self._read: Callable[[str], bytes] = lambda rel: b""

    def read(self, rel: str, most: int) -> bytes:
        size = self.sizes.get(rel)
        if size is None:
            raise PackError(f"{rel} is not in the pack")
        if size > most:
            raise PackError(f"{rel} is too large ({size // 1024} KB)")
        data = self._read(rel)
        if len(data) > most:
            raise PackError(f"{rel} is too large")
        return data

    @classmethod
    def folder(cls, root: str, marker: str = "pack.json") -> "_Source":
        source = cls()
        root = os.path.realpath(root)
        if not os.path.isdir(root):
            raise PackError("That is not a folder.")
        if not os.path.isfile(os.path.join(root, marker)):
            # A folder holding one pack (out/packs, or a zip unpacked into a folder of its name)
            inner = [e for e in os.scandir(root) if e.is_dir(follow_symlinks=False)
                     and os.path.isfile(os.path.join(e.path, marker))]
            if len(inner) != 1:
                raise PackError(f"No {marker} in that folder: choose the pack's own folder"
                                + (" (out/packs/<theme> in Sluka Theme Studio)." if marker == "pack.json" else "."))
            root = os.path.realpath(inner[0].path)
        for here, dirs, files in os.walk(root, followlinks=False):
            dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(here, d))]
            for name in files:
                full = os.path.join(here, name)
                rel = os.path.relpath(full, root).replace(os.sep, "/")
                try:
                    st = os.lstat(full)
                except OSError:
                    continue
                if not stat.S_ISREG(st.st_mode) or _parts(rel) is None:
                    continue
                source.sizes[rel] = st.st_size
                if len(source.sizes) > MAX_FILES:
                    raise PackError(f"More than {MAX_FILES} files in that folder.")

        def read(rel: str) -> bytes:
            with open(os.path.join(root, *rel.split("/")), "rb") as handle:
                return handle.read(MAX_FILE + 1)

        source._read = read
        source.where = root  # type: ignore[attr-defined]
        return source

    @classmethod
    def zipped(cls, data: bytes, marker: str = "pack.json") -> "_Source":
        source = cls()
        try:
            archive = zipfile.ZipFile(io.BytesIO(data))
        except (zipfile.BadZipFile, ValueError) as err:
            raise PackError(f"That is not a zip file ({err}).") from None
        infos = [i for i in archive.infolist() if not i.is_dir() and not i.filename.startswith("__MACOSX/")
                 and stat.S_IFMT(i.external_attr >> 16) != stat.S_IFLNK]
        names = [i.filename.replace("\\", "/") for i in infos]
        prefix = ""
        if marker not in names:
            tops = {n.split("/", 1)[0] for n in names if n.endswith("/" + marker) and n.count("/") == 1}
            if len(tops) != 1:
                raise PackError(f"No {marker} in that zip: zip the pack's own folder"
                                + (" (out/packs/<theme>)." if marker == "pack.json" else "."))
            prefix = tops.pop() + "/"
        chosen: dict[str, zipfile.ZipInfo] = {}
        for info, name in zip(infos, names):
            if not name.startswith(prefix):
                continue
            rel = name[len(prefix):]
            if _parts(rel) is None:
                continue
            chosen[rel] = info
            source.sizes[rel] = info.file_size
            if len(chosen) > MAX_FILES:
                raise PackError(f"More than {MAX_FILES} files in that zip.")

        def read(rel: str) -> bytes:
            with archive.open(chosen[rel]) as handle:
                return handle.read(MAX_FILE + 1)

        source._read = read
        return source


def css_for(text: str, base: str, has: Callable[[str], bool]) -> str:
    """The pack's CSS as the pages take it: its own files named by their address here (``base`` + their path), data
    as it is, and anything else -- an address elsewhere, a file not in the pack, an @import -- taken out."""
    text = IMPORT.sub("", text)

    def one(match: re.Match) -> str:
        value = next((g for g in match.groups() if g is not None), "").strip()
        if value.lower().startswith("data:"):
            return match.group(0)
        if value.startswith("#"):
            return match.group(0)  # (a part of the same document: an SVG filter's id)
        rel = value.split("?", 1)[0].split("#", 1)[0]
        while rel.startswith("./"):
            rel = rel[2:]
        if ":" in rel or rel.startswith(("/", "\\")) or _parts(rel) is None or not has(rel):
            return NOWHERE
        return f'url("{base}{rel}")'

    return URL.sub(one, text)


class Themes:
    """The theme pack put in, if any (one at a time), under data/theme/."""

    def __init__(self, data_dir: Path, picker=None, on_change: Optional[Callable[[], None]] = None):
        self.folder = Path(data_dir) / "theme"
        self.picker = picker
        self.on_change = on_change
        self._lock = threading.Lock()
        self._busy = False
        self._about: dict = {}
        self._load()

    # ---- what there is

    def _load(self) -> None:
        try:
            about = json.loads((self.folder / "theme.json").read_text(encoding="utf-8"))
            rev = str(about.get("rev", ""))
            if re.fullmatch(r"[0-9a-f]{12}", rev) and (self.folder / f"pack-{rev}" / "pack.json").is_file():
                self._about = about
                return
        except (OSError, ValueError, AttributeError):
            pass
        self._about = {}

    def state(self) -> dict:
        about = self._about
        if not about:
            return {"on": False, "busy": self._busy}
        rev = about["rev"]
        return {"on": True, "busy": self._busy, "name": about.get("name", ""), "rev": rev,
                "base": f"/__sluka__/theme/{rev}/", "css": about.get("css", ""), "format": about.get("format", 1),
                "pictures": about.get("pictures", 0), "voices": about.get("voices", 0), "bytes": about.get("bytes", 0),
                "animations": bool(about.get("animations")), "talk": bool(about.get("talk")),
                "from": about.get("from", ""), "when": about.get("when", 0)}

    # ---- putting one in, taking it away

    def put_folder(self, path: str) -> dict:
        source = _Source.folder(path)
        return self._put(source, os.path.basename(getattr(source, "where", path).rstrip("\\/")))

    def put_zip(self, data: bytes, name: str = "") -> dict:
        if len(data) > MAX_ZIP:
            raise PackError("That zip is too large.")
        return self._put(_Source.zipped(data), name)

    def _put(self, source: _Source, origin: str) -> dict:
        try:
            pack = json.loads(source.read("pack.json", MAX_JSON).decode("utf-8-sig"))
        except (UnicodeDecodeError, ValueError) as err:
            raise PackError(f"Its pack.json is not JSON ({err}).") from None
        if not isinstance(pack, dict):
            raise PackError("Its pack.json says nothing a pack says.")
        fmt = pack.get("format")
        if not isinstance(fmt, int) or isinstance(fmt, bool) or fmt < 1:
            raise PackError("Its pack.json has no format: not a pack of Sluka Theme Studio's.")
        if fmt > 2:
            log.info("a pack of format %s (this app knows 1 and 2): what it knows of it is used", fmt)
        css_name = pack.get("css", "theme.css")
        if not isinstance(css_name, str) or not css_name.lower().endswith(".css") or _parts(css_name) is None \
                or css_name not in source.sizes:
            raise PackError("Its CSS file is missing.")
        files = [rel for rel in source.sizes if _kind(rel)]
        total = sum(source.sizes[rel] for rel in files) + source.sizes[css_name]
        if total > MAX_TOTAL:
            raise PackError(f"The pack is too large ({total // (1024 * 1024)} MB; at most {MAX_TOTAL // (1024 * 1024)}).")
        with self._lock:
            if self._busy:
                raise PackError("A pack is being put in already.")
            self._busy = True
        try:
            rev = secrets.token_hex(6)
            base = f"/__sluka__/theme/{rev}/"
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
                if _kind(rel).startswith("image/"):
                    pictures += 1
                else:
                    voices += 1
            have = set(files)
            text = source.read(css_name, MAX_CSS).decode("utf-8-sig", errors="replace")
            css = css_for(text, base, lambda rel: rel in have)
            (part / "theme.css").write_text(css, encoding="utf-8")
            pack["css"] = "theme.css"
            (part / "pack.json").write_text(json.dumps(pack, ensure_ascii=False), encoding="utf-8")
            os.replace(part, self.folder / f"pack-{rev}")
            name = str(pack.get("name") or origin or "Theme pack").strip()[:120]
            sequences = pack.get("sequences") if isinstance(pack.get("sequences"), dict) else {}
            about = {"rev": rev, "name": name, "css": "theme.css", "format": fmt, "pictures": pictures,
                     "voices": voices, "bytes": total, "from": str(origin)[:200], "when": int(time.time()),
                     "animations": bool(sequences.get("poses")), "talk": isinstance(pack.get("talk"), dict)}
            temp = self.folder / "theme.json.tmp"
            temp.write_text(json.dumps(about, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(temp, self.folder / "theme.json")
            self._about = about
        except PackError:
            shutil.rmtree(self.folder / f"pack-{rev}.part", ignore_errors=True)
            raise
        except OSError as err:
            shutil.rmtree(self.folder / f"pack-{rev}.part", ignore_errors=True)
            raise PackError(f"It could not be copied here: {err}") from None
        finally:
            with self._lock:
                self._busy = False
        self._sweep(keep=rev)
        log.info("theme pack put in: %s (%d pictures, %d voices, %d KB)", name, pictures, voices, total // 1024)
        self._changed()
        return self.state()

    def remove(self) -> dict:
        with self._lock:
            if self._busy:
                raise PackError("A pack is being put in.")
            self._about = {}
            try:
                (self.folder / "theme.json").unlink()
            except OSError:
                pass
        self._sweep(keep="")
        log.info("theme pack taken away")
        self._changed()
        return self.state()

    def _sweep(self, keep: str) -> None:
        """Packs put in before (and halfway ones) are taken away."""
        try:
            for entry in os.scandir(self.folder):
                if entry.is_dir(follow_symlinks=False) and entry.name.startswith("pack-") and entry.name != f"pack-{keep}":
                    shutil.rmtree(entry.path, ignore_errors=True)
        except OSError:
            pass

    def _changed(self) -> None:
        if self.on_change:
            try:
                self.on_change()
            except Exception:
                log.exception("the pages could not be told of the theme pack")

    # ---- its files

    def serve(self, rest: str, req: Request) -> Response:
        """/__sluka__/theme/<rev>/<path>: the pack's own files (its CSS, pack.json, pictures, voices), nothing else."""
        not_found = Response(status=404, content_type="text/plain; charset=utf-8", body=b"Not found")
        rev, _, rel = rest.partition("/")
        if not self._about or rev != self._about.get("rev") or _parts(rel) is None:
            return not_found
        kind = _kind(rel) or {"theme.css": "text/css; charset=utf-8", "pack.json": "application/json; charset=utf-8"}.get(rel)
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
        # Never changed under its address (a new pack is a new rev): kept, so a frame is never fetched twice.
        headers = {"Cache-Control": "private, max-age=31536000, immutable", "X-Content-Type-Options": "nosniff",
                   "Content-Security-Policy": "default-src 'none'; style-src 'self' data:; img-src 'self' data:"}
        # Anki's review screen (its own little server, on this computer) takes the pack from here (0.23.0): it may read
        # the pictures it draws.  No other site is let read them.
        origin = str((getattr(req, "headers", None) or {}).get("origin", "") or "")
        if LOOPBACK.fullmatch(origin):
            headers["Access-Control-Allow-Origin"] = origin
            headers["Vary"] = "Origin"
        return Response(status=200, content_type=kind, headers=headers, file=(real, 0, size))

    def state_for(self, origin: str) -> dict:
        """What is on, as a page outside the app is told it (Anki's review screen): its files at the app's own address."""
        state = self.state()
        if state.get("on"):
            # (and its folder's name, as the Anki add-on has it, linked or copied: Anki reads it from its own address)
            state = {**state, "dir": f"pack-{state['rev']}"}
            if origin:
                state = {**state, "base": f"{origin}{state['base']}", "origin": origin}
        return state

    # ---- the calls (Desktop themes', and the pages')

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
        if name == "remove":
            try:
                respond(json_response({"ok": True, **self.remove()}))
            except PackError as err:
                respond(json_response({"ok": False, "error": str(err), **self.state()}))
            return
        if name == "zip":
            data = req.body or b""
            label = str(req.headers.get("x-sluka-name", "") or "")[:200]
            label = re.sub(r"\.zip$", "", label, flags=re.IGNORECASE)

            def put_zip() -> None:
                try:
                    respond(json_response({"ok": True, **self.put_zip(data, label)}))
                except PackError as err:
                    respond(json_response({"ok": False, "error": str(err), **self.state()}))
                except Exception as err:  # a pack must never take the app down
                    log.exception("a theme pack could not be put in")
                    respond(json_response({"ok": False, "error": f"{type(err).__name__}: {err}", **self.state()}))

            threading.Thread(target=put_zip, name="theme-zip", daemon=True).start()
            return
        if name == "pick":
            if not self.picker:
                respond(json_response({"ok": False, "error": "This window cannot ask for a folder.", **self.state()}))
                return

            def pick() -> None:
                try:
                    path = self.picker("Choose a theme pack's folder", "theme-pack")
                    if not path:
                        respond(json_response({"ok": False, "cancelled": True, **self.state()}))
                        return
                    respond(json_response({"ok": True, **self.put_folder(path)}))
                except PackError as err:
                    respond(json_response({"ok": False, "error": str(err), **self.state()}))
                except Exception as err:
                    log.exception("a theme pack could not be put in")
                    respond(json_response({"ok": False, "error": f"{type(err).__name__}: {err}", **self.state()}))

            threading.Thread(target=pick, name="theme-pick", daemon=True).start()
            return
        respond(error_response(404, "no such theme call"))
