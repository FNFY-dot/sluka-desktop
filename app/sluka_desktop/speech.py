# SPDX-License-Identifier: LicenseRef-Sluka
# Copyright (c) 2026 Sluka. Part of Sluka Desktop; see LICENSE.txt.
"""Audio subtitles (the Audio tab of the game text menu): what a game's characters say, heard in the game's own sound
and written out, line by line, for the floating subtitles -- offline, on this computer.

The speech engine is whisper.cpp's server (MIT: Georgi Gerganov and the ggml-org contributors), and what it hears with
is one of OpenAI's Whisper models (MIT), as whisper.cpp converts them -- or, for Japanese, Kotoba-Whisper (Apache-2.0:
Kotoba Technologies).  None of them comes with Sluka Desktop.  Each is downloaded only when asked for, from its
publisher's own page (GitHub, Hugging Face); checked, before it is used, against the checksum its publisher gives
(pinned here where known, asked of the publisher otherwise); and kept in the data folder's "speech" folder, from which
the tab takes it away again, one at a time or all of it (Downloads).

How a line is heard (SpeechText):

*   the game's sound is taken as its Anki cards take it (gamesound.py: Windows' process loopback, that program's sound
    alone, kept in memory), while the Audio tab listens to it;
*   it is cut where it goes quiet (Segmenter: how loud each 20 ms is, against how loud the game is under its voices),
    an utterance being MOST_SECONDS long at most;
*   each utterance is made 16 kHz (to_16k) and sent to whisper.cpp's server -- run here as a program apart, reached at
    127.0.0.1 only -- which leaves out what is not speech (the Silero speech detector, downloaded with the engine);
*   what comes back is cleaned (clean_heard: what Whisper is known to write over music and silence, such as "Thank you
    for watching", left out) and shown as the game's line, with the time it was said, so that its Anki card takes its
    very sound.

Nothing of the sound is written to disk or sent anywhere but to that server on this computer.
"""

from __future__ import annotations

import array
import collections
import hashlib
import http.client
import json
import logging
import math
import os
import queue
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.request
import uuid
import zipfile
import zlib
from pathlib import Path

from . import gamesound, winproc

log = logging.getLogger("sluka.speech")

IS_WINDOWS = sys.platform == "win32"

# ---------------------------------------------------------------- what can be downloaded

#: whisper.cpp's release whose Windows programs are used: its server reads a WAV file sent to it and answers in JSON.
WHISPER_TAG = "v1.8.2"
_RELEASE = f"https://github.com/ggml-org/whisper.cpp/releases/download/{WHISPER_TAG}/"
_RELEASE_API = f"https://api.github.com/repos/ggml-org/whisper.cpp/releases/tags/{WHISPER_TAG}"
_WHISPER_PAGE = f"https://github.com/ggml-org/whisper.cpp/releases/tag/{WHISPER_TAG}"
_WHISPER_BY = "Georgi Gerganov and the whisper.cpp contributors (ggml-org)"
_OPENAI_BY = "OpenAI (Whisper); made into whisper.cpp's format by Georgi Gerganov"
_GG = "ggerganov/whisper.cpp"


#: Where Hugging Face lists a repository's files, each with its size and SHA-256 (its Git LFS checksum).
HF_API = "https://huggingface.co/api/models/{repo}/tree/main"


def _hf(repo: str, file: str) -> str:
    return f"https://huggingface.co/{repo}/resolve/main/{file}"


#: Everything the Audio tab offers.  ``sha256``/``sha1``/``size``: pinned (from the publisher's own pages); ``check``:
#: where the publisher says a file's checksum, asked at download time where none is pinned.  ``approx``: its size as
#: the tab shows it before it is downloaded.  A model's ``langs``: the languages it knows (None: all of Whisper's).
CATALOGUE: dict[str, dict] = {
    "engine-cpu": {
        "kind": "engine", "name": "Speech engine for any PC", "short": "the processor engine", "dir": "cpu", "gpu": False,
        "file": "whisper-bin-x64.zip", "url": _RELEASE + "whisper-bin-x64.zip",
        "check": ("github", _RELEASE_API, "whisper-bin-x64.zip"), "approx": 3_800_000,
        "note": f"whisper.cpp {WHISPER_TAG[1:]}, run on the processor: works on every PC.",
        "by": _WHISPER_BY, "licence": "MIT", "page": _WHISPER_PAGE,
    },
    "engine-nvidia": {
        "kind": "engine", "name": "Speech engine for NVIDIA graphics cards", "short": "the NVIDIA engine", "dir": "nvidia",
        "gpu": True, "file": "whisper-cublas-12.4.0-bin-x64.zip", "url": _RELEASE + "whisper-cublas-12.4.0-bin-x64.zip",
        "check": ("github", _RELEASE_API, "whisper-cublas-12.4.0-bin-x64.zip"), "approx": 457_300_000,
        "note": f"whisper.cpp {WHISPER_TAG[1:]}, run on an NVIDIA card (CUDA 12.4): many times quicker.  It is large "
                "because NVIDIA's CUDA libraries come in it.",
        "by": _WHISPER_BY, "licence": "MIT; NVIDIA's CUDA libraries in it under NVIDIA's CUDA licence (EULA)",
        "page": _WHISPER_PAGE,
    },
    "vad": {
        "kind": "helper", "name": "Speech detector", "short": "the speech detector",
        "file": "ggml-silero-v5.1.2.bin", "url": _hf("ggml-org/whisper-vad", "ggml-silero-v5.1.2.bin"),
        "check": ("hf", "ggml-org/whisper-vad", "ggml-silero-v5.1.2.bin"), "approx": 885_000,
        "note": "Silero VAD 5.1.2: tells the engine what is speech and what is music or noise.  Downloaded with an engine.",
        "by": "the Silero team (silero-vad); made into whisper.cpp's format by ggml-org", "licence": "MIT",
        "page": "https://huggingface.co/ggml-org/whisper-vad",
    },
    "general": {
        "kind": "model", "name": "General", "model": "Whisper large-v3-turbo (q5_0)", "default": True,
        "file": "ggml-large-v3-turbo-q5_0.bin", "url": _hf(_GG, "ggml-large-v3-turbo-q5_0.bin"),
        "check": ("hf", _GG, "ggml-large-v3-turbo-q5_0.bin"), "sha1": "e050f7970618a659205450ad97eb95a18d69c9ee",
        "approx": 574_000_000, "langs": None,
        "note": "Every language Sluka has, and the most accurate.  With an NVIDIA card it keeps up with any game; on the "
                "processor alone it may fall seconds behind.",
        "by": _OPENAI_BY, "licence": "MIT", "page": "https://huggingface.co/ggerganov/whisper.cpp",
    },
    "kotoba": {
        "kind": "model", "name": "Japanese", "model": "Kotoba-Whisper v2.0 (q5_0)", "only": "ja",
        "file": "ggml-kotoba-whisper-v2.0-q5_0.bin", "url": _hf("kotoba-tech/kotoba-whisper-v2.0-ggml", "ggml-kotoba-whisper-v2.0-q5_0.bin"),
        "check": ("hf", "kotoba-tech/kotoba-whisper-v2.0-ggml", "ggml-kotoba-whisper-v2.0-q5_0.bin"),
        "approx": 538_000_000, "langs": ("ja",),
        "note": "Japanese only: Whisper large-v3 made smaller on Japanese speech; on Japanese about as accurate as the "
                "full large-v3, and quicker.",
        "by": "Kotoba Technologies and Asahi Ushio", "licence": "Apache-2.0",
        "page": "https://huggingface.co/kotoba-tech/kotoba-whisper-v2.0-ggml",
    },
    "small": {
        "kind": "model", "name": "Small", "model": "Whisper small (q5_1)",
        "file": "ggml-small-q5_1.bin", "url": _hf(_GG, "ggml-small-q5_1.bin"),
        "sha256": "ae85e4a935d7a567bd102fe55afc16bb595bdb618e11b2fc7591bc08120411bb", "approx": 190_000_000,
        "langs": "v2",
        "note": "For a PC without an NVIDIA card: most languages, less accurately than the general model.",
        "by": _OPENAI_BY, "licence": "MIT", "page": "https://huggingface.co/ggerganov/whisper.cpp",
    },
    "base": {
        "kind": "model", "name": "Base", "model": "Whisper base (q5_1)",
        "file": "ggml-base-q5_1.bin", "url": _hf(_GG, "ggml-base-q5_1.bin"),
        "sha256": "422f1ae452ade6f30a004d7e5c6a43195e4433bc370bf23fac9cc591f01a8898", "size": 59_707_625,
        "approx": 59_707_625, "langs": "v2",
        "note": "For an older PC: quick, but it mishears more.",
        "by": _OPENAI_BY, "licence": "MIT", "page": "https://huggingface.co/ggerganov/whisper.cpp",
    },
    "tiny": {
        "kind": "model", "name": "Tiny", "model": "Whisper tiny (q5_1)",
        "file": "ggml-tiny-q5_1.bin", "url": _hf(_GG, "ggml-tiny-q5_1.bin"),
        "sha256": "818710568da3ca15689e31a743197b520007872ff9576237bda97bd1b469c3d7", "approx": 32_200_000,
        "langs": "v2",
        "note": "For the weakest PCs: the quickest, and it mishears the most; best with clear speech.",
        "by": _OPENAI_BY, "licence": "MIT", "page": "https://huggingface.co/ggerganov/whisper.cpp",
    },
}
ENGINES = ("engine-nvidia", "engine-cpu")
MODELS = ("general", "kotoba", "small", "base", "tiny")
#: The models in the order one is taken where the one chosen is not downloaded.
FALLBACK = ("general", "kotoba", "small", "base", "tiny")
ENGINE_CHOICES = ("auto", "nvidia", "cpu")

#: Whisper's languages (its own codes), by their English names.
WHISPER_LANGS = {
    "en": "English", "zh": "Chinese", "de": "German", "es": "Spanish", "ru": "Russian", "ko": "Korean", "fr": "French",
    "ja": "Japanese", "pt": "Portuguese", "tr": "Turkish", "pl": "Polish", "ca": "Catalan", "nl": "Dutch",
    "ar": "Arabic", "sv": "Swedish", "it": "Italian", "id": "Indonesian", "hi": "Hindi", "fi": "Finnish",
    "vi": "Vietnamese", "he": "Hebrew", "uk": "Ukrainian", "el": "Greek", "ms": "Malay", "cs": "Czech",
    "ro": "Romanian", "da": "Danish", "hu": "Hungarian", "ta": "Tamil", "no": "Norwegian", "th": "Thai", "ur": "Urdu",
    "hr": "Croatian", "bg": "Bulgarian", "lt": "Lithuanian", "la": "Latin", "mi": "Maori", "ml": "Malayalam",
    "cy": "Welsh", "sk": "Slovak", "te": "Telugu", "fa": "Persian", "lv": "Latvian", "bn": "Bengali", "sr": "Serbian",
    "az": "Azerbaijani", "sl": "Slovenian", "kn": "Kannada", "et": "Estonian", "mk": "Macedonian", "br": "Breton",
    "eu": "Basque", "is": "Icelandic", "hy": "Armenian", "ne": "Nepali", "mn": "Mongolian", "bs": "Bosnian",
    "kk": "Kazakh", "sq": "Albanian", "sw": "Swahili", "gl": "Galician", "mr": "Marathi", "pa": "Punjabi",
    "si": "Sinhala", "km": "Khmer", "sn": "Shona", "yo": "Yoruba", "so": "Somali", "af": "Afrikaans", "oc": "Occitan",
    "ka": "Georgian", "be": "Belarusian", "tg": "Tajik", "sd": "Sindhi", "gu": "Gujarati", "am": "Amharic",
    "yi": "Yiddish", "lo": "Lao", "uz": "Uzbek", "fo": "Faroese", "ht": "Haitian Creole", "ps": "Pashto",
    "tk": "Turkmen", "nn": "Nynorsk", "mt": "Maltese", "sa": "Sanskrit", "lb": "Luxembourgish", "my": "Myanmar",
    "bo": "Tibetan", "tl": "Tagalog", "mg": "Malagasy", "as": "Assamese", "tt": "Tatar", "haw": "Hawaiian",
    "ln": "Lingala", "ha": "Hausa", "ba": "Bashkir", "jw": "Javanese", "su": "Sundanese", "yue": "Cantonese",
}
#: Sluka's own languages whose Whisper code is another.
SLUKA_TO_WHISPER = {"nb": "no", "jv": "jw"}
#: The languages written without spaces between words (the lines of a long utterance are joined without one).
UNSPACED = {"ja", "zh", "yue", "th", "lo", "km", "my", "bo"}


def whisper_code(lang: str) -> str:
    """Whisper's code for a language Sluka names (its own id, or the code given for a language added by hand): ''
    where Whisper does not know it."""
    code = str(lang or "").strip().lower().replace("_", "-")
    if code in ("zh-yue", "yue", "zh-hk"):
        return "yue"
    primary = code.split("-", 1)[0]
    primary = SLUKA_TO_WHISPER.get(primary, primary)
    return primary if primary in WHISPER_LANGS else ""


def knows(item: dict, code: str) -> bool:
    """Whether a model knows language ``code`` (a Whisper code; "auto": found from what is said).  Whisper's first
    models ("v2") know all of its languages but Cantonese, which they hear as Chinese (ask_code)."""
    langs = item.get("langs")
    if langs is None or langs == "v2":
        return True
    return code in langs


def ask_code(item: dict, code: str) -> str:
    """The language a model is asked for: Cantonese is Chinese to Whisper's first models."""
    if code == "yue" and item.get("langs") == "v2":
        return "zh"
    return code or "auto"


def sluka_languages(store) -> dict:
    """Sluka's own language and the languages ticked under Languages I'm learning (Settings), as the extension keeps
    them (lib/settings.js: chrome.storage.local, "settings"), each as {"id", "code"}: its Whisper code ('' where
    Whisper does not know it)."""
    out = {"active": "", "studied": []}
    if store is None:
        return out
    try:
        raw = store.get("local", ["settings"]).get("settings")
        settings = json.loads(raw) if raw else {}
    except Exception:
        return out
    if not isinstance(settings, dict):
        return out
    customs = {}
    for item in settings.get("customLanguages") or ():
        if isinstance(item, dict) and isinstance(item.get("id"), str):
            customs[item["id"]] = str(item.get("code") or "")

    def code_of(lang_id):
        return whisper_code(customs.get(lang_id, lang_id) if lang_id in customs else lang_id)

    studied = []
    for lang_id in settings.get("activeLanguages") or ():
        if isinstance(lang_id, str) and lang_id and all(s["id"] != lang_id for s in studied):
            studied.append({"id": lang_id, "code": code_of(lang_id)})
    active = settings.get("activeLang")
    if isinstance(active, str) and active:
        out["active"] = active
        out["active_code"] = code_of(active)
        if not studied:
            studied.append({"id": active, "code": code_of(active)})
    out["studied"] = studied
    return out


# ---------------------------------------------------------------- the computer it runs on

def graphics_cards() -> list[str]:
    """The names of this computer's graphics cards (Windows): [] where they cannot be had."""
    if not IS_WINDOWS:
        return []
    try:
        from ctypes import wintypes
        import ctypes

        class DisplayDevice(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("DeviceName", ctypes.c_wchar * 32), ("DeviceString", ctypes.c_wchar * 128),
                        ("StateFlags", wintypes.DWORD), ("DeviceID", ctypes.c_wchar * 128), ("DeviceKey", ctypes.c_wchar * 128)]

        enum = ctypes.WinDLL("user32").EnumDisplayDevicesW
        enum.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(DisplayDevice), wintypes.DWORD]
        enum.restype = wintypes.BOOL
        names: list[str] = []
        for i in range(32):
            device = DisplayDevice()
            device.cb = ctypes.sizeof(device)
            if not enum(None, i, ctypes.byref(device), 0):
                break
            name = device.DeviceString.strip()
            if name and name not in names:
                names.append(name)
        return names
    except Exception:
        log.exception("the graphics cards could not be looked at")
        return []


def nvidia_driver() -> bool:
    """Whether NVIDIA's driver is installed (its CUDA library is in Windows' System32)."""
    if not IS_WINDOWS:
        return False
    root = os.environ.get("SystemRoot") or r"C:\Windows"
    return os.path.isfile(os.path.join(root, "System32", "nvcuda.dll"))


def threads_for(gpu: bool) -> int:
    """The processor threads whisper.cpp is given: a few with a graphics card doing the work, else most of the
    processor's, one or two left for the game."""
    count = os.cpu_count() or 4
    if gpu:
        return max(2, min(4, count))
    return max(2, min(8, count - 2))


# ---------------------------------------------------------------- downloads

USER_AGENT = "Sluka-Desktop (speech model download; +https://sluka.app)"
CHUNK = 1 << 20
#: What is read off the network at a time (small: Stop takes effect at once).
NET_CHUNK = 1 << 16
#: Tries of one download, when the connection breaks, before it is left for Resume.
RETRIES = 4
#: What is kept free on the disk besides a download (and, for an engine, its unpacked files).
SPACE_MARGIN = 200_000_000
#: The most an engine's archive may unpack to.
UNPACKED_MOST = 3_000_000_000
#: How often a download's progress is told.
TELL_EVERY = 0.25
HEX64 = re.compile(r"^[0-9a-f]{64}$")


class DownloadError(Exception):
    pass


class Stopped(Exception):
    pass


def _human(n: float) -> str:
    for unit in ("bytes", "KB", "MB", "GB"):
        if abs(n) < 1000 or unit == "GB":
            return f"{n:.0f} {unit}" if unit in ("bytes", "KB") else f"{n:.1f} {unit}".replace(".0 ", " ")
        n /= 1000.0
    return f"{n:.1f} GB"


def safe_unzip(archive: Path, dest: Path, most: int = UNPACKED_MOST) -> list[str]:
    """An archive's files written under ``dest`` -- the folder all of them are in, if one is, left out (whisper.cpp's
    zips hold a "Release" folder) -- none of them outside it, nor more than ``most`` bytes in all.  A damaged archive
    raises zipfile.BadZipFile (its checksums are checked as it is read)."""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    root = dest.resolve()
    written = []
    with zipfile.ZipFile(archive) as z:
        infos = [i for i in z.infolist() if not i.is_dir()]
        if sum(i.file_size for i in infos) > most:
            raise DownloadError("the engine's archive unpacks to more than it should")
        names = [i.filename.replace("\\", "/") for i in infos]
        tops = {n.split("/", 1)[0] for n in names}
        prefix = tops.pop() + "/" if len(tops) == 1 and all("/" in n for n in names) else ""
        for info, name in zip(infos, names):
            rel = name[len(prefix):]
            parts = [p for p in rel.split("/") if p not in ("", ".")]
            if not parts or ".." in parts or ":" in rel or name.startswith("/"):
                raise DownloadError(f"the engine's archive has a file where none may be ({name!r})")
            target = dest.joinpath(*parts)
            if not str(target.resolve()).startswith(str(root) + os.sep):
                raise DownloadError(f"the engine's archive has a file where none may be ({name!r})")
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, open(target, "wb") as out:
                shutil.copyfileobj(src, out, CHUNK)
            written.append("/".join(parts))
    return written


def _read_json(path: Path) -> dict:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_json(path: Path, data: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def _remove(path: Path) -> bool:
    """A file or folder taken away: whether it is gone."""
    path = Path(path)
    try:
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path, ignore_errors=True)
        elif path.exists() or path.is_symlink():
            path.unlink()
    except OSError:
        pass
    return not (path.exists() or path.is_symlink())


def folder_size(path: Path) -> int:
    total = 0
    for root, _dirs, files in os.walk(path):
        for name in files:
            try:
                total += os.path.getsize(os.path.join(root, name))
            except OSError:
                pass
    return total


class Downloads:
    """What the Audio tab downloads, one at a time (in the order asked for), into ``folder``:

    *   ``parts/<id>.part``: a download not yet finished -- resumed where it stopped (HTTP Range) when asked again, or
        when the connection breaks (RETRIES times), the app closed, the computer restarted; ``parts/<id>.json``: what
        it is to be (where from, its checksum), so that a part of another file is never resumed into it;
    *   checked once whole: its size and SHA-256 (and SHA-1, where pinned) against what its publisher gives -- a file
        that is not what was asked for is deleted, never used;
    *   ``models/<file>``: a model, or the speech detector; ``engines/<cpu|nvidia>/``: an engine's programs, unpacked;
    *   ``installed.json``: what was installed, when, and its checksum.

    Taken away (``remove``, ``remove_all``), nothing of it is left: what Windows does not let go of at once (a program
    still running) is noted in ``<folder>-leftovers.json`` and taken away when Sluka Desktop starts again.
    """

    def __init__(self, folder, opener=None, on_change=None, catalogue=None, free=None, sleep=None):
        self.folder = Path(folder)
        self.catalogue = catalogue or CATALOGUE
        self._opener = opener or (lambda: urllib.request.build_opener())
        self._on_change = on_change or (lambda: None)
        self._free = free or (lambda path: shutil.disk_usage(str(path)).free)
        self._sleep = sleep or time.sleep
        self._lock = threading.RLock()
        self._jobs: dict[str, dict] = {}
        self._queue: list[str] = []
        self._stop: set[str] = set()
        self._remove_after: set[str] = set()
        self._busy = ""
        self._worker: threading.Thread | None = None
        self._closing = False
        self._done = threading.Event()
        self._done.set()
        self.leftovers_file = self.folder.parent / (self.folder.name + "-leftovers.json")
        self.clean_leftovers()

    # -------------------------------------------------------------- where things are

    def part(self, item_id: str) -> Path:
        return self.folder / "parts" / f"{item_id}.part"

    def _meta(self, item_id: str) -> Path:
        return self.folder / "parts" / f"{item_id}.json"

    def target(self, item_id: str) -> Path:
        item = self.catalogue[item_id]
        if item["kind"] == "engine":
            return self.folder / "engines" / item["dir"]
        return self.folder / "models" / item["file"]

    def server_exe(self, item_id: str) -> Path | None:
        """An engine's server program, where it is installed."""
        record = _read_json(self.folder / "installed.json").get(item_id) or {}
        folder = self.target(item_id)
        exe = folder / str(record.get("server") or "whisper-server.exe")
        return exe if exe.is_file() else None

    def installed(self, item_id: str) -> bool:
        item = self.catalogue.get(item_id)
        if item is None:
            return False
        if item["kind"] == "engine":
            return self.server_exe(item_id) is not None
        return self.target(item_id).is_file()

    # -------------------------------------------------------------- what the tab shows

    def job(self, item_id: str) -> dict | None:
        """A download asked for, going, stopped or failed: {"state", "got", "total", "rate", "error"}; a part left
        from before (the app closed meanwhile) shows as stopped."""
        with self._lock:
            job = dict(self._jobs[item_id]) if item_id in self._jobs else None
        if job is None:
            part = self.part(item_id)
            if part.is_file():
                meta = _read_json(self._meta(item_id))
                job = {"state": "stopped", "got": part.stat().st_size, "total": int(meta.get("size") or 0), "rate": 0,
                       "error": ""}
        return job

    def busy(self) -> str:
        with self._lock:
            return self._busy

    def _tell(self, item_id: str, **changes) -> None:
        with self._lock:
            job = self._jobs.setdefault(item_id, {"state": "", "got": 0, "total": 0, "rate": 0, "error": ""})
            job.update(changes)
        try:
            self._on_change()
        except Exception:
            log.exception("a download's progress could not be told")

    # -------------------------------------------------------------- asked for

    def start(self, item_id: str) -> dict:
        if item_id not in self.catalogue:
            return {"ok": False, "error": "no such download"}
        if self.installed(item_id):
            return {"ok": True, "installed": True}
        with self._lock:
            if self._closing:
                return {"ok": False, "error": "Sluka Desktop is closing."}
            self._stop.discard(item_id)
            self._remove_after.discard(item_id)
            if item_id == self._busy or item_id in self._queue:
                return {"ok": True, "queued": True}
            self._queue.append(item_id)
            have = self.part(item_id).stat().st_size if self.part(item_id).is_file() else 0
            self._jobs[item_id] = {"state": "queued", "got": have, "total": 0, "rate": 0, "error": ""}
            if self._worker is None:
                self._done.clear()
                self._worker = threading.Thread(target=self._work, name="sluka-speech-download", daemon=True)
                self._worker.start()
        self._on_change()
        return {"ok": True, "queued": True}

    def stop(self, item_id: str) -> dict:
        """A download stopped where it is: what came is kept, for Resume."""
        with self._lock:
            if item_id in self._queue:
                self._queue.remove(item_id)
                self._jobs.pop(item_id, None)
            elif item_id == self._busy:
                self._stop.add(item_id)
        self._on_change()
        return {"ok": True}

    def remove(self, item_id: str) -> dict:
        """A download, or what it installed, taken away -- all of it."""
        if item_id not in self.catalogue:
            return {"ok": False, "error": "no such download"}
        with self._lock:
            if item_id in self._queue:
                self._queue.remove(item_id)
            if item_id == self._busy:
                self._stop.add(item_id)
                self._remove_after.add(item_id)
                self._jobs[item_id] = dict(self._jobs.get(item_id) or {}, state="removing")
                waiting = True
            else:
                self._jobs.pop(item_id, None)
                waiting = False
        if waiting:
            self._on_change()
            return {"ok": True, "removing": True}
        left = self._take_away(item_id)
        self._on_change()
        if left:
            return {"ok": False, "error": "Windows has not let go of some of its files yet; they are taken away when "
                                          "Sluka Desktop starts again.", "left": left}
        return {"ok": True}

    def _take_away(self, item_id: str) -> list[str]:
        paths = [self.part(item_id), self._meta(item_id), self.target(item_id)]
        item = self.catalogue[item_id]
        if item["kind"] == "engine":
            paths += [self.target(item_id).with_name(item["dir"] + ".new"), self.target(item_id).with_name(item["dir"] + ".old")]
        left = [str(p) for p in paths if not _remove(p)]
        record_path = self.folder / "installed.json"
        record = _read_json(record_path)
        if item_id in record:
            record.pop(item_id)
            try:
                _write_json(record_path, record)
            except OSError:
                pass
        if left:
            self._leave(left)
        return left

    def remove_all(self, wait: float = 10.0) -> dict:
        """Every download stopped, and the whole speech folder taken away."""
        with self._lock:
            self._queue.clear()
            if self._busy:
                self._stop.add(self._busy)
                self._remove_after.add(self._busy)
        self._done.wait(wait)
        with self._lock:
            self._jobs.clear()
        left = [] if _remove(self.folder) else [str(self.folder)]
        if left:
            self._leave(left)
        self._on_change()
        if left:
            return {"ok": False, "error": "Windows has not let go of some of its files yet; they are taken away when "
                                          "Sluka Desktop starts again.", "left": left}
        return {"ok": True}

    def close(self) -> None:
        """Downloads stopped as the app closes (what came is kept, for Resume)."""
        with self._lock:
            self._closing = True
            self._queue.clear()
            if self._busy:
                self._stop.add(self._busy)
        self._done.wait(3.0)

    # -------------------------------------------------------------- what Windows held on to

    def _leave(self, paths: list[str]) -> None:
        try:
            known = _read_json(self.leftovers_file).get("paths") or []
            _write_json(self.leftovers_file, {"paths": sorted(set(known) | set(paths))})
        except OSError:
            log.warning("the speech files left could not be noted")

    def clean_leftovers(self) -> None:
        if not self.leftovers_file.is_file():
            return
        paths = _read_json(self.leftovers_file).get("paths") or []
        left = [p for p in paths if isinstance(p, str) and not _remove(Path(p))]
        if left:
            try:
                _write_json(self.leftovers_file, {"paths": left})
            except OSError:
                pass
        else:
            _remove(self.leftovers_file)

    # -------------------------------------------------------------- the work

    def _work(self) -> None:
        try:
            while True:
                with self._lock:
                    if not self._queue or self._closing:
                        self._worker = None
                        self._busy = ""
                        return
                    item_id = self._queue.pop(0)
                    self._busy = item_id
                try:
                    self._fetch(item_id)
                    with self._lock:
                        self._jobs.pop(item_id, None)
                        removing = item_id in self._remove_after
                        self._remove_after.discard(item_id)
                    if removing:  # (asked to go while it was being unpacked)
                        self._take_away(item_id)
                except Stopped:
                    with self._lock:
                        removing = item_id in self._remove_after
                        self._remove_after.discard(item_id)
                        self._stop.discard(item_id)
                    if removing:
                        self._take_away(item_id)
                        with self._lock:
                            self._jobs.pop(item_id, None)
                    else:
                        self._tell(item_id, state="stopped", rate=0, got=self._have(item_id))
                except DownloadError as err:
                    log.warning("speech download %s: %s", item_id, err)
                    self._tell(item_id, state="failed", rate=0, error=str(err), got=self._have(item_id))
                except Exception as err:  # pragma: no cover - anything unforeseen, said
                    log.exception("speech download %s failed", item_id)
                    self._tell(item_id, state="failed", rate=0, error=f"It could not be downloaded: {err}")
                finally:
                    with self._lock:
                        self._busy = ""
                        self._stop.discard(item_id)
                    self._on_change()
        finally:
            with self._lock:
                self._worker = None
                self._busy = ""
            self._done.set()

    def _have(self, item_id: str) -> int:
        """How much of a download has come (its part's size)."""
        try:
            return self.part(item_id).stat().st_size
        except OSError:
            return 0

    def _stopping(self, item_id: str) -> bool:
        with self._lock:
            return item_id in self._stop or self._closing

    def _open(self, url: str, headers: dict | None = None, timeout: float = 30):
        try:
            opener = self._opener()
        except OSError as err:  # dictionaries.Offline: set to work offline
            raise DownloadError(str(err)) from None
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept-Encoding": "identity", **(headers or {})})
        return opener.open(request, timeout=timeout)

    def _ask_publisher(self, check) -> dict:
        """The checksum and size the publisher gives for a file: {"sha256", "size"}."""
        how = check[0]
        if how == "hf":
            _how, repo, path = check
            with self._open(HF_API.format(repo=repo), {"Accept": "application/json"}, 30) as r:
                listing = json.loads(r.read(4_000_000).decode("utf-8"))
            for entry in listing if isinstance(listing, list) else ():
                if isinstance(entry, dict) and entry.get("path") == path:
                    lfs = entry.get("lfs") if isinstance(entry.get("lfs"), dict) else {}
                    sha = str(lfs.get("oid") or lfs.get("sha256") or "").lower()
                    size = int(lfs.get("size") or entry.get("size") or 0)
                    return {"sha256": sha if HEX64.match(sha) else "", "size": size}
            raise DownloadError(f"Hugging Face does not list {path} any more")
        if how == "github":
            _how, api, name = check
            with self._open(api, {"Accept": "application/vnd.github+json"}, 30) as r:
                release = json.loads(r.read(4_000_000).decode("utf-8"))
            for asset in release.get("assets") or () if isinstance(release, dict) else ():
                if isinstance(asset, dict) and asset.get("name") == name:
                    digest = str(asset.get("digest") or "").lower()
                    sha = digest.split(":", 1)[1] if digest.startswith("sha256:") else ""
                    return {"sha256": sha if HEX64.match(sha) else "", "size": int(asset.get("size") or 0)}
            raise DownloadError(f"GitHub does not list {name} in whisper.cpp's release any more")
        return {}

    def _expect(self, item_id: str) -> dict:
        item = self.catalogue[item_id]
        expect = {"sha256": item.get("sha256", ""), "sha1": item.get("sha1", ""), "size": int(item.get("size") or 0)}
        why = ""
        if not expect["sha256"] and item.get("check"):
            self._tell(item_id, state="asking")
            try:
                given = self._ask_publisher(item["check"])
                expect["sha256"] = given.get("sha256", "")
                expect["size"] = expect["size"] or int(given.get("size") or 0)
            except DownloadError:
                raise
            except (urllib.error.URLError, OSError, ValueError, http.client.HTTPException) as err:
                why = str(getattr(err, "reason", "") or err)
        if not expect["sha256"] and not expect["sha1"] and item["kind"] != "engine":
            raise DownloadError("Sluka could not ask its publisher for the file's checksum"
                                + (f" ({why})" if why else "") + ", so it is not downloaded unchecked.  Try again in a moment.")
        return expect

    def _fetch(self, item_id: str) -> None:
        item = self.catalogue[item_id]
        expect = self._expect(item_id)
        part, meta_path = self.part(item_id), self._meta(item_id)
        part.parent.mkdir(parents=True, exist_ok=True)
        meta = _read_json(meta_path)
        same = (meta.get("url") == item["url"]
                and (not expect["sha256"] or not meta.get("sha256") or meta["sha256"] == expect["sha256"])
                and (not expect["size"] or not meta.get("size") or int(meta["size"]) == expect["size"]))
        if not same:
            _remove(part)
        _write_json(meta_path, {"url": item["url"], "sha256": expect["sha256"], "sha1": expect["sha1"], "size": expect["size"]})
        have = part.stat().st_size if part.is_file() else 0
        if expect["size"] and have > expect["size"]:
            _remove(part)
            have = 0
        size = expect["size"] or int(item.get("approx") or 0)
        need = max(0, size - have) + (size * 2 if item["kind"] == "engine" else 0) + SPACE_MARGIN
        try:
            free = int(self._free(self.folder.parent if not self.folder.exists() else self.folder))
        except OSError:
            free = -1
        if 0 <= free < need:
            raise DownloadError(f"There is not enough free space on the disk: {_human(need)} is needed, "
                                f"{_human(free)} is free.")
        tries = 0
        while True:
            if self._stopping(item_id):
                raise Stopped()
            try:
                self._stream(item_id, item, part, expect)
                break
            except (Stopped, DownloadError):
                raise
            except urllib.error.HTTPError as err:
                if err.code == 416 and part.is_file() and expect["size"] and part.stat().st_size == expect["size"]:
                    break  # all of it had come
                if err.code == 416:
                    _remove(part)
                elif err.code in (401, 403, 404, 410, 451):
                    raise DownloadError(f"Its publisher's site answered {err.code} ({err.reason}): the file cannot be "
                                        "downloaded from there now.") from None
                tries += 1
                if tries > RETRIES:
                    raise DownloadError(f"Its publisher's site answered {err.code} ({err.reason}).  Try again later.") from None
            except (urllib.error.URLError, OSError, http.client.HTTPException) as err:
                tries += 1
                if tries > RETRIES:
                    reason = getattr(err, "reason", "") or err
                    raise DownloadError(f"The download broke off ({reason}).  Resume goes on from where it stopped.") from None
            for _ in range(int(min(30, 2 ** tries) * 10)):
                if self._stopping(item_id):
                    raise Stopped()
                self._sleep(0.1)
        self._tell(item_id, state="checking", rate=0)
        self._check(item_id, part, expect)
        self._install(item_id, item, part, expect)

    def _stream(self, item_id: str, item: dict, part: Path, expect: dict) -> None:
        have = part.stat().st_size if part.is_file() else 0
        headers = {"Range": f"bytes={have}-"} if have else {}
        with self._open(item["url"], headers) as response:
            status = getattr(response, "status", None) or response.getcode()
            length = int(response.headers.get("Content-Length") or 0)
            if status == 206:
                found = re.match(r"bytes (\d+)-(\d+)/(\d+|\*)", str(response.headers.get("Content-Range") or ""))
                if not found or int(found.group(1)) != have:
                    _remove(part)
                    raise OSError("the site sent another part of the file than the one asked for")
                total = int(found.group(3)) if found.group(3) != "*" else have + length
            else:
                have = 0  # the whole file, from its start
                total = length
            if expect["size"] and total and total != expect["size"]:
                raise DownloadError(f"The file on its publisher's site is not the one expected ({_human(total)}, not "
                                    f"{_human(expect['size'])}): Sluka Desktop may need updating.")
            total = total or expect["size"]
            self._tell(item_id, state="downloading", got=have, total=total, error="")
            got, told, mark, rate = have, 0.0, (time.monotonic(), have), 0.0
            with open(part, "ab" if have else "wb") as out:
                while True:
                    if self._stopping(item_id):
                        raise Stopped()
                    chunk = response.read(NET_CHUNK)
                    if not chunk:
                        break
                    out.write(chunk)
                    got += len(chunk)
                    now = time.monotonic()
                    if now - told >= TELL_EVERY:
                        if now - mark[0] >= 1.0:
                            rate = (got - mark[1]) / (now - mark[0])
                            mark = (now, got)
                        told = now
                        self._tell(item_id, got=got, rate=rate)
            if total and got < total:
                raise OSError(f"the connection closed after {_human(got)} of {_human(total)}")
            self._tell(item_id, got=got, total=total or got)

    def _check(self, item_id: str, part: Path, expect: dict) -> None:
        size = part.stat().st_size if part.is_file() else 0
        sha256, sha1 = hashlib.sha256(), hashlib.sha1()
        with open(part, "rb") as f:
            while True:
                if self._stopping(item_id):
                    raise Stopped()
                chunk = f.read(CHUNK)
                if not chunk:
                    break
                sha256.update(chunk)
                sha1.update(chunk)
        bad = ""
        if expect["size"] and size != expect["size"]:
            bad = f"its size is {size} bytes, not {expect['size']}"
        elif expect["sha256"] and sha256.hexdigest() != expect["sha256"]:
            bad = "its SHA-256 checksum is not the one its publisher gives"
        elif expect["sha1"] and sha1.hexdigest() != expect["sha1"]:
            bad = "its SHA-1 checksum is not the one its publisher gives"
        if bad:
            _remove(part)
            _remove(self._meta(item_id))
            raise DownloadError(f"What came is not the one expected ({bad}), so it was deleted.  Try again.")
        expect["got_sha256"] = sha256.hexdigest()

    def _install(self, item_id: str, item: dict, part: Path, expect: dict) -> None:
        record = {"sha256": expect.get("got_sha256", ""), "size": part.stat().st_size, "at": int(time.time()),
                  "url": item["url"]}
        if item["kind"] == "engine":
            self._tell(item_id, state="unpacking")
            dest = self.target(item_id)
            new, old = dest.with_name(dest.name + ".new"), dest.with_name(dest.name + ".old")
            _remove(new)
            try:
                files = safe_unzip(part, new)
            except (zipfile.BadZipFile, zlib.error, EOFError) as err:
                _remove(new)
                _remove(part)
                _remove(self._meta(item_id))
                raise DownloadError(f"The engine's archive is damaged ({err}), so it was deleted.  Try again.") from None
            except DownloadError:
                _remove(new)
                _remove(part)
                raise
            server = next((f for f in files if f.lower().rsplit("/", 1)[-1] in ("whisper-server.exe", "whisper-server")), "")
            if not server:
                _remove(new)
                raise DownloadError("The engine's archive has no whisper-server.exe in it.")
            if dest.exists():
                _remove(old)
                try:
                    os.replace(dest, old)
                except OSError:
                    _remove(new)
                    raise DownloadError("The engine installed before is still in use: stop listening, and try again.") from None
            os.replace(new, dest)
            if old.exists() and not _remove(old):
                self._leave([str(old)])
            _remove(part)
            record["server"] = server
        else:
            dest = self.target(item_id)
            dest.parent.mkdir(parents=True, exist_ok=True)
            os.replace(part, dest)
        _remove(self._meta(item_id))
        path = self.folder / "installed.json"
        installed = _read_json(path)
        installed[item_id] = record
        _write_json(path, installed)
        log.info("speech: %s installed (%s)", item_id, _human(record["size"]))


# ---------------------------------------------------------------- the sound, cut where it goes quiet

FRAME = 0.02
#: The quietest a voice is taken to be (16-bit RMS): about -42 dBFS.
LEVEL_LEAST = 250.0
#: How much louder than what is under the voices (the game's music, its quiet) a frame is to be speech.
ON_RATIO = 2.0
OFF_RATIO = 1.4
#: How long the game is quiet before a line is taken to have ended.
QUIET_AFTER = 0.45
PRE = 0.30
POST = 0.15
LEAST_SPEECH = 0.35
MOST_SECONDS = 12.0
#: How long a stretch is looked back at for what is under the voices.
FLOOR_SECONDS = 8.0


def _rms(data: bytes) -> float:
    samples = array.array("h")
    samples.frombytes(data[: len(data) - len(data) % 2])
    if sys.byteorder != "little":
        samples.byteswap()
    if not samples:
        return 0.0
    return (sum(x * x for x in samples) / len(samples)) ** 0.5


class Segmenter:
    """A game's sound, fed as it comes (``feed``), cut into what was said: ``ready`` fills with (time, pcm) -- the
    time it began, by gamesound's clock, and its sound (16-bit, one channel, at ``rate``)."""

    def __init__(self, rate: int = gamesound.RATE, quiet_after: float = QUIET_AFTER, most: float = MOST_SECONDS):
        self.rate = int(rate)
        #: How long a pause ends a line, and how long a line may be at most (Audio settings, "Line timing").
        self.quiet_after = float(quiet_after)
        self.most = float(most)
        self.frame = max(1, int(self.rate * FRAME)) * 2  # bytes
        self._levels: collections.deque = collections.deque(maxlen=int(FLOOR_SECONDS / FRAME))
        self._floor = 0.0
        self._count = 0
        self._buf = bytearray()
        self._buf_at: float | None = None
        self._pre: collections.deque = collections.deque(maxlen=max(1, int(PRE / FRAME)))
        self._cur: list = []
        self._speaking = False
        self._loud = 0
        self._quiet = 0
        self._voiced = 0
        self.ready: list[tuple[float, bytes]] = []

    def thresholds(self) -> tuple[float, float]:
        return max(LEVEL_LEAST, self._floor * ON_RATIO), max(LEVEL_LEAST * 0.7, self._floor * OFF_RATIO)

    def feed(self, at: float, pcm: bytes) -> None:
        if self._buf_at is None or not self._buf:
            self._buf_at = float(at)
        self._buf += pcm
        step = self.frame / 2 / self.rate
        while len(self._buf) >= self.frame:
            data = bytes(self._buf[: self.frame])
            del self._buf[: self.frame]
            self._frame(self._buf_at, data)
            self._buf_at += step

    def quiet(self) -> None:
        """Nothing more came (the game went silent): a line being said has ended."""
        if self._speaking:
            self._close(len(self._cur))
        self._buf.clear()
        self._buf_at = None

    def _frame(self, at: float, data: bytes) -> None:
        level = _rms(data)
        self._levels.append(level)
        self._count += 1
        if self._count <= 50 or self._count % 25 == 0:
            # What is under the voices: the quieter tenth of the last few seconds (between words and lines).
            ordered = sorted(self._levels)
            self._floor = ordered[int(len(ordered) * 0.1)]
        on, off = self.thresholds()
        if not self._speaking:
            self._pre.append((at, data, level))
            self._loud = self._loud + 1 if level >= on else 0
            if self._loud >= 3:
                self._speaking = True
                self._cur = list(self._pre)
                self._pre.clear()
                # (what was loud just before counts: the first syllables, heard before what is under them was known)
                self._voiced = sum(1 for _a, _d, lv in self._cur if lv >= on)
                self._quiet = 0
            return
        self._cur.append((at, data, level))
        if level >= off:
            self._quiet = 0
            if level >= on:
                self._voiced += 1
        else:
            self._quiet += 1
        if self._quiet * FRAME >= self.quiet_after:
            keep = len(self._cur) - self._quiet + int(POST / FRAME)
            self._close(keep)
        elif len(self._cur) * FRAME >= self.most:
            # Too long without a pause: cut where it is quietest in its last few seconds, and go on from there.
            look = int(min(3.0, self.most / 3) / FRAME)
            start = max(int(LEAST_SPEECH / FRAME), len(self._cur) - look)
            cut = min(range(start, len(self._cur)), key=lambda i: self._cur[i][2])
            rest = self._cur[cut:]
            self._close(cut, keep_speaking=True)
            self._cur = rest
            self._voiced = sum(1 for _a, _d, lv in rest if lv >= on)

    def _close(self, keep: int, keep_speaking: bool = False) -> None:
        frames = self._cur[: max(0, keep)]
        if frames and self._voiced * FRAME >= LEAST_SPEECH:
            self.ready.append((frames[0][0], b"".join(d for _a, d, _l in frames)))
        if not keep_speaking:
            self._speaking = False
            self._cur = []
            self._quiet = 0
            self._loud = 0
            self._voiced = 0


def to_16k(pcm: bytes, rate: int) -> bytes:
    """16-bit, one-channel sound at ``rate`` made 16 kHz, as Whisper hears (smoothed first where it is made fewer)."""
    if rate == 16000 or not pcm:
        return bytes(pcm)
    samples = array.array("h")
    samples.frombytes(bytes(pcm[: len(pcm) - len(pcm) % 2]))
    if sys.byteorder != "little":
        samples.byteswap()
    n = len(samples)
    if n < 2:
        return samples.tobytes()
    step = rate / 16000.0
    if step > 1.0:
        width = max(2, int(round(step)))
        smooth = [0] * n
        acc = 0
        for i in range(n):
            acc += samples[i]
            if i >= width:
                acc -= samples[i - width]
            smooth[i] = acc // min(i + 1, width)
        # (a running mean lags by half its width: read it half a width on)
        shift = (width - 1) / 2.0
        src = smooth
    else:
        shift = 0.0
        src = samples
    count = int(n / step)
    out = array.array("h", bytes(2 * count))
    last = n - 1
    for j in range(count):
        x = j * step + shift
        i = int(x)
        if i >= last:
            out[j] = src[last]
            continue
        f = x - i
        value = int(src[i] + (src[i + 1] - src[i]) * f)
        out[j] = -32768 if value < -32768 else 32767 if value > 32767 else value
    if sys.byteorder != "little":
        out.byteswap()
    return out.tobytes()


# ---------------------------------------------------------------- what came back, cleaned

#: What Whisper writes over music, applause and silence, having learnt it from video subtitles' credits: a line that is
#: one of these (as a whole: words, then punctuation and spaces left out, small letters) is dropped.
HEARD_NOT_SAID = {
    "ja": ["ご視聴ありがとうございました", "ご視聴ありがとうございます", "ご覧いただきありがとうございます",
           "ご覧いただきありがとうございました", "チャンネル登録をお願いします", "チャンネル登録よろしくお願いします",
           "最後までご視聴いただきありがとうございました", "おやすみなさいご視聴ありがとうございました"],
    "zh": ["请不吝点赞订阅转发打赏支持明镜与点点栏目", "谢谢观看", "感谢观看", "謝謝觀看", "感謝觀看", "请订阅我的频道",
           "字幕由amaraorg社区提供", "字幕志愿者"],
    "yue": ["多謝收睇", "謝謝觀看", "字幕由amaraorg社區提供"],
    "ko": ["시청해주셔서감사합니다", "시청해주셔서고맙습니다", "구독과좋아요부탁드립니다", "구독과좋아요"],
    "en": ["thank you for watching", "thanks for watching", "thank you so much for watching", "please subscribe",
           "like and subscribe", "please like and subscribe", "subscribe to my channel", "see you in the next video",
           "subtitles by the amaraorg community"],
    "fr": ["merci davoir regardé", "merci davoir regardé cette vidéo", "abonnezvous", "soustitrage st 501",
           "soustitres réalisés par la communauté damaraorg"],
    "de": ["vielen dank fürs zuschauen", "danke fürs zuschauen", "untertitel der amaraorgcommunity",
           "untertitel im auftrag des zdf 2017", "untertitel im auftrag des zdf 2018", "untertitel im auftrag des zdf 2020"],
    "es": ["gracias por ver", "gracias por ver el video", "suscríbete", "subtítulos realizados por la comunidad de amaraorg"],
    "pt": ["obrigado por assistir", "obrigada por assistir", "inscrevase no canal", "legendas pela comunidade amaraorg"],
    "it": ["grazie per la visione", "grazie per aver guardato", "sottotitoli creati dalla comunità amaraorg",
           "sottotitoli e revisione a cura di qtss"],
    "ru": ["продолжение следует", "спасибо за просмотр", "субтитры сделал dimatorzok", "субтитры создавал dimatorzok",
           "редактор субтитров асинкевич", "подписывайтесь на канал"],
    "uk": ["дякую за перегляд", "продовження буде", "дякуємо за перегляд"],
    "nl": ["bedankt voor het kijken", "ondertiteld door de amaraorg gemeenschap", "ondertiteling door de amaraorg gemeenschap"],
    "pl": ["dziękuję za obejrzenie", "dzięki za obejrzenie", "napisy stworzone przez społeczność amaraorg",
           "subskrybuj kanał"],
    "tr": ["izlediğiniz için teşekkürler", "abone olmayı unutmayın"],
    "vi": ["cảm ơn các bạn đã theo dõi", "hãy subscribe cho kênh", "đăng ký kênh"],
    "id": ["terima kasih telah menonton", "terima kasih sudah menonton"],
    "ar": ["شكرا للمشاهدة", "اشتركوا في القناة"],
    "sv": ["tack för att du tittade", "tack för att ni tittade", "undertexter från amaraorg gemenskapen"],
    "th": ["ขอบคุณที่รับชม"],
    "el": ["ευχαριστώ για την παρακολούθηση"],
}
#: Found anywhere in a line, these are never said in a game: the line is dropped.
NEVER_SAID = ("amaraorg", "dimatorzok", "明镜与点点", "字幕由", "www.", "http")
_TAGS = re.compile(r"\[[^\]\n]{0,40}\]|【[^】\n]{0,40}】|\([^)\n]{0,30}\)|（[^）\n]{0,30}）|\*[^*\n]{1,30}\*|[♪♫♬]+")


def _flat(text: str) -> str:
    """A line as the list above has its lines: small letters, without punctuation, symbols or spaces (but one space
    between words of a spaced language)."""
    text = unicodedata.normalize("NFKC", text).lower()
    kept = []
    for ch in text:
        cat = unicodedata.category(ch)
        if cat[0] in "LN" or cat == "Mn" or cat == "Mc":
            kept.append(ch)
        elif ch.isspace():
            kept.append(" ")
    return " ".join("".join(kept).split())


def _never_said(text: str, lang: str) -> bool:
    flat = _flat(text)
    joined = flat.replace(" ", "")
    if any(mark in joined or mark in text.lower() for mark in NEVER_SAID):
        return True
    for code, lines in HEARD_NOT_SAID.items():
        for line in lines:
            if flat == line or joined == line.replace(" ", ""):
                return True
    return False


def _looping(text: str) -> bool:
    """Whisper stuck saying the same again and again (its own test: the line squeezes to much less than itself)."""
    raw = text.encode("utf-8")
    return len(text) >= 24 and len(raw) / max(1, len(zlib.compress(raw))) > 2.4


def clean_heard(answer: dict, lang: str = "") -> str:
    """The line whisper.cpp's server heard (its verbose JSON), or '' where it is not taken to have been said: the
    parts Whisper itself thinks were not speech, sound named in brackets ("[Music]", "(拍手)"), and what it is known
    to write over music and silence."""
    if not isinstance(answer, dict):
        return ""
    segments = answer.get("segments")
    if isinstance(segments, list) and segments:
        parts = []
        for seg in segments:
            if not isinstance(seg, dict):
                continue
            try:
                no_speech = float(seg.get("no_speech_prob") or 0.0)
                logprob = float(seg.get("avg_logprob") or 0.0)
            except (TypeError, ValueError):
                no_speech, logprob = 0.0, 0.0
            if (no_speech > 0.6 and logprob < -1.0) or logprob < -1.5:
                continue
            parts.append(str(seg.get("text") or ""))
        text = "".join(parts)
    else:
        text = str(answer.get("text") or "")
    text = _TAGS.sub(" ", text)
    text = " ".join(text.split())
    if lang in UNSPACED:
        # (Whisper's segments of an unspaced language may still come with a space between them)
        text = re.sub(r"(?<=[^\x00-\x7f]) (?=[^\x00-\x7f])", "", text)
    text = text.strip(" -–—")
    if not any(ch.isalnum() for ch in text):
        return ""
    if _never_said(text, lang) or _looping(text):
        return ""
    return text


# ---------------------------------------------------------------- whisper.cpp's server

#: How long the server is given to load its model and start answering (a large model, from a slow disk, the first
#: time a graphics card is set up).
STARTUP_SECONDS = 180.0
#: How long one utterance is given to be heard.
ASK_SECONDS = 120.0
CREATE_NO_WINDOW = 0x08000000

#: What Windows says when a program ends as it starts (its exit code), in a person's words.
EXIT_WHY = {
    0xC0000135: "a file it needs is missing -- for the NVIDIA engine, NVIDIA's driver (or a recent one)",
    0xC000007B: "one of its files is for another kind of Windows",
    0xC000001D: "this processor lacks instructions the engine needs (AVX); the processor engine of an older whisper.cpp may be needed",
    0xC0000005: "it crashed",
    0xC0000409: "it stopped itself (an error it could not go on from)",
    0xC0000142: "Windows could not start it",
}


class ServerError(Exception):
    pass


#: Whisper hears in windows of 30 seconds -- 1500 of its encoder's steps, 50 a second -- the window it learnt in, and
#: hears best in.  A shorter one is quicker, a share of the time (Audio settings, "Window": 5, 15 or 30 seconds), but a
#: large model can then miss words; a line longer than its window is heard in one its length and a second more.
WINDOW_STEPS = 1500


def _steps(seconds: float) -> int:
    return int(math.ceil(seconds * 50 / 32.0)) * 32


def window_for(seconds: float, least: float = 5.0) -> int:
    """The window a line of ``seconds`` is heard in, the window chosen being ``least`` seconds (whisper.cpp's
    audio_ctx): 0 for the whole 30 seconds."""
    if least >= 30:
        return 0
    steps = max(_steps(least), _steps(seconds + 1.0))
    return 0 if steps >= WINDOW_STEPS else steps


def engine_said(lines) -> dict:
    """What whisper.cpp says of itself as it starts (its server or its benchmark): the NVIDIA card it found and its
    compute capability, whether it uses it, and the card generations it was built for ("CUDA : ARCHS = 520")."""
    out = {"card": "", "cc": "", "gpu": None, "archs": ""}
    for line in lines:
        found = re.search(r"Device \d+: (.+?), compute capability (\d+\.\d+)", line)
        if found and not out["card"]:
            out["card"], out["cc"] = found.group(1).strip(), found.group(2)
        if re.search(r"using (CUDA|Vulkan|Metal)\d* backend", line):
            out["gpu"] = True
        elif "no GPU found" in line:
            out["gpu"] = False
        found = re.search(r"CUDA : ARCHS = ([\d,; ]+)", line)
        if found:
            out["archs"] = ",".join(a for a in re.split(r"[,; ]+", found.group(1)) if a)
    return out


def older_build(said: dict) -> bool:
    """Whether the engine was built for older NVIDIA cards than the one here (it runs, more slowly than it could)."""
    try:
        cc = int(round(float(said.get("cc") or 0) * 10))
        archs = [int(a) // 10 for a in str(said.get("archs") or "").split(",") if a.strip().isdigit()]
    except ValueError:
        return False
    return bool(cc and archs) and max(archs) < cc


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _multipart(fields: dict, file_field: str, file_name: str, data: bytes) -> tuple[bytes, str]:
    boundary = "sluka" + uuid.uuid4().hex
    lines = []
    for key, value in fields.items():
        lines.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{key}\"\r\n\r\n{value}\r\n".encode("utf-8"))
    lines.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{file_field}\"; filename=\"{file_name}\"\r\n"
                 f"Content-Type: audio/wav\r\n\r\n".encode("utf-8") + data + b"\r\n")
    lines.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(lines), f"multipart/form-data; boundary={boundary}"


_straight = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _launch(command: list[str], cwd: str, procs=None):
    proc = subprocess.Popen(command, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            creationflags=CREATE_NO_WINDOW if IS_WINDOWS else 0, bufsize=0)
    if procs is not None and IS_WINDOWS:
        try:
            procs.bind(getattr(proc, "_handle", 0))  # ended with the app, however it ends
        except Exception:
            log.exception("the speech engine could not be tied to the app")
    return proc


class Server:
    """whisper.cpp's server, run on 127.0.0.1 with one model, until ``stop``."""

    def __init__(self, exe: Path, model: Path, lang: str, gpu: bool, vad: Path | None = None, threads: int = 4,
                 launcher=None, procs=None, startup: float = STARTUP_SECONDS):
        self.exe, self.model, self.lang, self.gpu, self.vad = Path(exe), Path(model), lang or "auto", gpu, vad
        self.threads = threads
        self._launcher = launcher or _launch
        self._procs = procs
        self.startup = startup
        self.proc = None
        self.port = 0
        self.output: collections.deque = collections.deque(maxlen=80)
        self.vad_on = False
        self._stopped = threading.Event()

    def command(self, vad: bool) -> list[str]:
        command = [str(self.exe), "--host", "127.0.0.1", "--port", str(self.port), "-m", str(self.model),
                   "-l", self.lang, "-t", str(self.threads)]
        if not self.gpu:
            command.append("-ng")
        if vad and self.vad is not None:
            command += ["--vad", "-vm", str(self.vad)]
        return command

    @property
    def alive(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def start(self) -> None:
        tried_vad = self.vad is not None
        for vad in ((True, False) if tried_vad else (False,)):
            try:
                self._start(vad)
                self.vad_on = vad
                return
            except ServerError as err:
                said = "\n".join(self.output).lower()
                if vad and ("unknown argument" in said or "usage:" in said or "vad" in said):
                    log.warning("speech engine: started again without its speech detector (%s)", err)
                    continue
                raise

    def _start(self, vad: bool) -> None:
        self.stop()
        self._stopped.clear()
        self.port = _free_port()
        self.output.clear()
        command = self.command(vad)
        log.info("speech engine: %s", " ".join(command))
        try:
            self.proc = self._launcher(command, str(self.exe.parent), self._procs)
        except OSError as err:
            raise ServerError(f"the engine could not be started: {err}") from None
        proc = self.proc
        threading.Thread(target=self._read, args=(proc,), name="sluka-speech-out", daemon=True).start()
        deadline = time.monotonic() + self.startup
        while time.monotonic() < deadline:
            code = proc.poll()
            if code is not None:
                time.sleep(0.2)  # (what it said last)
                raise ServerError(self._why(code))
            if self._stopped.is_set():
                raise ServerError("stopped")
            try:
                with socket.create_connection(("127.0.0.1", self.port), timeout=0.5):
                    return
            except OSError:
                time.sleep(0.25)
        self.stop()
        raise ServerError("the engine took too long to load its model")

    def _read(self, proc) -> None:
        stream = proc.stdout
        if stream is None:
            return
        try:
            for raw in iter(stream.readline, b""):
                line = raw.decode("utf-8", "replace").rstrip()
                if line:
                    self.output.append(line)
                    log.debug("whisper: %s", line)
        except (OSError, ValueError):
            pass

    def _why(self, code: int) -> str:
        said = "\n".join(self.output)
        low = said.lower()
        if "out of memory" in low or "cudamalloc failed" in low or "failed to allocate" in low:
            return "the graphics card does not have the memory for this model: choose a smaller one"
        if "failed to load model" in low or "invalid model" in low or "bad magic" in low:
            return "the model could not be read: remove it, and download it again"
        why = EXIT_WHY.get(code & 0xFFFFFFFF)
        last = [ln for ln in self.output if ln.strip()][-2:]
        return (why or f"the engine ended as it started (code {code})") + (f" -- it said: {' / '.join(last)}" if last and not why else "")

    def said(self) -> dict:
        return engine_said(list(self.output))

    def ask(self, wav: bytes, lang: str, window: int = 0) -> dict:
        """What was said in ``wav`` (a 16 kHz WAV file): whisper.cpp's verbose JSON.  ``window``: the window it is
        heard in (audio_ctx; 0: the whole 30 seconds)."""
        if not self.alive:
            raise ServerError("the engine has stopped")
        fields = {"response_format": "verbose_json", "temperature": "0.0", "temperature_inc": "0.2",
                  "language": lang or "auto", "no_context": "true", "suppress_non_speech": "true"}
        if window:
            fields["audio_ctx"] = str(int(window))
        body, kind = _multipart(fields, "file", "line.wav", wav)
        request = urllib.request.Request(f"http://127.0.0.1:{self.port}/inference", data=body, method="POST",
                                         headers={"Content-Type": kind})
        try:
            with _straight.open(request, timeout=ASK_SECONDS) as response:
                answer = json.loads(response.read(8_000_000).decode("utf-8", "replace"))
        except urllib.error.HTTPError as err:
            raise ServerError(f"the engine answered {err.code}") from None
        except (urllib.error.URLError, OSError, ValueError, http.client.HTTPException) as err:
            raise ServerError(f"the engine could not be asked: {getattr(err, 'reason', '') or err}") from None
        if isinstance(answer, dict) and answer.get("error"):
            raise ServerError(f"the engine said: {answer['error']}")
        return answer if isinstance(answer, dict) else {}

    def stop(self) -> None:
        self._stopped.set()
        proc, self.proc = self.proc, None
        if proc is None:
            return
        try:
            proc.terminate()
            proc.wait(5)
        except Exception:
            try:
                proc.kill()
                proc.wait(5)
            except Exception:
                log.exception("the speech engine could not be stopped")
        try:
            if proc.stdout is not None:
                proc.stdout.close()
        except OSError:
            pass


# ---------------------------------------------------------------- the Audio tab

#: An utterance heard later than this after it was said is not shown (the engine cannot keep up): said instead.
BEHIND_MOST = 20.0
#: How long the game is to stay quiet (no sound comes at all) before a line being said is taken to have ended.
SILENT_AFTER = 0.5
PICK_SECONDS = 10.0
#: The utterances waiting to be heard, at most (the oldest dropped beyond).
WAITING_MOST = 12
#: Waiting utterances this close to each other are heard together, in one go (the engine behind).
TOGETHER_WITHIN = 3.0
#: What a line that goes on ends in (a sentence's end): one that does not is joined by the next piece said.
SENTENCE_ENDS = "。！？!?.…‥♪～~」』）)\"'”"
#: Audio settings' line timing: their choices (gametext.AUDIO_CHOICES) and what each means.
PAUSES = ("0.45", "0.7", "0.9", "1.2", "1.5")
LONGEST = ("6", "10", "15")
WINDOWS = ("5", "15", "30")
BEHIND = ("10", "20", "60")
BENCH_SECONDS = 600.0


def ends_sentence(text: str) -> bool:
    text = text.rstrip()
    return not text or text[-1] in SENTENCE_ENDS


def _run(command: list[str], cwd: str, timeout: float) -> tuple[int, str]:
    done = subprocess.run(command, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          timeout=timeout, creationflags=CREATE_NO_WINDOW if IS_WINDOWS else 0)
    return done.returncode, done.stdout.decode("utf-8", "replace")


def bench_said(output: str) -> dict:
    """whisper-bench's timings: its encoder's time for one 30-second window, and its decoder's for one word."""
    out = {}
    found = re.search(r"encode time\s*=\s*([\d.]+) ms", output)
    if found:
        out["encode_ms"] = float(found.group(1))
    found = re.search(r"decode time\s*=\s*([\d.]+) ms\s*/\s*(\d+) runs", output)
    if found and int(found.group(2)):
        out["word_ms"] = float(found.group(1)) / int(found.group(2))
    return out


class SpeechText:
    """The Audio tab: what can be downloaded for it, the game listened to, and its lines."""

    def __init__(self, owner, downloads: Downloads | None = None, server_factory=None, cards=None, here: bool | None = None,
                 clock=None, bench_runner=None):
        self.g = owner
        config = owner.config
        self.folder = Path(config.data_dir) / "speech"
        self.here = IS_WINDOWS if here is None else bool(here)

        def opener():
            from .dictionaries import opener_for
            return opener_for(config)

        self.downloads = downloads or Downloads(self.folder, opener=opener, on_change=self._download_changed)
        self._server_factory = server_factory or Server
        self._cards = cards  # (graphics_cards, nvidia_driver) where given, for tests
        self.clock = clock or gamesound.now
        self._lock = threading.RLock()
        self.target: dict | None = None
        self.listening = False
        self.picking = 0.0
        self._mine: set[int] = set()
        self.server: Server | None = None
        self.server_for: tuple | None = None
        self.status = {"state": "", "text": ""}
        self.error = ""
        self.note = ""
        self.last = {"text": "", "at": 0.0, "ms": 0, "seconds": 0.0, "heard": ""}
        self.heard = 0
        self.dropped = 0
        self._said_behind = False
        self._stop = threading.Event()
        self._threads: list[threading.Thread] = []
        self._utterances: queue.Queue = queue.Queue()
        self._gpu_names: list[str] | None = None
        self._nvidia: bool | None = None
        self._next_alive = 0.0
        self._last_sent = ("", 0.0)
        self._langs: tuple | None = None
        #: The line shown last, while the next piece said may still be joined to it.
        self._joined: dict | None = None
        #: What the engine said of itself as it last started (engine_said), and "Test my PC" (test).
        self.engine_info: dict = {}
        self.bench: dict = {}
        self._bench_runner = bench_runner or _run
        #: Karaoke's checks after a line (karaoke.py): a server of their own, started at the first, one at a time.
        self._checker: Server | None = None
        self._checker_for: tuple | None = None
        self._check_lock = threading.Lock()
        self._downloaded_before = {i for i in CATALOGUE if self.downloads.installed(i)}

    # -------------------------------------------------------------- this computer

    def cards(self) -> tuple[list[str], bool]:
        """Its graphics cards, and whether one is NVIDIA's (with its driver)."""
        if self._gpu_names is None:
            if self._cards is not None:
                names, driver = self._cards
            else:
                names, driver = graphics_cards(), nvidia_driver()
            self._gpu_names = list(names)
            self._nvidia = driver or any("nvidia" in n.lower() for n in names)
        return list(self._gpu_names), bool(self._nvidia)

    def languages(self) -> dict:
        """Sluka's languages (sluka_languages), read again at most once a second."""
        now = time.monotonic()
        with self._lock:
            cached = self._langs
            if cached is not None and now - cached[0] < 1.0:
                return cached[1]
        langs = sluka_languages(getattr(self.g.host, "store", None))
        with self._lock:
            self._langs = (now, langs)
        return langs

    def japanese(self) -> bool:
        """Whether Japanese is one of the languages being learnt in Sluka (the Japanese model is offered then)."""
        langs = self.languages()
        return any(s["code"] == "ja" for s in langs["studied"]) or langs.get("active_code") == "ja"

    def lang(self) -> tuple[str, str]:
        """The language listened for (a Whisper code, "auto": any), and why where it is not the one asked for."""
        setting = self.g.settings.get("audio_lang") or "sluka"
        if setting == "sluka":
            langs = self.languages()
            code = langs.get("active_code") or ""
            if not code:
                if langs.get("active"):
                    return "auto", "Whisper does not know Sluka’s language: the language is found from what is said"
                return "auto", ""
            return code, ""
        return setting, ""

    # -------------------------------------------------------------- what it runs with

    def engine(self) -> tuple[str, str]:
        """The engine used (its id: '' where none is downloaded), and why where it is not the one chosen."""
        setting = self.g.settings.get("audio_engine") or "auto"
        have = [i for i in ENGINES if self.downloads.installed(i)]
        if not have:
            return "", ""
        if setting == "nvidia":
            return ("engine-nvidia", "") if "engine-nvidia" in have else (have[0], "the NVIDIA engine is not downloaded")
        if setting == "cpu":
            return ("engine-cpu", "") if "engine-cpu" in have else (have[0], "the processor engine is not downloaded")
        _names, nvidia = self.cards()
        if "engine-nvidia" in have and (nvidia or "engine-cpu" not in have):
            return "engine-nvidia", ""
        return "engine-cpu" if "engine-cpu" in have else have[0], ""

    def model(self) -> tuple[str, str]:
        """The model used (its id: '' where none fits), and why where it is not the one chosen."""
        chosen = self.g.settings.get("audio_model") or "general"
        code, _why = self.lang()
        if chosen in CATALOGUE and self.downloads.installed(chosen) and knows(CATALOGUE[chosen], code):
            return chosen, ""
        for other in FALLBACK:
            if other != chosen and self.downloads.installed(other) and knows(CATALOGUE[other], code):
                name = CATALOGUE.get(chosen, {}).get("name", chosen)
                if chosen in CATALOGUE and self.downloads.installed(chosen):
                    why = f"the {name} model knows only Japanese" if chosen == "kotoba" else f"the {name} model does not know this language"
                else:
                    why = f"the {name} model is not downloaded"
                return other, why
        return "", ""

    def timing(self) -> dict:
        """Audio settings' line timing: the pause that ends a line, its longest, the window it is heard in, whether its
        pieces are joined, and how late a line may be shown."""
        settings = self.g.settings

        def number(key, default):
            try:
                return float(settings.get(key))
            except (TypeError, ValueError):
                return default

        return {"pause": number("audio_pause", 0.9), "longest": number("audio_longest", 10.0),
                "window": number("audio_window", 30.0), "join": settings.get("audio_join", True) is not False,
                "behind": number("audio_behind", BEHIND_MOST)}

    def ask_lang(self, model: str) -> str:
        code, _ = self.lang()
        return ask_code(CATALOGUE.get(model) or {}, code)

    # -------------------------------------------------------------- downloads

    def _download_changed(self) -> None:
        # A model downloaded while the one chosen is not there becomes the one chosen.
        try:
            now = {i for i in CATALOGUE if self.downloads.installed(i)}
        except Exception:
            now = set()
        new = now - self._downloaded_before
        self._downloaded_before = now
        chosen = self.g.settings.get("audio_model") or "general"
        for item_id in new:
            if CATALOGUE[item_id]["kind"] == "model" and not self.downloads.installed(chosen):
                self.g.update({"audio_model": item_id})
                break
        self.g._changed()

    def download(self, item_id: str) -> dict:
        if not self.here:
            return {"ok": False, "error": "Audio subtitles need Windows."}
        if item_id not in CATALOGUE:
            return {"ok": False, "error": "no such download"}
        if item_id == "kotoba" and not self.japanese() and not self.downloads.installed("kotoba") \
                and self.downloads.job("kotoba") is None:
            return {"ok": False, "error": "The Japanese model is offered when Japanese is one of your languages in Sluka."}
        result = self.downloads.start(item_id)
        if result.get("ok") and CATALOGUE[item_id]["kind"] == "engine" and not self.downloads.installed("vad"):
            self.downloads.start("vad")  # the speech detector comes with an engine
        return result

    def stop_download(self, item_id: str) -> dict:
        return self.downloads.stop(item_id)

    def _in_use(self, item_id: str) -> bool:
        with self._lock:
            used = self.server_for or ()
        return item_id in used

    def remove(self, item_id: str) -> dict:
        if item_id not in CATALOGUE:
            return {"ok": False, "error": "no such download"}
        if self._in_use(item_id):
            self.stop(say=f"Stopped: {CATALOGUE[item_id].get('short') or CATALOGUE[item_id]['name']} was removed.")
        result = self.downloads.remove(item_id)
        self.g._changed()
        return result

    def remove_all(self) -> dict:
        self.stop(say="Stopped: everything audio subtitles had downloaded was removed.")
        result = self.downloads.remove_all()
        with self._lock:
            self._downloaded_before = set()
        self.g._changed()
        return result

    # -------------------------------------------------------------- the game listened to

    def _target_for(self, pid: int) -> dict:
        exe = ""
        try:
            exe = self.g.procs.exe(pid) or ""
        except Exception:
            pass
        title = ""
        try:
            title = self.g.procs.title_of(pid) or ""
        except Exception:
            pass
        name = os.path.basename(exe.replace("\\", "/")) if exe else ""
        return {"pid": int(pid), "pids": [int(pid)], "exe": name, "title": title or name}

    def listen(self, pid: int) -> dict:
        if not self.here:
            return {"ok": False, "error": "Audio subtitles need Windows 10 (version 2004) or later."}
        pid = int(pid or 0)
        if pid <= 0:
            return {"ok": False, "error": "Choose the game first."}
        engine, _ = self.engine()
        model, _ = self.model()
        if not engine:
            return {"ok": False, "error": "Download a speech engine first (below)."}
        if not model:
            return {"ok": False, "error": "Download a model first (below)."}
        try:
            running = self.g.procs.is_running(pid)
        except Exception:
            running = True
        if not running:
            return {"ok": False, "error": "That program is not running any more."}
        self.stop(quiet=True)
        self.stop_checker()  # (the graphics card for listening)
        with self._lock:
            self.target = self._target_for(pid)
            self.picking = 0.0
            self.listening = True
            self.error = ""
            self.note = ""
            self.dropped = 0
            self._said_behind = False
            self._joined = None
            self.status = {"state": "starting", "text": ""}
            self._stop = threading.Event()
            self._utterances = queue.Queue()
            stop, utterances = self._stop, self._utterances
        self.g._follow_sound()
        hear = threading.Thread(target=self._hear, args=(stop, pid, utterances), name="sluka-speech-hear", daemon=True)
        write = threading.Thread(target=self._write, args=(stop, utterances), name="sluka-speech-write", daemon=True)
        self._threads = [hear, write]
        hear.start()
        write.start()
        self.g.note(f"Audio subtitles: listening to {self.target['title'] or self.target['exe'] or f'program {pid}'}.")
        self.g._changed()
        return {"ok": True}

    def stop(self, quiet: bool = False, say: str = "") -> dict:
        with self._lock:
            was = self.listening
            self.listening = False
            self._stop.set()
            threads, self._threads = self._threads, []
            server, self.server, self.server_for = self.server, None, None
            if was:
                self.status = {"state": "stopped", "text": say}
        if server is not None:
            server.stop()
        for t in threads:
            if t is not threading.current_thread():
                t.join(2.0)
        self.g._follow_sound()
        if was and not quiet:
            self.g.note(say or "Audio subtitles: stopped listening.")
        self.g._changed()
        return {"ok": True}

    def listened_pid(self) -> int:
        """The program whose sound is kept for audio subtitles (gametext._follow_sound): 0 while none is listened to."""
        with self._lock:
            if not self.listening or not self.target:
                return 0
            return int(self.target["pid"])

    def pick(self, seconds: float = PICK_SECONDS) -> dict:
        """"Click on the game's window": the next window put in front, not Sluka's, is the one listened to."""
        with self._lock:
            if self.picking:
                self.picking = 0.0
                cancel = True
            else:
                cancel = False
        if cancel:
            self.g._changed()
            return {"ok": True, "picking": False}
        try:
            mine = self.g.screen._mine()
        except Exception:
            mine = {os.getpid()}
        with self._lock:
            self._mine = set(mine)
            self.picking = time.monotonic() + max(2.0, min(30.0, float(seconds)))
        self.g._changed()
        return {"ok": True, "picking": True}

    def cancel_pick(self) -> dict:
        with self._lock:
            self.picking = 0.0
        self.g._changed()
        return {"ok": True}

    def tick(self, now: float) -> None:
        with self._lock:
            picking, mine = self.picking, set(self._mine)
        if picking:
            if now > picking:
                with self._lock:
                    self.picking = 0.0
                self.g.note("No game window was clicked.")
                self.g._changed()
            else:
                pid = self.g.procs.foreground_pid()
                if pid and pid not in mine:
                    path = self.g.procs.exe(pid) or ""
                    base = os.path.basename(path.replace("\\", "/")).lower()
                    if base not in winproc.NOT_GAMES:
                        with self._lock:
                            self.picking = 0.0
                        result = self.listen(pid)
                        if not result.get("ok"):
                            with self._lock:
                                self.error = result.get("error", "")
                            self.g._changed()
        if now >= self._next_alive:
            self._next_alive = now + 1.0
            pid = self.listened_pid()
            if pid:
                try:
                    running = self.g.procs.is_running(pid)
                except Exception:
                    running = True
                if not running:
                    self.stop(say="The game has closed.")
                    with self._lock:
                        self.status = {"state": "ended", "text": "The game has closed."}
                    self.g._changed()

    def activate(self) -> None:
        pass

    def deactivate(self) -> None:
        self.stop(quiet=True)
        self.cancel_pick()

    def settings_changed(self, before: dict, after: dict) -> None:
        keys = ("audio_model", "audio_engine", "audio_lang")
        if any(before.get(k) != after.get(k) for k in keys) and self.listened_pid():
            with self._lock:
                server, self.server, self.server_for = self.server, None, None
            if server is not None:
                server.stop()  # (started again, with what is chosen now, for the next line)

    def close(self) -> None:
        self.stop(quiet=True)
        self.stop_checker()
        self.downloads.close()

    # -------------------------------------------------------------- hearing

    def _hear(self, stop: threading.Event, pid: int, utterances: queue.Queue) -> None:
        """The game's sound, as it comes, cut into what was said (Segmenter), for _write."""
        sound = self.g.cards.sound
        ring = None
        deadline = time.monotonic() + 6.0
        while not stop.is_set() and ring is None:
            ring = sound.ring(pid)
            if ring is None:
                why = sound.error(pid)
                if why or time.monotonic() > deadline:
                    self._fail(f"The game’s sound cannot be had: {why or 'Windows gives none'}.")
                    return
                stop.wait(0.1)
        if ring is None:
            return
        timing = self.timing()
        seg = Segmenter(ring.rate, timing["pause"], timing["longest"])
        cursor = self.clock()  # (from now on: what the game played before it was listened to is not heard)
        silent = False
        last_came = time.monotonic()
        looks = 0
        while not stop.wait(0.05):
            looks += 1
            if looks % 20 == 0:  # (Audio settings changed while listening: from now on)
                timing = self.timing()
                seg.quiet_after, seg.most = timing["pause"], timing["longest"]
            silent_after = max(SILENT_AFTER, seg.quiet_after)
            span = ring.span()
            if span is None:
                continue
            start, end = span
            if end > cursor + 0.001:
                cursor = max(cursor, start)
                pcm, at = ring.cut(cursor, end), cursor
                if silent:
                    # The sound comes again after a silence (which the ring keeps as silence: nothing came): from a
                    # little before where it comes again, so that no word loses its start.
                    lead = len(pcm) - len(pcm.lstrip(b"\0"))
                    skip = max(0, lead - lead % 2 - int(0.3 * ring.rate) * 2)
                    pcm, at = pcm[skip:], cursor + skip / 2 / ring.rate
                    silent = False
                seg.feed(at, pcm)
                cursor = end
                last_came = time.monotonic()
            elif not silent and time.monotonic() - last_came > silent_after:
                seg.quiet()
                silent = True
            while seg.ready:
                at, pcm = seg.ready.pop(0)
                if utterances.qsize() >= WAITING_MOST:
                    try:
                        utterances.get_nowait()
                        self._behind()
                    except queue.Empty:
                        pass
                utterances.put((at, pcm, ring.rate))
                with self._lock:
                    if self.status.get("state") in ("listening", ""):
                        self.status = {"state": "hearing", "text": ""}

    def _behind(self, seconds: float = 0.0) -> None:
        with self._lock:
            self.dropped += 1
            say = not self._said_behind
            self._said_behind = True
        if say:
            self.g.note("Audio subtitles: the model is too slow for this PC to keep up with the game, so some lines were "
                        "skipped. A smaller model, or the NVIDIA engine, keeps up.", "error")
        self.g._changed()

    def _fail(self, text: str) -> None:
        with self._lock:
            self.status = {"state": "failed", "text": text}
            self.error = text
            self.listening = False
            self._stop.set()
            server, self.server, self.server_for = self.server, None, None
        if server is not None:
            server.stop()
        self.g.note(f"Audio subtitles: {text}", "error")
        self.g._follow_sound()
        self.g._changed()

    def _server(self, stop: threading.Event) -> Server | None:
        """The server for what is chosen now: started (again) where it is not running with it."""
        engine, _ = self.engine()
        model, _ = self.model()
        if not engine or not model:
            self._fail("The speech engine or the model was removed.")
            return None
        code = self.ask_lang(model)
        vad = self.downloads.target("vad") if self.downloads.installed("vad") else None
        want = (engine, model, "vad" if vad else "", code)
        with self._lock:
            if self.server is not None and self.server_for == want and self.server.alive:
                return self.server
            old, self.server, self.server_for = self.server, None, None
            self.status = {"state": "starting", "text": ""}
        if old is not None:
            old.stop()
        self.g._changed()
        gpu = CATALOGUE[engine].get("gpu", False)
        exe = self.downloads.server_exe(engine)
        server = self._server_factory(exe, self.downloads.target(model), code, gpu=gpu, vad=vad, threads=threads_for(gpu),
                                      procs=getattr(self.g, "procs", None))
        try:
            server.start()
        except ServerError as err:
            server.stop()
            if stop.is_set():
                return None
            # The NVIDIA engine chosen by itself that cannot start here: the processor engine, where it is downloaded.
            if engine == "engine-nvidia" and (self.g.settings.get("audio_engine") or "auto") == "auto" \
                    and self.downloads.installed("engine-cpu"):
                self.g.note(f"Audio subtitles: the NVIDIA engine could not start ({err}); the processor engine is used.", "error")
                with self._lock:
                    self._nvidia = False
                return self._server(stop)
            self._fail(f"The speech engine could not start: {err}.")
            return None
        if stop.is_set():
            server.stop()
            return None
        with self._lock:
            self.server, self.server_for = server, want
            self.status = {"state": "listening", "text": ""}
            try:
                self.engine_info = dict(server.said(), engine=engine)
            except Exception:
                self.engine_info = {"engine": engine}
        info = self.engine_info
        if gpu and info.get("gpu") is False:
            self.g.note("Audio subtitles: the NVIDIA engine found no NVIDIA card it can use, so it runs on the processor "
                        "(slowly).  An NVIDIA driver from 2023 or later is needed.", "error")
        elif gpu and older_build(info):
            self.g.note(f"Audio subtitles: whisper.cpp's NVIDIA engine was built for older cards (architecture "
                        f"{info['archs']}); your {info.get('card') or 'card'} ({info['cc']}) runs it more slowly than it "
                        "could.  “Each line’s own length” (Audio settings) keeps it quick; “Test my PC” says how quick.")
        if vad is not None and not server.vad_on:
            self.g.note("Audio subtitles: this engine has no speech detector; music may be taken for speech now and then.")
        self.g._changed()
        return server

    def _write(self, stop: threading.Event, utterances: queue.Queue) -> None:
        """What was said, heard by whisper.cpp's server and shown."""
        if self._server(stop) is None:
            return
        while not stop.is_set():
            try:
                at, pcm, rate = utterances.get(timeout=0.2)
            except queue.Empty:
                with self._lock:
                    if self.status.get("state") == "hearing" and utterances.empty():
                        self.status = {"state": "listening", "text": ""}
                continue
            timing = self.timing()
            # Pieces waiting close to each other (the engine behind): heard together, in one go.
            while True:
                try:
                    nxt = utterances.queue[0]
                except IndexError:
                    break
                end = at + len(pcm) / 2 / rate
                if nxt[2] != rate or nxt[0] - end > TOGETHER_WITHIN or (nxt[0] + len(nxt[1]) / 2 / rate) - at > timing["longest"] * 1.5:
                    break
                try:
                    nxt = utterances.get_nowait()
                except queue.Empty:
                    break
                gap = max(0.0, min(0.3, nxt[0] - end))
                pcm = pcm + bytes(int(gap * rate) * 2) + nxt[1]
            seconds = len(pcm) / 2 / rate
            late = self.clock() - (at + seconds)
            if late > timing["behind"]:
                self._behind(late)
                continue
            server = self._server(stop)
            if server is None:
                return
            with self._lock:
                self.status = {"state": "writing", "text": ""}
                model = (self.server_for or ("", ""))[1]
            self.g._changed()
            code = self.ask_lang(model)
            started = time.monotonic()
            try:
                window = window_for(seconds, timing["window"])
                answer = server.ask(gamesound.wav(to_16k(pcm, rate), 16000), code, window)
            except ServerError as err:
                if stop.is_set():
                    return
                log.warning("speech: %s", err)
                if not server.alive:
                    self.g.note(f"Audio subtitles: the speech engine stopped ({err}); it is started again.", "error")
                    with self._lock:
                        self.server, self.server_for = None, None
                continue
            ms = int((time.monotonic() - started) * 1000)
            heard = str(answer.get("text") or "").strip()
            text = clean_heard(answer, code)
            with self._lock:
                self.heard += 1
                self.last = {"text": text, "at": time.time(), "ms": ms, "seconds": round(seconds, 2),
                             "heard": heard[:300] if not text else ""}
                self.status = {"state": "listening" if utterances.empty() else "hearing", "text": ""}
                target = dict(self.target or {})
            if text and not stop.is_set():
                previous, when = self._last_sent
                self._last_sent = (text, at)
                game = {"pid": target.get("pid", 0), "pids": target.get("pids") or [], "title": target.get("title", ""),
                        "exe": target.get("exe", "")} if target else None
                joined = self._joined
                start, shown = at, text
                # A piece that goes on from the line before (said just after it, that line not ending a sentence): the
                # two shown as one line, from where the first began (and its Anki card, its sound, from there).
                if timing["join"] and joined and 0 <= at - joined["end"] <= max(2.5, timing["pause"] + 1.5) \
                        and not ends_sentence(joined["text"]) and len(joined["text"]) + len(text) <= 240:
                    start = joined["at"]
                    shown = joined["text"] + ("" if code in UNSPACED else " ") + text
                self._joined = {"text": shown, "at": start, "end": at + seconds}
                self.g._deliver("audio", shown, force=shown != text or not (text == previous and at - when < 3.0),
                                at=start, game=game)
            self.g._changed()

    # -------------------------------------------------------------- karaoke's check after a line

    def heard_text(self, pcm: bytes, rate: int) -> str | None:
        """What the speech model heard in a line's sound, for karaoke (karaoke.py: did the voice say the line?): None
        where it cannot be had now -- nothing downloaded, the Audio tab listening, the engine not starting."""
        if not self.here or self.listening or not pcm:
            return None
        engine, _ = self.engine()
        model, _ = self.model()
        if not engine or not model:
            return None
        code = self.ask_lang(model)
        seconds = len(pcm) / 2 / rate
        with self._check_lock:
            want = (engine, model, code)
            server = self._checker
            if server is None or not server.alive or self._checker_for != want:
                if server is not None:
                    server.stop()
                gpu = bool(CATALOGUE[engine].get("gpu"))
                vad = self.downloads.target("vad") if self.downloads.installed("vad") else None
                server = self._server_factory(self.downloads.server_exe(engine), self.downloads.target(model), code, gpu=gpu,
                                              vad=vad, threads=threads_for(gpu), procs=getattr(self.g, "procs", None))
                try:
                    server.start()
                except ServerError as err:
                    log.warning("karaoke's check: the speech engine could not start (%s)", err)
                    server.stop()
                    self._checker, self._checker_for = None, None
                    return None
                self._checker, self._checker_for = server, want
            try:
                answer = server.ask(gamesound.wav(to_16k(pcm, rate), 16000), code,
                                    window_for(seconds, self.timing()["window"]))
            except ServerError as err:
                log.warning("karaoke's check: %s", err)
                return None
        return clean_heard(answer, code) or str(answer.get("text") or "")

    def stop_checker(self) -> None:
        with self._check_lock:
            server, self._checker, self._checker_for = self._checker, None, None
        if server is not None:
            server.stop()

    # -------------------------------------------------------------- "Test my PC"

    def test(self) -> dict:
        """whisper.cpp's own benchmark (whisper-bench, beside its server) run with the engine and model chosen: how
        long a line takes to be written down here, in each window, and what fits this PC."""
        if not self.here:
            return {"ok": False, "error": "Audio subtitles need Windows."}
        engine, _ = self.engine()
        model, _ = self.model()
        if not engine or not model:
            return {"ok": False, "error": "Download a speech engine and a model first."}
        if self.listening:
            return {"ok": False, "error": "Stop listening first: the test needs the graphics card (or processor) to itself."}
        with self._lock:
            if self.bench.get("state") == "running":
                return {"ok": True, "running": True}
            exe = self.downloads.server_exe(engine)
            bench = None
            if exe is not None:
                for name in ("whisper-bench.exe", "whisper-bench"):
                    if (exe.parent / name).is_file():
                        bench = exe.parent / name
                        break
            if bench is None:
                return {"ok": False, "error": "This engine has no whisper-bench.exe to test with."}
            gpu = bool(CATALOGUE[engine].get("gpu"))
            self.bench = {"state": "running", "engine": engine, "model": model, "started": time.time()}
        command = [str(bench), "-m", str(self.downloads.target(model)), "-t", str(threads_for(gpu))]
        if not gpu:
            command.append("-ng")
        threading.Thread(target=self._test, args=(command, str(bench.parent), engine, model, gpu),
                         name="sluka-speech-test", daemon=True).start()
        self.g._changed()
        return {"ok": True, "running": True}

    def _test(self, command, cwd, engine, model, gpu) -> None:
        log.info("speech test: %s", " ".join(command))
        try:
            code, output = self._bench_runner(command, cwd, BENCH_SECONDS)
        except subprocess.TimeoutExpired:
            code, output = -1, "(it took more than ten minutes)"
        except OSError as err:
            code, output = -1, str(err)
        said = engine_said(output.splitlines())
        times = bench_said(output)
        result = {"state": "done", "engine": engine, "model": model, "at": time.time(), **said}
        if "encode_ms" not in times:
            last = [ln for ln in output.splitlines() if ln.strip()][-2:]
            result.update(state="failed", error="The test did not finish" + (f": {' / '.join(last)}" if last else "") + ".")
        else:
            word = times.get("word_ms", 0.0)
            # A line of 3 seconds, of about 20 words, in each window: 30 seconds (Whisper's own), 15, 5.
            took = {w: times["encode_ms"] * ((window_for(3.0, w) or WINDOW_STEPS) / WINDOW_STEPS) + 20 * word for w in (30, 15, 5)}
            result.update(encode_ms=round(times["encode_ms"]), word_ms=round(word, 2), full_ms=round(took[30]),
                          mid_ms=round(took[15]), line_ms=round(took[5]))
            if took[30] <= 1500:
                result.update(advice="30", text="This PC keeps up in Whisper’s own 30-second window, its most accurate: "
                              "keep it.")
            elif took[15] <= 1500:
                result.update(advice="15", text="The 15-second window keeps up here, and misses few words; the 30-second "
                              "one would fall behind.")
            elif took[5] <= 2000:
                result.update(advice="5", text="Only the 5-second window keeps up here with this model; it is the "
                              "quickest, but a large model can miss words in it.  A smaller model in a longer window is "
                              "worth a try.")
            else:
                result.update(advice="smaller", text="Even the 5-second window is slow here with this model: a smaller "
                              "model (Small, or Base) keeps up.")
            if gpu and said.get("gpu") is False:
                result["text"] += "  The NVIDIA engine found no NVIDIA card it can use: an NVIDIA driver from 2023 or later is needed."
            elif gpu and older_build(said):
                result["text"] += (f"  whisper.cpp built this NVIDIA engine for older cards (architecture {said['archs']}); "
                                   f"your {said.get('card') or 'card'} ({said['cc']}) runs it more slowly than a build for it would.")
        log.info("speech test: %s", {k: v for k, v in result.items() if k != "text"})
        with self._lock:
            self.bench = result
        self.g.note(f"Audio subtitles, Test my PC: {result.get('text') or result.get('error')}",
                    "error" if result["state"] == "failed" else "info")
        self.g._changed()

    # -------------------------------------------------------------- what the tab shows

    def items(self) -> list[dict]:
        japanese = self.japanese()
        engine, _ = self.engine()
        model, _ = self.model()
        chosen = self.g.settings.get("audio_model") or "general"
        out = []
        for item_id, item in CATALOGUE.items():
            installed = self.downloads.installed(item_id)
            job = self.downloads.job(item_id)
            offered = not item.get("only") or (item["only"] == "ja" and japanese) or installed or job is not None
            out.append({
                "id": item_id, "kind": item["kind"], "name": item["name"], "model": item.get("model", ""),
                "note": item["note"], "size": int(item.get("size") or item.get("approx") or 0), "licence": item["licence"],
                "by": item["by"], "page": item["page"], "source": item["url"], "default": bool(item.get("default")),
                "only": item.get("only", ""), "gpu": bool(item.get("gpu")), "offered": bool(offered),
                "installed": installed, "job": job, "chosen": item_id == chosen,
                "used": item_id in (engine, model) or (item_id == "vad" and installed),
            })
        return out

    def state(self) -> dict:
        names, nvidia = self.cards() if self.here else ([], False)
        engine, engine_why = self.engine()
        model, model_why = self.model()
        code, lang_why = self.lang()
        langs = self.languages()
        try:
            used = folder_size(self.folder) if self.folder.exists() else 0
        except OSError:
            used = 0
        try:
            free = shutil.disk_usage(str(self.folder if self.folder.exists() else self.folder.parent)).free
        except OSError:
            free = -1
        with self._lock:
            target = dict(self.target) if self.target else None
            out = {
                "here": self.here,
                "cards": names, "nvidia": nvidia,
                "items": self.items(),
                "engine": {"id": engine, "why": engine_why}, "model": {"id": model, "why": model_why},
                "lang": {"code": code, "name": WHISPER_LANGS.get(code, ""), "why": lang_why,
                         "sluka": langs.get("active", ""), "studied": langs["studied"]},
                "japanese": self.japanese(),
                "ready": bool(engine and model),
                "target": target, "listening": self.listening,
                "picking": max(0.0, round(self.picking - time.monotonic(), 1)) if self.picking else 0,
                "status": dict(self.status), "error": self.error, "note": self.note,
                "last": dict(self.last), "heard": self.heard, "dropped": self.dropped,
                "busy": self.downloads.busy(),
                "folder": str(self.folder), "used": used, "free": free,
                "vad": bool(self.server.vad_on) if self.server is not None else None,
                "timing": self.timing(), "engine_info": dict(self.engine_info), "bench": dict(self.bench),
                "older": bool(self.engine_info.get("cc")) and older_build(self.engine_info),
                "langs": sorted(([c, n] for c, n in WHISPER_LANGS.items()), key=lambda cn: cn[1]),
            }
        return out

    def brief(self) -> dict:
        with self._lock:
            return {"window": (self.target or {}).get("title", "") if self.listening else "",
                    "status": self.status.get("state", ""), "listening": self.listening}

    def status_info(self) -> dict:
        with self._lock:
            return {"listening": self.listening, "target": (self.target or {}).get("exe", ""),
                    "status": dict(self.status), "heard": self.heard, "dropped": self.dropped,
                    "installed": [i for i in CATALOGUE if self.downloads.installed(i)],
                    "engine": self.engine()[0], "model": self.model()[0]}
