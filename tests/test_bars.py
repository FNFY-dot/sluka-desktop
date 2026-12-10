"""More than one floating subtitle bar (0.22.0): bars.py, translators.py, and their windows (winshell)."""

from __future__ import annotations

import io
import json
import threading
import time
import urllib.error
from types import SimpleNamespace

import pytest

import fakes
from fakes import World
from test_winshell import free_port, make_app, post, wait_for

from sluka_desktop import bars as bars_mod
from sluka_desktop import translators, winshell
from sluka_desktop.bar import Bar


class Shell:
    """What the bars ask of the windows' side, written down."""

    bars_most = 5

    def __init__(self):
        self.asked = []

    def open_bar(self, n=1):
        self.asked.append(("open", n))

    def close_bar(self, n=1):
        self.asked.append(("close", n))

    def bar_through(self, on, n=1):
        self.asked.append(("through", on, n))


def make(tmp_path, shell=None, translate=None):
    config = SimpleNamespace(data_dir=tmp_path, network_mode="direct")
    host = SimpleNamespace(mpv=None, games=None)
    first = Bar(config, host)
    first.shell = shell
    bars = bars_mod.Bars(config, host, first)
    if translate is not None:
        bars.translate = translate
    return bars, first


def shown(bar):
    return [m for m in bar._queue if m.get("t") == "text"]


def settle(bars, n=2, seconds=5.0):
    """Waits for bar ``n``'s translations to be done."""
    end = time.time() + seconds
    while time.time() < end:
        worker = bars._workers[n]
        with worker._cond:
            idle = worker._next is None
        if idle and (bars.last.get(n) or not bars.extra[n]._queue == []):
            time.sleep(0.05)
            return
        time.sleep(0.02)


def wait_until(test, seconds=5.0):
    end = time.time() + seconds
    while time.time() < end:
        if test():
            return True
        time.sleep(0.02)
    raise AssertionError("never")


def test_bars_follow_bar_1_and_show_its_line_in_their_languages(tmp_path):
    """Bars 2 to 5: on while Bar 1 is and they are counted; each shows Bar 1's line put into its own language by its
    own translator, in turn; a line in its language already as it is; a bar with no language, or a line not
    translated, Bar 1's line as it came (its tab says why); a heard line heard; an empty line, empty."""
    asked = []

    def translate(bar, by, text, to):
        asked.append((bar.index, by, text, to))
        if text == "broken":
            raise translators.TranslateError("DeepL did not take the key: check it under the bar's tab.")
        return f"[{to}:{by}] {text}"

    shell = Shell()
    bars, first = make(tmp_path, shell, translate)
    assert bars.count == 1 and bars.shown() == 1 and bars.most() == 5
    assert all(not b.on for b in bars.extra.values())
    # Three bars: while Bar 1 is off, none is shown.
    assert bars.set_count(3) == 3
    assert shell.asked == []
    first.set_on(True)
    assert shell.asked == [("open", 1), ("open", 2), ("open", 3)]
    assert bars.extra[2].on and bars.extra[3].on and not bars.extra[4].on
    bars.set_bar(2, lang="es")
    bars.set_bar(3, lang="fr", translator="deepl")
    assert bars.set_bar(3, translator="bing") == {"ok": False, "error": "not a translator"}
    assert bars.set_bar(9, lang="es")["ok"] is False
    # A line on Bar 1: on Bars 2 and 3 in theirs.
    first.inject("運命と出会い", "ja")
    wait_until(lambda: shown(bars.extra[2]) and shown(bars.extra[3]))
    assert shown(bars.extra[2])[-1]["text"] == "[es:google] 運命と出会い" and shown(bars.extra[2])[-1]["lang"] == "es"
    assert shown(bars.extra[3])[-1]["text"] == "[fr:deepl] 運命と出会い" and shown(bars.extra[3])[-1]["lang"] == "fr"
    assert bars.last[2]["ok"] and bars.last[2]["from"] == "運命と出会い" and bars.last[2]["by"] == "google"
    assert shown(first)[-1]["text"] == "運命と出会い"   # (Bar 1's as it always was)
    # A heard line (the Audio tab's): heard on the others too.
    first.inject("聞こえた", "ja", heard=True)
    wait_until(lambda: shown(bars.extra[2])[-1]["text"].endswith("聞こえた"))
    assert shown(bars.extra[2])[-1]["heard"] is True
    # Not translated: shown as it came, the reason kept for the tab.
    first.inject("broken", "ja")
    wait_until(lambda: bars.last.get(3, {}).get("from") == "broken")
    wait_until(lambda: shown(bars.extra[3])[-1]["text"] == "broken")
    assert bars.last[3]["ok"] is False and "DeepL did not take the key" in bars.last[3]["error"]
    # A line in a bar's language already: as it is, untranslated.
    count = len(asked)
    first.inject("ya en español", "es")
    wait_until(lambda: shown(bars.extra[2])[-1]["text"] == "ya en español")
    assert not any(a[0] == 2 and a[2] == "ya en español" for a in asked[count:])
    # A bar with no language: Bar 1's line as it came, and why.
    bars.set_bar(2, lang="")
    first.inject("言葉", "ja")
    wait_until(lambda: shown(bars.extra[2])[-1]["text"] == "言葉")
    assert bars.last[2]["error"].startswith("Choose this bar's language")
    # An empty line: the others emptied too.
    first.inject("")
    wait_until(lambda: shown(bars.extra[3])[-1]["text"] == "")
    # Fewer bars: the last goes; more again: it comes back with Bar 1's line at once.
    bars.set_count(2)
    assert ("close", 3) in shell.asked and not bars.extra[3].on
    first.inject("春", "ja")
    bars.set_count(3)
    assert ("open", 3) in shell.asked[-2:]
    wait_until(lambda: shown(bars.extra[3]) and shown(bars.extra[3])[-1]["text"] == "[fr:deepl] 春")
    # Bar 1 off: all off.
    first.set_on(False)
    assert ("close", 2) in shell.asked and ("close", 3) in shell.asked
    assert not any(b.on for b in bars.extra.values())
    # Each page is told how many bars there are, for its mark.
    assert {"t": "set", "state": {"n": 2, "count": 3}} in list(bars.extra[2]._queue)
    bars.close()


def test_each_bar_s_page_knows_which_it_is_and_asks_at_its_own_address(tmp_path):
    shell = Shell()
    bars, first = make(tmp_path, shell)
    bars.set_count(2)
    answers = []
    request = SimpleNamespace(method="POST", headers={}, query={}, body=json.dumps({"fresh": True}).encode())
    bars.extra[2].api("poll", request, answers.append)
    state = json.loads(answers[-1].body)["msgs"][0]["state"]
    assert state["n"] == 2 and state["count"] == 2
    answers.clear()
    first.api("poll", request, answers.append)
    assert json.loads(answers[-1].body)["msgs"][0]["state"]["n"] == 1
    # Bars 2 to 5 take no text from other programs, and are never put on or off by themselves.
    for name in ("text", "toggle", "show", "hide"):
        answers.clear()
        bars.extra[2].api(name, SimpleNamespace(method="POST", headers={}, query={}, body=b"{}"), answers.append)
        assert answers[-1].status == 404
    # Its own player of the engine's: "bar2".
    assert bars_mod.Bars is not None and type(bars.extra[2]).__name__ == "Bar"
    from sluka_desktop.bar import BarPlayer
    assert BarPlayer(bars.extra[2]).key == "bar2" and BarPlayer(first).key == "bar"
    bars.close()


def test_the_bars_settings_and_keys_kept(tmp_path):
    """How many bars, each one's language and translator (data/bars.json), and the user's own keys
    (data/translators.json): kept between starts; a page is told whether a key is there and its last four
    characters, never the key."""
    bars, first = make(tmp_path, Shell())
    bars.set_count(4)
    bars.set_bar(2, lang="es", translator="microsoft")
    assert bars.keys.set({"deepl": "short"}) == {"ok": False, "error": "That does not look like a DeepL key."}
    assert bars.keys.set({"microsoft_region": "West Europe!"})["ok"] is False
    assert bars.keys.set({"deepl": "0123456789abcdef:fx", "microsoft": "a" * 32, "microsoft_region": "WestEurope"}) == {"ok": True}
    state = bars.state()
    assert state["keys"] == {"deepl": True, "deepl_end": "f:fx", "microsoft": True, "microsoft_end": "aaaa", "microsoft_region": "westeurope"}
    assert "0123456789abcdef" not in json.dumps(state)
    assert state["count"] == 4 and state["bars"][0] == {"n": 2, "lang": "es", "translator": "microsoft", "on": False, "last": {}}
    bars.close()
    again, _ = make(tmp_path, Shell())
    assert again.count == 4 and again.settings[2] == {"lang": "es", "translator": "microsoft"}
    assert again.keys.get("deepl") == "0123456789abcdef:fx" and again.keys.get("microsoft_region") == "westeurope"
    assert again.keys.set({"deepl": ""}) == {"ok": True} and not again.state()["keys"]["deepl"]
    again.close()
    # A file that is not one: as at first.
    (tmp_path / "bars.json").write_text('{"count": 99, "bars": {"2": {"lang": "../x", "translator": "evil"}}}')
    (tmp_path / "translators.json").write_text('[1, 2]')
    third, _ = make(tmp_path, Shell())
    assert third.count == 1 and third.settings[2] == {"lang": "", "translator": "google"}
    assert third.keys.told()["microsoft"] is False
    third.close()


def test_one_bar_where_the_windows_can_show_no_more(tmp_path):
    """A shell with one bar only (or none): as many bars as are chosen are kept, one is shown."""

    class OneShell(Shell):
        bars_most = 1

    bars, first = make(tmp_path, OneShell())
    bars.set_count(3)
    first.set_on(True)
    assert bars.most() == 1 and bars.shown() == 1 and not bars.extra[2].on
    bars.close()
    nobody, first = make(tmp_path / "x", None)
    assert nobody.most() == 1
    nobody.close()


# ---------------------------------------------------------------- DeepL and Microsoft, by their own APIs


class Opener:
    """A stand-in for urllib's opener: what is asked, and the answer given."""

    def __init__(self, status=200, body=None):
        self.status = status
        self.body = body if body is not None else {}
        self.asked = []

    def open(self, request, timeout=None):
        self.asked.append({"url": request.full_url, "headers": {k.lower(): v for k, v in request.header_items()},
                           "body": json.loads(request.data.decode("utf-8")), "method": request.get_method()})
        raw = json.dumps(self.body).encode()
        if self.status != 200:
            raise urllib.error.HTTPError(request.full_url, self.status, "no", {}, io.BytesIO(raw))
        return io.BytesIO(raw)


def test_deepl_by_its_own_api_with_the_user_s_key():
    opener = Opener(body={"translations": [{"detected_source_language": "JA", "text": "Un día de primavera"}]})
    assert translators.deepl(opener, "0123456789abcdef:fx", "ある春の日", "es") == "Un día de primavera"
    asked = opener.asked[-1]
    assert asked["url"] == translators.DEEPL_FREE and asked["method"] == "POST"
    assert asked["headers"]["authorization"] == "DeepL-Auth-Key 0123456789abcdef:fx"
    assert asked["body"] == {"text": ["ある春の日"], "target_lang": "ES"}
    translators.deepl(opener, "0123456789abcdef-pro", "x", "zh")
    assert opener.asked[-1]["url"] == translators.DEEPL_PRO and opener.asked[-1]["body"]["target_lang"] == "ZH-HANS"
    translators.deepl(opener, "0123456789abcdef:fx", "x", "en")
    assert opener.asked[-1]["body"]["target_lang"] == "EN-US"
    with pytest.raises(translators.TranslateError, match="does not translate into this language"):
        translators.deepl(opener, "0123456789abcdef:fx", "x", "yue")
    with pytest.raises(translators.TranslateError, match="needs your own free key"):
        translators.deepl(opener, "", "x", "es")
    for status, said in ((403, "did not take the key"), (456, "used up"), (429, "pause"), (500, "said no")):
        with pytest.raises(translators.TranslateError, match=said):
            translators.deepl(Opener(status, {"message": "x"}), "0123456789abcdef:fx", "x", "es")
    with pytest.raises(translators.TranslateError, match="no translation"):
        translators.deepl(Opener(body={"translations": []}), "0123456789abcdef:fx", "x", "es")


def test_microsoft_by_its_own_api_with_the_user_s_key():
    opener = Opener(body=[{"detectedLanguage": {"language": "ja"}, "translations": [{"text": "Un jour", "to": "fr"}]}])
    assert translators.microsoft(opener, "k" * 32, "westeurope", "ある日", "fr") == "Un jour"
    asked = opener.asked[-1]
    assert asked["url"] == translators.MICROSOFT + "?api-version=3.0&to=fr"
    assert asked["headers"]["ocp-apim-subscription-key"] == "k" * 32 and asked["headers"]["ocp-apim-subscription-region"] == "westeurope"
    assert asked["body"] == [{"Text": "ある日"}]
    translators.microsoft(opener, "k" * 32, "", "x", "zh")
    assert "to=zh-Hans" in opener.asked[-1]["url"] and "ocp-apim-subscription-region" not in opener.asked[-1]["headers"]
    translators.microsoft(opener, "k" * 32, "global", "x", "ja")
    assert "ocp-apim-subscription-region" not in opener.asked[-1]["headers"]
    with pytest.raises(translators.TranslateError, match="needs your own free key"):
        translators.microsoft(opener, "", "", "x", "es")
    for status, said in ((401, "did not take the key"), (403, "used up"), (429, "pause"), (400, "Microsoft said no")):
        with pytest.raises(translators.TranslateError, match=said):
            translators.microsoft(Opener(status, {"error": {"code": 400036, "message": "The target language is not valid."}}), "k" * 32, "", "x", "es")


def test_google_by_sluka_s_engine_through_the_bar_s_own_player(tmp_path):
    """Google Translate, for a bar, is asked of Sluka's engine as its word panel's Translate is, through the bar's
    own player (bar.py translate_line): not there while its page is not."""
    bars, first = make(tmp_path, Shell())
    with pytest.raises(translators.TranslateError, match="not on"):
        bars.translate(bars.extra[2], "google", "春", "es")
    bars.config.network_mode = "offline"
    with pytest.raises(translators.TranslateError, match="offline"):
        bars.translate(bars.extra[2], "deepl", "春", "es")
    bars.close()


# ---------------------------------------------------------------- their windows, through the app


def bar_windows(world):
    return {h: w for h, w in world.win.windows.items() if w.get("class") == winshell.BAR_CLASS_NAME and not w["destroyed"]}


def view_of(world, hwnd):
    found = [w for w in world.webviews() if w.controller.hwnd == hwnd]
    return found[-1] if found else None


def test_each_bar_its_own_window(tmp_path, monkeypatch):
    """Through the app: as many bar windows as bars are chosen, while the floating subtitles are on; each its own
    page (bar.html?bar=2 ...), shape, clicks-through and screen; Bar 1 as it always was."""
    monkeypatch.setattr(winshell, "CLOSE_GRACE_MS", 60)
    monkeypatch.setattr(winshell, "QUIT_GRACE_MS", 60)
    port = free_port()
    config = make_app(tmp_path, port)
    world = World()
    failure = []
    W = world.win
    EX = winshell

    def driver():
        try:
            wait_for(lambda: len(world.webviews()) == 2 and world.webviews()[1].navigated, 10)
            main = world.webviews()[1].controller.hwnd
            state = post(port, "bars/state", {})
            assert state["count"] == 1 and state["most"] == 5 and state["shown"] == 1
            assert post(port, "bars/count", {"count": 3})["shown"] == 3
            assert not bar_windows(world)                                   # (the floating subtitles are off)
            assert post(port, "bar/toggle", {}) == {"on": True}
            wait_for(lambda: len(bar_windows(world)) == 3, 10)
            pages = {}
            for hwnd in bar_windows(world):
                wait_for(lambda h=hwnd: view_of(world, h) is not None and view_of(world, h).navigated, 10)
                pages[view_of(world, hwnd).navigated[0].rsplit("/", 1)[1]] = hwnd
            assert set(pages) == {"bar.html", "bar.html?bar=2", "bar.html?bar=3"}
            assert W.windows[pages["bar.html?bar=2"]]["title"].endswith("bar 2")
            # Each its own shape, its own clicks.
            post(port, "bar2/shape", {"rects": [[10, 20, 100, 50]], "dpr": 1.0})
            wait_for(lambda: W.windows[pages["bar.html?bar=2"]]["region"] == [(10, 20, 110, 70)])
            assert W.windows[pages["bar.html"]]["region"] == [] and W.windows[pages["bar.html?bar=3"]]["region"] == []
            assert post(port, "bar3/state", {"state": {"through": True}})["state"]["through"] is True
            three = W.windows[pages["bar.html?bar=3"]]
            wait_for(lambda: three["ex"] & EX.WS_EX_LAYERED)
            assert not W.windows[pages["bar.html"]]["ex"] & EX.WS_EX_LAYERED
            # Its own screen.
            answer = post(port, "bar2/monitor", {"x": 2000, "y": 500, "dpr": 1.5})
            assert answer["ok"]
            two = W.windows[pages["bar.html?bar=2"]]
            wait_for(lambda: (two["x"], two["w"]) == (2880, 1920))
            assert W.windows[pages["bar.html"]]["x"] == 0
            kept2 = config.data_dir / "bar-2.json"
            wait_for(lambda: kept2.exists() and json.loads(kept2.read_text()).get("monitor") == [2880, 0, 4800, 1080], 5)
            # Each a player of its own; its page told which it is.
            first = post(port, "bar2/poll", {"fresh": True})["msgs"][0]
            assert first["state"]["n"] == 2 and first["state"]["count"] == 3
            assert post(port, "bar2/say", {"msg": {"t": "hello", "v": 2, "sub_lang": ""}}) == {"ok": True}
            assert {"player": "bar2", "msg": {"t": "hello", "v": 2, "sub_lang": ""}} in post(port, "mpv/poll", {"fresh": True})["msgs"]
            # Text from another program is Bar 1's alone.
            with pytest.raises(urllib.error.HTTPError) as refused:
                post(port, "bar2/text", {"text": "x"})
            assert refused.value.code == 404
            with pytest.raises(urllib.error.HTTPError) as refused:
                post(port, "bar7/poll", {})
            assert refused.value.code == 404
            # Bars set from the side panel: one's language and translator; keys never told back.
            got = post(port, "bars/set", {"n": 2, "lang": "es", "translator": "deepl"})
            assert got["ok"] and got["bars"][0]["lang"] == "es"
            got = post(port, "bars/keys", {"deepl": "0123456789abcdef:fx"})
            assert got["ok"] and got["keys"]["deepl_end"] == "f:fx" and "0123456789abcdef" not in json.dumps(got)
            # Fewer: the last goes.
            post(port, "bars/count", {"count": 2})
            wait_for(lambda: len(bar_windows(world)) == 2, 10)
            # Off: all go; on: as many as there were.
            W.system_command(main, EX.MENU_BAR)
            wait_for(lambda: not bar_windows(world), 10)
            post(port, "bar/toggle", {})
            wait_for(lambda: len(bar_windows(world)) == 2, 10)
            W.close(main)
        except BaseException as err:
            failure.append(err)
            for h in list(W.app_windows()):
                W.close(h)

    thread = threading.Thread(target=driver, daemon=True)
    thread.start()
    code = winshell.run_app(config, api=world.win, entry=world.entry, runtime=fakes.runtime())
    thread.join(10)
    if failure:
        raise failure[0]
    assert code == 0
    assert not world.unexpected, world.unexpected
    kept = json.loads((config.data_dir / "bars.json").read_text())
    assert kept["count"] == 2 and kept["bars"]["2"] == {"lang": "es", "translator": "deepl"}


def test_the_bars_come_back_with_bar_1(tmp_path, monkeypatch):
    """Left on with three bars: at the next start, three windows again."""
    monkeypatch.setattr(winshell, "CLOSE_GRACE_MS", 60)
    monkeypatch.setattr(winshell, "QUIT_GRACE_MS", 60)
    port = free_port()
    config = make_app(tmp_path, port)
    config.data_dir.mkdir(parents=True, exist_ok=True)
    (config.data_dir / "bar.json").write_text(json.dumps({"on": True}))
    (config.data_dir / "bars.json").write_text(json.dumps({"count": 3}))
    (config.data_dir / "bar-3.json").write_text(json.dumps({"on": True, "monitor": [2880, 0, 4800, 1080]}))
    world = World()
    failure = []

    def driver():
        try:
            wait_for(lambda: len(bar_windows(world)) == 3, 10)
            xs = sorted(w["x"] for w in bar_windows(world).values())
            assert xs == [0, 0, 2880]                                       # (Bar 3 on the screen it was on)
        except BaseException as err:
            failure.append(err)
        finally:
            for h, w in list(world.win.app_windows().items()):
                if w.get("class") != winshell.BAR_CLASS_NAME:
                    world.win.close(h)

    thread = threading.Thread(target=driver, daemon=True)
    thread.start()
    code = winshell.run_app(config, api=world.win, entry=world.entry, runtime=fakes.runtime())
    thread.join(10)
    if failure:
        raise failure[0]
    assert code == 0


def test_the_engine_takes_bars_2_to_5_for_bars():
    """In Sluka's engine (mpv-engine.js), Bars 2 to 5 are bars -- read as a bar's line is, a popup style theirs too --
    but not Bar 1: no karaoke readings, no card's sound and picture from the game (those are Bar 1's line's)."""
    import os
    import shutil
    import subprocess
    from pathlib import Path

    node = shutil.which("node")
    if not node:
        pytest.skip("no Node here")
    app = Path(os.environ.get("SLUKA_APP", "/home/claude/work/sluka-desktop/app"))
    text = (app / "web" / "mpv-engine.js").read_text(encoding="utf-8")
    start = text.index("const EXTRA_BAR = ")
    kind = text.index("function kindOf(")
    part = text[start:text.index("\n", start)] + "\n" + text[kind:text.index("async function tracked", kind)]
    out = subprocess.run([node, "-e", part + "\nconsole.log(JSON.stringify(['bar', 'bar2', 'bar5', 'bar6', 'vision', '7001']"
                                          ".map((key) => kindOf({ key }))));"], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    assert json.loads(out.stdout) == ["bar", "bar", "bar", "mpv", "vision", "mpv"]
    # Karaoke's readings and a card's sound from the game are Bar 1's alone (its key, not its kind).
    assert "if (player.key === 'bar') await send(player, { t: 'readings'" in text
    assert "const game = GAME_PLAYERS.has(player.key);" in text
