"""Sluka companion in the side panel (web/dock.js, 0.23.0): her moods as the panel opens and closes, her lines, and
her click, in a real Chromium, with a small pack of coloured frames (each animation its own colour, so what is drawn
tells which animation plays).  The app's side is dock-stub.js; her pack is served as companions.py serves it.
"""

from __future__ import annotations

import functools
import http.server
import json
import threading
import time

import pytest

import test_dock_page as D

playwright = pytest.importorskip("playwright.sync_api")
from PIL import Image, ImageDraw  # noqa: E402

ROOT = "sluka-desktop-dock"
COLOURS = {"idle": (40, 90, 220), "leave": (220, 40, 40), "interact": (40, 200, 80), "held": (230, 220, 40),
           "angry-idle": (240, 150, 20), "angry-leave": (150, 40, 200)}


def make_pack(folder):
    """A pack of discs, 300 x 400 (a disc in the middle, the rest see-through): each animation's colour its own."""
    anims = {}
    counts = {"idle": 1, "leave": 6, "interact": 4, "held": 2, "angry-idle": 1, "angry-leave": 6}
    for name, n in counts.items():
        (folder / name).mkdir(parents=True)
        frames = []
        for i in range(n):
            img = Image.new("RGBA", (300, 400), (0, 0, 0, 0))
            ImageDraw.Draw(img).ellipse((60, 120, 240, 380), fill=COLOURS[name] + (255,))
            rel = f"{name}/{i + 1:04d}.png"
            img.save(folder / rel)
            frames.append(rel)
        anims[name] = frames
    panel = {
        "kind": "sluka-panel", "format": 1, "name": "Test companion", "figure": {"width": 300, "height": 400},
        "animations": {"idle": {"fps": 24, "frames": anims["idle"]}, "leave": {"fps": 12, "frames": anims["leave"]},
                       "interact": {"fps": 20, "frames": anims["interact"]},
                       "interactHold": {"fps": 12, "frames": anims["held"]}},
        "moods": {"angry": {"animations": {"idle": {"fps": 24, "frames": anims["angry-idle"]},
                                           "leave": {"fps": 12, "frames": anims["angry-leave"]}}}},
        "interact": {"hold_ms": 1500, "back_fps": 40},
        "rules": {"fast_s": 2, "quick_s": 3, "calm_s": 6, "cooldown_s": 3, "idle_s": 600, "nudge_s": 600},
        "languages": ["en", "ja", "es"],
        "lines": {k: [{"text": f"{k} line", "voice": "", "texts": {"ja": f"{k}の台詞", "es": f"{k} línea"}, "voices": {},
                       "vol": 100}]
                  for k in ("greetings", "angry", "sulk", "forgive", "interact", "idle", "angryIdle", "taunt")},
        "look": {"volume": 100, "bubble": {"accent": "#e60f23"}},
    }
    panel["lines"]["idle"].append({"text": "idle line 2"})
    panel["lines"]["motivate"] = [{"text": "deadline line", "when": "goalUnmet"}, {"text": "motivate line"}]
    # her voice: a greeting with one, and a leave line
    import wave
    (folder / "voice").mkdir()
    for name in ("hello.wav", "bye.wav", "cross-bye.wav"):
        with wave.open(str(folder / "voice" / name), "wb") as w:
            w.setnchannels(1), w.setsampwidth(2), w.setframerate(8000), w.writeframes(b"\0\0" * 8000)
    panel["lines"]["greetings"][0]["voice"] = "voice/hello.wav"
    panel["lines"]["leave"] = [{"text": "bye", "voice": "voice/bye.wav", "texts": {}, "voices": {}, "vol": 50}]
    panel["lines"]["angryLeave"] = [{"text": "hmph", "voice": "voice/cross-bye.wav", "texts": {}, "voices": {}, "vol": 100}]
    (folder / "panel.json").write_text(json.dumps(panel), encoding="utf-8")


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    pack = tmp_path_factory.mktemp("companion")
    make_pack(pack)
    D.COMPANION_PACK = pack
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(D.Site))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    D.COMPANION_PACK = None


@pytest.fixture(scope="module")
def browser():
    with playwright.sync_playwright() as p:
        chrome = p.chromium.launch(executable_path=D.CHROME, args=["--no-sandbox"])
        yield chrome
        chrome.close()


def colour(page):
    """The colour drawn in her middle now, or None where nothing is."""
    got = page.evaluate(f"""() => {{
      const c = document.querySelector('{ROOT}').shadowRoot.querySelector('.comp canvas');
      if (!c || !c.width) return null;
      const d = c.getContext('2d').getImageData(Math.floor(c.width / 2), Math.floor(c.height * 0.62), 1, 1).data;
      return d[3] > 200 ? [d[0], d[1], d[2]] : null; }}""")
    if not got:
        return None
    return min(COLOURS, key=lambda k: sum((a - b) ** 2 for a, b in zip(COLOURS[k], got)))


def said(page):
    say = page.locator(f"{ROOT} .comp .say:not(.out)")
    say.wait_for(state="attached")
    page.wait_for_function(f"""() => {{ const s = document.querySelector('{ROOT}').shadowRoot.querySelector('.comp .say:not(.out)');
      return s && !s.querySelector('.ghost').textContent; }}""", timeout=5000)
    return say.locator(".tx").inner_text(), say.evaluate("s => s.classList.contains('from-left')")


def wait_colour(page, want, timeout=3.0):
    end = time.time() + timeout
    while time.time() < end:
        if colour(page) == want:
            return True
        time.sleep(0.03)
    return False


def toggle(page):
    page.locator(f"{ROOT} .handle").click()


def test_her_in_the_side_panel_her_line_and_her_click(browser, site):
    """She stands in the room above the buttons in place of Sluka's icon -- bottom-anchored on the buttons, at most 380 px tall -- and
    says a greeting in her bubble, typed out under her.  A click on the space beside her does nothing; on her own
    pixels, her interact animation, held (her interactHold looping), then played back, and she stands as before."""
    page, errors = D.open_page(browser, site, "?socialbtn=no&companion=on")
    page.evaluate("() => localStorage.clear()")
    D.open_side(page)
    canvas = page.locator(f"{ROOT} .room .comp canvas")
    canvas.wait_for()
    assert page.locator(f"{ROOT} .room .locked.hello").count() == 0
    assert wait_colour(page, "idle")
    box = canvas.bounding_box()
    room = page.locator(f"{ROOT} .room").bounding_box()
    assert box["height"] <= 380 and abs((room["y"] + room["height"]) - (box["y"] + box["height"])) < 2
    assert said(page) == ("greetings line", False)
    D.shot(page, "companion-calm")
    # Beside her (a see-through corner of her picture): nothing.
    canvas.click(position={"x": 4, "y": 4})
    time.sleep(0.3)
    assert colour(page) == "idle"
    # On her.
    canvas.click(position={"x": box["width"] / 2, "y": box["height"] * 0.62})
    assert wait_colour(page, "interact", 1)
    assert said(page)[0] == "interact line"
    assert colour(page) == "held"              # (held: her interactHold looping -- talking in the pose)
    assert wait_colour(page, "idle", 2.5)      # (and back)
    assert not errors, errors


def test_her_moods_angry_then_sulking_then_forgiving(browser, site):
    """Closed: her leave, the slide as long as it.  Opened again at once: angry -- her angry idle and an angry line --
    and closed, her angry leave.  Once more: she won't come out, only her bubble from the panel's left side; opened again
    within the cooldown, the same.  After it: herself again, with a line of forgiveness.  Her click only while calm."""
    page, errors = D.open_page(browser, site, "?socialbtn=no&companion=on")
    page.evaluate("() => localStorage.clear()")
    D.open_side(page)
    assert wait_colour(page, "idle")
    edge = page.locator(f"{ROOT} .edge")
    toggle(page)
    assert wait_colour(page, "leave", 0.4)
    assert edge.evaluate("e => e.style.transitionDuration") == "0.5s"       # (6 frames at 12 fps)
    time.sleep(0.6)
    # Opened again at once: angry.
    toggle(page)
    assert wait_colour(page, "angry-idle")
    assert said(page) == ("angry line", False)
    D.shot(page, "companion-angry")
    canvas = page.locator(f"{ROOT} .room .comp canvas")
    box = canvas.bounding_box()
    canvas.click(position={"x": box["width"] / 2, "y": box["height"] * 0.62})
    time.sleep(0.3)
    assert colour(page) == "angry-idle"       # (no click while angry)
    toggle(page)
    assert wait_colour(page, "angry-leave", 0.4)
    time.sleep(0.6)
    # Once more: her bubble alone, from the left.
    toggle(page)
    page.locator(f"{ROOT} .comp.gone").wait_for(state="attached")
    assert said(page) == ("sulk line", True)
    assert colour(page) is None
    # (Sluka's icon in the room, as without her, behind her bubble)
    icon = page.locator(f"{ROOT} .comp .comp-icon .sluka-icon")
    icon.wait_for()
    z = page.evaluate(f"""() => {{ const r = document.querySelector('{ROOT}').shadowRoot;
      return [getComputedStyle(r.querySelector('.comp .comp-icon')).zIndex, getComputedStyle(r.querySelector('.comp .say:not(.out)')).zIndex]; }}""")
    assert int(z[0]) < int(z[1])
    D.shot(page, "companion-sulking")
    toggle(page)
    time.sleep(0.4)
    toggle(page)
    assert said(page) == ("sulk line", True)
    toggle(page)
    time.sleep(3.2)                            # (the cooldown: 3 s here)
    toggle(page)
    assert wait_colour(page, "idle")
    assert said(page) == ("forgive line", False)
    assert page.locator(f"{ROOT} .comp .comp-icon").count() == 0
    D.shot(page, "companion-forgiving")
    assert not errors, errors


def test_a_normal_close_does_not_cross_her(browser, site):
    """Only a quick toggle crosses her: the panel open a while (longer than quick_s), closed, and opened again at once,
    she is calm, with a greeting; then closed quickly and opened again at once, angry."""
    page, errors = D.open_page(browser, site, "?socialbtn=no&companion=on")
    page.evaluate("() => localStorage.clear()")
    D.open_side(page)
    assert wait_colour(page, "idle")
    time.sleep(3.3)                            # (a while: longer than quick_s, 3 s here)
    toggle(page)
    time.sleep(0.6)
    toggle(page)
    assert wait_colour(page, "idle") and said(page)[0] == "greetings line"
    toggle(page)                               # (closed at once, opened again at once)
    time.sleep(0.6)
    toggle(page)
    assert wait_colour(page, "angry-idle") and said(page)[0] == "angry line"
    # stopped: left open a while, closed, opened again at once -- not a toggle: calm again
    time.sleep(3.3)
    toggle(page)
    time.sleep(0.6)
    toggle(page)
    assert wait_colour(page, "idle") and said(page)[0] == "greetings line"
    assert not errors, errors


def test_her_lines_in_japanese_and_calm_again_after_a_while(browser, site):
    """Her lines in Japanese where her settings say so (Settings → Appearance → Sluka companion, "Her lines in");
    angry, then left closed a while, calm again with a greeting."""
    page, errors = D.open_page(browser, site, "?socialbtn=no&companion=on&lang=ja")
    page.evaluate("() => localStorage.clear()")
    D.open_side(page)
    assert said(page)[0] == "greetingsの台詞"
    toggle(page)
    time.sleep(0.6)
    toggle(page)
    assert said(page)[0] == "angryの台詞" and wait_colour(page, "angry-idle")
    toggle(page)
    page.evaluate("() => { const m = JSON.parse(localStorage.getItem('sluka-desktop:companion'));"
                  " m.lastClose -= 7000; localStorage.setItem('sluka-desktop:companion', JSON.stringify(m)); }")
    toggle(page)
    assert wait_colour(page, "idle") and said(page)[0] == "greetingsの台詞"
    assert not errors, errors


def test_sluka_s_icon_without_her(browser, site):
    """Her pack switched off, or none: Sluka's icon in the room, as before."""
    for query in ("?socialbtn=no&companion=hidden", "?socialbtn=no&companion=none", "?socialbtn=no"):
        page, errors = D.open_page(browser, site, query)
        D.open_side(page)
        page.locator(f"{ROOT} .room .locked.hello").wait_for()
        time.sleep(0.3)
        assert page.locator(f"{ROOT} .room .comp").count() == 0, query
        assert not errors, errors


AUDIO_LOG = """
  globalThis.__voices = [];
  globalThis.Audio = class { constructor(src) { this.src = src; this.volume = 1; this.paused = true; this.ended = [];
      globalThis.__voices.push(this); }
    play() { this.paused = false; return Promise.resolve(); }
    pause() { this.paused = true; }
    addEventListener(kind, f) { if (kind === 'ended') this.ended.push(f); } };
"""


def test_her_leave_voice_cuts_off_what_she_was_saying(browser, site):
    """Closed while she says her greeting (its voice playing): the greeting's voice stops, and her leave line's voice
    plays, at its own volume, with no bubble; angry, her angry leave line's.  Opened again: the leave voice stops."""
    page, errors = D.open_page(browser, site, "?socialbtn=no&companion=on", init=AUDIO_LOG)
    page.evaluate("() => localStorage.clear()")
    D.open_side(page)
    page.wait_for_function("() => globalThis.__voices.some((a) => a.src.endsWith('/voice/hello.wav') && !a.paused)")
    toggle(page)
    page.wait_for_function("() => globalThis.__voices.some((a) => a.src.endsWith('/voice/bye.wav') && !a.paused)")
    got = page.evaluate("() => globalThis.__voices.map((a) => [a.src.split('/').pop(), a.paused, a.volume])")
    assert ["hello.wav", True, 1] in got and ["bye.wav", False, 0.5] in got
    assert page.locator(f"{ROOT} .comp .say:not(.out)").count() == 0
    time.sleep(0.6)
    toggle(page)
    page.wait_for_function("() => globalThis.__voices.find((a) => a.src.endsWith('/voice/bye.wav')).paused")
    assert wait_colour(page, "angry-idle")
    toggle(page)
    page.wait_for_function("() => globalThis.__voices.some((a) => a.src.endsWith('/voice/cross-bye.wav') && !a.paused)")
    assert not errors, errors



QUICK = """
  // (her idle lines and notifications sooner, for the test: the pack's rules made short as the page fetches it)
  const real = globalThis.fetch;
  globalThis.fetch = async (url, o) => {
    const answer = await real(url, o);
    if (!String(url).endsWith('/panel.json')) return answer;
    const p = await answer.json();
    p.rules.idle_s = 3; p.rules.nudge_s = 3;
    return new Response(JSON.stringify(p), { headers: { 'Content-Type': 'application/json' } });
  };
"""


def test_her_idle_lines_while_you_look_at_her(browser, site):
    """Looked at in the open panel: every idle_s, an idle line of hers, in turn (calm: idle; angry: angryIdle)."""
    page, errors = D.open_page(browser, site, "?socialbtn=no&companion=on", init=QUICK)
    page.evaluate("() => localStorage.clear()")
    D.open_side(page)
    assert said(page)[0] == "greetings line"
    seen = []
    for _ in range(2):
        page.wait_for_function(f"""(was) => {{ const s = document.querySelector('{ROOT}').shadowRoot.querySelector('.comp .say:not(.out) .tx');
          return s && s.textContent.startsWith('idle') && !document.querySelector('{ROOT}').shadowRoot.querySelector('.comp .say:not(.out) .ghost').textContent
            && s.textContent !== was; }}""", arg=seen[-1] if seen else "", timeout=12000)
        seen.append(said(page)[0])
    assert seen == ["idle line", "idle line 2"]
    assert not errors, errors


def test_her_notifications_from_the_panel_s_edge(browser, site):
    """Her notifications on, the panel closed: her bubble out from the panel's edge beside its handle, a motivating
    line first (one with no "when" -- today unknown here), then a taunting one, in turn; clicked, it goes.  Never while
    the panel is open."""
    page, errors = D.open_page(browser, site, "?socialbtn=no&companion=on&notify=1", init=QUICK)
    page.evaluate("() => localStorage.clear()")
    D.open_side(page)
    toggle(page)
    nudge = page.locator(f"{ROOT} .say.nudge:not(.out)")
    nudge.wait_for(timeout=15000)
    page.wait_for_function(f"() => !document.querySelector('{ROOT}').shadowRoot.querySelector('.say.nudge:not(.out) .ghost').textContent")
    assert nudge.locator(".tx").inner_text() == "motivate line" and nudge.get_attribute("data-kind") == "motivate"
    box, handle = nudge.bounding_box(), page.locator(f"{ROOT} .handle").bounding_box()
    assert box["x"] >= handle["x"] + handle["width"] and abs((box["y"] + box["height"] / 2) - (handle["y"] + handle["height"] / 2)) < 120
    nudge.click()
    page.wait_for_function(f"() => !document.querySelector('{ROOT}').shadowRoot.querySelector('.say.nudge:not(.out)')")
    nudge.wait_for(timeout=15000)
    assert nudge.get_attribute("data-kind") == "taunt"
    D.shot(page, "companion-nudge")
    # opened: it goes, and none come while open
    toggle(page)
    page.wait_for_function(f"() => !document.querySelector('{ROOT}').shadowRoot.querySelector('.say.nudge:not(.out)')")
    time.sleep(4)
    assert page.locator(f"{ROOT} .say.nudge:not(.out)").count() == 0
    assert not errors, errors


def test_no_notifications_unless_switched_on(browser, site):
    page, errors = D.open_page(browser, site, "?socialbtn=no&companion=on", init=QUICK)
    page.evaluate("() => localStorage.clear()")
    time.sleep(8)
    assert page.locator(f"{ROOT} .say.nudge").count() == 0
    assert not errors, errors



def test_her_lines_in_any_language_of_her_pack(browser, site):
    """Not only Japanese: her lines in whichever of her pack's languages is chosen (Spanish here); a line with none in
    it (her idle line 2), in her pack's own language."""
    page, errors = D.open_page(browser, site, "?socialbtn=no&companion=on&lang=es", init=QUICK)
    page.evaluate("() => localStorage.clear()")
    D.open_side(page)
    assert said(page)[0] == "greetings línea"
    say = page.locator(f"{ROOT} .comp .say:not(.out)")
    assert say.get_attribute("lang") == "es"
    page.wait_for_function(f"""() => {{ const s = document.querySelector('{ROOT}').shadowRoot.querySelector('.comp .say:not(.out) .tx');
      return s && s.textContent === 'idle línea'; }}""", timeout=12000)
    page.wait_for_function(f"""() => {{ const s = document.querySelector('{ROOT}').shadowRoot.querySelector('.comp .say:not(.out) .tx');
      return s && s.textContent === 'idle line 2'; }}""", timeout=12000)
    assert page.locator(f"{ROOT} .comp .say:not(.out)").get_attribute("lang") == "en"
    assert not errors, errors
