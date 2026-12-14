"""A theme pack on the word panels (0.23.0): the floating subtitles' (bar.html) and Sluka Vision's (vision.html) pages in a
real Chromium, with a pack put in by themes.py and served as the app serves it, played by theme-pack.js.

Skipped where there is no Chrome and Playwright to drive it.
"""

from __future__ import annotations

import functools
import http.server
import io
import json
import threading
import time
from pathlib import Path

import pytest

import test_bar_page as B
import test_vision_page as V

from sluka_desktop import themes

playwright = pytest.importorskip("playwright.sync_api")
PIL = pytest.importorskip("PIL.Image")
SHOTS = Path("/home/claude/verify/theme")

# The pack's CSS, as a studio theme's works: the pose asked for in --n-pose (the level pointed at, here), the figure in the
# panel's ::before by --n-body, the face over it in ::after (hidden while frames play), the corner bars on the level row.
CSS = """
.panel { --n-pose: n-pose-main; --n-body: var(--n-body-main); --n-body-main: url("img/main-body.png");
  --n-body-book: url("img/book-body.png"); background: rgb(11, 11, 13) !important; color: #fff; padding-left: 90px !important;
  min-width: 420px !important; overflow: visible !important; }
.panel:has(.levels [data-set="3"]:hover) { --n-pose: n-pose-book; --n-body: var(--n-body-book); }
.panel:not([data-small])::before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 84px;
  background: var(--n-body) center / contain no-repeat; pointer-events: none; }
.panel:not([data-small])::after { content: ""; position: absolute; left: 0; top: 0; width: 84px; height: 40px;
  background-image: url("img/face.png"); pointer-events: none; }
.panel.n-playing::after { background-image: none !important; }
.panel:not([data-small]) > .levels::after { content: ""; position: absolute; inset: -34px; pointer-events: none;
  background: url("img/corner.png") no-repeat 100% 0 / 40px 40px; animation: corner-in 300ms both; }
@keyframes corner-in { from { opacity: 0; } to { opacity: 1; } }
.panel .defs li { color: rgb(201, 202, 203) !important; }
"""


def png(colour, size=(48, 115)) -> bytes:
    data = io.BytesIO()
    PIL.new("RGB", size, colour).save(data, "PNG")
    return data.getvalue()


def make_pack(folder: Path, appearing=True, fps=60) -> Path:
    img = folder / "img"
    img.mkdir(parents=True, exist_ok=True)
    names = {"main-body": (90, 90, 90), "book-body": (0, 90, 0), "face": (255, 255, 255), "corner": (230, 15, 35)}
    for i in range(3):
        names[f"main-enter-{i}"] = (200, 0, 10 * i)
    for i in range(4):
        names[f"book-enter-{i}"] = (0, 200, 10 * i)
    for i in range(2):
        names[f"main-wave-{i}"] = (0, 0, 200 + 10 * i)
        names[f"main-appear-{i}"] = (200, 200, 10 * i)
    for name, colour in names.items():
        (img / f"{name}.png").write_bytes(png(colour))
    states = [{"id": "wave", "name": "Wave", "when": "timer", "seconds": 1, "fps": fps, "frames": ["img/main-wave-0.png", "img/main-wave-1.png"]}]
    if appearing:
        states.append({"id": "appear", "name": "Appearing", "when": "open", "seconds": 12, "fps": fps,
                       "frames": ["img/main-appear-0.png", "img/main-appear-1.png"]})
    book_enter = [f"img/book-enter-{i}.png" for i in range(4)]
    pack = {"format": 2, "name": "Test pack", "css": "theme.css", "sequences": {"fps": fps, "poses": {
        "main": {"rest": "img/main-body.png", "enter": [f"img/main-enter-{i}.png" for i in range(3)], "leave": [],
                 "speeds": {"enter": fps}, "states": states},
        "book": {"rest": "img/book-body.png", "enter": book_enter, "leave": book_enter[::-1], "speeds": {"enter": fps, "leave": fps},
                 "states": []}}}}
    (folder / "pack.json").write_text(json.dumps(pack))
    (folder / "theme.css").write_text(CSS)
    (folder / "player.js").write_text("globalThis.__packScriptRan = true;")
    return folder


class Served:
    themes: themes.Themes | None = None


def theme_files(handler, path):
    """/__sluka__/theme/...: the pack's files, as the app's host serves them (themes.py)."""
    if not path.startswith("/__sluka__/theme/") or Served.themes is None:
        return False
    got = Served.themes.serve(path[len("/__sluka__/theme/"):], None)
    if got.status != 200:
        handler.send_error(404)
        return True
    handler._send(Path(got.file[0]).read_bytes(), got.content_type)
    return True


class BarSite(B.Site):
    def do_GET(self):  # noqa: N802
        if not theme_files(self, self.path.split("?", 1)[0]):
            super().do_GET()


class VisionSite(V.Site):
    def do_GET(self):  # noqa: N802
        if not theme_files(self, self.path.split("?", 1)[0]):
            super().do_GET()


def serve(cls):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(cls))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}"


@pytest.fixture(scope="module")
def sites():
    a, bar_site = serve(BarSite)
    b, vision_site = serve(VisionSite)
    yield bar_site, vision_site
    a.shutdown()
    b.shutdown()


@pytest.fixture(scope="module")
def browser():
    with playwright.sync_playwright() as p:
        chrome = p.chromium.launch(executable_path=B.CHROME, args=["--no-sandbox"])
        yield chrome
        chrome.close()


@pytest.fixture
def pack(tmp_path):
    t = themes.Themes(tmp_path / "data")
    state = t.put_folder(str(make_pack(tmp_path / "packs" / "test")))
    Served.themes = t
    yield t, state
    Served.themes = None


RECORD = """() => {
  const panel = document.getElementById('panel');
  const seen = (globalThis.__seen = []);
  let last = '';
  const rec = () => {
    // (what her figure's canvas shows: its picture, and whether a clip plays)
    const v = ((panel.querySelector(':scope > .n-figure')?.dataset.frame || '').match(/img\\/([a-z0-9-]+)\\.png/) || [, 'none'])[1];
    const now = v + (panel.classList.contains('n-playing') ? '' : ':rest');
    if (now !== last) { seen.push(now); last = now; }
    requestAnimationFrame(rec);
  };
  rec();
}"""


def open_bar(browser, site, state, popup_css=None):
    context = browser.new_context(viewport={"width": 1536, "height": 864}, device_scale_factor=1.25)
    context.add_init_script("globalThis.__themeState = " + json.dumps(state))
    if popup_css:
        context.add_init_script("globalThis.__popupCss = " + json.dumps(popup_css))
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"{site}/test.html")
    page.wait_for_function("() => !document.getElementById('bar').hidden && globalThis.__shapes.length > 0")
    page.wait_for_function("() => document.getElementById('pack-style')")
    return page, errors


def frames(page):
    """What her figure showed, in order (before it was first drawn: left out)."""
    return [f for f in page.evaluate("() => globalThis.__seen") if f != "none:rest"]


def from_(seen, first):
    return seen[seen.index(first):] if first in seen else seen


def test_a_pack_on_the_floating_subtitles(browser, sites, pack):
    """The pack's CSS on the panel and the card (kept to them), Sluka's popup style not under it; the card the panel's
    preview, her in it (0.23.0); her appearing as the panel opens, then entering her pose; each change of
    pose played -- the pose she was in leaves, to its end, then the one asked for enters -- every frame in its order,
    none skipped, drawn on her own canvas where the CSS puts her (never a picture swapped in the CSS, which shows nothing
    for a moment while the engine decodes it: 0.23.0), her face away while they play; her state animation when due; the
    pack's scripts never run."""
    t, state = pack
    page, errors = open_bar(browser, sites[0], state, popup_css=".panel { outline: 3px solid rgb(4, 5, 6) !important; }")
    sheet = page.evaluate("() => document.getElementById('pack-style').textContent")
    assert "@scope (body) to (:scope > :not(#popup))" in sheet and f"{state['base']}img/main-body.png" in sheet
    assert page.evaluate("() => document.getElementById('popup-style')?.textContent || ''") == ""   # (a whole theme)
    B.say_line(page)
    # The card: the panel's preview (0.23.0) -- the word, its standing, its meanings; her figure drawn and played.
    page.locator(".cc .w", has_text="運命").hover()
    page.wait_for_selector("#card:not([hidden])")
    card = page.locator("#card")
    assert "panel" in card.get_attribute("class") and card.get_attribute("data-preview") == ""
    page.wait_for_function("() => document.querySelector('#card > canvas.n-figure')?.dataset.frame", timeout=8000)
    assert [c for c in page.eval_on_selector_all("#card > *", "els => els.map(e => e.className)") if c != "n-figure"] == ["ph head", "sub", "body"]
    assert page.locator("#card .keys, #card .close, #card .levels, #card .say, #card .n-talk-key").count() == 0
    assert page.eval_on_selector("#card .defs li", "n => getComputedStyle(n).color") == "rgb(201, 202, 203)"
    assert "appear" not in page.eval_on_selector("#card > canvas.n-figure", "c => c.dataset.frame")   # (no appearing in a preview)
    SHOTS.mkdir(parents=True, exist_ok=True)
    # The panel: she appears, then enters her pose, then rests.
    page.evaluate(RECORD)
    page.locator(".cc .w", has_text="運命").click()
    page.wait_for_selector("#panel:not([hidden])")
    page.wait_for_function("() => globalThis.__seen.includes('main-enter-2') && globalThis.__seen.at(-1) === 'main-body:rest'", timeout=10000)
    assert from_(frames(page), "main-appear-0") == ["main-appear-0", "main-appear-1", "main-enter-0", "main-enter-1", "main-enter-2", "main-body:rest"]
    assert page.eval_on_selector("#panel", "n => getComputedStyle(n).outlineStyle") == "none"
    # Her figure: the canvas where the CSS's ::before is, the CSS's own picture of her not drawn under it.
    fig = page.locator("#panel > canvas.n-figure")
    assert fig.count() == 1 and fig.get_attribute("aria-hidden") == "true"
    before = page.eval_on_selector("#panel", "n => { const s = getComputedStyle(n, '::before'); return [s.left, s.top, s.width, s.height, s.backgroundImage]; }")
    drawn = fig.evaluate("c => { const s = getComputedStyle(c); return [s.left, s.top, s.width, s.height, s.position, s.pointerEvents]; }")
    assert drawn[:4] == before[:4] and drawn[4:] == ["absolute", "none"]
    assert before[4] == "none"
    # The pose asked for changes (level 3 pointed at): main has no leaving, book enters; back, book leaves, main enters.
    page.evaluate("() => { globalThis.__seen.length = 0; }")
    levels = page.locator("#panel .levels")
    row = levels.element_handle()
    page.locator("#panel .levels button[data-set='3']").hover()
    page.wait_for_function("() => globalThis.__seen.includes('book-enter-3') && globalThis.__seen.at(-1) === 'book-body:rest'", timeout=10000)
    assert frames(page) == ["book-enter-0", "book-enter-1", "book-enter-2", "book-enter-3", "book-body:rest"]
    # (drawn as the CSS would lay it: 84 px wide box, the 48 x 115 picture contained, centred)
    pixel = fig.evaluate("c => { const g = c.getContext('2d'); const x = Math.round(c.width / 2), y = Math.round(c.height / 2); return [...g.getImageData(x, y, 1, 1).data]; }")
    assert pixel[:3] == [0, 90, 0] and pixel[3] == 255
    page.evaluate("() => { globalThis.__seen.length = 0; }")
    page.mouse.move(40, 40)
    page.wait_for_function("() => globalThis.__seen.includes('main-enter-2') && globalThis.__seen.at(-1) === 'main-body:rest'", timeout=10000)
    assert frames(page) == ["book-enter-3", "book-enter-2", "book-enter-1", "book-enter-0", "main-enter-0", "main-enter-1",
                            "main-enter-2", "main-body:rest"]
    # Her face away while frames play (the pack's rule, and the app's own besides).
    assert "n-playing" not in page.locator("#panel").get_attribute("class")
    # At rest: her state animation, every second here.
    page.evaluate("() => { globalThis.__seen.length = 0; }")
    page.wait_for_function("() => globalThis.__seen.includes('main-wave-1') && globalThis.__seen.at(-1) === 'main-body:rest'", timeout=6000)
    assert frames(page)[:3] == ["main-wave-0", "main-wave-1", "main-body:rest"]
    # A level clicked: the panel made anew, its level row kept (the corner bars on it do not come in again).
    page.locator("#panel .levels button[data-set='3']").click()
    page.wait_for_function("() => document.querySelector('#panel .levels [data-set=\"3\"][data-active]')")
    assert levels.element_handle().evaluate("(n, old) => n === old", row)
    # The window's shape and the panel's place leave room for what the theme draws past the panel (its corner bars).
    box = page.locator("#panel").bounding_box()
    line = page.locator("#cc").bounding_box()
    assert box["y"] + box["height"] + 34 <= line["y"]
    shape = B.last_shape(page)
    assert any(r[0] <= box["x"] - 34 and r[1] <= box["y"] - 34 and r[0] + r[2] >= box["x"] + box["width"] + 34
               and r[1] + r[3] >= box["y"] + box["height"] + 34 for r in shape["rects"])
    page.screenshot(path=str(SHOTS / "test-pack-panel.png"))
    assert page.evaluate("() => globalThis.__packScriptRan") is None
    assert not errors, errors


def test_a_pack_taken_away_and_put_in_while_shown(browser, sites, pack):
    """Put in or taken away while the page shows (the app says so): the panel takes it, or goes back to as it was --
    Sluka's popup style under it again, her canvas gone; nothing left of the pack."""
    t, state = pack
    page, errors = open_bar(browser, sites[0], state, popup_css=".panel { outline: 3px solid rgb(4, 5, 6) !important; }")
    B.say_line(page)
    page.locator(".cc .w", has_text="運命").click()
    page.wait_for_selector("#panel:not([hidden])")
    page.evaluate("() => { globalThis.__themeState = { on: false }; globalThis.__push({ t: 'theme' }); }")
    page.wait_for_function("() => !document.getElementById('pack-style')?.isConnected")
    assert page.eval_on_selector("#panel", "n => getComputedStyle(n).outlineStyle") == "solid"
    assert page.locator("#panel .n-figure").count() == 0 and "n-drawn" not in page.locator("#panel").get_attribute("class")
    assert page.eval_on_selector("#panel", "n => getComputedStyle(n, '::before').content") in ("none", "normal")
    page.keyboard.press("Escape")
    page.locator(".cc .w", has_text="出会い").hover()
    page.wait_for_selector("#card:not([hidden])")
    assert "panel" not in page.locator("#card").get_attribute("class") and page.locator("#card .top .hw").count() == 1
    assert page.locator("#card .n-figure").count() == 0
    # And in again.
    page.evaluate("(s) => { globalThis.__themeState = s; globalThis.__push({ t: 'theme' }); }", state)
    page.wait_for_function("() => document.getElementById('pack-style')?.isConnected")
    page.wait_for_function("() => document.getElementById('card').classList.contains('panel')")
    assert page.locator("#card .ph .word").count() == 1
    assert page.evaluate("() => document.getElementById('popup-style')?.textContent || ''") == ""
    assert not errors, errors


def test_a_pack_without_animations(browser, sites, tmp_path):
    """A pack of format 1 (pictures, no animations): its CSS alone, and nothing played."""
    folder = make_pack(tmp_path / "flat")
    data = json.loads((folder / "pack.json").read_text())
    data.pop("sequences")
    data["format"] = 1
    (folder / "pack.json").write_text(json.dumps(data))
    t = themes.Themes(tmp_path / "d")
    state = t.put_folder(str(folder))
    Served.themes = t
    try:
        page, errors = open_bar(browser, sites[0], state)
        B.say_line(page)
        page.evaluate(RECORD)
        page.locator(".cc .w", has_text="運命").click()
        page.wait_for_selector("#panel:not([hidden])")
        page.locator("#panel .levels button[data-set='3']").hover()
        time.sleep(0.6)
        assert page.evaluate("() => globalThis.__seen") == ["none:rest"] and page.locator("#panel .n-figure").count() == 0
        assert page.eval_on_selector("#panel", "n => getComputedStyle(n, '::before').backgroundImage").endswith('img/book-body.png")')
        assert not errors, errors
    finally:
        Served.themes = None


def test_a_pack_on_sluka_vision(browser, sites, pack):
    """Sluka Vision's panel and card take the pack as the floating subtitles' do: the card its preview, the panel played."""
    t, state = pack
    context = browser.new_context(viewport={"width": 1260, "height": 679})
    context.add_init_script("globalThis.__themeState = " + json.dumps(state))
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"{sites[1]}/test.html")
    page.wait_for_function("() => globalThis.__shapes.length > 0 && globalThis.__calls.some(([n, b]) => n === 'vision/say' && b.msg.t === 'hello')")
    page.wait_for_function("() => document.getElementById('pack-style')")
    V.show(page)
    page.locator(".vw[data-i='2']").first.hover()
    page.wait_for_selector("#card:not([hidden])")
    assert "panel" in page.locator("#card").get_attribute("class") and page.locator("#card .ph .word").count() == 1
    page.evaluate(RECORD)
    page.locator(".vw[data-i='2']").first.click()
    page.wait_for_selector("#panel:not([hidden])")
    page.wait_for_function("() => globalThis.__seen.includes('main-enter-2') && globalThis.__seen.at(-1) === 'main-body:rest'", timeout=10000)
    assert from_(frames(page), "main-appear-0") == ["main-appear-0", "main-appear-1", "main-enter-0", "main-enter-1", "main-enter-2", "main-body:rest"]
    shape = page.evaluate("() => globalThis.__shapes.at(-1)")
    box = page.locator("#panel").bounding_box()
    assert any(r[0] <= box["x"] - 34 and r[0] + r[2] >= box["x"] + box["width"] + 34 for r in shape["rects"])
    page.screenshot(path=str(SHOTS / "test-pack-vision.png"))
    assert not errors, errors


# ---- her talk display (0.23.0, theme-talk.js)

TALK_CSS = """
.panel:not([data-small]) { --n-wipe-switch: 250; --n-wipe-end: 520; }
.panel > .n-talk-key { position: absolute; left: 8px; bottom: 8px; width: 30px; height: 30px; z-index: 8; }
.panel > .n-talk-box[hidden] { display: none; }
.panel > .n-talk-over { display: none; }
.panel.n-talk > :not(.n-talk-key):not(.n-talk-box):not(.n-talk-over):not(.n-talk-wipe) { display: none !important; }
.panel.n-talk:not([data-small]) { min-height: 320px !important; }
.panel > .n-talk-box { position: relative; min-height: 300px; }
.panel.n-gone::before, .panel.n-gone::after { opacity: 0 !important; }
.panel > .n-talk-wipe { position: absolute; inset: 0; z-index: 30; overflow: hidden; pointer-events: none; }
.n-talk-wipe > .n-set { position: absolute; inset: -62%; }
.panel > .n-talk-wipe { --n-thick: 22px; --n-gap: 7px; }
.n-talk-wipe .n-bar { position: absolute; left: 0; right: 0; height: var(--n-thick); background: #fff; }
.panel.n-talk.n-big:not([data-small]) { width: min(var(--n-talk-w, 720px), calc(100vw - 24px)) !important; min-width: 0 !important;
  max-width: none !important; padding: 0 !important; }
.panel.n-talk.n-big::before, .panel.n-talk.n-big::after { display: none !important; }
.panel.n-big > .n-talk-box.n-stage { aspect-ratio: 5 / 4; min-height: 0; display: block; overflow: hidden; }
.n-stage > .n-her { position: absolute; left: 50%; top: 2%; height: var(--n-her-h, 112%); transform: translateX(-50%); }
.n-stage > .n-her-say { position: absolute; left: 67%; top: 7%; max-width: 30%; }
.n-stage > .n-her-say[hidden] { display: none; }
.n-stage > .n-opts { position: absolute; inset: 0; pointer-events: none; }
.n-stage .n-opt { position: absolute; left: var(--x); bottom: var(--y); pointer-events: auto; transform: translateX(-50%); }
.n-stage > .n-opts.n-away .n-opt { pointer-events: none; }
.n-stage .n-off { visibility: hidden; }
"""

ANSWER = "You read {read} words today, and learned {learned}; {cards} cards."


def talk_pack(folder: Path, big: bool) -> Path:
    make_pack(folder)
    data = json.loads((folder / "pack.json").read_text())
    (folder / "voice").mkdir(exist_ok=True)
    (folder / "voice" / "hello.wav").write_bytes(b"RIFF" + b"\0" * 40)
    options = [
        {"id": "o1", "ask": "How much did I read today?", "face": "happy", "play": "Wave", "goto": "",
         "answers": [{"text": ANSWER, "voice": "hello.wav"}]},
        {"id": "o2", "ask": "Tell me something", "face": "thinking", "play": "", "goto": "",
         "answers": [{"text": "One fact.", "voice": ""}, {"text": "Another fact.", "voice": ""}]},
        {"id": "o3", "ask": "Today?", "face": "", "play": "", "goto": "today", "answers": []},
        {"id": "o4", "ask": "Four", "face": "", "play": "", "goto": "", "answers": [{"text": "4", "voice": ""}]},
        {"id": "o5", "ask": "Five", "face": "", "play": "", "goto": "", "answers": [{"text": "5", "voice": ""}]},
    ]
    talk = {"greeting": "What shall we talk about?", "options": options,
            "sets": [{"id": "today", "name": "Today", "options": [{"id": "t1", "ask": "Cards?", "face": "", "play": "", "goto": "",
                                                                   "answers": [{"text": "{cards} cards.", "voice": ""}]}]}],
            "look": {"open": "slide", "ambient": "none", "size": 100, "fit": 112}, "side": "left", "style": ""}
    if big:
        img = folder / "img"
        for name, colour in {"her-body": (120, 0, 120), "her-face": (250, 250, 0), "her-blink": (0, 0, 0),
                             "her-talk": (255, 0, 0), "her-idle-0": (0, 120, 120), "her-idle-1": (0, 140, 140),
                             "her-bye-0": (10, 10, 10), "her-hi-0": (200, 200, 200)}.items():
            (img / f"{name}.png").write_bytes(png(colour, (90, 116)))
        talk["her"] = {"w": 896, "h": 1152, "body": "img/her-body.png", "faces": {"neutral": "img/her-face.png"},
                       "talk": {"neutral": "img/her-talk.png"}, "blink": "img/her-blink.png", "anims": [
                           {"id": "idle", "name": "wind idle", "when": "timer", "seconds": 1, "fps": 30, "frames": ["img/her-idle-0.png", "img/her-idle-1.png"]},
                           {"id": "bye", "name": "Disappearing", "when": "ask", "seconds": 12, "fps": 30, "frames": ["img/her-bye-0.png"]},
                           {"id": "hi", "name": "Appearing", "when": "ask", "seconds": 12, "fps": 30, "frames": ["img/her-hi-0.png"]}]}
    data["talk"] = talk
    (folder / "pack.json").write_text(json.dumps(data))
    (folder / "theme.css").write_text(CSS + TALK_CSS)
    (folder / "talk.js").write_text("globalThis.__packScriptRan = true;")
    return folder


@pytest.fixture
def talking(tmp_path, request):
    t = themes.Themes(tmp_path / "data")
    state = t.put_folder(str(talk_pack(tmp_path / "packs" / "talk", big=request.param)))
    Served.themes = t
    yield t, state
    Served.themes = None


def open_talk(browser, site, state):
    page, errors = open_bar(browser, site, state)
    page.add_init_script("")  # (nothing more before the page)
    page.evaluate("""() => { globalThis.__voices = []; const A = globalThis.Audio;
      globalThis.Audio = function (src) { globalThis.__voices.push(src); return { play: () => Promise.resolve(), pause() {},
        addEventListener() {} }; }; }""")
    B.say_line(page)
    page.locator(".cc .w", has_text="運命").click()
    page.wait_for_selector("#panel:not([hidden])")
    page.locator("#panel > .n-talk-key").wait_for()
    return page, errors


@pytest.mark.parametrize("talking", [False], indirect=True)
def test_her_talk_display_the_small_one(browser, sites, talking):
    """The round button at her feet; pressed, the bars cross the panel (the theme's), the word goes and she stays,
    her greeting said; a thing asked, she answers -- {read}, {learned} and {cards} today's numbers, its voice played,
    her face and mouth the CSS's while she speaks; pressed again, the word is back.  The panel closed while talking:
    the word, next time.  The pack's talk.js never run."""
    t, state = talking
    page, errors = open_talk(browser, sites[0], state)
    key = page.locator("#panel > .n-talk-key")
    assert key.get_attribute("aria-pressed") == "false" and key.get_attribute("data-side") == "left"
    key.click()
    page.wait_for_selector("#panel > .n-talk-wipe")
    assert page.locator("#panel > .n-talk-wipe > .n-set").count() == 3
    assert page.locator("#panel > .n-talk-wipe > .n-set").first.locator(".n-bar").count() >= 6
    page.wait_for_function("() => document.getElementById('panel').classList.contains('n-talk')")
    page.wait_for_function("() => !document.querySelector('#panel > .n-talk-wipe')", timeout=5000)
    assert key.get_attribute("aria-pressed") == "true"
    assert page.locator("#panel > .ph").is_hidden() and page.locator("#panel > .levels").is_hidden()
    assert page.locator("#panel .n-talk-log .n-talk-her").inner_text() == "What shall we talk about?"
    # Her standing figure stays beside it.
    assert page.locator("#panel > .n-figure").is_visible()
    asks = page.locator("#panel .n-talk-asks .n-talk-ask")
    assert asks.count() == 5
    asks.first.click()
    page.wait_for_function("() => document.querySelectorAll('#panel .n-talk-log .n-talk-her').length === 2")
    lines = page.locator("#panel .n-talk-log .n-talk-line").all_inner_texts()
    assert lines[1:] == ["How much did I read today?", "You read 1,240 words today, and learned 18; 65 cards."]
    assert page.evaluate("() => globalThis.__voices").pop().endswith(f"{state['base']}voice/hello.wav")
    style = page.locator("#panel").get_attribute("style")
    assert "--n-face: var(--n-face-happy)" in style and "--n-speak: n-speak-0" in style
    # Never the same answer twice running, where there are two.
    for _ in range(4):
        asks.nth(1).click()
        time.sleep(0.05)
    hers = page.locator("#panel .n-talk-log .n-talk-her").all_inner_texts()[-4:]
    assert all(a != b for a, b in zip(hers, hers[1:]))
    # Back to the word.
    key.click()
    page.wait_for_function("() => !document.getElementById('panel').classList.contains('n-talk')", timeout=5000)
    page.wait_for_function("() => !document.querySelector('#panel > .n-talk-wipe')", timeout=5000)
    assert page.locator("#panel > .ph").is_visible() and key.get_attribute("aria-pressed") == "false"
    # Talking, then the panel closed and opened again: the word.
    key.click()
    page.wait_for_function("() => document.getElementById('panel').classList.contains('n-talk')")
    page.keyboard.press("Escape")
    page.wait_for_selector("#panel[hidden]", state="attached")
    page.locator(".cc .w", has_text="運命").click()
    page.wait_for_selector("#panel:not([hidden])")
    time.sleep(0.3)
    assert "n-talk" not in page.locator("#panel").get_attribute("class")
    assert page.locator("#panel > .n-talk-key").count() == 1 and page.locator("#panel > .ph").is_visible()
    assert page.evaluate("() => globalThis.__packScriptRan") is None
    assert not errors, errors


@pytest.mark.parametrize("talking", [True], indirect=True)
def test_her_talk_display_the_large_one(browser, sites, talking):
    """With a pose of hers for it: the panel grows (720 px), she stands big in its middle -- drawn on her own canvas,
    her face, eyes and mouth over her, her animations played -- her greeting typed beside her, then the things to say
    in an arc, four at a time with "more…"; a branch's own, with "main topics"; an answer typed, and anything pressed
    then brings the main topics back.  The window's shape takes in the larger panel."""
    t, state = talking
    page, errors = open_talk(browser, sites[0], state)
    page.locator("#panel > .n-talk-key").click()
    page.wait_for_function("() => document.getElementById('panel').classList.contains('n-big')", timeout=5000)
    box = page.locator("#panel > .n-talk-box.n-stage")
    box.wait_for(state="visible")
    assert round(page.locator("#panel").bounding_box()["width"]) == 720
    say = box.locator(".n-her-say")
    page.wait_for_function("() => document.querySelector('#panel .n-her-say b .n-on')?.textContent === 'What shall we talk about?'", timeout=6000)
    # Then the things to say: four, and more…
    page.wait_for_function("() => document.querySelectorAll('#panel .n-opts .n-opt').length === 5", timeout=6000)
    opts = box.locator(".n-opts .n-opt")
    assert opts.nth(4).get_attribute("class") == "n-opt n-opt-more"
    assert [opts.nth(i).get_attribute("data-shape") for i in range(5)] == ["0", "1", "2", "3", "0"]
    assert opts.first.evaluate("b => b.style.getPropertyValue('--x')") == "20.4%"
    page.wait_for_function("() => document.querySelector('#panel .n-opts .n-opt-more b .n-on')?.textContent === 'more…'", timeout=6000)
    # Her figure: her body, her face over it, drawn.
    fig = box.locator(".n-her > canvas.n-her-figure")
    page.wait_for_function("() => document.querySelector('#panel .n-her-figure')?.dataset.frame", timeout=6000)
    pixel = fig.evaluate("c => [...c.getContext('2d').getImageData(Math.round(c.width / 2), Math.round(c.height / 2), 1, 1).data]")
    assert pixel[3] == 255
    # Her idle animation, every second here.
    page.wait_for_function("() => /her-idle/.test(document.querySelector('#panel .n-her-figure').dataset.frame)", timeout=6000)
    # More: the fifth; a branch: its own and "main topics".
    opts.nth(4).click()
    page.wait_for_function("() => [...document.querySelectorAll('#panel .n-opts .n-opt b')].map((b) => b.textContent).join('|').includes('Five')", timeout=6000)
    texts = lambda: page.evaluate("() => [...document.querySelectorAll('#panel .n-opts .n-opt')].map((b) => b.querySelector('b').textContent)")
    page.wait_for_function("() => [...document.querySelectorAll('#panel .n-opts .n-opt b .n-on')].every((s) => !s.nextSibling?.textContent)", timeout=6000)
    assert texts() == ["Five", "more…"]
    opts.nth(1).click()
    page.wait_for_function("() => document.querySelectorAll('#panel .n-opts .n-opt').length === 5", timeout=6000)
    page.wait_for_function("() => [...document.querySelectorAll('#panel .n-opts .n-opt b .n-on')].every((s) => !s.nextSibling?.textContent)", timeout=6000)
    opts.nth(2).click()   # Today?
    page.wait_for_function("() => document.querySelector('#panel .n-opts .n-opt-back')", timeout=6000)
    page.wait_for_function("() => [...document.querySelectorAll('#panel .n-opts .n-opt b .n-on')].every((s) => !s.nextSibling?.textContent)", timeout=6000)
    assert texts() == ["Cards?", "main topics"]
    opts.first.click()
    page.wait_for_function("() => document.querySelector('#panel .n-her-say b .n-on')?.textContent === '65 cards.'", timeout=6000)
    assert "n-away" in box.locator(".n-opts").get_attribute("class")
    # Said: anything pressed brings the main topics back.
    time.sleep(0.2)
    box.click(position={"x": 30, "y": 30})
    page.wait_for_function("() => document.querySelectorAll('#panel .n-opts .n-opt').length === 5 && !document.querySelector('#panel .n-opts.n-away')", timeout=6000)
    assert say.is_hidden()
    # The window's shape takes in the panel as it is now.
    page.wait_for_timeout(300)
    p = page.locator("#panel").bounding_box()
    shape = B.last_shape(page)
    assert any(r[0] <= p["x"] and r[0] + r[2] >= p["x"] + p["width"] and r[1] <= p["y"] and r[1] + r[3] >= p["y"] + p["height"]
               for r in shape["rects"])
    page.screenshot(path=str(SHOTS / "test-pack-talk-big.png"))
    # Back to the word.
    page.locator("#panel > .n-talk-key").click()
    page.wait_for_function("() => !document.getElementById('panel').classList.contains('n-big')", timeout=6000)
    assert page.locator("#panel").evaluate("n => n.style.getPropertyValue('--n-talk-w')") == ""
    assert not errors, errors


@pytest.mark.parametrize("talking", [False], indirect=True)
def test_her_talk_display_on_sluka_vision(browser, sites, talking):
    """Sluka Vision's panel has her talk display as the floating subtitles' has, today's numbers and all."""
    t, state = talking
    context = browser.new_context(viewport={"width": 1260, "height": 679})
    context.add_init_script("globalThis.__themeState = " + json.dumps(state))
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"{sites[1]}/test.html")
    page.wait_for_function("() => globalThis.__shapes.length > 0 && globalThis.__calls.some(([n, b]) => n === 'vision/say' && b.msg.t === 'hello')")
    page.wait_for_function("() => document.getElementById('pack-style')")
    page.evaluate("() => { globalThis.Audio = function () { return { play: () => Promise.resolve(), pause() {}, addEventListener() {} }; }; }")
    V.show(page)
    page.locator(".vw[data-i='2']").first.click()
    page.wait_for_selector("#panel:not([hidden])")
    page.locator("#panel > .n-talk-key").click()
    page.wait_for_function("() => document.getElementById('panel').classList.contains('n-talk')", timeout=5000)
    page.locator("#panel .n-talk-asks .n-talk-ask").first.click()
    page.wait_for_function("() => document.querySelectorAll('#panel .n-talk-log .n-talk-her').length === 2", timeout=5000)
    assert page.locator("#panel .n-talk-log .n-talk-her").last.inner_text() == "You read 1,240 words today, and learned 18; 65 cards."
    assert not errors, errors


# ---- 0.23.0: the studio's newer packs

# Her voices, as the page plays them: where from, how loud, and their end when the test says.
AUDIO = """() => {
  globalThis.__voices = [];
  globalThis.Audio = function (src) {
    const on = {};
    const a = { src, volume: 1, paused: true, play() { this.paused = false; return Promise.resolve(); }, pause() { this.paused = true; },
      addEventListener(t, f) { (on[t] ??= []).push(f); }, dispatchEvent(e) { (on[e.type] || []).forEach((f) => f(e)); return true; } };
    globalThis.__voices.push(a);
    return a;
  };
  globalThis.__end = () => { const a = globalThis.__voices.at(-1); a.dispatchEvent(new Event('ended')); };
}"""


def newer_pack(folder: Path) -> Path:
    """The large display with what the studio's newer packs have: lines of her own as it opens and closes (voiced, a
    line's own loudness), every line's Japanese twin, the theme's pictures round her (one in front), she mirrored, her
    voices at half."""
    talk_pack(folder, big=True)
    data = json.loads((folder / "pack.json").read_text())
    for name in ("o1.wav", "o1ja.wav", "bye.wav", "byeja.wav"):
        (folder / "voice" / name).write_bytes(b"RIFF" + b"\0" * 40)
    (folder / "voice" / "behind-1.png").write_bytes(png((230, 15, 35), (40, 40)))
    (folder / "voice" / "behind-2.png").write_bytes(png((250, 250, 250), (40, 40)))
    talk = data["talk"]
    talk["her"]["anims"] = [a for a in talk["her"]["anims"] if a["name"] != "Appearing"]
    talk["greetingJa"] = "何について話しましょうか？"
    talk["options"][0]["askJa"] = "今日はどれくらい読んだ？"
    talk["options"][0]["answers"][0]["textJa"] = "今日は{read}語。"
    talk["openings"] = [[{"text": "Opening one.", "voice": "o1.wav", "textJa": "開く。", "voiceJa": "o1ja.wav", "vol": 30},
                         {"text": "Opening two.", "voice": ""}]]
    talk["leavings"] = [[{"text": "Bye now.", "voice": "bye.wav", "textJa": "じゃあ。", "voiceJa": "byeja.wav"}]]
    talk["mirror"] = True
    talk["look"].update({"volume": 50, "closing": 0.2, "behind": [
        {"file": "behind-1.png", "x": 20, "y": 13, "size": 17, "move": "snap", "front": True},
        {"file": "behind-2.png", "x": 30, "y": 25, "size": 13, "move": "rise"}]})
    (folder / "pack.json").write_text(json.dumps(data))
    return folder


@pytest.fixture
def newer(tmp_path):
    t = themes.Themes(tmp_path / "data")
    state = t.put_folder(str(newer_pack(tmp_path / "packs" / "newer")))
    Served.themes = t
    yield t, state
    Served.themes = None


def said(page):
    return page.evaluate("() => document.querySelector('#panel .n-her-say:not([hidden]) b')?.textContent || ''")


def test_her_lines_languages_voices_and_pictures(browser, sites, newer):
    """The large display of a newer pack: her opening lines once the bars have parted, one after another, each with its
    voice as loud as the theme and the line say (a voice's end, or a click, the next); then her greeting and the things
    to say.  The theme's pictures round her, where it puts them (mirrored with her), one in front, seen while she idles.
    EN | JP: her lines and the things to say in Japanese, kept for next time.  Closing: her leaving lines first (pressed
    again, on), then the bars."""
    t, state = newer
    page, errors = open_bar(browser, sites[0], state)
    page.evaluate(AUDIO)
    page.evaluate("() => { try { localStorage.removeItem('sluka-talk-lang'); } catch {} }")
    B.say_line(page)
    page.locator(".cc .w", has_text="運命").click()
    page.wait_for_selector("#panel:not([hidden])")
    key = page.locator("#panel > .n-talk-key")
    key.click()
    page.wait_for_function("() => document.getElementById('panel').classList.contains('n-big')", timeout=5000)
    box = page.locator("#panel > .n-talk-box.n-stage")
    # The pictures round her: in front, and behind; mirrored where they are.
    front = box.locator(".n-behind.n-front > img")
    back = box.locator(".n-behind:not(.n-front) > img")
    assert front.count() == 1 and back.count() == 1
    assert front.get_attribute("data-move") == "snap" and back.get_attribute("data-move") == "rise"
    assert front.evaluate("i => [i.style.left, i.style.top, i.style.width]") == ["80%", "13%", "17%"]
    assert back.evaluate("i => i.style.left") == "70%"
    assert front.get_attribute("src") == f"{state['base']}voice/behind-1.png"
    page.wait_for_function("() => document.querySelector('#panel .n-front > img').naturalWidth === 40", timeout=5000)
    assert "n-mirrored" in box.get_attribute("class")
    # Without an Appearing of her own: she comes out of the dark (the theme's CSS).
    assert "n-arrive" in box.locator(".n-her").get_attribute("class")
    # Her opening lines, the first with its voice at 50 % of 30 %.
    page.wait_for_function("() => document.querySelector('#panel .n-her-say b')?.textContent === 'Opening one.'", timeout=6000)
    voice = page.evaluate("() => { const a = globalThis.__voices.at(-1); return [a.src, a.volume]; }")
    assert voice[0] == f"{state['base']}voice/o1.wav" and abs(voice[1] - 0.15) < 1e-9
    page.evaluate("() => globalThis.__end()")
    page.wait_for_function("() => document.querySelector('#panel .n-her-say b')?.textContent === 'Opening two.'", timeout=3000)
    # (a click: on to the next -- her greeting)
    box.click(position={"x": 30, "y": 30})
    page.wait_for_function("() => document.querySelector('#panel .n-her-say b .n-on')?.textContent === 'What shall we talk about?'", timeout=6000)
    page.wait_for_function("() => document.querySelectorAll('#panel .n-opts .n-opt').length === 5", timeout=6000)
    # Idling: the pictures round her shown (the box says so for the theme's CSS).
    page.wait_for_function("() => document.querySelector('#panel > .n-talk-box').dataset.idle === '1'", timeout=6000)
    # EN | JP
    pill = box.locator(".n-lang")
    assert pill.is_visible()
    assert pill.locator("button[data-lang='en']").get_attribute("aria-pressed") == "true"
    pill.locator("button[data-lang='ja']").click()
    page.wait_for_function("() => [...document.querySelectorAll('#panel .n-opts .n-opt b')].some((b) => b.textContent === '今日はどれくらい読んだ？')", timeout=6000)
    page.wait_for_function("() => document.querySelector('#panel .n-opts .n-opt-more b .n-on')?.textContent === 'もっと…'", timeout=6000)
    assert page.evaluate("() => localStorage.getItem('sluka-talk-lang')") == "ja"
    box.locator(".n-opts .n-opt").first.click()
    page.wait_for_function("() => document.querySelector('#panel .n-her-say b .n-on')?.textContent === '今日は1,240語。'", timeout=6000)
    # (an answer with no Japanese voice, but an English one, and a Japanese text: not read out in English)
    assert not any(v.endswith("hello.wav") for v in page.evaluate("() => globalThis.__voices.map((a) => a.src)"))
    time.sleep(0.2)
    box.click(position={"x": 30, "y": 30})
    page.wait_for_function("() => document.querySelectorAll('#panel .n-opts .n-opt').length === 5 && !document.querySelector('#panel .n-opts.n-away')", timeout=6000)
    # Closing: her leaving lines first, in Japanese, voiced; pressed again: on, and the bars.
    key.click()
    page.wait_for_function("() => document.querySelector('#panel .n-her-say b')?.textContent === 'じゃあ。'", timeout=6000)
    assert page.evaluate("() => globalThis.__voices.at(-1).src").endswith("voice/byeja.wav")
    assert "n-big" in page.locator("#panel").get_attribute("class")
    key.click()
    page.wait_for_selector("#panel > .n-talk-wipe", state="attached", timeout=3000)
    page.wait_for_function("() => !document.getElementById('panel').classList.contains('n-big')", timeout=6000)
    page.wait_for_function("() => !document.querySelector('#panel > .n-talk-wipe')", timeout=6000)
    assert page.evaluate("() => globalThis.__voices.at(-1).paused")
    # Next time: Japanese still, her opening line in it.
    key.click()
    page.wait_for_function("() => document.querySelector('#panel .n-her-say b')?.textContent === '開く。'", timeout=6000)
    assert page.evaluate("() => globalThis.__voices.at(-1).src").endswith("voice/o1ja.wav")
    page.screenshot(path=str(SHOTS / "test-pack-newer.png"))
    assert page.evaluate("() => globalThis.__packScriptRan") is None
    assert not errors, errors


def click_pack(folder: Path) -> Path:
    """Her clicked for an animation, after which she stays in another pose (its last frame held)."""
    make_pack(folder, appearing=False, fps=20)
    data = json.loads((folder / "pack.json").read_text())
    for i in range(3):
        (folder / "img" / f"main-poke-{i}.png").write_bytes(png((250, 120, 10 * i)))
    data["sequences"]["poses"]["main"]["states"] = [
        {"id": "poke", "name": "interact", "when": "click", "seconds": 12, "fps": 20, "then": "book",
         "frames": [f"img/main-poke-{i}.png" for i in range(3)]}]
    (folder / "pack.json").write_text(json.dumps(data))
    return folder


def test_her_clicked_plays_her_animation_for_it(browser, sites, tmp_path):
    """Clicked on herself, she plays the animation of her pose that is set for a click, to its end; one after which she
    stays in another pose keeps its last frame until another pose is due, which comes after that pose's way out."""
    t = themes.Themes(tmp_path / "data")
    state = t.put_folder(str(click_pack(tmp_path / "packs" / "click")))
    Served.themes = t
    try:
        page, errors = open_bar(browser, sites[0], state)
        B.say_line(page)
        page.locator(".cc .w", has_text="運命").click()
        page.wait_for_selector("#panel:not([hidden])")
        page.wait_for_function("() => /main-body/.test(document.querySelector('#panel > .n-figure')?.dataset.frame || '')", timeout=5000)
        page.evaluate(RECORD)
        p = page.locator("#panel").bounding_box()
        page.mouse.click(p["x"] + 40, p["y"] + 40)
        page.wait_for_function("() => /main-poke-2/.test(document.querySelector('#panel > .n-figure').dataset.frame)", timeout=5000)
        time.sleep(0.6)
        seen = frames(page)
        assert seen[-3:] == ["main-poke-0", "main-poke-1", "main-poke-2"], seen
        # Held: her last frame stays (her own picture at rest not shown again).
        assert "n-playing" in page.locator("#panel").get_attribute("class")
        assert page.locator("#panel > .n-figure").get_attribute("data-frame").endswith("main-poke-2.png")
        # Another pose due: the held one's way out (the book's leaving), then the book's entering.
        page.locator("#panel .levels [data-set='3']").hover()
        page.wait_for_function("() => /book-body/.test(document.querySelector('#panel > .n-figure').dataset.frame)", timeout=5000)
        seen = from_(frames(page), "main-poke-2")
        assert seen[1:5] == ["book-enter-3", "book-enter-2", "book-enter-1", "book-enter-0"], seen
        assert "book-enter-3" in seen[5:], seen
        assert not errors, errors
    finally:
        Served.themes = None
