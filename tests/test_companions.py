"""Sluka companion's panel packs (0.23.0): companions.py, and the host's part (its files, its calls, Windows only)."""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

import pytest

from test_themes import call
from test_winshell import free_port, make_app

from sluka_desktop import companions, host as host_module
from sluka_desktop.host import Host, Request
from sluka_desktop.themes import PackError

WEBP = b"RIFF\x1a\x00\x00\x00WEBPVP8L" + b"\0" * 16  # (served as it is: never read here)


def make_panel(folder: Path, *, name="Utaha", panel=None, extra=None) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    for anim, n in (("idle", 2), ("leave", 3), ("interact", 4), ("angry-idle", 1), ("angry-leave", 2)):
        (folder / anim).mkdir(exist_ok=True)
        for i in range(n):
            (folder / anim / f"{i + 1:04d}.webp").write_bytes(WEBP)
    (folder / "voice").mkdir(exist_ok=True)
    (folder / "voice" / "hello.mp3").write_bytes(b"ID3" + b"\0" * 20)
    frames = lambda a, n: [f"{a}/{i + 1:04d}.webp" for i in range(n)]  # noqa: E731
    data = panel or {
        "kind": "sluka-panel", "format": 1, "name": name, "figure": {"width": 733, "height": 900},
        "animations": {"idle": {"fps": 24, "frames": frames("idle", 2)}, "leave": {"fps": 48, "frames": frames("leave", 3)},
                       "interact": {"fps": 24, "frames": frames("interact", 4)}},
        "moods": {"angry": {"animations": {"idle": {"fps": 24, "frames": frames("angry-idle", 1)},
                                           "leave": {"fps": 48, "frames": frames("angry-leave", 2)}}},
                  "jolly": {"animations": {"idle": {"frames": frames("idle", 1)}}}},
        "interact": {"hold_ms": 2000, "back_fps": 36},
        "rules": {"fast_s": 4, "calm_s": 30, "cooldown_s": 60},
        "languages": ["en", "ja", "es", "not a code"],
        "lines": {"greetings": [{"text": "Hello", "textJa": "こんにちは", "voice": "hello.mp3"}, "Just text",
                                {"text": "Hi", "texts": {"es": "Hola", "de": "Hallo", "bad code!": "x"},
                                 "voices": {"es": "voice/hello.mp3", "fr": "voice/hello.mp3"}}],
                  "sulk": [{"text": "Hmph."}], "nonsense": [{"text": "kept out"}],
                  "motivate": [{"text": "Deadline!", "when": "goalUnmet"}, {"text": "Go!", "when": "whenever"}],
                  "idle": [{"text": "Stop staring."}], "taunt": [{"text": "Rinri-kun..."}]},
        "look": {"volume": 80, "bubble": {"paper": "#ffffff", "ink": "red; background:url(x)"}},
        "script": "evil.js",
    }
    (folder / "panel.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    for rel, body in (extra or {}).items():
        (folder / rel).parent.mkdir(parents=True, exist_ok=True)
        (folder / rel).write_bytes(body)
    return folder


def zipped(folder: Path, inner="") -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        for f in folder.rglob("*"):
            if f.is_file():
                z.write(f, inner + f.relative_to(folder).as_posix())
    return out.getvalue()


def test_her_pack_put_in_and_cleaned(tmp_path):
    """Her pack from its folder (or a folder holding it): copied, its panel.json kept with the known fields alone, checked
    (colours that are colours, lines of known kinds, voices of the pack's own), what it does not use left behind; shown."""
    pack = make_panel(tmp_path / "out" / "panels" / "utaha", extra={"notes.txt": b"x", "unused/0001.webp": WEBP,
                                                                       "player.js": b"alert(1)"})
    c = companions.Companions(tmp_path / "data")
    assert c.state() == {"on": False, "busy": False, "shown": True, "notify": False, "lang": "en"}
    got = c.put_folder(str(tmp_path / "out" / "panels"))
    assert got["on"] and got["shown"] and got["name"] == "Utaha" and got["moods"] == ["angry"]
    assert got["pictures"] == 12 and got["voices"] == 1 and got["base"] == f"/__sluka__/companion/{got['rev']}/"
    kept = tmp_path / "data" / "companion" / f"pack-{got['rev']}"
    panel = json.loads((kept / "panel.json").read_text(encoding="utf-8"))
    assert set(panel) == {"kind", "format", "name", "figure", "animations", "moods", "interact", "rules", "lines", "look", "languages"}
    assert set(panel["moods"]) == {"angry"} and set(panel["lines"]) == {"greetings", "sulk", "motivate", "idle", "taunt"}
    # (a motivating line's "when" kept if it is one the app knows; an unknown one dropped, the line kept)
    assert [(l["text"], l.get("when")) for l in panel["lines"]["motivate"]] == [("Deadline!", "goalUnmet"), ("Go!", None)]
    assert panel["rules"]["idle_s"] == 90 and panel["rules"]["nudge_s"] == 300
    assert panel["lines"]["greetings"][0]["voice"] == "voice/hello.mp3"
    # (Japanese as packs first had it -- textJa -- kept as Japanese; any other language by its code)
    assert panel["lines"]["greetings"][0]["texts"] == {"ja": "こんにちは"}
    assert panel["lines"]["greetings"][1] == {"text": "Just text", "voice": "", "texts": {}, "voices": {}, "vol": 100}
    assert panel["lines"]["greetings"][2]["texts"] == {"es": "Hola", "de": "Hallo"}
    assert panel["lines"]["greetings"][2]["voices"] == {"es": "voice/hello.mp3"}
    assert panel["languages"] == ["en", "ja", "es", "de"] and got["languages"] == ["en", "ja", "es", "de"]
    assert panel["look"] == {"volume": 80, "bubble": {"paper": "#ffffff"}}
    assert not (kept / "player.js").exists() and not (kept / "unused").exists() and not (kept / "notes.txt").exists()
    # Switched off and on, kept; and read again by a new one (the app started again).
    assert c.show(True, notify=True)["notify"] is True
    assert c.show(False)["shown"] is False
    again = companions.Companions(tmp_path / "data")
    assert again.state()["on"] and again.state()["shown"] is False and again.state()["rev"] == got["rev"]
    assert again.state()["notify"] is True
    # Another, in its place: the first taken away; and removed.
    got2 = c.put_zip(zipped(make_panel(tmp_path / "z", name="From a zip"), inner="z/"), "z")
    assert got2["name"] == "From a zip" and got2["shown"] and not kept.exists()
    assert not c.remove()["on"]


@pytest.mark.parametrize("change, said", [
    (lambda p: p.pop("kind"), "not a panel pack"),
    (lambda p: p["animations"].pop("idle"), "no idle animation"),
    (lambda p: p["animations"]["leave"]["frames"].append("../../secret.webp"), "not one of the pack's pictures"),
    (lambda p: p["animations"]["leave"]["frames"].append("voice/hello.mp3"), "not one of the pack's pictures"),
    (lambda p: p["lines"]["sulk"].append({"text": "x", "voice": "nowhere.mp3"}), "not one of the pack's sound files"),
])
def test_what_is_not_her_pack(tmp_path, change, said):
    good = json.loads(make_panel(tmp_path / "a").joinpath("panel.json").read_text(encoding="utf-8"))
    change(good)
    folder = make_panel(tmp_path / "b", panel=good)
    with pytest.raises(PackError, match=said):
        companions.Companions(tmp_path / "data").put_folder(str(folder))


def test_a_theme_pack_is_not_her_pack(tmp_path):
    from test_themes import make_pack

    with pytest.raises(PackError, match="No panel.json"):
        companions.Companions(tmp_path / "data").put_folder(str(make_pack(tmp_path / "theme")))


def test_the_host_s_part(tmp_path, monkeypatch):
    """Windows only (the side panel's companion): elsewhere its calls are refused and pages are told it is not there.
    Its calls (same-origin pages only), its files at /__sluka__/companion/<rev>/ -- her pictures, voices and panel.json,
    nothing else."""
    config = make_app(tmp_path, free_port())
    host = Host(config)
    monkeypatch.setattr(host_module, "COMPANION", False)
    assert call(host, "companion/state", method="GET")[0] == 404
    boot = []
    host.handle(Request(method="GET", path="/__sluka__/boot.js"), boot.append)
    assert b'"companion": false' in boot[0].body
    monkeypatch.setattr(host_module, "COMPANION", True)
    host.handle(Request(method="GET", path="/__sluka__/boot.js"), boot.append)
    assert b'"companion": true' in boot[1].body
    assert call(host, "companion/state", method="GET") == (200, {"on": False, "busy": False, "shown": True, "notify": False, "lang": "en"})
    assert call(host, "companion/state", site="cross-site")[0] == 403
    pack = make_panel(tmp_path / "packs" / "utaha", extra={"player.js": b"x"})
    host.folders.picker = lambda title, remember="": str(pack)
    status, got = call(host, "companion/pick")
    assert got["ok"] and got["on"] and got["name"] == "Utaha"
    files = []
    for rel in ("idle/0001.webp", "voice/hello.mp3", "panel.json", "player.js", "../companion.json"):
        host.handle(Request(method="GET", path=f"{got['base']}{rel}"), files.append)
    assert [f.status for f in files] == [200, 200, 200, 404, 404]
    assert files[0].content_type == "image/webp" and files[2].content_type.startswith("application/json")
    status, off = call(host, "companion/show", {"shown": False})
    assert off["ok"] and off["shown"] is False
    assert call(host, "companion/show", {"shown": "yes"})[0] == 400
    status, on = call(host, "companion/show", {"shown": True, "notify": True})
    assert on["notify"] is True and on["shown"] is True
    assert call(host, "companion/show", {"notify": "often"})[0] == 400
    status, ja = call(host, "companion/show", {"lang": "ja"})
    assert ja["lang"] == "ja" and ja["notify"] is True
    status, fr = call(host, "companion/show", {"lang": "fr"})
    assert fr["lang"] == "fr"
    assert call(host, "companion/show", {"lang": "French!"})[0] == 400
    status, got2 = call(host, "companion/zip", raw=zipped(make_panel(tmp_path / "z", name="Zipped")))
    assert got2["ok"] and got2["name"] == "Zipped" and got2["shown"]
    status, bad = call(host, "companion/zip", raw=b"nope")
    assert not bad["ok"] and "not a zip" in bad["error"] and bad["name"] == "Zipped"
    status, gone = call(host, "companion/remove")
    assert gone["ok"] and not gone["on"]
