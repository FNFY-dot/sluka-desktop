"""A game controller in the engine that answers mpv and the floating subtitles (web/mpv-engine.js padPress, padRun):
the app's presses named by the layout for videos of Settings → Game controller -- the extension's own layouts and hold
buttons (lib/pad.js) -- and sent on to the player, with what it needs to do them; what a player has nothing for, said.

Run in a real Chromium against the Sluka extension's own modules.  Skipped where there is no Chrome and Playwright, or
no Sluka extension whole (SLUKA_EXTENSION_FULL).
"""

from __future__ import annotations

import functools
import http.server
import json
import threading
import time

import pytest

import test_engine_anki as base

playwright = base.playwright

PAGE = (
    base.PAGE
    .replace("const { KEY, STATUS } = await import('/ext/lib/constants.js');",
             "const { KEY, STATUS, DEFAULT_SETTINGS } = await import('/ext/lib/constants.js');")
    .replace("const tracked = async (fn) => fn();",
             "const tracked = async (fn) => fn();\n"
             "const kindOf = (p) => (p.key === 'bar' || p.key === 'vision' ? p.key : 'mpv');")
    .replace("globalThis.__engine = { headTools,", "globalThis.__engine = { padPress, DEFAULT_SETTINGS, headTools,")
)
assert "padPress, DEFAULT_SETTINGS" in PAGE and "const kindOf" in PAGE


class Site(base.Site):
    def do_GET(self):  # noqa: N802
        path = self.path.split("?", 1)[0]
        if path == "/test.html":
            return self._send(PAGE.replace("/*ENGINE*/", base.engine_part()).encode("utf-8"), "text/html; charset=utf-8")
        if path == "/padlayout.js":
            return self._send((base.APP / "web" / "padlayout.js").read_bytes(), "text/javascript")
        return super().do_GET()


@pytest.fixture(scope="module")
def page():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Site))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with playwright.sync_playwright() as p:
        chrome = p.chromium.launch(executable_path=base.CHROME, args=["--no-sandbox"])
        tab = chrome.new_page()
        tab.add_init_script(f"globalThis.__settings = {json.dumps(base.SETTINGS)};")
        tab.goto(f"http://127.0.0.1:{server.server_port}/test.html")
        tab.wait_for_function("() => globalThis.__ready || globalThis.__errors", timeout=20000)
        assert tab.evaluate("() => globalThis.__errors || null") is None
        yield tab
        chrome.close()
    server.shutdown()


def own(page, layout=None):
    """The app's own layout as Settings → Game controller keeps it (paddesk.js), or None for as it comes."""
    page.evaluate("(v) => globalThis.__setStore('slukaDesktopPad', v)", layout or {})
    page.wait_for_timeout(50)


def settings(page, pad=None, cc=None):
    """Sluka's settings with the extension's own controller layouts (as lib/settings.js merges them over what is saved)."""
    page.evaluate("""([pad, cc]) => {
      const d = structuredClone(globalThis.__engine.DEFAULT_SETTINGS);
      const merge = (a, b) => { for (const [k, v] of Object.entries(b || {})) a[k] = v && typeof v === 'object' && !Array.isArray(v) ? merge(a[k] || {}, v) : v; return a; };
      globalThis.__engine.setSettings({ ...globalThis.__settings, pad: merge(d.pad, pad), cc: merge(d.cc, cc) });
    }""", [pad or {}, cc or {}])


def presses(page, key, *steps):
    """Buttons down (+name), up (-name) and held (~name), in order, for player `key`; what the engine sent it."""
    return page.evaluate("""async ([key, steps]) => {
      const e = globalThis.__engine;
      const player = e.players.get(key) || { key };
      e.players.set(key, player);
      globalThis.__said.length = 0;
      for (const step of steps) {
        const button = step.slice(1);
        if (step[0] === '+') await e.padPress(player, { t: 'pad', button, down: true });
        else if (step[0] === '-') await e.padPress(player, { t: 'pad', button, down: false });
        else await e.padPress(player, { t: 'pad', button, down: true, repeat: true });
      }
      return globalThis.__said.filter(([k]) => k === key).map(([, m]) => m);
    }""", [key, list(steps)])


def acts(said):
    return [m.get("act") or ("say: " + m.get("text", "")) for m in said]


def test_the_apps_own_layout(page):
    settings(page)
    own(page)
    said = presses(page, "mpv:1", "+right", "-right", "+left", "-left", "+up", "-up", "+down", "-down",
                   "+east", "-east", "+west", "-west", "+south", "-south", "+north", "-north", "+zl", "-zl", "+zr", "-zr",
                   "+select", "-select", "+start", "-start", "+home", "-home", "+l", "-l")
    assert acts(said) == ["next", "prev", "videoKnown", "videoExit", "ccNext", "ccPrev", "playPause", "ccWordBig",
                          "cycleGrade", "ankiPick", "askWord", "say", "ccToggle", "ccAutoPause"]
    # R tapped alone: nothing.
    assert presses(page, "mpv:1", "+r", "-r") == []
    first = said[0]
    assert first == {"t": "pad", "act": "next", "button": "right", "big": False}
    assert said[2]["resume"] is True


def test_a_held_d_pad_repeats_and_what_does_once_does_not(page):
    settings(page)
    own(page)
    said = presses(page, "mpv:1", "+right", "~right", "~right", "-right", "+south", "~south", "-south")
    assert acts(said) == ["next", "next", "next", "playPause"]
    assert said[1]["repeat"] is True and "repeat" not in said[0]


def test_the_hold_buttons(page):
    settings(page)
    own(page)
    # R held: the known words, the panel's meanings, Ignore, the panel taller, the first dictionary, the AI check.
    said = presses(page, "mpv:1", "+r", "+right", "-right", "+left", "-left", "+down", "-down", "+up", "-up",
                   "+south", "-south", "+east", "-east", "+west", "-west", "+north", "-north", "-r")
    assert acts(said) == ["nextKnown", "prevKnown", "panelScrollDown", "panelScrollUp", "ignore", "panelTall",
                          "translate", "askWord"]
    assert said[2]["share"] == 0.5
    # L held: round the panel's buttons, press the one marked, Google Translate.
    said = presses(page, "mpv:1", "+l", "+down", "-down", "+up", "-up", "+right", "-right", "+east", "-east", "+north", "-north", "-l")
    assert acts(said) == ["panelNext", "panelPrev", "panelNext", "panelPress", "translateWord"]
    # A press of Sluka's own layout the players have nothing for is said so.
    own(page, {"video": {"r": "ccNextFrequent"}})
    said = presses(page, "mpv:1", "+r", "-r")
    assert acts(said) == ["say: Next line or sentence with a frequent word: not in mpv"]
    # Held too long, it was a hold after all, and does nothing.
    presses(page, "mpv:1", "+r")
    time.sleep(0.6)
    assert presses(page, "mpv:1", "-r") == []


def test_settings_say_what_each_button_does(page):
    settings(page, pad={"video": {"east": "level5"}, "panelStep": 30}, cc={"keyPopup": "big", "autoResume": False})
    own(page, {"video": {"east": "level2", "west": "ccEarlier", "right": "next", "up": "videoKnown"}})
    said = presses(page, "mpv:1", "+east", "-east", "+west", "-west", "+right", "-right", "+up", "-up", "+r", "+down", "-down", "-r")
    assert acts(said) == ["level2", "ccEarlier", "next", "videoKnown", "panelScrollDown"]
    assert said[1]["step"] == 0.25
    assert said[2]["big"] is True
    assert said[3]["resume"] is False
    assert said[4]["share"] == 0.3
    # Settings → Game controller turned off: nothing.
    settings(page, pad={"on": False})
    assert presses(page, "mpv:1", "+right", "-right") == []


def test_the_floating_subtitles_have_no_video(page):
    settings(page)
    own(page)
    said = presses(page, "bar", "+right", "-right", "+up", "-up", "+south", "-south", "+east", "-east")
    assert acts(said) == ["next", "videoKnown", "say: Play or pause the video: not on the floating subtitles",
                          "say: Next line (sentence by sentence: the next sentence): not on the floating subtitles"]
    # Held, the D-pad goes on; a button the player has nothing for is not said again and again.
    said = presses(page, "bar", "+r", "+left", "~left", "-left", "-r")
    assert acts(said) == ["prevKnown", "prevKnown"]
    own(page, {"video": {"left": "ccPeek"}})
    said = presses(page, "bar", "+left", "~left", "~left", "-left")
    assert acts(said) == ["say: Peek at a hidden or blurred line (sentence by sentence: the translation): not on the floating subtitles"]
