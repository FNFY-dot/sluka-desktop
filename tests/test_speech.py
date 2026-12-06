"""Audio subtitles (speech.py, the Audio tab of the game text menu): what can be downloaded for it, and from where; each
download checked against its publisher's checksum, resumed where it broke off or was stopped (in this run of the app
or the next), and taken away again without a trace; the game's sound cut where it goes quiet and made 16 kHz; what
whisper.cpp's server heard cleaned of what Whisper writes over music; and the whole of it, end to end, against a
stand-in for whisper.cpp's server (fake_whisper_server.py) and a game whose sound is played into the app.

The publishers' sites are stood in for by a site here (Site): their files, Hugging Face's and GitHub's listings, a
connection that breaks, a file that is not the one expected.
"""

from __future__ import annotations

import copy
import hashlib
import http.server
import json
import math
import re
import struct
import subprocess
import sys
import threading
import time
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest

import fakes  # noqa: F401  (puts the app on the path)
from sluka_desktop import ankicards, gamesound, gametext, speech
from test_gametext import FakeBar, FakeClipboard, FakeProcs, ask, wait_for

HERE = Path(__file__).resolve().parent
FAKE_SERVER = HERE / "fake_whisper_server.py"
RATE = gamesound.RATE
SLUKA_LANGUAGES = ["zh", "yue", "ja", "ko", "th", "it", "fr", "es", "pt", "de", "nl", "sv", "da", "nb", "pl", "tr", "id", "fi",
                   "el", "ru", "uk", "en", "vi", "ar"]


def tone(seconds: float, loud: int = 8000, hz: float = 220.0, rate: int = RATE) -> bytes:
    n = int(seconds * rate)
    return struct.pack(f"<{n}h", *(int(loud * math.sin(2 * math.pi * hz * i / rate)) for i in range(n)))


def hush(seconds: float, rate: int = RATE) -> bytes:
    return bytes(int(seconds * rate) * 2)


def say(seconds: float, loud: int = 8000) -> bytes:
    """Something said: syllables, each a fifth of a second, with the short near-silences between them that speech
    has (and a steady tone has not)."""
    out = b""
    while len(out) < int(seconds * RATE) * 2:
        out += tone(0.2, loud) + tone(0.06, 300)
    return out[: int(seconds * RATE) * 2]


def mix(a: bytes, b: bytes) -> bytes:
    n = min(len(a), len(b)) // 2
    return struct.pack(f"<{n}h", *(max(-32768, min(32767, x + y)) for x, y in zip(
        struct.unpack(f"<{n}h", a[: n * 2]), struct.unpack(f"<{n}h", b[: n * 2]))))


# ---------------------------------------------------------------- the publishers' sites, stood in for


class Site:
    """Files served as GitHub's and Hugging Face's are: Range asked for, a part sent (206); and, where a test says,
    a connection that breaks after so many bytes, a slow one, one that sends the whole file again, an error."""

    def __init__(self):
        self.routes: dict[str, dict] = {}
        self.seen: list[tuple] = []
        site = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):  # noqa: N802
                path = self.path
                site.seen.append((path, self.headers.get("Range"), self.headers.get("User-Agent")))
                route = site.routes.get(path)
                if route is None:
                    self.send_error(404)
                    return
                n = route["count"]
                route["count"] += 1
                if route.get("status"):
                    self.send_error(route["status"])
                    return
                if route.get("to"):
                    self.send_response(302)
                    self.send_header("Location", route["to"])
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                body = route["body"]
                start = 0
                wanted = self.headers.get("Range")
                if wanted and not route.get("no_range"):
                    start = int(re.match(r"bytes=(\d+)-", wanted).group(1))
                    if start >= len(body):
                        self.send_response(416)
                        self.send_header("Content-Range", f"bytes */{len(body)}")
                        self.send_header("Content-Length", "0")
                        self.end_headers()
                        return
                    self.send_response(206)
                    self.send_header("Content-Range", f"bytes {start}-{len(body) - 1}/{len(body)}")
                else:
                    self.send_response(200)
                self.send_header("Content-Type", route.get("type", "application/octet-stream"))
                self.send_header("Content-Length", str(len(body) - start))
                self.end_headers()
                cuts = route.get("cuts") or []
                end = min(cuts[n], len(body)) if n < len(cuts) else len(body)
                pos = start
                try:
                    while pos < end:
                        step = min(16384, end - pos)
                        self.wfile.write(body[pos:pos + step])
                        pos += step
                        if route.get("slow"):
                            self.wfile.flush()
                            time.sleep(route["slow"])
                except (BrokenPipeError, ConnectionResetError):
                    pass
                self.close_connection = True

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def add(self, path: str, body: bytes = b"", **opts) -> str:
        self.routes[path] = {"body": body, "count": 0, **opts}
        return self.base + path

    def add_json(self, path: str, data) -> str:
        return self.add(path, json.dumps(data).encode(), type="application/json")

    def ranges(self, path: str) -> list:
        return [r for p, r, _ua in self.seen if p == path]

    def close(self):
        self.server.shutdown()
        self.server.server_close()


@pytest.fixture
def site():
    s = Site()
    yield s
    s.close()


def blob(n: int, seed: int = 1) -> bytes:
    """``n`` bytes no two downloads share."""
    out = bytearray()
    block = hashlib.sha256(str(seed).encode()).digest()
    while len(out) < n:
        block = hashlib.sha256(block).digest()
        out += block
    return bytes(out[:n])


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def engine_zip(files: dict | None = None) -> bytes:
    import io

    files = files if files is not None else {"Release/whisper-server.exe": b"MZ the server", "Release/whisper.dll": b"MZ whisper",
                                             "Release/ggml.dll": b"MZ ggml", "Release/whisper-cli.exe": b"MZ cli",
                                             "Release/whisper-bench.exe": b"MZ bench"}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    return buf.getvalue()


def catalogue(site, **bodies) -> dict:
    """The catalogue, its files on the site here: models pinned (base), asked of "Hugging Face" (general), an engine
    asked of "GitHub"."""
    cat = {}
    model = bodies.get("model", blob(300_000, 1))
    cat["base"] = dict(speech.CATALOGUE["base"], url=site.add("/gg/ggml-base-q5_1.bin", model), sha256=sha(model),
                       size=len(model), approx=len(model))
    general = bodies.get("general", blob(500_000, 2))
    cat["general"] = dict(speech.CATALOGUE["general"], url=site.add("/gg/ggml-large-v3-turbo-q5_0.bin", general),
                          check=("hf", "ggerganov/whisper.cpp", "ggml-large-v3-turbo-q5_0.bin"),
                          sha1=hashlib.sha1(general).hexdigest(), approx=len(general))
    site.add_json("/api/models/ggerganov/whisper.cpp/tree/main", [
        {"type": "file", "path": "README.md", "size": 10},
        {"type": "file", "path": "ggml-large-v3-turbo-q5_0.bin", "size": len(general),
         "lfs": {"oid": sha(general), "size": len(general), "pointerSize": 134}}])
    archive = bodies.get("engine", engine_zip())
    api = site.add_json("/repos/ggml-org/whisper.cpp/releases/tags/v1.8.2",
                        {"assets": [{"name": "whisper-bin-x64.zip", "size": len(archive), "digest": "sha256:" + sha(archive)}]})
    cat["engine-cpu"] = dict(speech.CATALOGUE["engine-cpu"], url=site.add("/rel/whisper-bin-x64.zip", archive),
                             check=("github", api, "whisper-bin-x64.zip"), approx=len(archive))
    return cat


@pytest.fixture
def hf(site, monkeypatch):
    monkeypatch.setattr(speech, "HF_API", site.base + "/api/models/{repo}/tree/main")
    return site


def downloads(tmp_path, cat, **kw) -> speech.Downloads:
    told = []
    d = speech.Downloads(tmp_path / "data" / "speech", catalogue=cat, on_change=lambda: told.append(1),
                         sleep=lambda s: None, **kw)
    d.told = told
    return d


def finished(d: speech.Downloads, item_id: str, timeout: float = 15.0) -> dict | None:
    wait_for(lambda: d.busy() == "" and (d.job(item_id) or {}).get("state") not in ("queued", "asking", "downloading",
                                                                                     "checking", "unpacking", "removing"),
             timeout=timeout)
    return d.job(item_id)


# ---------------------------------------------------------------- what is offered, and from where


def test_the_catalogue_is_each_publishers_own():
    cat = speech.CATALOGUE
    assert set(speech.MODELS) == {i for i, item in cat.items() if item["kind"] == "model"}
    assert set(speech.ENGINES) == {i for i, item in cat.items() if item["kind"] == "engine"}
    for item_id, item in cat.items():
        url = item["url"]
        assert url.startswith("https://"), item_id
        assert (url.startswith("https://github.com/ggml-org/whisper.cpp/releases/download/v1.8.2/")
                or re.match(r"https://huggingface\.co/(ggerganov/whisper\.cpp|kotoba-tech/kotoba-whisper-v2\.0-ggml|"
                            r"ggml-org/whisper-vad)/resolve/main/[\w.\-]+\.bin$", url)), url
        assert url.endswith(item["file"]), item_id
        # Checked against what its publisher says: a SHA-256 pinned here, or asked of its publisher (and a SHA-1 too)
        assert item.get("sha256") or item.get("check"), item_id
        if item.get("sha256"):
            assert re.fullmatch(r"[0-9a-f]{64}", item["sha256"]), item_id
        if item.get("sha1"):
            assert re.fullmatch(r"[0-9a-f]{40}", item["sha1"]), item_id
        assert item["licence"] and item["by"] and item["page"].startswith("https://") and item["note"], item_id
        assert item.get("approx", 0) > 0, item_id
    # The general model is the default, for every language; the Japanese one is Japanese alone, offered for it alone.
    assert cat["general"]["default"] and cat["general"]["langs"] is None
    assert cat["kotoba"]["langs"] == ("ja",) and cat["kotoba"]["only"] == "ja"
    assert [m for m in speech.MODELS if cat[m].get("default")] == ["general"]
    # Smaller ones, for weaker PCs, each smaller than the last.
    sizes = [cat[m]["approx"] for m in ("general", "small", "base", "tiny")]
    assert sizes == sorted(sizes, reverse=True) and sizes[-1] < 40_000_000
    # Their licences: MIT (whisper.cpp, OpenAI's Whisper, Silero), Apache 2.0 (Kotoba-Whisper); NVIDIA's said.
    assert cat["kotoba"]["licence"] == "Apache-2.0"
    assert all(cat[m]["licence"] == "MIT" for m in ("general", "small", "base", "tiny", "vad", "engine-cpu"))
    assert "NVIDIA" in cat["engine-nvidia"]["licence"] and "MIT" in cat["engine-nvidia"]["licence"]
    # The pinned checksums, as their publishers' pages give them.
    assert cat["base"]["sha256"] == "422f1ae452ade6f30a004d7e5c6a43195e4433bc370bf23fac9cc591f01a8898"
    assert cat["base"]["size"] == 59_707_625
    assert cat["general"]["sha1"] == "e050f7970618a659205450ad97eb95a18d69c9ee"


def test_every_language_sluka_has_is_one_whisper_knows():
    for lang in SLUKA_LANGUAGES:
        code = speech.whisper_code(lang)
        assert code in speech.WHISPER_LANGS, lang
        assert speech.knows(speech.CATALOGUE["general"], code), lang
        assert speech.knows(speech.CATALOGUE["small"], code), lang
    assert speech.whisper_code("nb") == "no" and speech.whisper_code("zh-yue") == "yue" and speech.whisper_code("pt-BR") == "pt"
    assert speech.whisper_code("x-klingon") == "" and speech.whisper_code("") == ""
    # Cantonese is Chinese to Whisper's first models; Japanese alone to Kotoba-Whisper.
    assert speech.ask_code(speech.CATALOGUE["small"], "yue") == "zh"
    assert speech.ask_code(speech.CATALOGUE["general"], "yue") == "yue"
    assert speech.knows(speech.CATALOGUE["kotoba"], "ja") and not speech.knows(speech.CATALOGUE["kotoba"], "en")
    assert not speech.knows(speech.CATALOGUE["kotoba"], "auto")
    assert len(speech.WHISPER_LANGS) == 100


class Store:
    def __init__(self, settings=None):
        self.settings = settings

    def get(self, area, keys=None):
        if area != "local" or self.settings is None:
            return {}
        return {"settings": json.dumps(self.settings)}


def test_sluka_s_languages_are_read_as_the_extension_keeps_them():
    got = speech.sluka_languages(Store({"activeLang": "ja", "activeLanguages": ["ja", "en", "nb", "custom:ka"],
                                        "customLanguages": [{"id": "custom:ka", "name": "Georgian", "code": "ka"},
                                                            {"id": "custom:x", "name": "Mine", "code": ""}]}))
    assert got["active"] == "ja" and got["active_code"] == "ja"
    assert [(s["id"], s["code"]) for s in got["studied"]] == [("ja", "ja"), ("en", "en"), ("nb", "no"), ("custom:ka", "ka")]
    # A language added by hand with no code (or one Whisper does not know): none.
    got = speech.sluka_languages(Store({"activeLang": "custom:x", "activeLanguages": [],
                                        "customLanguages": [{"id": "custom:x", "name": "Mine", "code": ""}]}))
    assert got["active_code"] == "" and got["studied"] == [{"id": "custom:x", "code": ""}]
    assert speech.sluka_languages(None) == {"active": "", "studied": []}
    assert speech.sluka_languages(Store(None))["studied"] == []


# ---------------------------------------------------------------- downloads


def test_a_model_is_downloaded_checked_and_installed(tmp_path, hf):
    cat = catalogue(hf)
    d = downloads(tmp_path, cat)
    assert not d.installed("base") and d.job("base") is None
    assert d.start("base")["ok"]
    assert finished(d, "base") is None
    assert d.installed("base")
    body = hf.routes["/gg/ggml-base-q5_1.bin"]["body"]
    assert d.target("base").read_bytes() == body
    record = json.loads((d.folder / "installed.json").read_text())
    assert record["base"]["sha256"] == sha(body) and record["base"]["size"] == len(body)
    # Nothing is left of the download but the model.
    assert sorted(p.name for p in (d.folder / "parts").iterdir()) == []
    # Sluka Desktop says who it is.
    assert all("Sluka-Desktop" in (ua or "") for _p, _r, ua in hf.seen)
    # Asked again: there already.
    assert d.start("base") == {"ok": True, "installed": True}


def test_a_model_whose_checksum_is_asked_of_hugging_face(tmp_path, hf):
    cat = catalogue(hf)
    d = downloads(tmp_path, cat)
    d.start("general")
    assert finished(d, "general") is None and d.installed("general")
    assert hf.routes["/api/models/ggerganov/whisper.cpp/tree/main"]["count"] == 1
    # Hugging Face cannot be asked, and nothing is pinned to check it against but its SHA-1: checked against that.
    hf.routes["/api/models/ggerganov/whisper.cpp/tree/main"]["status"] = 503
    d.remove("general")
    d.start("general")
    assert finished(d, "general") is None and d.installed("general")
    # Nothing at all to check it against: not downloaded unchecked.
    cat["general"].pop("sha1")
    d.remove("general")
    d.start("general")
    job = finished(d, "general")
    assert job["state"] == "failed" and "not downloaded unchecked" in job["error"] and not d.installed("general")


def test_a_download_that_breaks_off_goes_on_from_where_it_stopped(tmp_path, hf):
    body = blob(1_000_000, 7)
    cat = catalogue(hf, model=body)
    hf.routes["/gg/ggml-base-q5_1.bin"]["cuts"] = [300_000, 650_000]  # the connection breaks twice
    d = downloads(tmp_path, cat)
    d.start("base")
    assert finished(d, "base") is None and d.installed("base")
    assert d.target("base").read_bytes() == body
    ranges = hf.ranges("/gg/ggml-base-q5_1.bin")
    assert ranges == [None, "bytes=300000-", "bytes=650000-"]


def test_a_download_stopped_is_resumed_in_this_run_or_the_next(tmp_path, hf):
    body = blob(2_000_000, 8)
    cat = catalogue(hf, model=body)
    hf.routes["/gg/ggml-base-q5_1.bin"]["slow"] = 0.01
    d = downloads(tmp_path, cat)
    d.start("base")
    wait_for(lambda: (d.job("base") or {}).get("got", 0) > 200_000)
    d.stop("base")
    job = finished(d, "base")
    assert job["state"] == "stopped" and 0 < job["got"] < len(body) and not d.installed("base")
    got = d.part("base").stat().st_size
    assert got == job["got"]
    # The app closed and started again: the part is there, and goes on from where it stopped.
    d.close()
    again = downloads(tmp_path, cat)
    job = again.job("base")
    assert job["state"] == "stopped" and job["got"] == got and job["total"] == len(body)
    hf.routes["/gg/ggml-base-q5_1.bin"]["slow"] = 0
    again.start("base")
    assert finished(again, "base") is None and again.installed("base")
    assert again.target("base").read_bytes() == body
    assert hf.ranges("/gg/ggml-base-q5_1.bin")[-1] == f"bytes={got}-"


def test_a_site_that_sends_the_whole_file_again_is_taken_from_its_start(tmp_path, hf):
    body = blob(400_000, 9)
    cat = catalogue(hf, model=body)
    route = hf.routes["/gg/ggml-base-q5_1.bin"]
    route.update(cuts=[100_000], no_range=True)
    d = downloads(tmp_path, cat)
    d.start("base")
    assert finished(d, "base") is None and d.target("base").read_bytes() == body


def test_a_file_that_is_not_the_one_expected_is_deleted_never_used(tmp_path, hf):
    cat = catalogue(hf)
    good = hf.routes["/gg/ggml-base-q5_1.bin"]["body"]
    hf.routes["/gg/ggml-base-q5_1.bin"]["body"] = blob(len(good), 99)  # the same size, another file
    d = downloads(tmp_path, cat)
    d.start("base")
    job = finished(d, "base")
    assert job["state"] == "failed" and "SHA-256" in job["error"] and "deleted" in job["error"]
    assert not d.installed("base") and not d.part("base").exists() and not d.target("base").exists()
    # Another size than its publisher gives: not downloaded at all.
    hf.routes["/gg/ggml-base-q5_1.bin"]["body"] = good + b"more"
    d.start("base")
    job = finished(d, "base")
    assert job["state"] == "failed" and "not the one expected" in job["error"] and not d.part("base").exists()
    # A part of another file (the catalogue changed between two runs) is never resumed into this one.
    hf.routes["/gg/ggml-base-q5_1.bin"]["body"] = good
    d.part("base").parent.mkdir(parents=True, exist_ok=True)
    d.part("base").write_bytes(b"x" * 1000)
    (d.part("base").with_suffix(".json")).write_text(json.dumps({"url": cat["base"]["url"], "sha256": "0" * 64,
                                                                  "size": len(good)}))
    d.start("base")
    assert finished(d, "base") is None and d.target("base").read_bytes() == good


def test_what_a_site_refuses_or_the_disk_cannot_hold_is_said(tmp_path, hf):
    cat = catalogue(hf)
    hf.routes["/gg/ggml-base-q5_1.bin"]["status"] = 404
    d = downloads(tmp_path, cat)
    d.start("base")
    job = finished(d, "base")
    assert job["state"] == "failed" and "404" in job["error"]
    hf.routes["/gg/ggml-base-q5_1.bin"].pop("status")
    full = downloads(tmp_path, cat, free=lambda path: 1000)
    full.start("base")
    job = finished(full, "base")
    assert job["state"] == "failed" and "not enough free space" in job["error"]
    assert hf.routes["/gg/ggml-base-q5_1.bin"]["count"] == 1  # (not even asked for)

    def offline():
        from sluka_desktop.dictionaries import Offline
        raise Offline("Sluka is set to work offline (config.ini, [network] mode = offline).")

    off = downloads(tmp_path, cat, opener=offline)
    off.start("base")
    job = finished(off, "base")
    assert job["state"] == "failed" and "offline" in job["error"]


def test_an_engine_is_checked_and_unpacked_its_folder_left_out(tmp_path, hf):
    cat = catalogue(hf)
    d = downloads(tmp_path, cat)
    d.start("engine-cpu")
    assert finished(d, "engine-cpu") is None and d.installed("engine-cpu")
    folder = d.target("engine-cpu")
    assert sorted(p.name for p in folder.iterdir()) == ["ggml.dll", "whisper-bench.exe", "whisper-cli.exe", "whisper-server.exe",
                                                        "whisper.dll"]
    assert d.server_exe("engine-cpu") == folder / "whisper-server.exe"
    assert not d.part("engine-cpu").exists() and not folder.with_name("cpu.new").exists()
    # GitHub's checksum, where it is given, is checked.
    d.remove("engine-cpu")
    hf.routes["/rel/whisper-bin-x64.zip"]["body"] = engine_zip({"Release/whisper-server.exe": b"MZ another"})
    d.start("engine-cpu")
    job = finished(d, "engine-cpu")
    assert job["state"] == "failed" and "not the one expected" in job["error"] and not d.installed("engine-cpu")


def test_an_engine_whose_archive_is_wrong_is_not_installed(tmp_path, hf, monkeypatch):
    # GitHub cannot be asked (its limit for the hour reached): the archive's own checksums are checked as it unpacks.
    for name, files in [("none", {"Release/whisper-cli.exe": b"MZ"}), ("out", {"../../evil.exe": b"MZ", "x/whisper-server.exe": b"MZ"})]:
        cat = catalogue(hf, engine=engine_zip(files))
        hf.routes["/repos/ggml-org/whisper.cpp/releases/tags/v1.8.2"]["status"] = 403
        d = downloads(tmp_path / name, cat)
        d.start("engine-cpu")
        job = finished(d, "engine-cpu")
        assert job["state"] == "failed" and not d.installed("engine-cpu"), job
        assert not (tmp_path / name / "evil.exe").exists() and not (tmp_path / "evil.exe").exists()
        assert not d.target("engine-cpu").with_name("cpu.new").exists()
    # A damaged archive.
    archive = bytearray(engine_zip())
    archive[60:80] = b"\0" * 20
    cat = catalogue(hf, engine=bytes(archive))
    hf.routes["/repos/ggml-org/whisper.cpp/releases/tags/v1.8.2"]["status"] = 403
    d = downloads(tmp_path / "damaged", cat)
    d.start("engine-cpu")
    job = finished(d, "engine-cpu")
    assert job["state"] == "failed" and "damaged" in job["error"] and not d.installed("engine-cpu")


def test_safe_unzip_writes_nothing_outside_its_folder(tmp_path):
    import io

    for bad in ("../up.txt", "/abs.txt", "C:/win.txt", "a/../../b.txt"):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("Release/ok.txt", b"ok")
            z.writestr(bad, b"bad")
        archive = tmp_path / "a.zip"
        archive.write_bytes(buf.getvalue())
        with pytest.raises(speech.DownloadError):
            speech.safe_unzip(archive, tmp_path / "out" / "x")
    assert not (tmp_path / "up.txt").exists() and not (tmp_path / "out" / "up.txt").exists()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("big.bin", b"\0" * 5000)
    (tmp_path / "b.zip").write_bytes(buf.getvalue())
    with pytest.raises(speech.DownloadError):
        speech.safe_unzip(tmp_path / "b.zip", tmp_path / "out" / "y", most=1000)


def test_removing_takes_away_everything_and_nothing_else(tmp_path, hf):
    cat = catalogue(hf)
    d = downloads(tmp_path, cat)
    mine = tmp_path / "data" / "gametext.json"
    mine.parent.mkdir(parents=True, exist_ok=True)
    mine.write_text("{}")
    for item in ("base", "engine-cpu"):
        d.start(item)
    wait_for(lambda: d.installed("base") and d.installed("engine-cpu"))
    assert d.remove("base") == {"ok": True}
    assert not d.target("base").exists() and "base" not in json.loads((d.folder / "installed.json").read_text())
    # A partial download taken away (Discard).
    hf.routes["/gg/ggml-large-v3-turbo-q5_0.bin"]["cuts"] = [100_000] * 10
    d.start("general")
    job = finished(d, "general")
    assert job["state"] == "failed" and d.part("general").exists()
    assert d.remove("general") == {"ok": True} and not d.part("general").exists() and d.job("general") is None
    # One taken away while it downloads.
    hf.routes["/gg/ggml-large-v3-turbo-q5_0.bin"].update(cuts=[], slow=0.01)
    d.start("general")
    wait_for(lambda: (d.job("general") or {}).get("got", 0) > 50_000)
    assert d.remove("general") == {"ok": True, "removing": True}
    wait_for(lambda: d.busy() == "" and d.job("general") is None)
    assert not d.part("general").exists() and not d.installed("general")
    # Everything: the whole speech folder, and nothing of the rest of the data folder.
    d.start("general")
    wait_for(lambda: (d.job("general") or {}).get("got", 0) > 50_000)
    assert d.remove_all() == {"ok": True}
    assert not d.folder.exists() and mine.exists()
    assert not d.leftovers_file.exists()


def test_what_windows_held_on_to_is_taken_away_at_the_next_start(tmp_path, hf, monkeypatch):
    cat = catalogue(hf)
    d = downloads(tmp_path, cat)
    d.start("base")
    wait_for(lambda: d.installed("base"))
    real = speech._remove
    monkeypatch.setattr(speech, "_remove", lambda path: False if Path(path).name.endswith(".bin") else real(path))
    answer = d.remove("base")
    assert answer["ok"] is False and "starts again" in answer["error"]
    assert json.loads(d.leftovers_file.read_text())["paths"] == [str(d.target("base"))]
    monkeypatch.setattr(speech, "_remove", real)
    downloads(tmp_path, cat)  # the app starts again
    assert not d.target("base").exists() and not d.leftovers_file.exists()


# ---------------------------------------------------------------- the sound, cut where it goes quiet


def segments(pcm: bytes, rate: int = RATE, piece: float = 0.05) -> list[tuple[float, float]]:
    seg = speech.Segmenter(rate)
    step = int(piece * rate) * 2
    for i in range(0, len(pcm), step):
        seg.feed(10.0 + i / 2 / rate, pcm[i:i + step])
    seg.quiet()
    return [(round(at - 10.0, 2), round(len(p) / 2 / rate, 2)) for at, p in seg.ready]


def test_lines_are_cut_where_the_game_goes_quiet():
    pcm = hush(1.0) + tone(1.2) + hush(0.8) + tone(0.9) + hush(1.0)
    got = segments(pcm)
    assert len(got) == 2
    (a0, a1), (b0, b1) = got
    assert 0.6 <= a0 <= 1.0 and 1.2 <= a1 <= 1.8  # (from a little before the voice to a little after)
    assert 2.7 <= b0 <= 3.0 and 0.9 <= b1 <= 1.5
    # Said over the game's music: the same.
    music = tone(6.0, loud=1500, hz=330)
    voices = hush(1.0) + tone(1.2, loud=9000) + hush(0.8) + tone(0.9, loud=9000) + hush(2.1)
    assert len(segments(mix(music, voices))) == 2
    # A click is not a line; nor is music alone.
    assert segments(hush(1.0) + tone(0.1) + hush(1.0)) == []
    assert segments(tone(6.0, loud=1500, hz=330)) == []
    # A line ended by the game going silent (no more sound comes at all).
    seg = speech.Segmenter(RATE)
    seg.feed(0.0, hush(0.5) + tone(1.0))
    assert seg.ready == []
    seg.quiet()
    assert len(seg.ready) == 1
    # Speech from the very first sound heard (listening begun as a line is said): heard, from its start.
    got = segments(say(1.5) + hush(1.0))
    assert len(got) == 1 and got[0][0] <= 0.1 and 1.5 <= got[0][1] <= 1.8


def test_speech_with_no_pause_is_cut_at_its_quietest():
    words = b"".join(tone(0.5, loud=9000) + tone(0.1, loud=2500) for _ in range(30))  # 18 s, never quiet for long
    got = segments(words)
    assert len(got) >= 2
    assert all(length <= speech.MOST_SECONDS + 0.05 for _at, length in got)
    assert abs(sum(length for _at, length in got) - 18.0) < 1.0


def test_sound_is_made_16_khz():
    pcm = tone(1.0, loud=10000, hz=440)
    out = speech.to_16k(pcm, RATE)
    samples = struct.unpack(f"<{len(out) // 2}h", out)
    assert len(samples) == 16000
    crossings = sum(1 for a, b in zip(samples, samples[1:]) if a < 0 <= b)
    assert 438 <= crossings <= 442  # the same pitch
    assert max(samples) > 8500
    assert speech.to_16k(pcm[:160], 16000) == pcm[:160] and speech.to_16k(b"", RATE) == b""


# ---------------------------------------------------------------- what came back


def test_what_whisper_writes_over_music_and_silence_is_left_out():
    clean = speech.clean_heard
    assert clean({"text": " ご視聴ありがとうございました"}, "ja") == ""
    assert clean({"text": " Thank you for watching!"}, "en") == ""
    assert clean({"text": " Sous-titres réalisés par la communauté d'Amara.org"}, "fr") == ""
    assert clean({"text": "字幕由Amara.org社区提供"}, "zh") == ""
    assert clean({"text": " Продолжение следует..."}, "ru") == ""
    assert clean({"text": " [Music]"}, "en") == "" and clean({"text": "(拍手)"}, "ja") == "" and clean({"text": "♪～"}, "ja") == ""
    assert clean({"text": " [BLANK_AUDIO]"}, "en") == ""
    # What is said stays -- the thanks of a character too, within a line.
    assert clean({"text": " Thank you for watching over her, Cloud."}, "en") == "Thank you for watching over her, Cloud."
    assert clean({"text": " (ため息) もう帰ろうか。"}, "ja") == "もう帰ろうか。"
    # Whisper's own doubt: a part it thinks was not speech.
    answer = {"text": "x", "segments": [{"text": "待って！", "no_speech_prob": 0.05, "avg_logprob": -0.3},
                                        {"text": "ありがとう", "no_speech_prob": 0.92, "avg_logprob": -1.3},
                                        {"text": "行くぞ", "no_speech_prob": 0.1, "avg_logprob": -1.9}]}
    assert clean(answer, "ja") == "待って！"
    # Parts of an unspaced language joined without a space; of a spaced one, with theirs.
    assert clean({"segments": [{"text": "今日は"}, {"text": " いい天気ですね"}]}, "ja") == "今日はいい天気ですね"
    assert clean({"segments": [{"text": " Hello,"}, {"text": " world."}]}, "en") == "Hello, world."
    # Stuck saying the same again and again.
    assert clean({"text": "ありがとう" * 12}, "ja") == ""
    assert clean({"text": " ..."}, "en") == "" and clean({}, "en") == "" and clean(None, "en") == ""


# ---------------------------------------------------------------- whisper.cpp's server, stood in for


def fake_launch(env=None):
    import os

    def launch(command, cwd, procs=None):
        assert command[0].endswith(("whisper-server.exe", "whisper-server"))
        return subprocess.Popen([sys.executable, "-I", str(FAKE_SERVER)] + command[1:], cwd=cwd, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env={**os.environ, **(env or {})})
    return launch


def model_file(path: Path, **spec) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(spec))
    return path


def log_of(model: Path) -> list[dict]:
    path = Path(str(model) + ".log.jsonl")
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_the_server_is_started_asked_and_stopped(tmp_path):
    model = model_file(tmp_path / "m" / "ggml.bin", answers=["こんにちは"])
    vad = model_file(tmp_path / "m" / "vad.bin")
    (tmp_path / "e").mkdir()
    server = speech.Server(tmp_path / "e" / "whisper-server.exe", model, "ja", gpu=False, vad=vad, threads=3, launcher=fake_launch())
    server.start()
    try:
        assert server.alive and server.vad_on
        start = log_of(model)[0]["start"]
        assert start[:2] == ["--host", "127.0.0.1"] and start[start.index("-m") + 1] == str(model)
        assert start[start.index("-l") + 1] == "ja" and "-ng" in start and start[start.index("-vm") + 1] == str(vad)
        answer = server.ask(gamesound.wav(speech.to_16k(tone(1.0), RATE), 16000), "ja")
        assert answer["text"] == "こんにちは"
        asked = log_of(model)[1]
        assert asked["rate"] == 16000 and asked["channels"] == 1 and asked["width"] == 2 and abs(asked["seconds"] - 1.0) < 0.01
        assert asked["fields"]["language"] == "ja" and asked["fields"]["response_format"] == "verbose_json"
        assert asked["fields"]["temperature"] == "0.0"
    finally:
        server.stop()
    assert not server.alive
    with pytest.raises(speech.ServerError):
        server.ask(b"", "ja")


def test_a_server_without_a_speech_detector_or_with_a_bad_model(tmp_path):
    model = model_file(tmp_path / "ggml.bin", answers=["hi"])
    server = speech.Server(tmp_path / "whisper-server.exe", model, "en", gpu=True, vad=tmp_path / "vad.bin",
                           launcher=fake_launch({"FAKE_WHISPER_NO_VAD": "1"}))
    server.start()  # started again without it
    try:
        assert server.alive and not server.vad_on and "-ng" not in log_of(model)[-1]["start"]
    finally:
        server.stop()
    bad = tmp_path / "bad.bin"
    bad.write_text("not a model")
    server = speech.Server(tmp_path / "whisper-server.exe", bad, "en", gpu=False, launcher=fake_launch())
    with pytest.raises(speech.ServerError, match="model could not be read"):
        server.start()
    # What Windows says of a program that ends as it starts, in a person's words.
    assert "NVIDIA" in speech.Server(tmp_path / "x.exe", bad, "en", gpu=True)._why(0xC0000135)
    assert "processor" in speech.Server(tmp_path / "x.exe", bad, "en", gpu=False)._why(-1073741795)


# ---------------------------------------------------------------- the Audio tab, end to end


class Player:
    """Windows' process loopback, stood in for: the game's sound, played into the ring by the test."""

    made: list = []

    def __init__(self, pid, ring):
        self.pid, self.ring, self.error, self.running = pid, ring, "", False
        self.until = 0.0
        Player.made.append(self)

    def start(self):
        self.running = True

    def stop(self):
        self.running = False

    def play(self, pcm: bytes, live: bool = False) -> float:
        """``pcm`` played from now on -- or, where what was played before is still playing, after it (a game's sound
        goes on in time, as Windows hands it over).  ``live``: handed over as it plays, 20 ms at a time, as Windows
        does (else all at once)."""
        at = max(gamesound.now(), self.until)
        self.until = at + len(pcm) / 2 / RATE
        step = int(0.02 * RATE) * 2
        for i in range(0, len(pcm), step):
            if live:
                time.sleep(max(0.0, at + i / 2 / RATE - gamesound.now()))
            self.ring.write(at + i / 2 / RATE, pcm[i:i + step])
        return at


class Procs(FakeProcs):
    def __init__(self):
        super().__init__()
        self.running = {4242: ("C:\\Games\\FF7\\ff7rebirth.exe", 64, "FINAL FANTASY VII REBIRTH")}


@pytest.fixture
def audio(tmp_path, hf, monkeypatch):
    """The game text, on "Windows", with the Audio tab's downloads on the site here and whisper.cpp's server stood in
    for: ``build(languages=..., nvidia=...)``."""
    Player.made = []
    cat = copy.deepcopy(speech.CATALOGUE)
    files = catalogue(hf)
    for key, item in files.items():
        cat[key].update(item)
    # The NVIDIA engine, the speech detector, the small and Japanese models: on the site here too.
    nv = engine_zip()
    api = hf.routes["/repos/ggml-org/whisper.cpp/releases/tags/v1.8.2"]
    release = json.loads(api["body"])
    release["assets"].append({"name": "whisper-cublas-12.4.0-bin-x64.zip", "size": len(nv), "digest": "sha256:" + sha(nv)})
    api["body"] = json.dumps(release).encode()
    cat["engine-nvidia"].update(url=hf.add("/rel/whisper-cublas-12.4.0-bin-x64.zip", nv), approx=len(nv),
                                check=("github", files["engine-cpu"]["check"][1], "whisper-cublas-12.4.0-bin-x64.zip"))
    listings = {}
    for key, repo in (("vad", "ggml-org/whisper-vad"), ("kotoba", "kotoba-tech/kotoba-whisper-v2.0-ggml"), ("small", None)):
        body = json.dumps({"answers": ["(model)"]}).encode() if key != "vad" else b"silero"
        url = hf.add(f"/m/{cat[key]['file']}", body)
        cat[key].update(url=url, approx=len(body))
        if repo:
            listings.setdefault(repo, []).append({"type": "file", "path": cat[key]["file"], "size": len(body),
                                                  "lfs": {"oid": sha(body), "size": len(body)}})
        else:
            cat[key].update(sha256=sha(body))
    for repo, listing in listings.items():
        hf.add_json(f"/api/models/{repo}/tree/main", listing)
    monkeypatch.setattr(speech, "CATALOGUE", cat)
    made = []

    def build(languages=("ja",), nvidia=False, answers=("今日はいい天気ですね",), env=None, store=True, think=0.0, bench=None,
              settings=None):
        config = SimpleNamespace(data_dir=tmp_path / "data", log_dir=tmp_path / "data" / "logs", network_mode="direct",
                                 socks="127.0.0.1:9050", engine_dir=tmp_path / "engine", root=tmp_path)
        host = SimpleNamespace(bar=FakeBar())
        if store:
            host.store = Store({"activeLang": languages[0] if languages else "", "activeLanguages": list(languages)})
        procs = Procs()
        cards = ankicards.Cards(None, sound=gamesound.GameSound(factory=Player))

        def factory(*args, **kw):
            return speech.Server(*args, launcher=fake_launch(env), **kw)

        gt = gametext.GameText(config, host, procs=procs, clipboard_factory=FakeClipboard, popup=lambda t, x: None,
                               cards=cards, audio={"here": True, "server_factory": factory, "bench_runner": bench,
                                                   "cards": (["NVIDIA GeForce GTX 1660"] if nvidia else ["Intel(R) UHD Graphics"], nvidia)})
        cards.g = gt
        gt.audio.downloads._sleep = lambda s: None
        gt.start()
        if settings:
            gt.update(settings)
        made.append(gt)
        gt.answers = list(answers)
        gt.think = think
        return gt

    yield SimpleNamespace(build=build, site=hf, cat=cat)
    for gt in made:
        gt.close()


def install(gt, *items, answers=None):
    for item in items:
        assert ask(gt, "audio-download", {"id": item})["ok"], item
    wait_for(lambda: all(gt.audio.downloads.installed(i) for i in items), timeout=20)
    # The stand-in's "models" say what it is to answer.
    for item in items:
        if speech.CATALOGUE[item]["kind"] == "model":
            target = gt.audio.downloads.target(item)
            target.write_text(json.dumps({"answers": answers if answers is not None else gt.answers, "think": gt.think}))


def audio_state(gt):
    return ask(gt, "state")["audio"]


def test_the_tab_offers_the_japanese_model_only_to_a_learner_of_japanese(audio):
    gt = audio.build(languages=("en", "fr"))
    a = audio_state(gt)
    offered = {i["id"]: i["offered"] for i in a["items"]}
    assert offered == {"engine-cpu": True, "engine-nvidia": True, "vad": True, "general": True, "kotoba": False,
                       "small": True, "base": True, "tiny": True}
    assert ask(gt, "audio-download", {"id": "kotoba"})["ok"] is False
    assert a["japanese"] is False and a["ready"] is False and a["here"] is True
    assert [i["id"] for i in a["items"] if i["default"]] == ["general"]
    jp = audio.build(languages=("ja", "en"))
    a = audio_state(jp)
    assert {i["id"]: i["offered"] for i in a["items"]}["kotoba"] is True and a["japanese"] is True
    assert a["lang"]["code"] == "ja" and a["lang"]["name"] == "Japanese"
    # No NVIDIA card: the processor engine is the one for this PC; one: the NVIDIA one.
    assert a["nvidia"] is False and a["cards"] == ["Intel(R) UHD Graphics"]


def test_downloads_from_the_tab_and_the_model_chosen(audio):
    gt = audio.build(languages=("ja",))
    assert ask(gt, "audio-download", {"id": "engine-cpu"})["ok"]
    # The speech detector comes with an engine.
    wait_for(lambda: gt.audio.downloads.installed("engine-cpu") and gt.audio.downloads.installed("vad"), timeout=20)
    assert ask(gt, "audio-download", {"id": "small"})["ok"]
    # (chosen just after it is in place: waited for too)
    wait_for(lambda: gt.audio.downloads.installed("small") and gt.settings["audio_model"] == "small", timeout=20)
    a = audio_state(gt)
    # The general model, chosen as it comes, is not downloaded: the one downloaded is chosen.
    assert gt.settings["audio_model"] == "small" and a["model"]["id"] == "small" and a["engine"]["id"] == "engine-cpu"
    assert a["ready"] is True and a["used"] > 0 and a["folder"].endswith("speech")
    item = {i["id"]: i for i in a["items"]}["small"]
    assert item["installed"] and item["chosen"] and item["job"] is None
    # Another downloaded later does not take its place by itself.
    install(gt, "base")
    assert gt.settings["audio_model"] == "small"
    assert ask(gt, "settings", {"settings": {"audio_model": "base"}})["settings"]["audio_model"] == "base"
    assert ask(gt, "settings", {"settings": {"audio_model": "nonsense", "audio_engine": "gpu", "audio_lang": "xx"}})["settings"] \
        ["audio_model"] == "base"
    assert gt.settings["audio_engine"] == "auto" and gt.settings["audio_lang"] == "sluka"
    # Remove everything: all of it gone, the tab back to its start.
    assert ask(gt, "audio-remove-all") == {"ok": True}
    a = audio_state(gt)
    assert not Path(a["folder"]).exists() and a["ready"] is False and not any(i["installed"] for i in a["items"])


def listening(gt, pid=4242):
    assert ask(gt, "mode", {"mode": "audio"})["ok"]
    assert ask(gt, "audio-listen", {"pid": pid}) == {"ok": True}
    wait_for(lambda: audio_state(gt)["status"]["state"] == "listening", timeout=15)
    wait_for(lambda: Player.made and Player.made[-1].running)
    return Player.made[-1]


def test_a_game_s_lines_heard_written_and_shown_with_their_sound_for_anki(audio):
    gt = audio.build(languages=("ja",), answers=["今日はいい天気ですね", "ご視聴ありがとうございました", "散歩に行こうか"],
                     settings={"audio_pause": "0.45", "audio_join": False})
    install(gt, "engine-cpu", "general")
    assert gt.host.bar.on is False
    game = listening(gt)
    assert gt.host.bar.on is True  # (the floating subtitles turned on with the tab, as for the clipboard and the screen)
    # The game's sound is kept, for audio subtitles, while they listen.
    assert gt.cards.sound.status()["holders"].get("audio") == 4242
    first = game.play(hush(0.5) + tone(1.2) + hush(0.9) + tone(0.8) + hush(0.9) + tone(1.0) + hush(0.9), live=True)
    wait_for(lambda: len(gt.host.bar.lines) >= 2, timeout=15)
    time.sleep(0.5)
    # The second, what Whisper writes over music, is not shown.
    assert gt.host.bar.lines == ["今日はいい天気ですね", "散歩に行こうか"]
    # Heard, not read: the floating subtitles told, so that they are not counted as words read.
    assert gt.host.bar.heard[-2:] == [True, True]
    a = audio_state(gt)
    assert a["heard"] == 3 and a["last"]["text"] == "散歩に行こうか" and a["listening"] is True
    assert a["model"]["id"] == "general" and a["engine"]["id"] == "engine-cpu" and a["vad"] is True
    # What the server was sent: 16 kHz, one channel, each line apart, Japanese asked for.
    model = gt.audio.downloads.target("general")
    asked = [e for e in log_of(model) if "fields" in e]
    assert len(asked) == 3 and all(e["rate"] == 16000 and e["channels"] == 1 for e in asked)
    assert all(e["fields"]["language"] == "ja" for e in asked)
    assert 1.2 <= asked[0]["seconds"] <= 1.9 and 0.8 <= asked[1]["seconds"] <= 1.5
    start = log_of(model)[0]["start"]
    assert "-ng" in start and "--vad" in start and start[start.index("-l") + 1] == "ja"
    # Each line on its Anki card: the game it came from, and the time it was said (so its clip is its own sound).
    lines = list(gt.cards._lines["bar"])
    assert [ln["text"] for ln in lines] == ["今日はいい天気ですね", "散歩に行こうか"]
    assert lines[0]["game"]["pid"] == 4242 and lines[0]["game"]["exe"] == "ff7rebirth.exe"
    assert first + 0.1 <= lines[0]["at"] <= first + 0.6
    assert gt.last_line["from"] == "audio"
    # Stopped: the server ends, and the game's sound is let go of.
    server = gt.audio.server
    assert ask(gt, "audio-stop") == {"ok": True}
    assert server.proc is None and gt.cards.sound.status()["holders"].get("audio") is None
    assert audio_state(gt)["status"]["state"] == "stopped" and not Player.made[-1].running


def test_another_tab_or_the_game_closing_stops_listening(audio):
    gt = audio.build()
    install(gt, "engine-cpu", "general")
    listening(gt)
    server = gt.audio.server
    assert ask(gt, "mode", {"mode": "clipboard"})["ok"]
    wait_for(lambda: not gt.audio.listening)
    assert not server.alive and gt.cards.sound.status()["holders"].get("audio") is None
    listening(gt)
    gt.procs.running.pop(4242)  # the game closes
    wait_for(lambda: audio_state(gt)["status"]["state"] == "ended")
    assert not gt.audio.listening and gt.audio.server is None
    assert ask(gt, "audio-listen", {"pid": 4242})["ok"] is False  # (not running)


def test_the_game_chosen_by_clicking_its_window(audio):
    gt = audio.build()
    install(gt, "engine-cpu", "general")
    assert ask(gt, "mode", {"mode": "audio"})["ok"]
    assert ask(gt, "audio-pick", {"seconds": 10})["picking"] is True
    assert audio_state(gt)["picking"] > 0
    gt.procs.foreground = 1002  # Sluka's own window: not it
    time.sleep(0.3)
    assert not gt.audio.listening
    gt.procs.foreground = 4242
    wait_for(lambda: gt.audio.listening)
    assert audio_state(gt)["target"]["title"] == "FINAL FANTASY VII REBIRTH"


def test_nothing_to_listen_with_is_said(audio):
    gt = audio.build()
    assert ask(gt, "mode", {"mode": "audio"})["ok"]
    assert "speech engine" in ask(gt, "audio-listen", {"pid": 4242})["error"]
    install(gt, "engine-cpu")
    assert "model" in ask(gt, "audio-listen", {"pid": 4242})["error"]


def test_the_nvidia_engine_that_cannot_start_gives_way_to_the_processor_one(audio):
    gt = audio.build(nvidia=True)
    install(gt, "engine-nvidia", "engine-cpu", "general")
    model = gt.audio.downloads.target("general")
    model.write_text(json.dumps({"answers": ["hello"], "gpu_exit": 3}))
    assert audio_state(gt)["engine"]["id"] == "engine-nvidia"
    listening(gt)
    starts = [e["start"] for e in log_of(model) if "start" in e]
    assert "-ng" not in starts[0] and "-ng" in starts[-1]
    assert gt.audio.server_for[0] == "engine-cpu"
    assert any("NVIDIA engine could not start" in line[2] for line in gt.log)


def test_an_engine_with_no_speech_detector_still_listens(audio):
    gt = audio.build(env={"FAKE_WHISPER_NO_VAD": "1"})
    install(gt, "engine-cpu", "general")
    listening(gt)
    assert audio_state(gt)["vad"] is False
    assert any("no speech detector" in line[2] for line in gt.log)


def test_a_model_that_cannot_start_is_said(audio):
    gt = audio.build()
    install(gt, "engine-cpu", "general")
    gt.audio.downloads.target("general").write_text("damaged")
    assert ask(gt, "mode", {"mode": "audio"})["ok"]
    assert ask(gt, "audio-listen", {"pid": 4242})["ok"]
    wait_for(lambda: audio_state(gt)["status"]["state"] == "failed", timeout=15)
    a = audio_state(gt)
    assert "model could not be read" in a["status"]["text"] and not a["listening"]
    assert gt.cards.sound.status()["holders"].get("audio") is None


def test_settings_changed_while_listening_take_effect_at_the_next_line(audio):
    gt = audio.build(languages=("ja", "en"))
    install(gt, "engine-cpu", "general", "small")
    assert gt.settings["audio_model"] == "general"
    game = listening(gt)
    first = gt.audio.server
    ask(gt, "settings", {"settings": {"audio_model": "small", "audio_lang": "en"}})
    assert not first.alive
    game.play(say(1.0) + hush(0.9))
    wait_for(lambda: gt.audio.server_for and gt.audio.server_for[1] == "small" and gt.host.bar.lines, timeout=15)
    asked = [e for e in log_of(gt.audio.downloads.target("small")) if "fields" in e]
    assert asked and asked[0]["fields"]["language"] == "en"


def test_the_japanese_model_listens_only_for_japanese(audio):
    gt = audio.build(languages=("ja", "en"))
    install(gt, "engine-cpu", "kotoba", "small")
    ask(gt, "settings", {"settings": {"audio_model": "kotoba"}})
    a = audio_state(gt)
    assert a["model"] == {"id": "kotoba", "why": ""}
    ask(gt, "settings", {"settings": {"audio_lang": "en"}})
    a = audio_state(gt)
    assert a["model"]["id"] == "small" and "only Japanese" in a["model"]["why"]


def test_removing_what_is_listened_with_stops_listening_first(audio):
    gt = audio.build()
    install(gt, "engine-cpu", "general")
    listening(gt)
    server = gt.audio.server
    assert ask(gt, "audio-remove", {"id": "general"}) == {"ok": True}
    assert not server.alive and not gt.audio.listening
    assert not gt.audio.downloads.target("general").exists()
    assert "removed" in audio_state(gt)["status"]["text"]


def test_lines_heard_too_late_are_skipped_and_said(audio, monkeypatch):
    # (each line as if it came much later than it was said: the model too slow for this PC)
    timing = speech.SpeechText.timing
    monkeypatch.setattr(speech.SpeechText, "timing", lambda self: dict(timing(self), behind=-60.0))
    gt = audio.build(answers=["一", "二", "三"], settings={"audio_pause": "0.45"})
    install(gt, "engine-cpu", "general")
    game = listening(gt)
    game.play(hush(0.3) + say(0.8) + hush(0.6) + say(0.8) + hush(0.6) + say(0.8) + hush(0.8), live=True)
    wait_for(lambda: audio_state(gt)["dropped"] == 3, timeout=15)
    assert gt.host.bar.lines == [] and not [e for e in log_of(gt.audio.downloads.target("general")) if "fields" in e]
    assert sum("too slow for this PC" in line[2] for line in gt.log) == 1  # (said once)


def test_audio_subtitles_need_windows(tmp_path):
    config = SimpleNamespace(data_dir=tmp_path / "data", log_dir=tmp_path / "data" / "logs", network_mode="direct",
                             socks="127.0.0.1:9050", engine_dir=tmp_path / "engine", root=tmp_path)
    gt = gametext.GameText(config, SimpleNamespace(bar=FakeBar()), procs=FakeProcs(), clipboard_factory=FakeClipboard,
                           popup=lambda t, x: None, audio={"here": False})
    gt.start()
    try:
        a = ask(gt, "state")["audio"]
        assert a["here"] is False
        assert "Windows" in ask(gt, "audio-download", {"id": "base"})["error"]
        assert "Windows" in ask(gt, "audio-listen", {"pid": 4242})["error"]
        assert ask(gt, "audio-nonsense")["status"] == 404
    finally:
        gt.close()


# ---------------------------------------------------------------- line timing, for quick PCs and slow ones (0.17.1)


def test_a_longer_pause_keeps_a_sentence_with_breaths_in_it_together():
    breaths = hush(0.5) + say(1.0) + hush(0.6) + say(1.0) + hush(0.6) + say(0.8) + hush(1.6)
    assert len(segments_with(breaths, 0.45)) == 3
    assert len(segments_with(breaths, 0.9)) == 1
    # The longest a line is: cut at its quietest within it.
    long = say(14.0) + hush(1.5)
    assert all(length <= 6.05 for _a, length in segments_with(long, 0.9, most=6.0))
    assert len(segments_with(long, 0.9, most=15.0)) == 1


def segments_with(pcm, pause, most=10.0):
    seg = speech.Segmenter(RATE, pause, most)
    step = int(0.05 * RATE) * 2
    for i in range(0, len(pcm), step):
        seg.feed(i / 2 / RATE, pcm[i:i + step])
    seg.quiet()
    return [(round(at, 2), round(len(p) / 2 / RATE, 2)) for at, p in seg.ready]


def test_the_window_a_line_is_heard_in():
    # 5 seconds: 250 of Whisper's steps (50 a second), in 32s: 256.
    assert speech.window_for(1.5, 5) == 256 and speech.window_for(3.0, 5) == 256
    assert speech.window_for(10.0, 5) == 576      # (a longer line: its 10 seconds and one more)
    assert speech.window_for(3.0, 15) == 768 and speech.window_for(20.0, 15) == 1056
    assert speech.window_for(3.0, 30) == 0        # (Whisper's own 30 seconds)
    assert speech.window_for(29.0, 5) == 0


GTX_1660_BENCH = """ggml_cuda_init: found 1 CUDA devices:
  Device 0: NVIDIA GeForce GTX 1660, compute capability 7.5, VMM: yes

system_info: n_threads = 4 / 4 | WHISPER : COREML = 0 | OPENVINO = 0 | CUDA : ARCHS = 520 | PEER_MAX_BATCH_SIZE = 128 | CPU : SSE3 = 1 |
whisper_backend_init_gpu: using CUDA0 backend
whisper_print_timings:     load time =  1426.48 ms
whisper_print_timings:   encode time =  4199.92 ms /     1 runs (  4199.92 ms per run)
whisper_print_timings:   decode time =   499.46 ms /   256 runs (     1.95 ms per run)
whisper_print_timings:   batchd time =   125.27 ms /   320 runs (     0.39 ms per run)
whisper_print_timings:    total time =  6801.67 ms
"""


def test_what_the_engine_says_of_the_card_it_uses():
    said = speech.engine_said(GTX_1660_BENCH.splitlines())
    assert said == {"card": "NVIDIA GeForce GTX 1660", "cc": "7.5", "gpu": True, "archs": "520"}
    # Built for cards before this one: said; for this one or newer, not.
    assert speech.older_build(said)
    assert not speech.older_build(dict(said, archs="520,610,750,860"))
    assert not speech.older_build(dict(said, cc="5.2"))
    assert not speech.older_build({"card": "", "cc": "", "gpu": False, "archs": ""})
    assert speech.engine_said(["whisper_backend_init_gpu: no GPU found"])["gpu"] is False
    assert speech.bench_said(GTX_1660_BENCH) == {"encode_ms": 4199.92, "word_ms": 499.46 / 256}


def test_test_my_pc_measures_and_advises(audio):
    ran = []

    def bench(command, cwd, timeout):
        ran.append(command)
        return 0, outputs.pop(0)

    outputs = [GTX_1660_BENCH,
               GTX_1660_BENCH.replace("4199.92", "700.00").replace("ARCHS = 520", "ARCHS = 520,610,750,860"),
               GTX_1660_BENCH.replace("4199.92", "30000.00"), "error: failed to load model\n"]
    gt = audio.build(nvidia=True, bench=bench)
    assert "speech engine" in ask(gt, "audio-test")["error"]
    install(gt, "engine-nvidia", "general")

    def tested():
        assert ask(gt, "audio-test")["ok"]
        wait_for(lambda: audio_state(gt)["bench"].get("state") in ("done", "failed"))
        return audio_state(gt)["bench"]

    # A GTX 1660 with whisper.cpp's own NVIDIA build: the 5-second window keeps up; the build said to be older.
    b = tested()
    assert ran[0][0].endswith("whisper-bench.exe") and "-ng" not in ran[0]
    assert ran[0][ran[0].index("-m") + 1].endswith("ggml-large-v3-turbo-q5_0.bin")
    assert (b["advice"], b["full_ms"], b["mid_ms"], b["line_ms"]) == ("5", 4239, 2189, 756)
    assert "built this NVIDIA engine for older cards (architecture 520)" in b["text"] and b["card"] == "NVIDIA GeForce GTX 1660"
    # A quick card, with a build for it: Whisper's own 30 seconds, and nothing said of the build.
    b = tested()
    assert b["advice"] == "30" and "older" not in b["text"]
    # Too slow even so: a smaller model.
    assert tested()["advice"] == "smaller"
    b = tested()
    assert b["state"] == "failed" and "did not finish" in b["error"]
    # Not while listening (the card is the game's and the engine's then).
    listening(gt)
    assert "Stop listening first" in ask(gt, "audio-test")["error"]


def test_each_line_is_heard_in_the_window_chosen(audio):
    gt = audio.build(answers=["一。"], settings={"audio_window": "5"})
    install(gt, "engine-cpu", "general")
    game = listening(gt)
    game.play(say(1.5) + hush(1.2))
    wait_for(lambda: gt.host.bar.lines, timeout=15)
    asked = [e for e in log_of(gt.audio.downloads.target("general")) if "fields" in e]
    assert asked[0]["fields"]["audio_ctx"] == "256"
    ask(gt, "settings", {"settings": {"audio_window": "30"}})
    game.play(say(1.5) + hush(1.2))
    wait_for(lambda: len([e for e in log_of(gt.audio.downloads.target("general")) if "fields" in e]) == 2, timeout=15)
    asked = [e for e in log_of(gt.audio.downloads.target("general")) if "fields" in e]
    assert "audio_ctx" not in asked[1]["fields"]


def test_the_pieces_of_a_sentence_are_joined_on_the_bar(audio):
    gt = audio.build(answers=["今日は、", "いい天気ですね。", "次の話"], settings={"audio_pause": "0.45"})
    install(gt, "engine-cpu", "general")
    game = listening(gt)
    first = game.play(hush(0.3) + say(1.0) + hush(0.7) + say(1.0) + hush(0.7) + say(1.0) + hush(1.2), live=True)
    wait_for(lambda: len(gt.host.bar.lines) == 3, timeout=15)
    # The second goes on from the first (which ended in 、); the third follows a sentence's end: a line of its own.
    assert gt.host.bar.lines == ["今日は、", "今日は、いい天気ですね。", "次の話"]
    lines = list(gt.cards._lines["bar"])
    assert lines[1]["text"] == "今日は、いい天気ですね。" and abs(lines[1]["at"] - lines[0]["at"]) < 0.01
    assert first <= lines[0]["at"] <= first + 0.6
    # Joining off: each piece apart.
    ask(gt, "settings", {"settings": {"audio_join": False}})
    gt.audio.downloads.target("general").write_text(json.dumps({"answers": ["それで、", "終わり"]}))
    ask(gt, "audio-stop")
    game = listening(gt)
    game.play(hush(0.3) + say(1.0) + hush(0.7) + say(1.0) + hush(1.2), live=True)
    wait_for(lambda: len(gt.host.bar.lines) == 5, timeout=15)
    assert gt.host.bar.lines[3:] == ["それで、", "終わり"]


def test_pieces_waiting_for_a_slow_engine_are_heard_together(audio):
    gt = audio.build(answers=["一つ目。", "二つ目と三つ目。"], think=4.5, settings={"audio_pause": "0.45", "audio_join": False})
    install(gt, "engine-cpu", "general")
    game = listening(gt)
    game.play(hush(0.3) + say(1.0) + hush(0.7) + say(1.0) + hush(0.7) + say(1.0) + hush(1.2), live=True)
    wait_for(lambda: len(gt.host.bar.lines) == 2, timeout=20)
    asked = [e for e in log_of(gt.audio.downloads.target("general")) if "fields" in e]
    assert len(asked) == 2 and asked[1]["seconds"] > asked[0]["seconds"] * 1.6
    assert audio_state(gt)["dropped"] == 0


def test_the_card_the_engine_uses_is_said(audio):
    gt = audio.build(nvidia=True)
    install(gt, "engine-nvidia", "general")
    model = gt.audio.downloads.target("general")
    model.write_text(json.dumps({"answers": ["x"], "card": "NVIDIA GeForce GTX 1660", "cc": "7.5"}))
    listening(gt)
    info = audio_state(gt)["engine_info"]
    assert info["card"] == "NVIDIA GeForce GTX 1660" and info["gpu"] is True and info["engine"] == "engine-nvidia"
    # An NVIDIA engine that found no card it can use: said.
    ask(gt, "audio-stop")
    model.write_text(json.dumps({"answers": ["x"]}))
    listening(gt)
    assert audio_state(gt)["engine_info"]["gpu"] is False
    assert any("found no NVIDIA card it can use" in line[2] for line in gt.log)


def test_line_timing_settings_and_their_choices(audio):
    gt = audio.build()
    t = audio_state(gt)["timing"]
    # Whisper's own 30-second window by default: the most accurate.
    assert t == {"pause": 0.9, "longest": 10.0, "window": 30.0, "join": True, "behind": 20.0}
    got = ask(gt, "settings", {"settings": {"audio_pause": "1.5", "audio_longest": "15", "audio_window": "15",
                                            "audio_join": False, "audio_behind": "60"}})["settings"]
    assert (got["audio_pause"], got["audio_longest"], got["audio_window"], got["audio_join"], got["audio_behind"]) == \
        ("1.5", "15", "15", False, "60")
    assert audio_state(gt)["timing"]["window"] == 15.0
    got = ask(gt, "settings", {"settings": {"audio_pause": "0.1", "audio_window": "line", "audio_behind": "1"}})["settings"]
    assert (got["audio_pause"], got["audio_window"], got["audio_behind"]) == ("1.5", "15", "60")
    ask(gt, "settings", {"settings": {"audio_window": "5"}})
    assert audio_state(gt)["timing"]["window"] == 5.0
