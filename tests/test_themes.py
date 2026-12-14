"""Theme packs (0.23.0): themes.py, and the host's part (its files, its calls, the pages told)."""

from __future__ import annotations

import io
import json
import threading
import time
import zipfile
from pathlib import Path

import pytest

from test_winshell import free_port, make_app

from sluka_desktop import themes
from sluka_desktop.host import Host, Request

AVIF = b"\x00\x00\x00\x1cftypavif" + b"\0" * 40  # (served as it is: never read here)


def make_pack(folder: Path, *, name="Test pack", extra_css="", sequences=True, more=None) -> Path:
    """A pack as Sluka Theme Studio exports one (build-pack.mjs): pack.json, theme.css, img/, its scripts beside them."""
    folder.mkdir(parents=True, exist_ok=True)
    img = folder / "img"
    img.mkdir(exist_ok=True)
    files = ["main-body.avif", "main-blink.avif", "main-enter-000.avif", "main-enter-001.avif", "book-body.avif",
             "book-enter-000.avif", "book-enter-001.avif", "main-state-a-000.avif"]
    for f in files:
        (img / f).write_bytes(AVIF)
    (folder / "voice").mkdir(exist_ok=True)
    (folder / "voice" / "hello.mp3").write_bytes(b"ID3" + b"\0" * 20)
    pack = {"format": 2, "name": name, "character": "test", "css": "theme.css", "figure": {"width": 480, "height": 1152},
            "pictures": len(files), "player": "player.js", "talker": "talk.js", "talk": {"greeting": "Hi", "options": []}}
    if sequences:
        pack["sequences"] = {"fps": 12, "poses": {
            "main": {"rest": "img/main-body.avif", "enter": ["img/main-enter-000.avif", "img/main-enter-001.avif"], "leave": [],
                     "speeds": {"enter": 24}, "states": [{"id": "a", "name": "Wave", "when": "timer", "seconds": 5, "fps": 12,
                                                         "frames": ["img/main-state-a-000.avif"]}]},
            "book": {"rest": "img/book-body.avif", "enter": ["img/book-enter-000.avif", "img/book-enter-001.avif"],
                     "leave": ["img/book-enter-001.avif", "img/book-enter-000.avif"], "speeds": {"enter": 30, "leave": 30}, "states": []}}}
    if more:
        pack.update(more)
    (folder / "pack.json").write_text(json.dumps(pack))
    (folder / "theme.css").write_text(
        '.panel { --n-body-main: url("img/main-body.avif"); --n-blink-main: url(img/main-blink.avif); '
        "--n-body-book: url('img/book-body.avif'); }\n"
        '.panel::before { background-image: url("data:image/svg+xml,%3Csvg/%3E"), var(--n-body); }\n'
        + extra_css)
    (folder / "player.js").write_text("alert('a pack script')")
    (folder / "talk.js").write_text("fetch('/__sluka__/api/storage')")
    (folder / "preview.html").write_text("<script>alert(1)</script>")
    return folder


def zipped(folder: Path, top: str = "pack") -> bytes:
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        for f in folder.rglob("*"):
            if f.is_file():
                z.write(f, f"{top}/{f.relative_to(folder).as_posix()}" if top else f.relative_to(folder).as_posix())
    return data.getvalue()


def test_a_pack_put_in_from_its_folder(tmp_path):
    """Its folder copied in: pack.json, its CSS (its own files named at their address here), pictures and voices --
    never its scripts or pages; what it is, said; its files served under its rev, kept by the browser, nothing else."""
    told = []
    t = themes.Themes(tmp_path / "data", on_change=lambda: told.append(1))
    assert t.state() == {"on": False, "busy": False}
    state = t.put_folder(str(make_pack(tmp_path / "out" / "packs" / "test")))
    assert state["on"] and state["name"] == "Test pack" and state["format"] == 2
    assert state["pictures"] == 8 and state["voices"] == 1 and state["animations"] and state["talk"]
    assert state["base"] == f"/__sluka__/theme/{state['rev']}/" and told == [1]
    where = tmp_path / "data" / "theme" / f"pack-{state['rev']}"
    kept = sorted(p.relative_to(where).as_posix() for p in where.rglob("*") if p.is_file())
    assert "player.js" not in kept and "talk.js" not in kept and "preview.html" not in kept
    assert "img/main-body.avif" in kept and "voice/hello.mp3" in kept and "pack.json" in kept and "theme.css" in kept
    css = (where / "theme.css").read_text()
    base = state["base"]
    assert f'url("{base}img/main-body.avif")' in css and f'url("{base}img/main-blink.avif")' in css
    assert f'url("{base}img/book-body.avif")' in css
    assert 'url("data:image/svg+xml,%3Csvg/%3E")' in css      # (data as it is)
    # Served: its files, under its rev, to be kept; not its scripts, not another rev's, nothing outside it.
    got = t.serve(f"{state['rev']}/img/main-body.avif", None)
    assert got.status == 200 and got.content_type == "image/avif" and "immutable" in got.headers["Cache-Control"]
    assert got.headers["X-Content-Type-Options"] == "nosniff"
    assert t.serve(f"{state['rev']}/theme.css", None).content_type.startswith("text/css")
    assert t.serve(f"{state['rev']}/pack.json", None).status == 200
    for bad in (f"{state['rev']}/player.js", f"{state['rev']}/preview.html", "000000000000/theme.css",
                f"{state['rev']}/../theme.json", f"{state['rev']}/img/../../theme.json", f"{state['rev']}/voice/nothere.mp3"):
        assert t.serve(bad, None).status == 404, bad
    # Kept between starts.
    again = themes.Themes(tmp_path / "data")
    assert again.state()["rev"] == state["rev"] and again.state()["name"] == "Test pack"


def test_a_pack_cannot_reach_out(tmp_path):
    """The CSS may name the pack's own files and data, nothing else: an address elsewhere, a file not in the pack, a path
    out of it, an @import -- taken out as it is copied (a pack cannot say to anyone what is read)."""
    evil = ('@import url("https://evil.example/x.css");\n'
            '.panel:has(.word[lang]) { background: url(https://evil.example/seen.png); }\n'
            '.panel { --a: url("//evil.example/b.png"); --b: url("/__sluka__/api/storage"); --c: url("../../secret.png"); '
            '--d: url("img/missing.avif"); --e: url(file:///C:/x.png); --f: url("#filter"); }\n')
    t = themes.Themes(tmp_path / "data")
    state = t.put_folder(str(make_pack(tmp_path / "p", extra_css=evil)))
    css = (tmp_path / "data" / "theme" / f"pack-{state['rev']}" / "theme.css").read_text()
    assert "evil.example" not in css and "@import" not in css and "/__sluka__/api" not in css
    assert "secret.png" not in css and "missing.avif" not in css and "file:" not in css
    assert css.count('url("data:,")') == 6
    assert 'url("#filter")' in css


def test_a_pack_from_a_zip(tmp_path):
    """The folder zipped (with its folder or without): the same; zip paths out of it, links, and what is not a pack's,
    left out; a zip without pack.json, or not a zip, said."""
    folder = make_pack(tmp_path / "z", name="Zipped")
    t = themes.Themes(tmp_path / "data")
    state = t.put_zip(zipped(folder, "utaha-breathing"), "utaha.zip")
    assert state["name"] == "Zipped" and state["pictures"] == 8
    state2 = t.put_zip(zipped(folder, ""))
    assert state2["rev"] != state["rev"]
    # The pack put in before is gone.
    assert sorted(p.name for p in (tmp_path / "data" / "theme").iterdir() if p.is_dir()) == [f"pack-{state2['rev']}"]
    # Paths out of the pack, in the zip: never written anywhere.
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        z.writestr("pack.json", json.dumps({"format": 2, "css": "theme.css", "name": "Slip"}))
        z.writestr("theme.css", ".panel{}")
        z.writestr("../../escaped.avif", AVIF)
        z.writestr("/abs.avif", AVIF)
        z.writestr("img/ok.avif", AVIF)
        z.writestr("img/run.exe", b"MZ")
    state3 = t.put_zip(data.getvalue())
    assert state3["pictures"] == 1
    assert not (tmp_path / "escaped.avif").exists() and not (tmp_path / "data" / "escaped.avif").exists()
    assert not list((tmp_path / "data").rglob("*.exe"))
    for bad, why in ((b"not a zip", "not a zip"), (zipped(tmp_path / "z" / "img"), "No pack.json")):
        with pytest.raises(themes.PackError, match=why):
            t.put_zip(bad)
    # What was on stays on.
    assert t.state()["rev"] == state3["rev"]


def test_what_is_not_a_pack(tmp_path):
    """A folder without pack.json (or with one of another kind), without its CSS, or too large: said why, nothing put in.
    The folder above a pack (out/packs with one pack in it) is taken as that pack."""
    t = themes.Themes(tmp_path / "data")
    (tmp_path / "empty").mkdir()
    with pytest.raises(themes.PackError, match="No pack.json"):
        t.put_folder(str(tmp_path / "empty"))
    nofmt = make_pack(tmp_path / "nofmt")
    (nofmt / "pack.json").write_text(json.dumps({"name": "x", "css": "theme.css"}))
    with pytest.raises(themes.PackError, match="no format"):
        t.put_folder(str(nofmt))
    nocss = make_pack(tmp_path / "nocss")
    (nocss / "theme.css").unlink()
    with pytest.raises(themes.PackError, match="CSS"):
        t.put_folder(str(nocss))
    (tmp_path / "notjson").mkdir()
    (tmp_path / "notjson" / "pack.json").write_text("{nope")
    with pytest.raises(themes.PackError, match="not JSON"):
        t.put_folder(str(tmp_path / "notjson"))
    assert t.state() == {"on": False, "busy": False}
    # out/packs, one pack in it: that pack.
    state = t.put_folder(str(make_pack(tmp_path / "packs" / "only").parent))
    assert state["on"] and state["from"] == "only"
    # Taken away: off, its files gone, the pages told.
    told = []
    t.on_change = lambda: told.append(1)
    assert t.remove() == {"on": False, "busy": False} and told == [1]
    assert not [p for p in (tmp_path / "data" / "theme").iterdir() if p.is_dir()]
    assert t.serve(f"{state['rev']}/theme.css", None).status == 404


def test_too_large(tmp_path, monkeypatch):
    monkeypatch.setattr(themes, "MAX_TOTAL", 100)
    t = themes.Themes(tmp_path / "data")
    with pytest.raises(themes.PackError, match="too large"):
        t.put_folder(str(make_pack(tmp_path / "big")))
    assert not t.state()["on"]


def call(host, name, body=None, method="POST", site="same-origin", raw=None):
    answers = []
    done = threading.Event()

    def respond(r):
        answers.append(r)
        done.set()

    data = raw if raw is not None else json.dumps(body or {}).encode()
    host.handle(Request(method=method, path=f"/__sluka__/api/{name}", headers={"sec-fetch-site": site} if site else {},
                        body=data), respond)
    assert done.wait(10)
    r = answers[0]
    return r.status, json.loads(r.body) if r.body else None


def test_the_host_s_part(tmp_path):
    """The calls (same-origin pages only): state, pick (the shell's folder window), zip, remove; the pack's files at
    /__sluka__/theme/<rev>/...; and each page that shows it -- every bar's, Sluka Vision's -- told when it changes."""
    config = make_app(tmp_path, free_port())
    host = Host(config)
    told = []

    class Page:
        def __init__(self, name):
            self.name = name

        def to_page(self, m):
            told.append((self.name, m))

    host.bar = Page("bar")
    host.bars = type("B", (), {"extra": {2: Page("bar2")}})()
    host.games = type("G", (), {"vision": Page("vision")})()
    assert call(host, "theme/state", method="GET") == (200, {"on": False, "busy": False})
    assert call(host, "theme/state", site="cross-site")[0] == 403
    assert call(host, "theme/remove", method="GET")[0] == 405
    # No folder window in this shell: said.
    status, got = call(host, "theme/pick")
    assert status == 200 and not got["ok"] and "cannot ask for a folder" in got["error"]
    pack = make_pack(tmp_path / "packs" / "utaha")
    host.folders.picker = lambda title, remember="": str(pack)
    status, got = call(host, "theme/pick")
    assert got["ok"] and got["on"] and got["name"] == "Test pack"
    assert sorted(n for n, _ in told) == ["bar", "bar2", "vision"] and all(m == {"t": "theme"} for _, m in told)
    # Its files, by the host.
    files = []
    host.handle(Request(method="GET", path=f"{got['base']}img/book-body.avif"), files.append)
    assert files[0].status == 200 and files[0].content_type == "image/avif"
    host.handle(Request(method="GET", path=f"{got['base']}player.js"), files.append)
    assert files[1].status == 404
    # A zip, sent whole.
    status, got2 = call(host, "theme/zip", raw=zipped(make_pack(tmp_path / "z", name="From a zip")))
    assert got2["ok"] and got2["name"] == "From a zip"
    status, bad = call(host, "theme/zip", raw=b"nope")
    assert not bad["ok"] and "not a zip" in bad["error"] and bad["on"] and bad["name"] == "From a zip"
    # Cancelled in the folder window: nothing changes.
    host.folders.picker = lambda title, remember="": ""
    status, got3 = call(host, "theme/pick")
    assert got3["cancelled"] and got3["name"] == "From a zip"
    status, off = call(host, "theme/remove")
    assert off["ok"] and not off["on"]


def test_anki_s_review_screen_asks_for_the_theme(tmp_path):
    """0.23.0: a page in Anki asks the app, through the add-on, what pack is on: told it with its files at the app's own
    address (the page is Anki's, not the app's).  Nothing else of the app is asked that way."""
    from types import SimpleNamespace

    from sluka_desktop import ankibridge

    t = themes.Themes(tmp_path / "data")
    sent = []
    link = SimpleNamespace(send=sent.append)
    fake = SimpleNamespace(host=SimpleNamespace(themes=t, served_at="http://127.0.0.1:47821"))
    ankibridge.AnkiBridge._call(fake, link, {"name": "theme", "body": {}, "client": "c", "id": 1})
    assert sent[-1] == {"t": "reply", "to": "c", "id": 1, "ok": True, "data": {"on": False, "busy": False}}
    state = t.put_folder(str(make_pack(tmp_path / "p")))
    ankibridge.AnkiBridge._call(fake, link, {"name": "theme", "body": {}, "client": "c", "id": 2})
    got = sent[-1]["data"]
    assert got["base"] == f"http://127.0.0.1:47821/__sluka__/theme/{state['rev']}/" and got["origin"] == "http://127.0.0.1:47821"
    assert got["name"] == "Test pack" and t.state()["base"] == f"/__sluka__/theme/{state['rev']}/"
    ankibridge.AnkiBridge._call(fake, link, {"name": "theme/zip", "body": {}, "client": "c", "id": 3})
    assert sent[-1]["ok"] is False and "not for a page outside the app" in sent[-1]["error"]
