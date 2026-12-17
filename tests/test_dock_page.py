"""The side panel in the app's windows (web/dock.js): its handle, the subtitles' button, the game text menu and karaoke's, in a real Chromium.

The app's side is a stand-in in the page (web/dock-stub.js).  Skipped where there is no Chrome and Playwright.
"""

from __future__ import annotations

import functools
import json
import http.server
import os
import shutil
import threading
import time
from pathlib import Path

import pytest
import fakes  # noqa: F401  (puts the app on the path, for the social preview)

APP = Path(os.environ.get("SLUKA_APP", "/home/claude/work/sluka-desktop/app"))
WEB = APP / "web"
STUB = Path(__file__).parent / "web" / "dock-stub.js"
SHOTS = Path(os.environ.get("SLUKA_SHOTS", "/home/claude/verify/dock"))
CHROME = shutil.which("google-chrome") or shutil.which("chromium")

playwright = pytest.importorskip("playwright.sync_api")
if not CHROME:
    pytest.skip("no Chrome here", allow_module_level=True)

PAGE = """<!doctype html><html><head><meta charset="utf-8"><script src="/stub.js"></script>
<script src="/__sluka__/dock.js"></script></head>
<body style="margin:0;background:%s;color:%s;font:16px system-ui">
<div style="position:fixed;top:12px;right:12px;display:flex;gap:8px">
  <button>Library</button><button>Settings</button></div>
<main style="padding:80px 40px">今日は友達と映画を見に行きます。</main></body></html>"""


#: Her panel pack, served at /__sluka__/companion/abcdef123456/ (the companion tests set it).
COMPANION_PACK = None

#: Sluka social's server stood in for (socialpreview.py, the real one), one for each page that asks: by its ?room=.
PREVIEWS: dict = {}
ME = {"name": "Akira", "level": 57, "exp": 6_123_456, "ranked": True,
      "stats": {"read": 182_340, "listen_h": 140.5, "anki": 6210, "known": 3480}}


def preview_for(room: str):
    import tempfile

    from sluka_desktop import socialpreview

    if room not in PREVIEWS:
        PREVIEWS[room] = socialpreview.Preview(tempfile.mkdtemp(prefix="social-"), me=lambda: dict(ME))
    return PREVIEWS[room]


class Site(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):  # noqa: N802
        """social/<call>: the groups' calls, as social.py passes them to Sluka social's server."""
        from urllib.parse import parse_qs, urlparse

        from sluka_desktop import social

        url = urlparse(self.path)
        if not url.path.startswith("/social/"):
            return self.send_error(404)
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        query = parse_qs(url.query)
        call = url.path[len("/social/"):]
        if call == "doc":
            answer = social.read_doc(body.get("name", ""))
        else:
            holder = type("Holder", (), {})()
            holder.server = preview_for(query.get("room", ["x"])[0])
            holder.numbers = lambda: {"licensed": query.get("licensed", ["0"])[0] == "1"}
            holder.viewed_profile = lambda: None
            answer = social.Social._group_call(holder, call, body)
        return self._send(json.dumps(answer).encode(), "application/json")

    def do_GET(self):  # noqa: N802
        path = self.path.split("?", 1)[0]
        if path == "/page.html":
            dark = "dark" in self.path
            body = PAGE % (("#1b1b1a", "#eee") if dark else ("#ffffff", "#222"))
            return self._send(body.encode("utf-8"), "text/html; charset=utf-8")
        if path == "/stub.js":
            return self._send(STUB.read_bytes(), "text/javascript")
        if path.startswith("/__sluka__/companion/abcdef123456/") and COMPANION_PACK:
            file = COMPANION_PACK / path[len("/__sluka__/companion/abcdef123456/"):]
            if file.is_file():
                kind = "application/json" if file.suffix == ".json" else "image/webp" if file.suffix == ".webp" else "image/png"
                return self._send(file.read_bytes(), kind)
            return self.send_error(404)
        if path.startswith("/__sluka__/"):
            file = WEB / path[len("/__sluka__/"):]
            if file.is_file():
                return self._send(file.read_bytes(), "text/javascript")
        self.send_error(404)

    def _send(self, body: bytes, kind: str):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


@pytest.fixture(scope="module")
def site():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Site))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture(scope="module")
def browser():
    with playwright.sync_playwright() as p:
        chrome = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        yield chrome
        chrome.close()


def open_page(browser, site, query="", init=""):
    context = browser.new_context(viewport={"width": 1100, "height": 760})
    if init:
        context.add_init_script(init)
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"{site}/page.html{query}")
    page.wait_for_function("() => document.querySelector('sluka-desktop-dock')?.shadowRoot?.querySelector('.edge')")
    return page, errors


def open_side(page):
    """The side panel slid out by its handle (0.17.3)."""
    page.locator("sluka-desktop-dock .handle").click()
    page.locator("sluka-desktop-dock .side .home").wait_for(state="visible")
    time.sleep(0.3)  # (its slide)


def open_game(page):
    """The game text menu, in the side panel: its handle, then Game text."""
    open_side(page)
    page.locator("sluka-desktop-dock .long.game").click()


def calls(page, name):
    return page.evaluate(f"() => globalThis.__calls.filter(([n]) => n === {name!r}).map(([, b]) => b)")


def change(page, script):
    """The app's state changed as ``script`` says (a function of S), and said to the page."""
    page.evaluate(f"() => {{ const S = globalThis.__S; {script}; globalThis.__bump(); }}")


def profile_tab(view, tab):
    """A profile's tab (0.20.6): General or Milestones -- clicked, and shown."""
    view.locator(f".proftabs .ptab[data-tab='{tab}']").click()
    view.locator(f".ptpanel[data-tab='{tab}']:not([hidden])").wait_for(state="attached")


def shot(page, name):
    SHOTS.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(SHOTS / f"{name}.png"))


def test_the_side_panel_from_its_handle(browser, site):
    """Sluka Desktop's buttons in a side panel slid out from the window's left edge by a handle at its foot (0.17.3):
    hidden until then; the floating subtitles and karaoke turned on and off by their long buttons, green while on (and
    the handle green too); the game text menu and karaoke's in the panel, in the buttons' place, with a way back; closed
    by its handle or a click outside it."""
    page, errors = open_page(browser, site)
    root = "sluka-desktop-dock"
    handle = page.locator(f"{root} .handle")
    box = handle.bounding_box()
    assert box["x"] == pytest.approx(0, abs=1) and box["y"] + box["height"] == pytest.approx(760 - 16, abs=2)
    # Hidden until the handle is clicked: the buttons are not there to be seen.
    assert not page.locator(f"{root} .long.sub").is_visible() and not page.locator(f"{root} .long.game").is_visible()
    shot(page, "side-closed")
    open_side(page)
    side = page.locator(f"{root} .side")
    sb = side.bounding_box()
    assert sb["x"] == pytest.approx(0, abs=1) and sb["width"] == pytest.approx(400, abs=1)
    assert handle.bounding_box()["x"] == pytest.approx(400, abs=2)  # (it came out with the panel)
    # The four long buttons, at the panel's foot, Game text first, room above them -- the lock in it.
    buttons = page.locator(f"{root} .home .buttons > *")
    assert buttons.count() == 4
    assert [buttons.nth(i).locator(".nm").first.inner_text() for i in range(4)] == \
        ["Game text", "Floating subtitles", "Karaoke", "Sluka game & social"]
    # (just above the legal links, at the very foot since 0.18.9)
    foot = page.locator(f"{root} .long.social").bounding_box()
    legal = page.locator(f"{root} .side > .legal").bounding_box()
    assert foot["y"] + foot["height"] == pytest.approx(legal["y"] - 12, abs=2)
    assert legal["y"] + legal["height"] == pytest.approx(sb["y"] + sb["height"], abs=2)
    lock = page.locator(f"{root} .room .locked")
    assert lock.is_visible() and lock.locator("svg").bounding_box()["width"] >= 80
    assert lock.locator("p").inner_text() == "Extra features available only with Sluka game & social turned on"
    # Green: the panel's outline and glow too, while something is on (karaoke is, as it comes).
    glow = f"() => getComputedStyle(document.querySelector('{root}').shadowRoot.querySelector('.side')).boxShadow"
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side').hasAttribute('data-on')")
    time.sleep(0.35)
    assert "rgba(31, 154, 87" in page.evaluate(glow)
    shot(page, "side-open")
    # The floating subtitles: on and off, as before; green while on, and the handle too.
    sub = page.locator(f"{root} .long.sub")
    assert sub.get_attribute("aria-pressed") == "false"
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.handle').hasAttribute('data-on')")  # (karaoke is on)
    sub.click()
    page.wait_for_function("() => globalThis.__calls.some(([n]) => n === 'bar/toggle')")
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.long.sub').getAttribute('aria-pressed') === 'true'")
    assert sub.locator(".st").inner_text() == "On" and handle.get_attribute("data-on") == ""
    time.sleep(0.3)  # (its colour's change)
    green = sub.evaluate("b => getComputedStyle(b).color")
    assert green == "rgb(31, 154, 87)"
    sub.click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.long.sub').getAttribute('aria-pressed') === 'false'")
    # Karaoke: its button turns it on and off.
    kara = page.locator(f"{root} .long.kara")
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.long.kara').classList.contains('on')")
    assert handle.get_attribute("data-on") == ""
    kara.locator(".kt").click()
    assert calls(page, "games/settings")[-1] == {"settings": {"karaoke": False}}
    page.wait_for_function(f"() => !document.querySelector('{root}').shadowRoot.querySelector('.long.kara').classList.contains('on')")
    assert kara.locator(".st").inner_text() == "Off" and handle.get_attribute("data-on") is None  # (both off: plain)
    assert page.locator(f"{root} .side").get_attribute("data-on") is None
    time.sleep(0.35)
    assert "rgba(31, 154, 87" not in page.evaluate(glow)
    shot(page, "side-all-off")
    # Sluka game & social: on and off, green while on, its lock opened.
    social = page.locator(f"{root} .long.social")
    social.click()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/settings' && b.settings.social === true)")
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.long.social').classList.contains('on')")
    assert social.get_attribute("aria-pressed") == "true" and social.locator(".st").inner_text() == "On"
    assert handle.get_attribute("data-on") == "" and lock.get_attribute("class") == "locked open"
    shot(page, "side-social-on")
    social.click()
    page.wait_for_function(f"() => !document.querySelector('{root}').shadowRoot.querySelector('.long.social').classList.contains('on')")
    assert handle.get_attribute("data-on") is None
    kara.locator(".kt").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.long.kara').classList.contains('on')")
    # Its ⋯: its menu in the panel, in the buttons' place, at once (0.22.0: no bubble on the way).
    assert kara.locator(".more").get_attribute("title") == "Karaoke settings"
    kara.locator(".more").click()
    menu = page.locator(f"{root} .kara-view")
    menu.wait_for(state="visible")
    assert not page.locator(f"{root} .home").is_visible()
    assert page.locator(f"{root} .side > .top h2").inner_text() == "Karaoke"
    assert menu.locator("label:has-text('Light the words as the voice says them') input").is_checked()
    assert not menu.locator("label:has-text('Check the pace with the speech model') input").is_checked()
    menu.locator(".how:has-text('Listening for the voice of sakura.exe')").wait_for()
    shot(page, "side-karaoke-menu")
    menu.get_by_role("button", name="Start the pace again").click()
    assert calls(page, "games/karaoke-reset")
    menu.locator(".small:has-text('sakura.exe’s pace starts again')").wait_for()
    # Back: the buttons again.
    page.locator(f"{root} .side .back").click()
    page.locator(f"{root} .home").wait_for(state="visible")
    assert not menu.is_visible()
    # The game text menu: in the panel too, with its state beside its name.
    page.locator(f"{root} .long.game").click()
    panel = page.locator(f"{root} .panel:not(.kara-view)")
    panel.wait_for(state="visible")
    assert page.locator(f"{root} .side > .top h2").inner_text().startswith("Game text")
    assert page.locator(f"{root} .side > .top .pill").is_visible()
    assert not page.locator(f"{root} .home").is_visible()
    shot(page, "side-game-text")
    page.keyboard.press("Escape")
    page.locator(f"{root} .home").wait_for(state="visible")
    # Closed by its handle, and by a click outside it.
    handle.click()
    page.wait_for_function(f"() => !document.querySelector('{root}').shadowRoot.querySelector('.edge').classList.contains('open')")
    time.sleep(0.4)
    assert not sub.is_visible()
    open_side(page)
    page.mouse.click(800, 300)
    page.wait_for_function(f"() => !document.querySelector('{root}').shadowRoot.querySelector('.edge').classList.contains('open')")
    # Where the buttons were dragged to before (0.6.0 to 0.17.2) is forgotten.
    page.evaluate("() => localStorage.setItem('sluka-desktop:dock', JSON.stringify({x: .5, y: .5}))")
    page.reload()
    page.wait_for_function("() => document.querySelector('sluka-desktop-dock')?.shadowRoot?.querySelector('.edge')")
    assert page.evaluate("() => localStorage.getItem('sluka-desktop:dock')") is None
    assert not errors, errors


def test_without_game_text(browser, site):
    """Where there is no game text (not Windows): the side panel has the floating subtitles' button alone -- on the
    left edge, whatever corner the old buttons were set to."""
    page, errors = open_page(browser, site, "?games=no&corner=top-right")
    assert page.locator("sluka-desktop-dock .handle").bounding_box()["x"] == pytest.approx(0, abs=1)
    open_side(page)
    assert page.locator("sluka-desktop-dock .home .buttons > *").count() == 1
    assert page.locator("sluka-desktop-dock .long.sub").is_visible()
    assert page.locator("sluka-desktop-dock .long.game").count() == 0 and page.locator("sluka-desktop-dock .long.kara").count() == 0
    assert not errors, errors


def test_the_game_text_menu(browser, site):
    page, errors = open_page(browser, site)
    root = "sluka-desktop-dock"
    open_game(page)
    panel = page.locator(f"{root} .panel")
    panel.wait_for(state="visible")
    assert panel.get_attribute("data-theme") == "light"
    # In the side panel, inside the window.
    box = panel.bounding_box()
    assert box["x"] == pytest.approx(0, abs=1) and box["y"] >= 0 and box["y"] + box["height"] <= 760
    # The game first: Sluka's own engine is there, so the games are offered at once -- nothing to fetch.
    assert panel.locator(".tabs [aria-selected='true']").inner_text() == "Game"
    select = panel.locator("select[aria-label='The game']")
    select.wait_for()
    assert "Fetch" not in panel.inner_text()
    # The programs with a window, the one used before first.
    options = select.locator("option").all_inner_texts()
    assert options[1].startswith("★ 桜の詩 — sakura.exe") and "32-bit" in options[1] and "admingame.exe" in options[2]
    assert select.input_value() == "4242"

    # A game run as administrator: said so, and hooked as administrator when asked.
    select.select_option("77")
    panel.get_by_role("button", name="Hook", exact=True).click()
    panel.locator(".err:has-text('runs as administrator')").wait_for()
    admin = panel.get_by_role("button", name="Hook as administrator")
    admin.wait_for()
    shot(page, "menu-admin")
    admin.click()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/attach' && b.pid === 77 && b.elevate === true)")
    panel.locator(".state .name").wait_for()
    assert "as administrator" in panel.locator(".state .how").inner_text()
    assert not admin.is_visible()
    panel.get_by_role("button", name="Let go").click()
    page.wait_for_function("() => globalThis.__calls.some(([n]) => n === 'games/detach')")

    select.select_option("4242")
    panel.get_by_role("button", name="Hook", exact=True).click()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/attach' && b.pid === 4242)")
    panel.locator(".state .name:has-text('sakura.exe')").wait_for()
    assert panel.locator(".state .name").inner_text() == "桜の詩 — sakura.exe"
    assert "Hooking" in panel.locator(".state .how").inner_text()

    # The threads come: listed with what each said last, the one like dialogue marked; the game's engine is named.
    change(page, "S.game.state = 'attached'; S.game.engine = 'KiriKiri'; S.threads = ["
                 "{id: 1, name: 'KiriKiriZ', code: 'HW-4@55E0E:sakura.exe', text: '今日はいい天気ですね', lines: ['今日はいい天気ですね'], count: 3, last: 1},"
                 "{id: 2, name: 'GetGlyphOutlineW', code: 'HW@0:gdi32.dll:GetGlyphOutlineW', text: '今', lines: ['今'], count: 40, last: 1},"
                 "{id: 3, name: 'Menu', code: 'HS@1:sakura.exe', text: 'Load Save', lines: ['Load Save'], count: 9, last: 1}];"
                 "S.suggested = 1")
    rows = panel.locator("ol.threads > li")
    rows.nth(2).wait_for()
    assert rows.count() == 3
    assert rows.nth(0).locator(".line").inner_text() == "今日はいい天気ですね"
    assert rows.nth(0).locator(".tag").inner_text() == "looks like dialogue"
    assert rows.nth(1).locator(".nm").inner_text() == "GetGlyphOutlineW"
    assert "No thread is picked yet" in panel.inner_text()
    assert "KiriKiri" in panel.locator(".state .how").inner_text()
    shot(page, "menu-threads")
    # A click picks one; ticking another adds it.
    rows.nth(0).click()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/select' && b.id === 1 && b.only)")
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('li[data-id=\"1\"]').getAttribute('aria-selected') === 'true'")
    rows.nth(2).locator("input").check()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/select' && b.id === 3 && b.on === true && !b.only)")
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelectorAll('li[aria-selected=\"true\"]').length === 2")
    # More lines: the rows are the same rows, with the new text.
    change(page, "S.threads[0].text = '空がとても青い'; S.threads[0].count = 4; S.last = {text: '空がとても青い', at: Date.now() / 1000, from: 'game'}")
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('li[data-id=\"1\"] .line').textContent === '空がとても青い'")
    assert panel.locator("footer .txt").inner_text() == "空がとても青い"
    shot(page, "menu-picked")

    # Windows' own text functions too, for this game.
    panel.locator("label:has-text('Read Windows’ text functions too') input").check()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/pchooks' && b.on === true)")
    # The game's lines on the clipboard too: where it can be seen, under the threads.
    copy = panel.locator("label:has-text('Copy each line to the clipboard too') input")
    assert copy.is_visible()
    copy.check()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/settings' && b.settings.copy === true)")

    # A hook code: a wrong one is said to be wrong, a right one is taken.
    code = panel.locator("input[aria-label='Hook code']")
    code.fill("HS 4@12")
    code.press("Enter")
    panel.locator(".err:has-text('not a hook code')").wait_for()
    code.fill("HS-4@1234:sakura.exe")
    panel.get_by_role("button", name="Add").click()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/hookcode' && b.code === 'HS-4@1234:sakura.exe')")
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector(\"input[aria-label='Hook code']\").value === ''")

    # The settings: the engine's wait for the rest of a line, and the game's code page, as numbers.
    panel.locator("summary:has-text('Text settings')").click()
    panel.locator(".field:has-text('Wait for the rest of a line') select").select_option("800")
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/settings' && b.settings.flush_ms === 800)")
    codepage = panel.locator(".field:has-text('The game’s text is in') select")
    assert codepage.input_value() == "932" and "Japanese (Shift-JIS, 932)" in codepage.locator("option").all_inner_texts()
    codepage.select_option("936")
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/settings' && b.settings.codepage === 936)")
    text = panel.inner_text()
    assert "LunaHook, from LunaTranslator 12.1.3.12, in C:\\Sluka\\engine" in text and "running" in text
    shot(page, "menu-settings")

    # The clipboard.
    panel.locator(".tabs [data-mode='clipboard']").click()
    panel.locator("text=Watching the clipboard.").wait_for()

    panel.locator(".tabs [data-mode='off']").click()
    panel.locator("text=Sluka takes no text from games").wait_for()
    shot(page, "menu-off")

    # Escape closes it; the game button's dot says how it is going.
    page.keyboard.press("Escape")
    panel.wait_for(state="hidden")
    change(page, "S.mode = 'game'")
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.dot').dataset.tone === 'live'", timeout=8000)
    assert not errors, errors


def test_an_engine_an_antivirus_took_is_explained(browser, site):
    page, errors = open_page(browser, site, "?engine=broken")
    root = "sluka-desktop-dock"
    open_game(page)
    panel = page.locator(f"{root} .panel")
    panel.wait_for(state="visible")
    panel.locator(".err:has-text('LunaHook32.dll')").wait_for()
    assert "GPL-3.0" in panel.inner_text() and "Protection history" in panel.inner_text()
    assert not panel.locator("select[aria-label='The game']").is_visible()
    page.wait_for_function("() => globalThis.__calls.some(([n]) => n === 'games/rescan')")  # looked at again as it opens
    shot(page, "menu-engine-missing")
    # Put back, and looked at again: the games are offered.
    page.evaluate("() => { globalThis.__fixed = true; }")
    panel.get_by_role("button", name="Look again").click()
    panel.locator("select[aria-label='The game']").wait_for()
    assert not panel.locator(".err:has-text('LunaHook32.dll')").is_visible()
    assert not errors, errors


def test_the_menu_on_a_dark_page(browser, site):
    page, errors = open_page(browser, site, "?dark=1")
    open_game(page)
    panel = page.locator("sluka-desktop-dock .panel")
    panel.wait_for(state="visible")
    assert panel.get_attribute("data-theme") == "dark"
    page.locator("sluka-desktop-dock select[aria-label='The game']").wait_for()
    shot(page, "menu-dark")
    # A click elsewhere in the page closes it.
    page.mouse.click(700, 200)
    panel.wait_for(state="hidden")
    assert not errors, errors


def test_the_screen_tab(browser, site):
    page, errors = open_page(browser, site)
    root = "sluka-desktop-dock"
    open_game(page)
    panel = page.locator(f"{root} .panel")
    panel.wait_for(state="visible")
    # Six tabs, the screen's next to the game's, audio subtitles' after the clipboard's, all in the menu's width.
    assert panel.locator(".tabs button").all_inner_texts() == ["Game", "Screen", "Clipboard", "Audio", "Sluka Vision", "Off"]
    assert page.evaluate(f"() => {{ const t = document.querySelector('{root}').shadowRoot.querySelector('.tabs'); return t.scrollWidth <= t.clientWidth; }}")
    panel.locator(".tabs [data-mode='screen']").click()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/mode' && b.mode === 'screen')")
    page.wait_for_function("() => globalThis.__calls.some(([n]) => n === 'games/ocr-engines')")
    readers = panel.locator("select[aria-label='Read with']")
    readers.wait_for()
    assert readers.locator("option").all_inner_texts() == [
        "Auto (the best one here)", "Sluka’s own — offline", "Windows’ OCR — offline", "Google Lens — online"]
    panel.locator(".note:has-text('Here: Sluka’s own OCR, offline, in the engine folder')").wait_for()
    assert panel.page.locator("sluka-desktop-dock .side .pill").inner_text() == "no box"
    shot(page, "screen-first")

    # The box: dragged, then read; what was read, and by which reader.
    select = panel.get_by_role("button", name="Select the text box", exact=True)
    select.click()
    page.wait_for_function("() => globalThis.__calls.some(([n]) => n === 'games/ocr-select')")
    panel.get_by_role("button", name="Dragging the box… (click here to stop)").wait_for()
    card = panel.locator("[data-pane='screen'] .card")
    card.locator(".name:has-text('桜の詩 — sakura.exe')").wait_for()
    how = card.locator(".how").inner_text()
    assert how.startswith("Reading · Sluka’s own OCR · 600×110 px"), how
    assert card.locator(".read").inner_text() == "今日はいい天気ですね\n散歩に行こうか"
    assert "Read just now in 0.1 s by Sluka’s own OCR." in card.inner_text()
    assert panel.page.locator("sluka-desktop-dock .side .pill").inner_text() == "reading"
    assert panel.get_by_role("button", name="Select another box").is_visible()
    assert "left out of screenshots and recordings" in panel.inner_text()
    assert "To have them in your recordings, read the game’s own window (Reading settings)" in panel.inner_text()
    change(page, "S.settings.ocr_capture = 'window'; S.screen.target.how = 'window'")
    panel.locator("p:has-text('The game’s own window is read: Sluka’s windows, the floating subtitles too, show in screenshots')").wait_for()
    change(page, "S.settings.ocr_capture = 'screen'; S.screen.target.how = 'screen'")
    shot(page, "screen-reading")
    panel.get_by_role("button", name="Read now").click()
    page.wait_for_function("() => globalThis.__calls.some(([n]) => n === 'games/ocr-once')")
    card.locator(".read:has-text('空がとても青い')").wait_for()
    panel.get_by_role("button", name="Stop", exact=True).click()
    page.wait_for_function("() => globalThis.__calls.some(([n]) => n === 'games/ocr-stop')")
    panel.get_by_role("button", name="Read", exact=True).wait_for()
    assert panel.get_by_role("button", name="Read now").is_disabled()
    panel.get_by_role("button", name="Read", exact=True).click()
    page.wait_for_function("() => globalThis.__calls.some(([n]) => n === 'games/ocr-start')")
    panel.get_by_role("button", name="Forget this box").click()
    page.wait_for_function("() => globalThis.__calls.some(([n]) => n === 'games/ocr-forget')")
    panel.get_by_role("button", name="Forget this box").wait_for(state="hidden")

    # The settings: when to read (and how often, every few seconds), the reader, Windows' OCR's language.
    panel.locator("summary:has-text('Reading settings')").click()
    often = panel.locator(".field:has-text('How often')")
    assert not often.is_visible()
    panel.locator(".field:has-text('When to read') select").select_option("interval")
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/settings' && b.settings.ocr_mode === 'interval')")
    often.wait_for()
    often.locator("select").select_option("3000")
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/settings' && b.settings.ocr_interval_ms === 3000)")
    language = panel.locator(".field:has-text('Windows’ OCR reads')")
    assert not language.is_visible()
    readers.select_option("windows")
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/settings' && b.settings.ocr_engine === 'windows')")
    language.wait_for()
    assert language.locator("option").all_inner_texts() == ["日本語 (ja)", "English (United States) (en-US)"]
    language.locator("select").select_option("en-US")
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/settings' && b.settings.ocr_lang === 'en-US')")
    panel.locator(".field:has-text('What is read') select").select_option("window")
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/settings' && b.settings.ocr_capture === 'window')")
    panel.locator("label:has-text('Leave out furigana') input").uncheck()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/settings' && b.settings.ocr_furigana === false)")
    readers.select_option("lens")
    panel.locator(".note:has-text('Online: each picture of the box is sent to Google.')").wait_for()
    # The copy setting is the game's too: ticked here, ticked there.
    panel.locator("label:has-text('Copy each text read to the clipboard too') input").check()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/settings' && b.settings.copy === true)")
    panel.locator(".tabs [data-mode='game']").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector(\"[data-pane='game']\").textContent.includes('Copy each line')")
    assert panel.locator("label:has-text('Copy each line to the clipboard too') input").is_checked()
    panel.locator(".tabs [data-mode='screen']").click()
    shot(page, "screen-settings")
    page.keyboard.press("Escape")
    panel.wait_for(state="hidden")
    assert not errors, errors


def test_the_screen_tab_where_slukas_own_ocr_cannot_start(browser, site):
    page, errors = open_page(browser, site, "?ocr=old&mode=screen&dark=1")
    open_game(page)
    panel = page.locator("sluka-desktop-dock .panel")
    panel.wait_for(state="visible")
    assert panel.locator(".tabs [aria-selected='true']").inner_text() == "Screen"
    panel.locator(".note:has-text('Here: Windows’ OCR')").wait_for()
    readers = panel.locator("select[aria-label='Read with']")
    assert readers.locator("option").all_inner_texts()[1] == "Sluka’s own — offline (not here)"
    readers.select_option("builtin")
    note = panel.locator(".note[data-tone='bad']")
    note.wait_for()
    assert "14.40 or later" in note.inner_text()
    shot(page, "screen-old-runtime")
    assert not errors, errors


def test_keys_for_the_screen(browser, site):
    """The Screen tab's keys: set by pressing them in the menu, cleared, and what cannot be one said."""
    page, errors = open_page(browser, site, "?mode=screen")
    open_game(page)
    panel = page.locator("sluka-desktop-dock .panel")
    panel.wait_for(state="visible")
    keys = panel.locator("[data-pane='screen'] .keys")
    keys.wait_for()
    assert keys.locator(".keyrow > span").all_inner_texts() == ["Read the box now", "Select the text box", "Read a box once",
                                                                "Start or stop reading", "Pause the game: on or off",
                                                                "Freeze the line: on or off"]
    assert keys.locator(".key").all_inner_texts() == ["Set a key"] * 6
    assert "the game too" in keys.locator(".keyshead").inner_text()
    read = panel.get_by_role("button", name="Key: Read the box now")
    read.click()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/ocr-keys-listen' && b.on === true)")
    assert read.inner_text() == "Press the keys… (Esc: none)"
    page.keyboard.press("Control+Shift+KeyR")
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/ocr-key' && b.action === 'read' && b.vk === 82 && b.ctrl && b.shift && !b.alt)")
    panel.get_by_role("button", name="Key: Read the box now").filter(has_text="Ctrl+Shift+R").wait_for()
    assert panel.get_by_role("button", name="No key for Read the box now").is_visible()
    # Escape while a key is awaited: none set, and the menu stays open.
    once = panel.get_by_role("button", name="Key: Read a box once")
    once.click()
    page.keyboard.press("Escape")
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/ocr-keys-listen' && b.on === false)")
    assert panel.is_visible() and once.inner_text() == "Set a key"
    # A key alone that types: said why not.
    panel.get_by_role("button", name="Key: Start or stop reading").click()
    page.keyboard.press("KeyP")
    panel.locator(".keys .note[data-tone='bad']:has-text('P alone types: take it with Ctrl or Alt.')").wait_for()
    # A function key alone is one; Ctrl+Alt with a letter is AltGr with it on many keyboards: said.
    once.click()
    page.keyboard.press("F8")
    once.filter(has_text="F8").wait_for()
    select = panel.get_by_role("button", name="Key: Select the text box")
    select.click()
    page.keyboard.press("Control+Alt+KeyS")
    select.filter(has_text="Ctrl+Alt+S").wait_for()
    panel.locator(".keys .note:has-text('AltGr+S types nothing')").wait_for()
    shot(page, "screen-keys")
    # None again.
    panel.get_by_role("button", name="No key for Read the box now").click()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/ocr-key' && b.action === 'read' && b.clear)")
    panel.get_by_role("button", name="Key: Read the box now").filter(has_text="Set a key").wait_for()
    page.keyboard.press("Escape")
    panel.wait_for(state="hidden")
    assert not errors, errors


def test_the_sluka_vision_tab(browser, site):
    """Sluka Vision's tab: its reader (Google Lens first), how to begin, the window read and what was read, its keys."""
    page, errors = open_page(browser, site)
    root = "sluka-desktop-dock"
    open_game(page)
    panel = page.locator(f"{root} .panel")
    panel.wait_for(state="visible")
    panel.locator(".tabs [data-mode='vision']").click()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/mode' && b.mode === 'vision')")
    page.wait_for_function("() => globalThis.__calls.some(([n]) => n === 'games/vision-engines')")
    pane = panel.locator("[data-pane='vision']")
    readers = pane.locator("select[aria-label='Sluka Vision reads with']")
    readers.wait_for()
    assert readers.input_value() == "lens"
    pane.locator("option:has-text('Windows’ OCR — offline (not here)')").wait_for(state="attached")
    assert readers.locator("option").all_inner_texts() == ["Google Lens — online (best)", "Sluka’s own — offline",
                                                           "Windows’ OCR — offline (not here)"]
    # Google Lens not yet said yes to (lensask.py): the note says the question comes first.
    assert "Sluka asks first, before any picture of the game’s window goes to Google" in pane.locator(".note").first.inner_text()
    # How to begin: its key, pressed in the game, or the window chosen by a click.
    pane.locator("p.start:has-text('Press Alt+S in the game')").wait_for()
    assert panel.page.locator("sluka-desktop-dock .side .pill").inner_text() == "no window"
    keys = pane.locator(".keys")
    assert keys.locator(".keyrow > span").all_inner_texts() == ["Read the window", "Read by itself: on or off", "Put the words away",
                                                                "Pause the game: on or off", "Freeze the picture: on or off"]
    assert keys.locator(".key").all_inner_texts() == ["Alt+S", "Set a key", "Alt+V", "Alt+P", "Alt+F"]
    assert pane.locator("label:has-text('Read again by itself as the window changes') input").is_checked()
    assert "exclusive full screen" in pane.inner_text()
    # Read off the screen: its words are left out of screenshots and recordings, and the menu says how to have them.
    assert "To have them in your recordings, read the game’s own window" in pane.inner_text()
    # (and its setting says what reading the game's own window does)
    assert pane.locator("small:has-text('The game’s own window: its words show in screenshots and recordings')").count() == 1
    change(page, "S.settings.vision_capture = 'window'; S.vision.capture = 'window'")
    pane.locator("p:has-text('The game’s own window is read: Sluka Vision’s words show in screenshots and recordings')").wait_for()
    change(page, "S.vision.capture = 'screen'")  # (its own window gives no picture of itself: the screen is read)
    pane.locator("p:has-text('left out of screenshots and recordings')").wait_for()
    change(page, "S.settings.vision_capture = 'screen'; S.vision.capture = ''")
    shot(page, "vision-first")
    pane.get_by_role("button", name="Choose the window", exact=True).click()
    page.wait_for_function("() => globalThis.__calls.some(([n]) => n === 'games/vision-pick')")
    pane.locator("button:has-text('Click on the game’s window now')").wait_for()

    # A window read: its name, how it is read, what was read last.
    change(page, "S.vision.picking = 0; S.vision.target = {hwnd: 42420, pid: 4242, title: '桜の詩', exe: 'sakura.exe', class: 'GameWindow', "
                 "client: [0, 0, 1280, 720]}; S.vision.status = {state: 'waiting', text: ''}; S.vision.shown = true; "
                 "S.vision.last = {at: Date.now() / 1000 - 3, ms: 840, lines: 4, engine: 'lens', why: 'key', "
                 "text: '今日はいい天気ですね / 縦書きの行です / 何で公衆電話に？ / わかった'}")
    pane.locator(".name:has-text('桜の詩 — sakura.exe')").wait_for()
    how = pane.locator(".boxstate .how").inner_text()
    assert "Watching the window" in how and "reads by itself as it changes" in how
    assert pane.locator(".read").inner_text().startswith("今日はいい天気ですね")
    assert "4 lines read" in pane.locator(".card .small").inner_text() and "by Google Lens" in pane.locator(".card .small").inner_text()
    assert panel.page.locator("sluka-desktop-dock .side .pill").inner_text() == "watching"
    pane.get_by_role("button", name="Read again", exact=True).click()
    page.wait_for_function("() => globalThis.__calls.some(([n]) => n === 'games/vision-read')")
    # The game stopped where it is, from the menu as by its keys: paused, or only its picture kept.
    pane.get_by_role("button", name="Pause the game (Alt+P)", exact=True).click()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/vision-freeze' && b.mode === 'pause')")
    change(page, "S.vision.frozen = 'pause'")
    pane.get_by_role("button", name="Go on (Alt+P)", exact=True).wait_for()
    assert "the game is paused" in pane.locator(".boxstate .how").inner_text()
    shot(page, "vision-paused")
    change(page, "S.vision.frozen = 'picture'")
    pane.get_by_role("button", name="Let the picture go (Alt+F)", exact=True).click()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/vision-freeze' && b.mode === 'picture')")
    assert "its picture is frozen" in pane.locator(".boxstate .how").inner_text()
    change(page, "S.vision.frozen = ''")
    pane.get_by_role("button", name="Put away", exact=True).click()
    page.wait_for_function("() => globalThis.__calls.some(([n]) => n === 'games/vision-clear')")
    # Reading by itself turned off from the menu.
    pane.locator("label:has-text('Read again by itself as the window changes') input").uncheck()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/settings' && b.settings.vision_auto === false)")
    # A key set by pressing it, sent as Sluka Vision's.
    pane.get_by_role("button", name="Key: Read by itself: on or off").click()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/vision-keys-listen' && b.on === true)")
    page.keyboard.press("Alt+KeyA")
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/vision-key' && b.action === 'auto' && b.vk === 65 && b.alt)")
    shot(page, "vision-window")
    # Reading: said; a reader that failed: said, in red.
    change(page, "S.vision.status = {state: 'failed', text: 'Google Lens answered 429'}; S.vision.error = 'The window could not be read: Google Lens answered 429'")
    pane.locator(".boxstate .how[data-tone='bad']").wait_for()
    assert "429" in pane.locator(".boxstate .how").inner_text()
    shot(page, "vision-failed")
    page.keyboard.press("Escape")
    panel.wait_for(state="hidden")
    assert not errors, errors


def test_line_translation_game_by_game(browser, site):
    """The Game, Screen and Clipboard tabs: the game's lines put into a language of Sluka's (linetrans.py)."""
    page, errors = open_page(browser, site)
    open_game(page)
    root = "sluka-desktop-dock"
    panel = page.locator(f"{root} .panel:not(.kara-view)")
    panel.wait_for(state="visible")
    block = panel.locator("[data-pane='game'] .xlate")
    block.wait_for(state="visible")
    box, lang = block.locator("input[type=checkbox]"), block.locator("select")
    assert block.locator(".opt span").first.inner_text().startswith("Translate sakura.exe’s lines")
    assert not box.is_checked() and not box.is_disabled()
    assert lang.locator("option").all_inner_texts() == ["Japanese (Sluka’s language)", "Korean"]
    assert lang.input_value() == "ja"
    box.check()
    page.wait_for_function("() => globalThis.__calls.some(([n]) => n === 'games/translate-game')")
    assert calls(page, "games/translate-game")[-1] == {"lang": "ja"}
    # Another language, while on: this game's.
    lang.select_option("ko")
    page.wait_for_function("() => globalThis.__calls.filter(([n]) => n === 'games/translate-game').length === 2")
    assert calls(page, "games/translate-game")[-1] == {"lang": "ko"}
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('[data-pane=game] .xlate input').checked")
    shot(page, "translate-game-tab")
    # Off.
    box.uncheck()
    page.wait_for_function("() => globalThis.__calls.filter(([n]) => n === 'games/translate-game').length === 3")
    assert calls(page, "games/translate-game")[-1] == {"lang": ""}
    # The same in the Screen and Clipboard tabs; none in Audio and Sluka Vision.
    for mode in ("screen", "clipboard"):
        panel.locator(f".tabs [data-mode='{mode}']").click()
        panel.locator(f"[data-pane='{mode}'] .xlate").wait_for(state="visible")
    for mode in ("audio", "vision"):
        assert panel.locator(f"[data-pane='{mode}'] .xlate").count() == 0
    # No game: nothing to switch on, and what to do first.
    page.evaluate("() => { globalThis.__S.translate.game = ''; globalThis.__S.translate.key = ''; globalThis.__bump(); }")
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('[data-pane=clipboard] .xlate input').disabled")
    assert "With the game in front" in panel.locator("[data-pane='clipboard'] .xlate small").inner_text()
    assert not errors, errors


def test_a_line_translation_that_failed_is_said(browser, site):
    page, errors = open_page(browser, site, "?xlate=failed")
    open_game(page)
    status = page.locator("sluka-desktop-dock [data-pane='game'] .xlate .xlate-status")
    status.wait_for(state="visible")
    assert status.inner_text() == ("The last line could not be translated (Google Translate did not answer in time): "
                                   "it was shown as it came.")
    assert page.locator("sluka-desktop-dock [data-pane='game'] .xlate input").is_checked()
    assert not errors, errors


def test_sluka_game_and_social_opens_onto_your_profile(browser, site):
    """Turned on: the lock opens, green, and a moment later your profile is there -- level, numbers, achievements."""
    page, errors = open_page(browser, site)
    root = "sluka-desktop-dock"
    open_side(page)
    page.locator(f"{root} .long.social").click()
    lock = page.locator(f"{root} .room .locked.open")
    lock.wait_for(state="visible")
    assert lock.locator("p").inner_text() == "Sluka game & social is on"
    shot(page, "social-unlocked")
    assert page.locator(f"{root} .prof").count() == 0  # (the lock first, for a moment)
    prof = page.locator(f"{root} .room .prof")
    prof.wait_for(state="visible", timeout=4000)
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.prof .nm2')")
    assert prof.locator(".nm2").inner_text() == "Akira" and prof.locator(".lv b").inner_text() == "57"
    # Level 57: magenta (50 to 59).
    assert prof.evaluate("p => getComputedStyle(p).getPropertyValue('--lv').trim()") == "#c63fb5"
    assert prof.locator(".barnote").inner_text().startswith("213,400 / 481,800 EXP")
    # Sluka's italic serif for the name (and the panel's title).
    assert "italic" in prof.locator(".nm2 > span").first.evaluate("n => getComputedStyle(n).fontStyle")
    assert "Palatino" in page.locator(f"{root} .side .top h2").evaluate("n => getComputedStyle(n).fontFamily")
    # Your numbers and achievements are not in the panel: they are in your profile, a click away.
    assert prof.locator(".num").count() == 0 and prof.locator(".chips").count() == 0 and prof.locator(".emblem").count() == 0
    # Your profile: 90% of the window, drawn as others' are (0.19.0) -- its banner (one in your level's colour, without
    # one of your own), your picture and name over its foot; your numbers, each with its icon, marked where others do
    # not see them; reading against listening as a ratio, in its own box.
    side_narrow = page.locator(f"{root} .side").bounding_box()["width"]
    prof.locator(".who.clickable").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side .top h2').textContent === 'Your profile'")
    time.sleep(0.4)  # (its widening)
    view = page.locator(f"{root} .soc-view")
    assert page.locator(f"{root} .side").bounding_box()["width"] == pytest.approx(1100 * 0.9, abs=3) and side_narrow < 420
    assert view.locator(".phead .bimg").count() == 1 and view.locator(".phead .bimg img").count() == 0
    assert view.locator(".phead .nm2 > span").first.inner_text() == "Akira"
    assert view.locator("h4", has_text="numbers").first.text_content() == "Akira’s numbers"
    assert [n.inner_text() for n in view.locator(".num .k").all()] == ["Words read", "Listened", "Anki reviews", "Words known", "Spent learning",
                                                                       "Reading vs Listening Ratio"]
    assert view.locator(".num .v").first.inner_text() == "182,340" and view.locator(".num .nic").count() == 6
    assert view.locator(".num .only").count() == 6 and view.locator(".eye, .switch").count() == 0
    ratio = view.locator(".num[data-stat='ratio']")
    assert ratio.locator(".v").inner_text() == "8/5" and ratio.locator(".ns").inner_text() == "229.2 h reading · 140.5 h listening"
    assert view.locator(".chips span").all_inner_texts() == ["Japanese", "Korean"]
    # (0.20.6) General as it opens: the achievements in it; the milestones in their own tab.
    assert view.locator(".proftabs .ptab[aria-selected='true']").inner_text() == "General"
    emblems = view.locator(".emblems .emblem")
    assert emblems.count() == 4 and emblems.first.get_attribute("title") == "Words read: Gold" and emblems.first.is_visible()
    assert "Member since" in view.locator(".row2").inner_text()
    # Customize, under your EXP: what others see, a switch each.
    view.locator(".custbtn").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side .top h2').textContent === 'Customize your profile'")
    read = view.locator(".swrow[data-stat='read'] .switch")
    assert read.get_attribute("aria-checked") == "false" and read.get_attribute("role") == "switch"
    read.click()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'social/public' && b.stat === 'read' && b.public === true)")
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector(\".swrow[data-stat='read'] .switch\").getAttribute('aria-checked') === 'true'")
    ranked = view.locator(".swrow[data-stat='ranked'] .switch")
    assert ranked.get_attribute("aria-checked") == "true"
    ranked.click()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'social/ranked' && b.ranked === false)")
    assert "comes with a Sluka licence" in view.locator(".picctl").inner_text()
    assert "comes with a Sluka licence" in view.locator(".bannerctl").inner_text()
    assert "do it for free, so a check may take a long while" in view.locator(".modwait").inner_text()
    shot(page, "customize")
    # Back on your profile: drawn again -- words read no longer marked; the chart marked, off the ranking.
    page.locator(f"{root} .side .back").click()
    assert view_title(page) == "Your profile"
    assert view.locator(".num[data-stat='read'] .only").count() == 0 and view.locator(".num .only").count() == 5
    assert view.locator(".xpchart h4 .only").count() == 1
    shot(page, "my-profile")
    page.locator(f"{root} .side .back").click()
    page.locator(f"{root} .side .home").wait_for(state="visible")
    time.sleep(0.4)
    assert page.locator(f"{root} .side").bounding_box()["width"] == pytest.approx(side_narrow, abs=2)
    # The buttons: below the profile now (scrolled to, once it is longer than the panel).
    home = page.locator(f"{root} .home.social-open")
    assert home.count() == 1
    side_box = page.locator(f"{root} .side").bounding_box()
    page.evaluate(f"() => document.querySelector('{root}').shadowRoot.querySelector('.home').scrollTo(0, 0)")
    time.sleep(0.8)  # (their slide)
    buttons = page.locator(f"{root} .home .buttons")
    room = page.locator(f"{root} .room").bounding_box()
    assert buttons.bounding_box()["y"] >= room["y"] + room["height"] - 1
    assert page.locator(f"{root} .home").evaluate("h => getComputedStyle(h).overflowY") == "auto"
    page.evaluate(f"() => document.querySelector('{root}').shadowRoot.querySelector('.home').scrollTo(0, 99999)")
    time.sleep(0.2)
    box = buttons.bounding_box()
    assert box["y"] + box["height"] <= side_box["y"] + side_box["height"] + 1
    shot(page, "social-profile-end")
    page.evaluate(f"() => document.querySelector('{root}').shadowRoot.querySelector('.home').scrollTo(0, 0)")
    shot(page, "social-profile")
    # The achievements' page (from your profile): each framed, its gem, the way to the next, all nine.
    page.locator(f"{root} .room .prof .who.clickable").click()
    page.locator(f"{root} .soc-view .emblems .emblem").first.click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side .top h2').textContent === 'Achievements'")
    cards = page.locator(f"{root} .soc-view .achcard")
    assert cards.count() == 4
    read = cards.first
    assert read.locator(".at").inner_text() == "Words read" and read.locator(".av").first.inner_text() == "Gold · 182,340"
    assert read.locator(".tiers > span").count() == 9 and read.locator(".tiers > span.got").count() == 3
    assert read.locator(".tiers > span").nth(8).get_attribute("title") == "Ruby: 10,000,000"
    assert read.locator(".av").last.inner_text() == "250,000 for Emerald"
    shot(page, "achievements")
    page.locator(f"{root} .side .back").click()
    assert view_title(page) == "Your profile"
    page.locator(f"{root} .side .back").click()
    page.locator(f"{root} .home.social-open").wait_for()
    # Off (scrolled down to its button): the lock again, the buttons back at the foot.
    page.evaluate(f"() => document.querySelector('{root}').shadowRoot.querySelector('.home').scrollTo(0, 99999)")
    page.locator(f"{root} .long.social").click()
    page.locator(f"{root} .room .locked:not(.open)").wait_for(state="visible")
    assert page.locator(f"{root} .room .prof").count() == 0 and page.locator(f"{root} .home.social-open").count() == 0
    time.sleep(0.8)
    box = page.locator(f"{root} .long.social").bounding_box()
    assert box["y"] + box["height"] == pytest.approx(page.locator(f"{root} .side > .legal").bounding_box()["y"] - 12, abs=2)
    assert not errors, errors


def test_a_profile_already_on_and_with_a_prestige(browser, site):
    page, errors = open_page(browser, site, "?social=on&level=157")
    root = "sluka-desktop-dock"
    open_side(page)
    prof = page.locator(f"{root} .room .prof .who")
    prof.wait_for(state="visible", timeout=3000)  # (straight to it: it was on already)
    assert prof.locator(".prestige").inner_text() == "I" and prof.locator(".lv b").inner_text() == "157"
    # Prestige I: a pair of stars on its orbit (0.20.8).
    assert prof.locator(".picwrap .orbit").get_attribute("data-stars") == "2"
    shot(page, "social-prestige")
    assert not errors, errors


def test_more_stars_the_higher_the_prestige(browser, site):
    # The orbit (0.20.8): a pair of stars more for each prestige, seven pairs at most; then a star on top: from VIII,
    # larger with a cut centre at IX, eight-pointed from X.
    for level, count, crown in ((57, None, None), (157, "2", ""), (357, "6", ""), (757, "14", ""), (857, "14", "star"),
                                (957, "14", "cut"), (2100, "14", "eight")):
        page, errors = open_page(browser, site, f"?social=on&level={level}")
        open_side(page)
        who = page.locator("sluka-desktop-dock .room .prof .who")
        who.wait_for(state="visible", timeout=3000)
        orbit = who.locator(".orbit")
        top = who.locator(".orbit-top")
        if count is None:
            assert orbit.get_attribute("data-stars") == "0" and orbit.locator(".slot").count() == 1 and top.count() == 0
        else:
            assert orbit.get_attribute("data-stars") == count
            assert (top.get_attribute("data-top") if top.count() else "") == crown
            who.screenshot(path=str(SHOTS / f"orbit-{level}.png"))
        # The frame: a gradient, lighter at the top, darker at the foot.
        assert "linear-gradient(135deg" in who.locator(".pic").evaluate("p => getComputedStyle(p).backgroundImage")
        assert not errors, errors
        page.context.close()


def test_a_profile_whose_numbers_cannot_be_read(browser, site):
    page, errors = open_page(browser, site, "?social=on&profile=error")
    open_side(page)
    note = page.locator("sluka-desktop-dock .room .prof .note.err")
    note.wait_for(state="visible", timeout=3000)
    assert note.inner_text() == "Your numbers could not be read: Sluka’s engine did not answer: it may still be starting."
    assert not errors, errors


def social_page(browser, site, room):
    page, errors = open_page(browser, site, f"?social=on&room={room}")
    open_side(page)
    page.locator("sluka-desktop-dock .room .prof .hubbtn").wait_for(state="visible", timeout=4000)
    return page, errors


def open_hub(page):
    """Groups & ranking (0.20.8): its one big button in the panel, the panel wide."""
    root = "sluka-desktop-dock"
    page.locator(f"{root} .room .hubbtn").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side .top h2').textContent === 'Groups & ranking'")


def to_hub(page):
    """Groups & ranking, from wherever the panel is: back along the trail to it, or opened from the panel's button."""
    root = "sluka-desktop-dock"
    for _ in range(8):
        if page.locator(f"{root} .soc-view .hubtiles").is_visible():
            return
        if page.locator(f"{root} .room .hubbtn").is_visible():
            open_hub(page)
            return
        page.locator(f"{root} .side .back").click()
        time.sleep(0.15)
    raise AssertionError("Groups & ranking could not be reached")


def hub_tile(page, text):
    """One of Groups & ranking's big buttons (the menu reached first)."""
    to_hub(page)
    page.locator(f"{root_of()} .soc-view .hubtile", has_text=text).click()
    page.wait_for_function(f"() => document.querySelector('{root_of()}').shadowRoot.querySelector('.side .top h2').textContent !== 'Groups & ranking'")


def root_of():
    return "sluka-desktop-dock"


def open_moderation(page):
    """Moderation: small, at the foot of Groups & ranking (a moderator's)."""
    to_hub(page)
    page.locator(f"{root_of()} .soc-view .hubmod .linkish").click()
    page.wait_for_function(f"() => document.querySelector('{root_of()}').shadowRoot.querySelector('.side .top h2').textContent === 'Moderation'")


def view_title(page):
    return page.locator("sluka-desktop-dock .side .top h2").inner_text()


def test_making_a_group_and_letting_someone_in(browser, site):
    """A public group, on request: made, its code, a request let in, its settings, and leaving it."""
    page, errors = social_page(browser, site, "make")
    root = "sluka-desktop-dock"
    open_hub(page)
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.groups .note')?.textContent === 'You are in no groups yet.'")
    hub_tile(page, "Make a group")
    view = page.locator(f"{root} .soc-view")
    view.wait_for(state="visible")
    assert view_title(page) == "Make a group"
    # Too short a name: said.
    view.locator("input[aria-label='The group’s name']").fill("ab")
    view.locator("button", has_text="Make the group").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.soc-view .err:not([hidden])')")
    assert "3 to 40 letters" in view.locator(".err:not([hidden])").inner_text()
    view.locator("input[aria-label='The group’s name']").fill("Manga club")
    view.locator("select").nth(2).select_option("8")
    shot(page, "group-make")
    view.locator("button", has_text="Make the group").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side .top h2').textContent === 'Manga club'")
    # Its code, its members (you, its maker), and someone asking to join.
    code = view.locator(".codebox b").inner_text()
    assert len(code) == 9 and code[4] == "-"
    assert view.locator(".mem[data-user='me'] .mn").inner_text().startswith("Akira")
    assert view.locator(".mem[data-user='me'] .lvb").inner_text() == "Lv 57"
    request = view.locator(".mem[data-user='u-mika']")
    assert request.locator(".mn").inner_text() == "Mika"
    shot(page, "group-yours")
    request.locator("button", has_text="Let in").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.soc-view').textContent.includes('2 of 8 members')")
    assert "Asking to join" not in view.inner_text() and view.locator(".mem[data-user='u-mika'] .mn").inner_text() == "Mika"
    assert "do it for free, so a check may take a long while" in view.locator(".modwait").inner_text()
    # Fewer at most: never below its members.
    size = view.locator("select").first
    assert size.locator("option").first.inner_text() == "2"
    size.select_option("2")
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.soc-view').textContent.includes('2 of 2 members')")
    # Back: the profile lists it.
    page.locator(f"{root} .side .back").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.groups .grp')")
    row = page.locator(f"{root} .groups .grp")
    assert row.locator(".gn").inner_text() == "Manga club" and row.locator(".gc").inner_text() == "2/2"
    assert row.locator(".tag").all_inner_texts() == ["Public", "Yours"]
    # Leaving it: it goes to Mika.
    row.click()
    view.locator("button", has_text="Leave the group").click()
    assert "goes to the member who has been in it longest" in view.inner_text()
    view.locator("button", has_text="Leave").last.click()
    # (back on Groups & ranking, still wide: your groups as they are now)
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side .top h2').textContent === 'Groups & ranking'")
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.groups .note')?.textContent === 'You are in no groups yet.'")
    assert not errors, errors


def test_taking_a_member_out_asks_first(browser, site):
    """0.19.1: a group's maker taking a member out -- never at one click: "are you sure?" first, over the panel;
    cancelled (or Escape), nothing happens."""
    page, errors = social_page(browser, site, "kick")
    root = "sluka-desktop-dock"
    hub_tile(page, "Make a group")
    view = page.locator(f"{root} .soc-view")
    view.locator("input[aria-label='The group’s name']").fill("Manga club")
    view.locator("button", has_text="Make the group").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side .top h2').textContent === 'Manga club'")
    view.locator(".mem[data-user='u-mika'] button", has_text="Let in").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.soc-view').textContent.includes('2 of')")
    x = view.locator(".mem[data-user='u-mika'] .x")
    x.click()
    sure = page.locator(f"{root} .veil .sure")
    sure.wait_for()
    assert sure.get_attribute("role") == "alertdialog" and sure.locator("h3").inner_text() == "Take Mika out of the group?"
    assert "no longer be a member of “Manga club”" in sure.inner_text()
    time.sleep(0.3)  # (its fading in)
    shot(page, "take-out-sure")
    # Cancelled: still a member.
    sure.locator("button", has_text="Cancel").click()
    assert page.locator(f"{root} .veil").count() == 0
    assert not any(n == "social/group-remove" for n, _ in page.evaluate("() => globalThis.__calls"))
    # Escape: the same (and the panel stays on the group).
    x.click()
    sure.wait_for()
    page.keyboard.press("Escape")
    assert page.locator(f"{root} .veil").count() == 0 and view_title(page) == "Manga club"
    assert view.locator(".mem[data-user='u-mika']").count() == 1
    # Sure: taken out.
    x.click()
    sure.locator("button.danger", has_text="Take them out").click()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'social/group-remove' && b.user === 'u-mika')")
    page.wait_for_function(f"() => !document.querySelector('{root}').shadowRoot.querySelector(\".soc-view .mem[data-user='u-mika']\")")
    assert not errors, errors


def test_moderation_a_key_reports_suspensions_and_the_red_lock(browser, site):
    """0.20.0: moderator mode with a one-time key from Sluka's owner; the reports settled -- each with why, asked
    first -- a suspension for any number of days, a picture taken down; someone let back; the log.  And a suspended or
    banned account: Sluka social locked in red, until when and why, an appeal from there (the preview: tried on
    yourself, and let back)."""
    from sluka_desktop import socialpreview

    page, errors = social_page(browser, site, "mod")
    root = "sluka-desktop-dock"
    view = page.locator(f"{root} .soc-view")
    open_hub(page)
    assert page.locator(f"{root} .hubmod").count() == 0       # (not a moderator: no way to Moderation)
    page.locator(f"{root} .side .back").click()
    page.locator(f"{root} .room .prof .who.clickable").click()
    view.locator(".custbtn").click()
    key_box = view.locator(".modkey input")
    key_box.scroll_into_view_if_needed()
    key_box.fill("AAAAA-BBBBB-CCCCC-DDDDD")
    view.locator(".modkey button", has_text="Use the key").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.soc-view .err:not([hidden])')")
    assert "not one, or has been used" in view.locator(".err:not([hidden])").last.inner_text()
    key = socialpreview.make_key()
    socialpreview.add_key(preview_for("mod").file.parent, key)
    key_box.fill(key.lower())
    view.locator(".modkey button", has_text="Use the key").click()
    view.locator(".cust .btn.mod", has_text="Open moderation").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side .top h2').textContent === 'Moderation'")
    assert view.locator("h3.part").first.inner_text() == "Reports (2)"
    yuki = view.locator(".mcard[data-target='u-yuki']")
    assert "Reported by Tomas" in yuki.inner_text() and "after being asked to stop" in yuki.inner_text()
    shot(page, "moderation")
    # Without why: not done.
    yuki.locator("button", has_text="Suspend").click()
    page.locator(f"{root} .veil button.danger").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector(\".mcard[data-target='u-yuki'] .err:not([hidden])\")")
    assert "they are told" in yuki.locator(".err").inner_text()
    # With why, for 10 days: asked first, then done.
    yuki.locator("textarea").fill("Harassing a member after being asked to stop.")
    yuki.locator("input.days").fill("10")
    yuki.locator("button", has_text="Suspend").click()
    sure = page.locator(f"{root} .veil .sure")
    assert sure.locator("h3").inner_text() == "Suspend Yuki for 10 days?"
    sure.locator("button.danger").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.soc-view h3.part').textContent === 'Reports (1)'")
    ban = view.locator(".mcard[data-ban='u-yuki']")
    assert "Suspended until" in ban.inner_text() and "Harassing a member" in ban.inner_text()
    assert "suspend (10 days) · Yuki" in view.locator(".mlog").inner_text()
    # Sora's picture taken down.
    sora = view.locator(".mcard[data-target='u-sora']")
    sora.locator("textarea").fill("Someone else's photo.")
    sora.locator("button", has_text="Take the picture down").click()
    page.locator(f"{root} .veil button.danger").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.soc-view h3.part').textContent === 'Reports (0)'")
    # Yuki, out of sight: not on the ranking; then let back.
    assert all(r["id"] != "u-yuki" for r in preview_for("mod").ranking()["rows"])
    ban.locator("button", has_text="Let back").click()
    page.locator(f"{root} .veil button.danger", has_text="Let back").click()
    page.wait_for_function(f"() => !document.querySelector('{root}').shadowRoot.querySelector(\".mcard[data-ban='u-yuki']\")")
    assert any(r["id"] == "u-yuki" for r in preview_for("mod").ranking()["rows"])
    # The preview: yourself suspended -- the lock red, until when, why; an appeal.
    view.locator("button", has_text="Suspend me for 3 days").click()
    away = page.locator(f"{root} .room .away[data-state='suspended']")
    away.wait_for(timeout=4000)
    assert away.locator("h3").inner_text() == "Sluka social is suspended for this account"
    assert away.locator(".until").inner_text().startswith("Until ") and "Preview" in away.locator(".why").inner_text()
    assert away.locator(".icon-lock").evaluate("n => getComputedStyle(n).color") != page.locator(f"{root} .side").evaluate("n => getComputedStyle(n).color")
    assert page.locator(f"{root} .room .prof").count() == 0
    away.locator("textarea").fill("Too short")
    away.locator("button", has_text="Send an appeal").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.away .err:not([hidden])')")
    away.locator("textarea").fill("I was only trying this out in the preview, please let me back.")
    shot(page, "suspended")
    away.locator("button", has_text="Send an appeal").click()
    page.locator(f"{root} .room .away .note", has_text="Your appeal is with the moderators").wait_for()
    # Locked: nothing else of Sluka social answers.
    assert preview_for("mod").standing()["appeal"]["status"] == "open"
    away = page.locator(f"{root} .room .away")
    away.locator("button", has_text="Let me back").click()
    page.locator(f"{root} .room .prof .who.clickable").wait_for(timeout=4000)
    # Banned: for good, unless an appeal.
    open_moderation(page)
    view.locator("button", has_text="Ban me").click()
    banned = page.locator(f"{root} .room .away[data-state='banned']")
    banned.wait_for(timeout=4000)
    assert banned.locator("h3").inner_text() == "Sluka social is banned for this account" and "For good" in banned.inner_text()
    shot(page, "banned")
    banned.locator("button", has_text="Let me back").click()
    page.locator(f"{root} .room .prof .who.clickable").wait_for(timeout=4000)
    assert not errors, errors


def test_finding_groups_banners_and_members_pictures(browser, site):
    """0.20.1: Find groups -- public ones only, by name or tag, narrowed by tags, sorted; each a card with its banner,
    its picture over it, members, tags and where you stand; a group's own banner (its maker's, a licence's); its
    members each with their picture in its frame; a lead moderator's keys."""
    import base64

    from sluka_desktop import socialpreview

    page, errors = open_page(browser, site, "?social=on&room=find&licensed=1")
    root = "sluka-desktop-dock"
    open_side(page)
    hub_tile(page, "Find groups")
    view = page.locator(f"{root} .soc-view")
    cards = view.locator(".gcard")
    cards.first.wait_for()
    assert view_title(page) == "Find groups" and cards.count() == 6
    assert "Study buddies" not in view.inner_text() and "Public" not in [c.inner_text() for c in view.locator(".gcard .tag").all()]
    assert view.locator(".gshown").inner_text() == "Showing 6 of 6 public groups"
    first = cards.first
    assert first.locator(".gban").count() == 1 and first.locator(".gpic").count() == 1 and first.locator(".gcw").inner_text() == "Open to join"
    time.sleep(0.3)
    shot(page, "find-groups")
    # Words: in a name, or a tag.
    view.locator(".gsearch").fill("hangul")
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelectorAll('.gcard').length === 1")
    assert cards.first.locator(".gcn").inner_text() == "Hangul hangout" and cards.first.locator(".gcw").inner_text() == "Joins on request"
    view.locator(".gsearch").fill("")
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelectorAll('.gcard').length === 6")
    # Tags: found, picked (all of them), unpicked.
    view.locator(".tagfind").fill("begin")
    assert view.locator(".gtagpick .tchip").all_inner_texts()[0].startswith("Beginners")
    view.locator(".gtagpick .tchip[data-tag='Beginners']").click()
    view.locator(".tagfind").fill("")
    view.locator(".gtagpick .tchip[data-tag='Japanese']").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.gshown').textContent.startsWith('Showing 2 ')")
    assert sorted(cards.locator(".gcn").all_inner_texts()) == ["Kanji a day", "Manga mornings"]
    assert calls(page, "social/find-groups")[-1]["tags"] == ["Beginners", "Japanese"]
    # A group's page: its banner, its members each in their frame.
    view.locator(".gcard", has_text="Manga mornings").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side .top h2').textContent === 'Manga mornings'")
    assert view.locator(".gban").count() == 1
    view.locator("button", has_text="Join it").click()
    hana = view.locator(".mem[data-user='u-hana']")
    hana.wait_for()
    assert hana.locator(".rpic .picwrap .orbit-top").count() == 1 and hana.locator(".rpic .orbit .slot").get_attribute("data-stone") == "ruby"
    assert view.locator(".mem[data-user='me'] .rpic .picwrap").count() == 1
    time.sleep(0.3)
    shot(page, "group-members-framed")
    # Your own group: a banner, its maker's.
    page.locator(f"{root} .side .back").click()
    page.locator(f"{root} .side .back").click()
    hub_tile(page, "Make a group")
    view.locator("input[aria-label='The group’s name']").fill("Banner club")
    view.locator("button", has_text="Make the group").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side .top h2').textContent === 'Banner club'")
    ctl = view.locator(".picctl", has_text="Its banner")
    ctl.locator("label.opt input").check()
    png = page.evaluate("""() => { const c = document.createElement('canvas'); c.width = 1500; c.height = 300;
      const g = c.getContext('2d'); g.fillStyle = '#7a2f7f'; g.fillRect(0, 0, 1500, 300); return c.toDataURL('image/png').split(',')[1]; }""")
    ctl.locator("input[type=file]").set_input_files(files=[{"name": "b.png", "mimeType": "image/png", "buffer": base64.b64decode(png)}])
    view.locator(".gban img").wait_for()
    assert "Waiting for a moderator’s yes" in view.locator(".picctl", has_text="Its banner").inner_text()
    # A lead moderator: keys for moderators who cannot make them.
    key = socialpreview.make_key()
    socialpreview.add_key(preview_for("find").file.parent, key, lead=True)
    assert preview_for("find").redeem(key)["lead"] is True
    page.locator(f"{root} .side .back").click()
    open_moderation(page)
    view.locator("button", has_text="Make a moderator key").click()
    made = view.locator(".codebox b")
    made.wait_for()
    assert len(made.inner_text()) == 23 and "Shown this once" in view.inner_text()
    assert not errors, errors


def test_waiting_for_a_moderators_yes_and_the_ranking_by_exp_gained(browser, site):
    """0.20.3: what waits for a moderator's yes -- a group's name, a tag of its own, a picture -- let through or refused
    (why needed, asked first); the maker then told.  And the level ranking by EXP gained: 1 day to All Time."""
    from sluka_desktop import socialpreview

    page, errors = social_page(browser, site, "queue")
    root = "sluka-desktop-dock"
    view = page.locator(f"{root} .soc-view")
    key = socialpreview.make_key()
    socialpreview.add_key(preview_for("queue").file.parent, key)
    preview_for("queue").redeem(key)
    # (the profile drawn again, as a moderator's: once past your profile and back)
    page.locator(f"{root} .room .prof .who.clickable").click()
    page.locator(f"{root} .side .back").click()
    open_moderation(page)
    waiting = view.locator(".mcard[data-item]")
    assert view.locator("h3.part", has_text="Waiting for a yes").inner_text() == "Waiting for a yes (3)"
    assert [c.get_attribute("data-kind") for c in waiting.all()] == ["group-name", "tag", "group-picture"]
    assert view.locator(".mcard[data-kind='group-picture'] img.qimg").get_attribute("src").startswith("data:image/png")
    assert "Night owls kanji" in view.locator(".mcard[data-kind='group-name']").inner_text()
    shot(page, "waiting-for-a-yes")
    view.locator(".mcard[data-kind='group-name'] button", has_text="Let through").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelectorAll('.mcard[data-item]').length === 2")
    tag = view.locator(".mcard[data-kind='tag']")
    tag.locator("button", has_text="Refuse").click()
    page.locator(f"{root} .veil button.danger").click()
    tag.locator(".err:not([hidden])").wait_for()
    tag.locator("textarea").fill("Not a level Sluka uses.")
    tag.locator("button", has_text="Refuse").click()
    page.locator(f"{root} .veil button.danger").click()
    page.wait_for_function(f"() => document.querySelectorAll && document.querySelector('{root}').shadowRoot.querySelectorAll('.mcard[data-item]').length === 1")
    assert preview_for("queue").find_groups("night owls")["groups"][0]["name"] == "Night owls kanji"
    assert "JLPT N2" not in [t["text"] for t in preview_for("queue").data["groups"]["g-night"]["tags"]]
    # The level ranking, by EXP gained.
    page.locator(f"{root} .side .back").click()
    hub_tile(page, "Level ranking")
    spans = view.locator(".rspans .ptab")
    spans.first.wait_for()
    assert spans.all_inner_texts() == ["1 Day", "7 Days", "30 Days", "6 Months", "1 Year", "All Time"]
    head = view.locator(".lbhead")
    assert head.locator(".lbtitle").inner_text() == "Leaderboard" and head.locator("svg.trophy").count() == 1
    assert head.evaluate("h => h.compareDocumentPosition(h.parentNode.querySelector('.rank')) & Node.DOCUMENT_POSITION_FOLLOWING")
    title_style = head.locator(".lbtitle").evaluate("e => [getComputedStyle(e).fontWeight, getComputedStyle(e).fontStyle, getComputedStyle(e).fontSize]")
    assert int(title_style[0]) >= 700 and title_style[1] == "italic" and float(title_style[2][:-2]) >= 30
    # (on the left, the trophy first: in line with the list's own left edge)
    trophy, first = head.locator("svg.trophy").bounding_box(), view.locator(".rank").first.bounding_box()
    assert abs(trophy["x"] - first["x"]) < 4 and trophy["width"] >= 44
    assert view.locator(".rspans .ptab[aria-selected='true']").inner_text() == "All Time"
    assert view.locator(".rank").first.locator(".rx").inner_text().endswith(" EXP") and not view.locator(".rank").first.locator(".rx").inner_text().startswith("+")
    spans.nth(1).click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector(\".rspans .ptab[aria-selected='true']\")?.textContent === '7 Days'")
    gained = [int(t.replace("+", "").replace(" EXP", "").replace(",", "")) for t in view.locator(".rank .rx").all_inner_texts()]
    assert gained == sorted(gained, reverse=True) and view.locator(".gbhead h4").text_content() == "EXP gained in the last 7 days"
    assert calls(page, "social/ranking")[-1] == {"period": "7d"}
    shot(page, "ranking-gained")
    # (still one step on the way back: the ranking, not one for each span -- back to Groups & ranking, then the panel)
    page.locator(f"{root} .side .back").click()
    assert view_title(page) == "Groups & ranking"
    page.locator(f"{root} .side .back").click()
    page.locator(f"{root} .side .home").wait_for(state="visible")
    assert not errors, errors


def test_joining_with_a_code_a_group_that_shares_numbers(browser, site):
    page, errors = social_page(browser, site, "code")
    root = "sluka-desktop-dock"
    hub_tile(page, "Join with a code")
    view = page.locator(f"{root} .soc-view")
    view.locator("input.code").fill("nope-nope")
    view.locator("button", has_text="Look it up").click()
    page.wait_for_function(f"() => !document.querySelector('{root}').shadowRoot.querySelector('.soc-view .err').hidden")
    assert view.locator(".err").inner_text() == "No group has this code."
    view.locator("input.code").fill("stdy bdds")
    view.locator("input.code").press("Enter")
    view.locator(".grp .gn", has_text="Study buddies").wait_for()
    assert view.locator(".grp .tag").all_inner_texts() == ["Private", "Numbers shared"]
    # Not without saying yes to showing your numbers to its members.
    view.locator("button", has_text="Join it").click()
    page.wait_for_function(f"() => !document.querySelector('{root}').shadowRoot.querySelector('.soc-view .err').hidden")
    assert "say yes to that to join it" in view.locator(".err").inner_text()
    view.locator("label.opt input").check()
    shot(page, "group-join-code")
    view.locator("button", has_text="Join it").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side .top h2').textContent === 'Study buddies'")
    # Its members' numbers, shown to one another; yours among them; not the maker, so no settings.
    tomas = view.locator(".mem[data-user='u-tomas'] .ms")
    assert tomas.inner_text() == "980,000 words read · 410.5 h listened · 22,900 Anki reviews · 9,870 known"
    assert view.locator(".mem[data-user='me'] .ms").inner_text().startswith("182,340 words read")
    assert view.locator(".mem .x").count() == 0 and "Its settings" not in view.inner_text()
    shot(page, "group-shared-numbers")
    # (0.20.2) The group's numbers: its totals, its leaderboard, its days -- all its members together.
    stats = view.locator(".gstats")
    stats.scroll_into_view_if_needed()
    total_read = 120_000 + 980_000 + 182_340
    assert stats.locator(".num[data-stat='read'] .v").inner_text() == f"{total_read:,}"
    assert stats.locator(".num[data-stat='listen'] .v").inner_text() == "611 h"
    board = stats.locator(".gbrow")
    assert board.count() == 3 and board.first.get_attribute("data-user") in ("u-tomas", "u-kenji", "me")
    stats.locator(".gbhead select").select_option("read")
    assert [r.get_attribute("data-user") for r in board.all()] == ["u-tomas", "me", "u-kenji"]
    assert board.nth(1).locator(".gbv").inner_text() == "182,340 words" and board.nth(1).locator(".tag").inner_text() == "You"
    assert board.first.locator(".rpic .picwrap").count() == 1
    charts = stats.locator(".daychart")
    assert [c.get_attribute("data-key") for c in charts.all()] == ["learn_h", "listen_h", "read", "exp"]
    assert all(c.locator(".hit").count() == 30 for c in charts.all())
    charts.nth(2).locator(".hit").nth(29).hover()
    assert "words" in charts.nth(2).locator(".ctip").inner_text()
    time.sleep(0.2)
    shot(page, "group-stats")
    # All the charts at once, from the toggle above them: weekly, monthly, All Time (since the beginning).
    tabs = stats.locator(".ptabs.global .ptab")
    assert tabs.all_inner_texts() == ["Daily", "Weekly", "Monthly", "All Time"]
    assert stats.locator(".ptabs.global .ptab[aria-selected='true']").inner_text() == "Daily"
    tabs.nth(1).click()
    assert charts.first.locator("h4").text_content() == "Time spent learning, each week"
    assert all(c.locator(".hit").count() == 26 for c in charts.all()) and "in 26 weeks" in charts.first.locator(".cmeta").inner_text()
    tabs.nth(2).click()
    assert charts.nth(3).locator("h4").text_content() == "EXP earned, each month" and charts.first.locator(".hit").count() == 12
    tabs.nth(3).click()
    # (Kenji: 200 days of learning; Tomas: 700 -- since Tomas's first month)
    forever = charts.first.locator(".hit").count()
    assert 23 <= forever <= 25 and "since the beginning" in charts.first.locator(".cmeta").inner_text()
    assert charts.first.locator(".caxis span").last.inner_text() == "this month"
    # One toggle, above them all (none under each chart).
    assert stats.locator(".ptabs").count() == 1 and stats.locator(".ptabs.global .ptab[aria-selected='true']").inner_text() == "All Time"
    time.sleep(0.2)
    shot(page, "group-stats-forever")
    assert not errors, errors


def test_asking_to_join_a_public_group(browser, site):
    page, errors = social_page(browser, site, "ask")
    root = "sluka-desktop-dock"
    hub_tile(page, "Find groups")
    view = page.locator(f"{root} .soc-view")
    view.locator(".gcard", has_text="Late-night readers").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side .top h2').textContent === 'Late-night readers'")
    # Not a member: no code, no members shown.
    assert view.locator(".codebox").count() == 0 and view.locator(".mem").count() == 0
    view.locator("label.opt input").check()
    view.locator("button", has_text="Ask to join").click()
    view.locator("button", has_text="Take back my request").wait_for()
    assert "its maker lets you in" in view.inner_text()
    page.locator(f"{root} .side .back").click()
    assert view_title(page) == "Find groups"
    page.locator(f"{root} .side .back").click()
    page.locator(f"{root} .groups .grp .tag.wait").wait_for()
    assert not errors, errors


def test_the_ranking_someone_s_profile_and_reporting_it(browser, site):
    page, errors = social_page(browser, site, "rank")
    root = "sluka-desktop-dock"
    hub_tile(page, "Level ranking")
    view = page.locator(f"{root} .soc-view")
    view.locator(".rank").first.wait_for()
    rows = view.locator(".rank")
    # Hana first: every prestige (level 1000 and more); then Lena, prestige I.
    assert rows.first.locator(".rn").inner_text().startswith("Hana") and rows.first.locator(".roman").inner_text() == "X"  # (level 1096)
    assert rows.nth(1).locator(".rn").inner_text().startswith("Lena") and rows.nth(1).locator(".roman").inner_text() == "I"
    you = view.locator(".rank.you")
    assert you.locator(".rn").inner_text().startswith("Akira") and you.locator(".lvb").inner_text() == "Lv 57"
    shot(page, "ranking")
    # Lena shows everything: numbers, achievements, languages, her public group.
    rows.nth(1).click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side .top h2').textContent === 'Lena'")
    # (0.19.0: and her reading against listening, as a ratio)
    assert view.locator(".num").count() == 6 and view.locator(".emblem").count() == 4
    assert view.locator(".num[data-stat='ratio'] .v").inner_text() == "1/5"
    assert view.locator(".picwrap .orbit").get_attribute("data-stars") == "2"  # (level 180: prestige I)
    assert view.locator(".chips span").all_inner_texts() == ["Japanese", "Chinese", "Korean"]
    assert view.locator(".grp .gn").all_inner_texts() == ["Kanji a day", "Podcast walkers"]
    shot(page, "profile-other")
    view.locator(".emblem").first.click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side .top h2').textContent === 'Lena’s achievements'")
    assert view.locator(".achcard").count() == 4
    # Back, step by step: Lena's profile, then the ranking.
    page.locator(f"{root} .side .back").click()
    assert view_title(page) == "Lena"
    page.locator(f"{root} .side .back").click()
    assert view_title(page) == "Level ranking"
    # Sora keeps everything private: only the level; reporting it, with why, hides the picture (five reports).
    view.locator(".rank", has_text="Sora").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side .top h2').textContent === 'Sora'")
    assert "keeps their numbers private" in view.inner_text() and view.locator(".num").count() == 0
    view.locator("button", has_text="Report…").click()
    view.locator("textarea").fill("no")
    view.locator("button", has_text="Send the report").click()
    page.wait_for_function(f"() => !document.querySelector('{root}').shadowRoot.querySelector('.report .err').hidden")
    assert view.locator(".report .err").inner_text() == "Say why, in 5 to 500 letters."
    view.locator("textarea").fill("Their picture is explicit.")
    shot(page, "report")
    view.locator("button", has_text="Send the report").click()
    view.locator(".report .note").wait_for()
    assert "hidden for a month" in view.locator(".report .note").inner_text()
    # Again: the picture blurred, and no second report.
    page.locator(f"{root} .side .back").click()
    view.locator(".rank", has_text="Sora").click()
    view.locator(".pic.blurred").wait_for()
    assert view.locator(".report .note").inner_text() == "You reported this profile: a moderator reads it."
    # A group's members open their profiles too.
    page.locator(f"{root} .side .back").click()
    page.locator(f"{root} .side .back").click()
    assert view_title(page) == "Groups & ranking"
    hub_tile(page, "Find groups")
    view.locator(".gcard", has_text="Kanji a day").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side .top h2').textContent === 'Kanji a day'")
    view.locator("button", has_text="Join it").click()
    view.locator(".mem.clickable[data-user='u-tomas']").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side .top h2').textContent === 'Tomas'")
    assert not errors, errors


def test_a_licence_holder_s_picture(browser, site):
    """A picture for your profile: a licence's, 18 or older said, kept whole (0.19.1: its shorter side 512 pixels at
    most) and placed in its circle by hand -- dragged in your profile's head, zoomed with a slider; shown so in the
    panel."""
    page, errors = open_page(browser, site, "?social=on&licensed=1")
    root = "sluka-desktop-dock"
    open_side(page)
    page.locator(f"{root} .room .prof .who.clickable").click()
    view = page.locator(f"{root} .soc-view")
    # (in Customize, under your EXP: 0.19.0)
    view.locator(".custbtn").click()
    pick = view.locator(".picctl button", has_text="Add a picture")
    pick.click()
    assert "18 or older" in view.locator(".picctl .err").inner_text()
    view.locator(".picctl label.opt input").check()
    # A wide picture: kept whole, its middle shown as it comes.
    png = page.evaluate("""() => { const c = document.createElement('canvas'); c.width = 600; c.height = 300;
      const g = c.getContext('2d'); g.fillStyle = '#2f6fdb'; g.fillRect(0, 0, 600, 300); g.fillStyle = '#ffcc00'; g.fillRect(150, 0, 300, 300);
      return c.toDataURL('image/png').split(',')[1]; }""")
    import base64
    view.locator(".picctl input[type=file]").set_input_files(files=[{"name": "me.png", "mimeType": "image/png", "buffer": base64.b64decode(png)}])
    page.wait_for_function("() => globalThis.__calls.some(([n]) => n === 'social/picture')")
    sent = calls(page, "social/picture")[-1]
    assert sent["adult"] is True and sent["data"].startswith("data:image/webp;base64,") and sent["fit"] == {"x": 50, "y": 50, "zoom": 1}
    size = page.evaluate("""(d) => new Promise((ok) => { const i = new Image(); i.onload = () => ok([i.width, i.height]); i.src = d; })""", sent["data"])
    assert size == [600, 300]
    pic = view.locator(".who .pic.has-picture")
    pic.wait_for()
    assert pic.locator("img").get_attribute("src").startswith("data:image/webp")
    # Waiting for a moderator's yes; a new one not before 24 hours (0.20.3).
    view.locator(".picctl .review.wait").wait_for()
    assert "once every 24 hours" in view.locator(".picctl .onceaday").inner_text()
    assert view.locator(".picctl .again").inner_text() == "You can add a new picture again in 24 hours."
    assert view.locator(".picctl button", has_text="Change the picture").is_disabled()
    # Dragged left in the head (drawn 1.65 times as big there): more of its right side in the circle; then zoomed in.
    head = view.locator(".cust .phead .bslot .pic.movable")
    head.scroll_into_view_if_needed()
    box = head.bounding_box()
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.mouse.down()
    page.mouse.move(box["x"] + box["width"] / 2 - 30, box["y"] + box["height"] / 2, steps=5)
    page.mouse.up()
    page.wait_for_function("() => globalThis.__calls.some(([n]) => n === 'social/picture-fit')")
    fit = calls(page, "social/picture-fit")[-1]["fit"]
    # (half of its width to spare in a 56-pixel circle: 56 pixels; 30 on the screen are 18.2 its own -- a third of it)
    assert fit["x"] == pytest.approx(50 + 30 / 1.65 / 56 * 100, abs=1.5) and fit["y"] == 50
    view.locator(".picctl .zoom input").evaluate("z => { z.value = '2'; z.dispatchEvent(new Event('input')); z.dispatchEvent(new Event('change')); }")
    page.wait_for_function("() => globalThis.__calls.filter(([n]) => n === 'social/picture-fit').some(([, b]) => b.fit.zoom === 2)")
    assert head.locator("img").evaluate("i => i.style.transform") == "scale(2)"
    # The name's first letter gone with a picture there (0.18.9).
    assert pic.text_content() == ""
    shot(page, "my-picture")
    # On your profile too, drawn again, as placed; and in the panel.
    page.locator(f"{root} .side .back").click()
    assert view.locator(".phead .pic.has-picture").text_content() == ""
    assert view.locator(".phead .pic img").evaluate("i => i.style.transform") == "scale(2)"
    page.locator(f"{root} .side .back").click()
    page.locator(f"{root} .room .prof .who .pic.has-picture").wait_for()
    assert page.locator(f"{root} .room .prof .who .pic.has-picture").text_content() == ""
    assert page.locator(f"{root} .room .prof .who .pic img").evaluate("i => i.style.objectPosition").startswith(f"{fit['x']}%")
    assert not errors, errors


def test_the_panel_in_the_extension_s_colours(browser, site):
    """On Sluka's own pages, the panel's ground is the extension's cards' -- Dark, Pure black -- as its theme has it."""
    page, errors = open_page(browser, site, "?dark=1")
    root = "sluka-desktop-dock"
    page.evaluate("() => document.documentElement.style.setProperty('--surface-1', '#0e0e0d')")
    open_side(page)
    assert page.locator(f"{root} .side").evaluate("s => getComputedStyle(s).backgroundColor") == "rgb(14, 14, 13)"
    page.evaluate("() => document.documentElement.style.setProperty('--surface-1', '#191918')")
    page.locator(f"{root} .handle").click()
    time.sleep(0.3)
    open_side(page)
    assert page.locator(f"{root} .side").evaluate("s => getComputedStyle(s).backgroundColor") == "rgb(25, 25, 24)"
    assert not errors, errors


def test_your_secret_rival(browser, site):
    """Under your name and level: a target round someone unseen, and hints in per cent only."""
    page, errors = open_page(browser, site, "?social=on")
    root = "sluka-desktop-dock"
    open_side(page)
    card = page.locator(f"{root} .room .prof .rival")
    card.wait_for(timeout=4000)
    assert card.locator(".rv-t").inner_text() == "Secret rival"
    assert card.locator(".rv-w").inner_text() == "This week your secret rival is 18% ahead of you."
    assert card.locator("[data-what='read']").inner_text() == "Your secret rival read 15% more than you today."
    assert card.locator("[data-what='listened']").inner_text() == "You listened 28% more than your secret rival today."
    assert card.locator("[data-what='read'] b").get_attribute("class") == "down"
    assert card.locator("[data-what='listened'] b").get_attribute("class") == "up"
    assert card.locator(".boost").count() == 0 and "won" not in card.get_attribute("class")
    # Under the name and level, above the way to the groups (0.20.8: one big button).
    who = page.locator(f"{root} .room .prof .who").bounding_box()
    assert card.bounding_box()["y"] > who["y"] and card.bounding_box()["y"] < page.locator(f"{root} .room .prof .hubbtn").bounding_box()["y"]
    shot(page, "rival")
    assert not errors, errors


def test_a_rival_conquered_and_its_boost(browser, site):
    page, errors = open_page(browser, site, "?social=on&rival=won")
    root = "sluka-desktop-dock"
    open_side(page)
    card = page.locator(f"{root} .room .prof .rival.won")
    card.wait_for(timeout=4000)
    assert card.locator(".tag.won").inner_text() == "Conquered"
    assert card.locator(".rv-w").inner_text() == "You caught up with your secret rival this week."
    assert card.locator("[data-what='listened']").inner_text() == "Your secret rival has listened today; you have not yet."
    assert card.locator(".boost").inner_text().startswith("+20% EXP until") and "+2,400 so far" in card.locator(".boost").inner_text()
    shot(page, "rival-won")
    assert not errors, errors


def test_your_stone_under_your_picture(browser, site):
    """The band under the picture, and in its setting the stone you chose from those you have unlocked."""
    page, errors = open_page(browser, site, "?social=on")
    root = "sluka-desktop-dock"
    open_side(page)
    who = page.locator(f"{root} .room .prof .who.clickable")
    who.wait_for(timeout=4000)
    assert who.locator(".orbit .slot").count() == 1 and who.locator(".orbit .slot").get_attribute("data-stone") == ""
    who.click()
    view = page.locator(f"{root} .soc-view")
    view.locator(".custbtn").click()
    stones = view.locator(".stones .stone")
    assert stones.count() == 10
    assert [b.get_attribute("data-gem") for b in stones.all() if b.is_enabled()] == ["", "bronze", "silver", "gold", "emerald"]
    assert view.locator(".stone[data-gem='ruby']").is_disabled()
    view.locator(".stone[data-gem='emerald']").click()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'social/stone' && b.gem === 'emerald')")
    view.locator(".stone[data-gem='emerald'][aria-pressed='true']").wait_for()
    assert view.locator(".who .orbit .slot").get_attribute("data-stone") == "emerald"
    shot(page, "stone")
    page.locator(f"{root} .side .back").click()
    view.locator(".phead .orbit .slot[data-stone='emerald']").wait_for()
    page.locator(f"{root} .side .back").click()
    page.locator(f"{root} .room .prof .who .orbit .slot[data-stone='emerald']").wait_for()
    assert not errors, errors


def test_milestones_below_the_achievements_and_a_title(browser, site):
    """Done-once milestones, each a rosette with its title, in the profile's Milestones tab (0.20.6); one shown under
    your name.  The achievements' own page: the four alone, centred."""
    page, errors = open_page(browser, site, "?social=on")
    root = "sluka-desktop-dock"
    open_side(page)
    page.locator(f"{root} .room .prof .who.clickable").click()
    view = page.locator(f"{root} .soc-view")
    view.locator(".emblems .emblem").first.click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side .top h2').textContent === 'Achievements'")
    assert view.locator(".achcard").count() == 4 and view.locator(".milegrid, h3.part").count() == 0
    grid, cards = view.locator(".achgrid").bounding_box(), [c.bounding_box() for c in view.locator(".achcard").all()]
    left, right = min(c["x"] for c in cards), max(c["x"] + c["width"] for c in cards)
    assert abs((left - grid["x"]) - (grid["x"] + grid["width"] - right)) < 3        # (centred)
    assert len({round(c["y"]) for c in cards}) == 2                               # (two by two)
    # Each card's nine gems inside it, side by side, none over the next.
    for card in view.locator(".achcard").all():
        box, tiers = card.bounding_box(), [t.bounding_box() for t in card.locator(".tiers > span").all()]
        assert len(tiers) == 9 and tiers[-1]["x"] + tiers[-1]["width"] <= box["x"] + box["width"]
        assert all(a["x"] + a["width"] <= b["x"] + 0.5 for a, b in zip(tiers, tiers[1:]))
    shot(page, "achievements-page")
    page.locator(f"{root} .side .back").click()
    profile_tab(view, "milestones")
    miles = view.locator(".milegrid:not(.secrets) .mile")
    assert view.locator("h4:not(.sechead)", has_text="Milestones").inner_text().startswith("MILESTONES · 9 OF 15") and miles.count() == 15
    assert view.locator(".emblems").count() == 0 or not view.locator(".emblems").first.is_visible()
    assert view.locator(".mile.no").count() == 6 and view.locator(".mile.no .use").count() == 0
    # Games played with Sluka, and the four achievements together (0.18.9): their own rosettes.
    assert view.locator(".mile[data-key='play-1h'] .mt").inner_text() == "Press Start"
    assert view.locator(".mile[data-key='balance-bronze'] .md").inner_text() == "Bronze or better in all four achievements"
    worm = view.locator(".mile[data-key='read-5k']")
    assert worm.locator(".mt").inner_text() == "Bookworm" and worm.locator(".md").inner_text() == "5,000 words read in a day"
    worm.locator(".use").click()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'social/title' && b.key === 'read-5k')")
    view.locator(".mile[data-key='read-5k'] .use[aria-pressed='true']").wait_for()
    assert view_title(page) == "Your profile" and view.locator(".proftabs .ptab[aria-selected='true']").inner_text() == "Milestones"
    view.locator(".milegrid").first.scroll_into_view_if_needed()
    shot(page, "milestones")
    page.locator(f"{root} .side .back").click()
    page.locator(f"{root} .room .prof .who .ttl").wait_for()
    assert page.locator(f"{root} .room .prof .who .ttl").inner_text() == "Bookworm"
    assert not errors, errors


def test_exp_each_day_and_framed_pictures_in_the_ranking(browser, site):
    """0.18.9: the ranking's rows each with its picture in its frame (crystals and stone); your EXP of each of the last
    30 days on your profile, said to be seen by others while you are on the ranking; someone's on theirs; Hana, with
    every prestige."""
    page, errors = social_page(browser, site, "chart")
    root = "sluka-desktop-dock"
    view = page.locator(f"{root} .soc-view")
    page.locator(f"{root} .room .prof .who.clickable").click()
    chart = view.locator(".xpchart")
    chart.wait_for()
    assert chart.locator("h4").text_content() == "EXP per day"
    # 30 days, one bar each (but the three days off), hovering one says its day's EXP.
    assert chart.locator(".hit").count() == 30 and chart.locator(".bar").count() == 27
    assert "1,024,500 EXP in the last 30 days" in chart.locator(".cmeta").inner_text()
    assert "best 94,500 (Nov 27)" in chart.locator(".cmeta").inner_text()
    assert chart.locator("table.sr tr").count() == 30
    chart.locator(".hit").nth(21).hover()
    assert chart.locator(".ctip").inner_text() == "Nov 27: 94,500 EXP"
    assert view.locator(".xpchart h4 .only").count() == 0  # (you are on the ranking: others see it)
    chart.scroll_into_view_if_needed()
    shot(page, "exp-per-day")
    page.locator(f"{root} .side .back").click()
    hub_tile(page, "Level ranking")
    view.locator(".rank").first.wait_for()
    # Each row: its picture in its frame, with its stone; no initial over a picture.
    hana = view.locator(".rank[data-user='u-hana']")
    assert hana.locator(".rpic .picwrap .orbit").get_attribute("data-stars") != "0"
    assert hana.locator(".orbit .slot").get_attribute("data-stone") == "ruby"
    assert view.locator(".rank .rpic .pic").count() == view.locator(".rank").count()
    shot(page, "ranking-framed")
    hana.click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side .top h2').textContent === 'Hana'")
    assert view.locator(".who .ttl").inner_text() == "Grand Master" and view.locator(".who .prestige").inner_text() == "X"
    # Her star on top (0.20.8: eight-pointed, prestige X): drawn after her picture, in front of it, above its top.
    wrap = view.locator(".phead .picwrap")
    assert wrap.evaluate("w => w.lastElementChild.getAttribute('class')") == "orbit-top"
    assert wrap.locator(".orbit-top").get_attribute("data-top") == "eight"
    assert wrap.locator(".orbit-top").evaluate("c => getComputedStyle(c).zIndex") == "1"
    star = wrap.locator(".orbit-top path").last.bounding_box()
    pic = wrap.locator(".pic").bounding_box()
    assert star["y"] + star["height"] < pic["y"] + 2
    # Her orbit: seven pairs of stars, none past her shoulders (the top clear but for the one star).
    assert wrap.locator(".orbit").get_attribute("data-stars") == "14"
    # Her achievements: centred, bigger.
    assert view.locator(".emblems.big").evaluate("e => getComputedStyle(e).justifyContent") == "center"
    assert view.locator(".emblems.big .emblem svg").first.get_attribute("width") == "134"
    view.locator(".xpchart").wait_for()
    assert view.locator(".xpchart .hit").count() == 30
    shot(page, "every-prestige")
    assert not errors, errors


def test_a_banner_and_your_colours(browser, site):
    """0.19.0, Customize: your profile's head on top as it is drawn; a banner (a licence's, 18 or older said, made 1600
    pixels wide at most), dragged into place there and zoomed; your level bar's, chart's and icons' colours; your
    profile as others see it; the banner taken away again."""
    import base64

    page, errors = open_page(browser, site, "?social=on&licensed=1&level=157")
    root = "sluka-desktop-dock"
    open_side(page)
    page.locator(f"{root} .room .prof .who.clickable").click()
    view = page.locator(f"{root} .soc-view")
    view.locator(".custbtn").click()
    head = view.locator(".cust .phead")
    head.wait_for()
    assert head.locator(".bimg img").count() == 0 and "No banner yet" in view.locator(".bannerctl").inner_text()
    view.locator(".bannerctl button", has_text="Add a banner").click()
    assert "18 or older" in view.locator(".bannerctl .err").inner_text()
    view.locator(".bannerctl label.opt input").check()
    png = page.evaluate("""() => { const c = document.createElement('canvas'); c.width = 2400; c.height = 480;
      const g = c.getContext('2d'); g.fillStyle = '#203a6b'; g.fillRect(0, 0, 2400, 480); g.fillStyle = '#f08a3c'; g.fillRect(1200, 0, 1200, 480);
      return c.toDataURL('image/png').split(',')[1]; }""")
    view.locator(".bannerctl input[type=file]").set_input_files(files=[{"name": "wide.png", "mimeType": "image/png", "buffer": base64.b64decode(png)}])
    page.wait_for_function("() => globalThis.__calls.some(([n]) => n === 'social/banner')")
    sent = calls(page, "social/banner")[-1]
    assert sent["adult"] is True and sent["data"].startswith("data:image/webp;base64,") and sent["fit"] == {"x": 50, "y": 50, "zoom": 1}
    size = page.evaluate("""(d) => new Promise((ok) => { const i = new Image(); i.onload = () => ok([i.width, i.height]); i.src = d; })""", sent["data"])
    assert size == [1600, 320]
    img = view.locator(".cust .phead .bimg.movable img")
    img.wait_for()
    # Dragged left (wider than its frame, 5 to 4): more of its right side shows.
    # (the page kept where it was, at the banner's buttons: up to the head)
    view.locator(".cust .phead .bimg").scroll_into_view_if_needed()
    box = view.locator(".cust .phead .bimg").bounding_box()
    page.mouse.move(box["x"] + 700, box["y"] + 60)
    page.mouse.down()
    page.mouse.move(box["x"] + 600, box["y"] + 60, steps=6)
    page.mouse.up()
    page.wait_for_function("() => globalThis.__calls.some(([n]) => n === 'social/banner-fit')")
    fit = calls(page, "social/banner-fit")[-1]["fit"]
    assert fit["x"] > 50 and fit["y"] == 50 and fit["zoom"] == 1
    # Zoomed in.
    view.locator(".bannerctl .zoom input").evaluate("z => { z.value = '1.8'; z.dispatchEvent(new Event('input')); z.dispatchEvent(new Event('change')); }")
    page.wait_for_function("() => globalThis.__calls.filter(([n]) => n === 'social/banner-fit').some(([, b]) => b.fit.zoom === 1.8)")
    assert img.evaluate("i => i.style.transform") == "scale(1.8)"
    # Your colours: the level bar blue, the chart orange, the icons any colour.
    view.locator(".swatches[aria-label='Level bar'] .swatch[data-colour='#2f6fdb']").click()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'social/colours' && b.part === 'bar' && b.colour === '#2f6fdb')")
    view.locator(".swatches[aria-label='EXP per day'] .swatch[data-colour='#e8822a'][aria-checked='false']").click()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'social/colours' && b.part === 'chart' && b.colour === '#e8822a')")
    view.locator(".swatches[aria-label='EXP per day'] .swatch[data-colour='#e8822a'][aria-checked='true']").wait_for()
    view.locator(".swatches[aria-label='Number icons'] input[type=color]").evaluate(
        "i => { i.value = '#0a7f6e'; i.dispatchEvent(new Event('change')); }")
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'social/colours' && b.part === 'icons' && b.colour === '#0a7f6e')")
    view.locator(".crow[data-part='icons'] .swatch.custom[aria-checked='true']").wait_for()
    shot(page, "customize-banner")
    # Your profile, drawn again: the banner as it sits, the bar, chart and icons in your colours.
    page.locator(f"{root} .side .back").click()
    assert view_title(page) == "Your profile"
    shown = view.locator(".phead .bimg img")
    assert shown.evaluate("i => i.style.transform") == "scale(1.8)" and shown.evaluate("i => i.style.objectPosition").startswith(f"{fit['x']}%")
    assert view.locator(".bar i").evaluate("i => getComputedStyle(i).backgroundColor") == "rgb(47, 111, 219)"
    assert view.locator(".xpchart .bar").first.evaluate("b => getComputedStyle(b).fill") == "rgb(232, 130, 42)"
    assert view.locator(".num .nic").first.evaluate("n => getComputedStyle(n).color") == "rgb(10, 127, 110)"
    shot(page, "my-profile-banner")
    # As others see it: only your level and the chart (on the ranking); nothing marked, no Customize.
    view.locator(".custbtn").click()
    view.locator(".cust button", has_text="See it as others do").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side .top h2').textContent === 'As others see it'")
    assert view.locator(".num").count() == 0 and view.locator(".emblem").count() == 0 and view.locator(".custbtn").count() == 0
    assert view.locator(".xpchart").count() == 1 and view.locator(".only").count() == 0
    # (0.20.6: your milestones shown as it comes -- so not "only your level"; your achievements kept to yourself, locked)
    assert "Only your level is shown" not in view.inner_text()
    profile_tab(view, "milestones")
    assert view.locator(".mlock").count() == 0
    assert view.locator(".milegrid:not(.secrets) .mile").count() == 15 and view.locator(".mile .use").count() == 0
    page.locator(f"{root} .side .back").click()
    # The banner taken away: your level's colour again.
    view.locator(".bannerctl button", has_text="Remove it").click()
    page.wait_for_function("() => globalThis.__calls.some(([n]) => n === 'social/banner-remove')")
    view.locator(".cust .phead .bimg:not(.movable)").wait_for()
    assert view.locator(".cust .phead .bimg img").count() == 0
    assert not errors, errors


def test_your_frame_crystal_gem_or_none(browser, site):
    """0.19.0: your picture's frame, in Customize -- the crystals of your prestige (as it comes; with a stone in their
    band, picked only then), a plain ring in the gradient of a gem you have unlocked, or none -- each shown as your
    picture would wear it; worn on your profile, in the panel and on the ranking, where others' frames show too."""
    page, errors = social_page(browser, site, "frames")
    root = "sluka-desktop-dock"
    page.locator(f"{root} .room .prof .who.clickable").click()
    view = page.locator(f"{root} .soc-view")
    view.locator(".custbtn").click()
    opts = view.locator(".frames .frameopt")
    opts.first.wait_for()
    assert [o.get_attribute("data-style") for o in opts.all()] == ["crystal", "gem", "none"]
    assert view.locator(".frameopt[aria-checked='true']").get_attribute("data-style") == "crystal"
    assert view.locator(".frameopt[data-style='gem'] .picwrap.gemring").get_attribute("data-gem") == "emerald"
    assert view.locator(".frameopt[data-style='none'] .picwrap.bare").count() == 1
    assert view.locator("h4", has_text="Your stone").count() == 1 and view.locator(".framegems").count() == 0
    shot(page, "frames")
    # A gem ring: the highest you have unlocked as it comes; another picked; no stone then, no crystals.
    view.locator(".frameopt[data-style='gem']").click()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'social/frame' && b.style === 'gem' && b.gem === 'emerald')")
    view.locator(".framegems").wait_for()
    assert view.locator("h4", has_text="Your stone").count() == 0
    assert view.locator(".framegems .stone[data-gem='ruby']").is_disabled()
    view.locator(".framegems .stone[data-gem='gold']").click()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'social/frame' && b.style === 'gem' && b.gem === 'gold')")
    ring = view.locator(".cust .phead .picwrap.gemring[data-gem='gold']")
    ring.wait_for()
    assert ring.locator(".orbit, .orbit-top").count() == 0
    assert "gradient" in ring.evaluate("w => getComputedStyle(w, '::before').backgroundImage")
    shot(page, "frame-gem")
    # Worn on your profile and in the panel.
    page.locator(f"{root} .side .back").click()
    assert view.locator(".phead .picwrap").get_attribute("data-gem") == "gold"
    page.locator(f"{root} .side .back").click()
    page.locator(f"{root} .room .prof .who .picwrap.gemring[data-gem='gold']").wait_for()
    # None: the picture alone.
    page.locator(f"{root} .room .prof .who.clickable").click()
    view.locator(".custbtn").click()
    view.locator(".frameopt[data-style='none']").click()
    bare = view.locator(".cust .phead .picwrap.bare")
    bare.wait_for()
    assert bare.evaluate("w => getComputedStyle(w, '::before').display") == "none" and view.locator(".framegems").count() == 0
    # The crystals again: the stone back with them.
    view.locator(".frameopt[data-style='crystal']").click()
    view.locator(".cust .phead .picwrap[data-frame='crystal'] .orbit").wait_for()
    assert view.locator("h4", has_text="Your stone").count() == 1
    # Others' frames on the ranking: Inês a gold ring, Yuki none, Lena the crystals.
    page.locator(f"{root} .side .back").click()
    page.locator(f"{root} .side .back").click()
    hub_tile(page, "Level ranking")
    view.locator(".rank").first.wait_for()
    assert view.locator(".rank[data-user='u-ines'] .picwrap").get_attribute("data-gem") == "gold"
    assert view.locator(".rank[data-user='u-yuki'] .picwrap").get_attribute("data-frame") == "none"
    assert view.locator(".rank[data-user='u-lena'] .picwrap").get_attribute("data-frame") == "crystal"
    view.locator(".rank[data-user='u-ines']").scroll_into_view_if_needed()
    shot(page, "ranking-frames")
    assert not errors, errors


def test_sluka_social_only_once_its_rules_are_accepted(browser, site):
    """0.19.0: turned on, before anything of it, Sluka social's rules -- its community guidelines and privacy policy,
    each read in the panel at 90% -- to accept, 16 or older said; until both are ticked, it does not go on; not now
    turns it off; accepted, your profile.  Its texts changed since: asked again."""
    page, errors = open_page(browser, site, "?social=on&accepted=0")
    root = "sluka-desktop-dock"
    open_side(page)
    card = page.locator(f"{root} .room .consent")
    card.wait_for(timeout=4000)
    assert card.locator("h3").inner_text() == "Before you start"
    assert "you must abide by the community guidelines and accept the privacy policy" in card.inner_text()
    assert page.locator(f"{root} .room .prof").count() == 0 and page.locator(f"{root} .hubbtn").count() == 0
    go = card.locator(".btn.primary")
    assert go.inner_text() == "Accept and continue" and go.is_disabled()
    shot(page, "consent")
    # "I have read them": not to be ticked before both texts are opened (0.19.2).
    readbox = card.locator("label.opt input").first
    assert readbox.is_disabled() and "Open both texts" in card.inner_text()
    # Each text, in the panel at 90%; back to the card, as it was left.
    card.locator(".cdoc[data-doc='community-guidelines']").click()
    page.locator(f"{root} .soc-view .doc[data-doc='community-guidelines']").wait_for()
    assert view_title(page) == "Community guidelines"
    page.locator(f"{root} .side .back").click()
    card.wait_for()
    assert readbox.is_disabled() and card.locator(".cdoc.opened").count() == 1
    card.locator(".cdoc[data-doc='privacy-policy']").click()
    page.locator(f"{root} .soc-view .doc[data-doc='privacy-policy']").wait_for()
    page.locator(f"{root} .side .back").click()
    card.wait_for()
    assert readbox.is_enabled() and "Open both texts" not in card.inner_text()
    readbox.check()
    assert go.is_disabled()
    # Both ticked: it goes on -- your profile.
    card.locator("label.opt input").nth(1).check()
    assert go.is_enabled()
    go.click()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'social/accept' && b.accept === true && b.age16 === true)")
    page.locator(f"{root} .room .prof .who.clickable").wait_for()
    assert page.locator(f"{root} .room .consent").count() == 0
    assert not errors, errors

    # Not now: Sluka game & social turned off.
    page, errors = open_page(browser, site, "?social=on&accepted=0")
    open_side(page)
    page.locator(f"{root} .room .consent .btn.quiet", has_text="Not now").click()
    page.locator(f"{root} .room .locked:not(.open)").wait_for(state="visible")
    assert page.locator(f"{root} .long.social").get_attribute("aria-pressed") == "false"
    assert not errors, errors

    # The texts changed since you accepted them: asked again.
    page, errors = open_page(browser, site, "?social=on&accepted=changed")
    open_side(page)
    card = page.locator(f"{root} .room .consent")
    card.wait_for(timeout=4000)
    assert card.locator("h3").inner_text() == "Sluka social’s rules have changed" and "accept them again" in card.inner_text()
    assert not errors, errors


def test_titles_in_the_ranking_and_on_profiles(browser, site):
    page, errors = social_page(browser, site, "titles")
    root = "sluka-desktop-dock"
    hub_tile(page, "Level ranking")
    view = page.locator(f"{root} .soc-view")
    view.locator(".rank").first.wait_for()
    assert view.locator(".rank[data-user='u-lena'] .ttl").inner_text() == "Unbreakable"
    view.locator(".rank[data-user='u-mika']").click()
    view.locator(".who .ttl").wait_for()
    assert view.locator(".who .ttl").inner_text() == "Bookworm"
    assert view.locator(".who .orbit .slot").get_attribute("data-stone") == "emerald"
    assert not errors, errors


def test_a_group_s_tags_and_picture(browser, site):
    """Tags: five at most, Sluka's own or your own words (held for a moderator); a picture with a licence, 18 or older."""
    page, errors = open_page(browser, site, "?social=on&room=tags&licensed=1")
    root = "sluka-desktop-dock"
    open_side(page)
    page.locator(f"{root} .room .prof .hubbtn").wait_for(timeout=4000)
    hub_tile(page, "Make a group")
    view = page.locator(f"{root} .soc-view")
    view.locator(".tagpick").wait_for()
    view.locator("input[type=text]").first.fill("Isekai readers")
    for tag in ("Japanese", "Light novels", "Anime", "Beginners"):
        view.locator(f".tchip[data-tag='{tag}']").click()
    own = view.locator(".tagpick input[type=text]")
    own.fill("isekai")
    own.press("Enter")
    assert view.locator(".tagpick .small", has_text="of 5").inner_text() == "5 of 5"
    # Five: no sixth.
    assert view.locator(".tchip[data-tag='Books']").is_disabled()
    assert "held" in view.locator(".tchip[data-tag='isekai']").inner_text()
    shot(page, "group-tags")
    view.locator("button", has_text="Make the group").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side .top h2').textContent === 'Isekai readers'")
    chips = view.locator(".ghead .gtag")
    assert chips.all_inner_texts() == ["Japanese", "Light novels", "Anime", "Beginners", "isekai"]
    assert view.locator(".ghead .gtag.held").all_inner_texts() == ["isekai"]
    # The maker's tags: one taken off, kept.
    view.locator(".field .tchip[data-tag='Anime']").click()
    view.locator("button", has_text="Keep these tags").click()
    page.wait_for_function(f"() => document.querySelectorAll('x').length === 0 && document.querySelector('{root}').shadowRoot.querySelectorAll('.ghead .gtag').length === 4")
    # Its picture: 18 or older said, a picture chosen.
    pic = view.locator(".picctl", has_text="Its picture")
    pic.locator("button", has_text="Add a picture").click()
    assert "18 or older" in pic.locator(".err").inner_text()
    pic.locator("label.opt input").check()
    png = page.evaluate("""() => { const c = document.createElement('canvas'); c.width = 300; c.height = 300;
      const g = c.getContext('2d'); g.fillStyle = '#e8822a'; g.fillRect(0, 0, 300, 300); return c.toDataURL('image/png').split(',')[1]; }""")
    import base64
    pic.locator("input[type=file]").set_input_files(files=[{"name": "g.png", "mimeType": "image/png", "buffer": base64.b64decode(png)}])
    view.locator(".ghead .gpic.has-picture").wait_for()
    assert "moderator’s yes" in view.locator(".picctl", has_text="Its picture").inner_text()
    shot(page, "group-picture")
    # In the list: its picture and its first tags.
    page.locator(f"{root} .side .back").click()
    row = page.locator(f"{root} .groups .grp", has_text="Isekai readers")
    row.wait_for()
    assert row.locator(".gpic.has-picture").count() == 1 and row.locator(".gtag").first.inner_text() == "Japanese"
    assert not errors, errors


def test_no_group_picture_without_a_licence(browser, site):
    page, errors = social_page(browser, site, "nolicence")
    root = "sluka-desktop-dock"
    hub_tile(page, "Make a group")
    view = page.locator(f"{root} .soc-view")
    view.locator("input[type=text]").first.fill("Plain group")
    view.locator("button", has_text="Make the group").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side .top h2').textContent === 'Plain group'")
    pic = view.locator(".picctl", has_text="Its picture")
    pic.locator("label.opt input").check()
    png = page.evaluate("""() => { const c = document.createElement('canvas'); c.width = 40; c.height = 40; return c.toDataURL('image/png').split(',')[1]; }""")
    import base64
    pic.locator("input[type=file]").set_input_files(files=[{"name": "g.png", "mimeType": "image/png", "buffer": base64.b64decode(png)}])
    page.wait_for_function(f"() => !document.querySelector('{root}').shadowRoot.querySelector('.picctl .err').hidden")
    assert "for licence holders" in pic.locator(".err").inner_text()
    assert not errors, errors


def test_the_community_guidelines_and_the_privacy_policy(browser, site):
    page, errors = open_page(browser, site, "?social=on")
    root = "sluka-desktop-dock"
    open_side(page)
    links = page.locator(f"{root} .room .prof .doclinks")
    links.wait_for(timeout=4000)
    links.locator("button", has_text="Community guidelines").click()
    doc = page.locator(f"{root} .soc-view .doc[data-doc='community-guidelines']")
    doc.wait_for()
    assert view_title(page) == "Community guidelines"
    heads = doc.locator("h3").all_inner_texts()
    assert heads == ["Respect the people you meet", "What may be public", "Protect other people's privacy", "Play fair with Sluka's numbers",
                     "Groups", "Reports and restrictions", "Changes"]
    assert "No impersonation" in doc.inner_text() and "No sexually explicit" in doc.inner_text()
    assert doc.locator("li").count() > 20
    shot(page, "guidelines")
    page.locator(f"{root} .side .back").click()
    links.locator("button", has_text="Privacy policy").click()
    doc = page.locator(f"{root} .soc-view .doc[data-doc='privacy-policy']")
    doc.wait_for()
    text = doc.inner_text()
    assert "not for anyone under 16" in text and "we will erase it" in text and "Your licence key itself is never sent" in text
    shot(page, "privacy")
    assert not errors, errors


def test_the_legal_texts_at_the_panel_s_foot(browser, site):
    """0.18.9: at the side panel's foot, whatever it shows (Sluka game & social on or off): the community guidelines and
    the privacy policy, read at 90% of the window with their headings in Sluka's type, and Sluka's terms on sluka.app in
    the web browser -- plain words to click, no buttons' look; out of the way in the game text and karaoke menus."""
    page, errors = open_page(browser, site)
    root = "sluka-desktop-dock"
    open_side(page)
    foot = page.locator(f"{root} .side > .legal")
    assert foot.is_visible()
    assert [n.strip() for n in foot.locator("button, a").all_inner_texts()] == ["Community guidelines", "Privacy policy", "Sluka’s terms ↗"]
    # Below the buttons, at the panel's foot.
    side = page.locator(f"{root} .side").bounding_box()
    box = foot.bounding_box()
    assert box["y"] + box["height"] == pytest.approx(side["y"] + side["height"], abs=1)
    assert box["y"] > page.locator(f"{root} .home .buttons").bounding_box()["y"]
    # Text, not buttons: no ground, no frame, no padding.
    look = foot.locator("button").first.evaluate(
        "b => { const s = getComputedStyle(b); return [s.backgroundColor, s.borderTopWidth, s.paddingLeft, s.textDecorationLine]; }")
    assert look == ["rgba(0, 0, 0, 0)", "0px", "0px", "none"]
    terms = foot.locator("a")
    assert terms.get_attribute("href") == "https://sluka.app/terms" and terms.get_attribute("target") == "_blank"
    assert "noopener" in terms.get_attribute("rel")
    shot(page, "legal-foot")
    # Social off, the privacy policy still to be read: at 90%, its headings in Sluka's italic serif.
    foot.locator("button", has_text="Privacy policy").click()
    doc = page.locator(f"{root} .soc-view .doc[data-doc='privacy-policy']")
    doc.wait_for()
    time.sleep(0.4)  # (its widening)
    assert view_title(page) == "Privacy policy"
    assert page.locator(f"{root} .side").bounding_box()["width"] == pytest.approx(1100 * 0.9, abs=3)
    head = doc.locator("h3").first
    assert "Palatino" in head.evaluate("n => getComputedStyle(n).fontFamily") and head.evaluate("n => getComputedStyle(n).fontStyle") == "italic"
    assert "Palatino" in doc.locator("h4").first.evaluate("n => getComputedStyle(n).fontFamily")
    assert foot.is_visible()
    shot(page, "legal-privacy")
    # From one to the other, and back.
    foot.locator("button", has_text="Community guidelines").click()
    page.locator(f"{root} .soc-view .doc[data-doc='community-guidelines']").wait_for()
    page.locator(f"{root} .side .back").click()
    assert view_title(page) == "Privacy policy"
    page.locator(f"{root} .side .back").click()
    page.locator(f"{root} .side .home").wait_for(state="visible")
    # In the game text menu, out of its way.
    page.locator(f"{root} .long.game").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side').dataset.view === 'game'")
    assert not foot.is_visible()
    assert not errors, errors


def test_profile_tabs_and_milestones_others_see(browser, site):
    """0.20.6: a profile's tabs above its numbers -- General (its numbers, EXP per day, achievements, languages) and
    Milestones (the milestones alone); milestones shown to others as it comes (a switch hides them: a lock where they
    were)."""
    page, errors = social_page(browser, site, "tabs")
    root = "sluka-desktop-dock"
    page.locator(f"{root} .room .prof .who.clickable").click()
    view = page.locator(f"{root} .soc-view")
    tabs = view.locator(".proftabs .ptab")
    tabs.first.wait_for()
    assert tabs.all_inner_texts() == ["General", "Milestones"] and tabs.first.get_attribute("aria-selected") == "true"
    # The tabs: under the Customize button, above your numbers.
    custom, row, numbers = (view.locator(sel).first.bounding_box() for sel in (".custbtn", ".proftabs", "h4:has-text('numbers')"))
    assert custom["y"] < row["y"] < numbers["y"]
    assert view.locator(".ptpanel[data-tab='milestones']").get_attribute("hidden") is not None
    # General: the achievements between the EXP per day and the languages; no favourite any more.
    chart, ach, langs = (view.locator(sel).first.bounding_box() for sel in (".xpchart", ".emblems", "h4:has-text('Languages')"))
    assert chart["y"] < ach["y"] < langs["y"] and view.locator(".favbig").count() == 0
    profile_tab(view, "milestones")
    assert view.locator(".milegrid:not(.secrets) .mile").count() == 15 and not view.locator(".emblems").first.is_visible()
    assert view.locator(".num").first.is_visible() is False
    # The new line: a place in a day's EXP ranking, its trophy rosette.
    assert view.locator(".mile[data-key='top-25'] .mt").inner_text() == "Contender"
    assert view.locator(".mile[data-key='top-1']").get_attribute("class") == "mile no"
    shot(page, "profile-milestones-tab")
    # Customize: milestones' switch, on as it comes; no favourite to choose.
    view.locator(".custbtn").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side .top h2').textContent === 'Customize your profile'")
    assert view.locator(".swrow[data-stat='milestones'] .switch").get_attribute("aria-checked") == "true"
    assert view.locator(".swrow[data-stat='achievements'] .switch").get_attribute("aria-checked") == "false"
    assert view.locator("select.favpick").count() == 0
    page.locator(f"{root} .side .back").click()
    # Others: Lena's milestones shown; Kenji keeps his private -- a lock where they are.
    page.locator(f"{root} .side .back").click()
    hub_tile(page, "Level ranking")
    view.locator(".rank", has_text="Lena").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side .top h2').textContent === 'Lena'")
    assert view.locator(".emblems .emblem").first.is_visible()
    profile_tab(view, "milestones")
    assert view.locator(".mlock").count() == 0 and view.locator(".milegrid:not(.secrets) .mile").count() > 30
    page.locator(f"{root} .side .back").click()
    view.locator(".rank", has_text="Kenji").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side .top h2').textContent === 'Kenji'")
    assert view.locator(".emblems .emblem").count() == 4
    profile_tab(view, "milestones")
    assert view.locator(".mlock").all_inner_texts() == ["Kenji keeps their milestones private."] and view.locator(".milegrid").count() == 0
    view.locator(".mlock").scroll_into_view_if_needed()
    shot(page, "profile-other-milestones-locked")
    assert not errors, errors


def test_groups_and_ranking_one_big_button_and_its_menu(browser, site):
    """0.20.8: one big button in the panel for the groups and the ranking; its menu with the panel wide -- four big
    buttons, your groups under them, Moderation small at its foot (a moderator's) -- and wide still on each step from
    it and back to it, until you leave it."""
    from sluka_desktop import socialpreview

    page, errors = social_page(browser, site, "hub")
    root = "sluka-desktop-dock"
    prof = page.locator(f"{root} .room .prof")
    assert prof.locator(".hubbtn .hubt").inner_text() == "Groups & ranking"
    assert prof.locator(".gbtns, .groups").count() == 0          # (no small buttons, no list: one big button)
    narrow = page.locator(f"{root} .side").bounding_box()["width"]
    shot(page, "hub-button")
    open_hub(page)
    time.sleep(0.4)  # (its widening)
    wide = page.locator(f"{root} .side").bounding_box()["width"]
    assert wide == pytest.approx(1100 * 0.9, abs=3) and narrow < 420
    view = page.locator(f"{root} .soc-view")
    tiles = view.locator(".hubtile")
    assert [t.locator(".hubt").inner_text() for t in tiles.all()] == ["Make a group", "Join with a code", "Find groups", "Level ranking"]
    boxes = [t.bounding_box() for t in tiles.all()]
    assert all(b["height"] >= 140 and b["width"] >= 200 for b in boxes)
    page.wait_for_function(f"() => !document.querySelector('{root}').shadowRoot.querySelector('.soc-view .groups').textContent.includes('Your groups…')")
    assert view.locator("h4", has_text="Your groups").bounding_box()["y"] < min(b["y"] for b in boxes)   # (0.20.9: above them)
    assert view.locator(".hubmod").count() == 0
    shot(page, "hub")
    # Wide on each step from it, and back to it; wide until it is left.
    for tile, title in (("Level ranking", "Level ranking"), ("Find groups", "Find groups"), ("Join with a code", "Join with a code")):
        hub_tile(page, tile)
        assert view_title(page) == title
        assert page.locator(f"{root} .side").bounding_box()["width"] == pytest.approx(wide, abs=3)
        page.locator(f"{root} .side .back").click()
        assert view_title(page) == "Groups & ranking"
        assert page.locator(f"{root} .side").bounding_box()["width"] == pytest.approx(wide, abs=3)
    page.locator(f"{root} .side .back").click()
    page.locator(f"{root} .side .home").wait_for(state="visible")
    time.sleep(0.4)
    assert page.locator(f"{root} .side").bounding_box()["width"] == pytest.approx(narrow, abs=2)
    # A moderator: Moderation small, at the menu's foot, under the groups.
    key = socialpreview.make_key()
    socialpreview.add_key(preview_for("hub").file.parent, key)
    preview_for("hub").redeem(key)
    open_hub(page)
    mod = view.locator(".hubmod .linkish")
    mod.wait_for()
    assert mod.bounding_box()["y"] > view.locator(".groups").bounding_box()["y"]
    assert mod.bounding_box()["height"] < 40 and "Moderation" in mod.inner_text()
    shot(page, "hub-moderator")
    open_moderation(page)
    assert not errors, errors


def test_secret_milestones_only_once_found(browser, site):
    """0.20.9: secret milestones, below the milestones in their tab -- only those found, in colour, each its medallion,
    "Secret", its title, its hint in italics; none found, nothing at all.  One may be your title.  Others' shown with
    their milestones (and locked with them)."""
    page, errors = open_page(browser, site, "?social=on&room=secrets&secrets=all")
    root = "sluka-desktop-dock"
    open_side(page)
    page.locator(f"{root} .room .prof .who.clickable").click()
    view = page.locator(f"{root} .soc-view")
    profile_tab(view, "milestones")
    head = view.locator("h4.sechead")
    assert head.inner_text() == "SECRET MILESTONES · 7 FOUND"
    assert head.bounding_box()["y"] > view.locator(".milegroups").bounding_box()["y"]
    cards = view.locator(".milegrid.secrets .mile.secret")
    assert [c.get_attribute("data-key") for c in cards.all()] == ["detective", "old", "card-whisperer", "projectionist", "midnight-showing",
                                                                 "night-owl", "interior-designer"]
    # (each its own sign at the heart, in white lines)
    signs = [c.locator("svg").evaluate("s => [...s.querySelectorAll('g[stroke=\"#fff\"]')].map((g) => g.innerHTML).join('')") for c in cards.all()]
    assert all(signs) and len(set(signs)) == 7
    det = cards.first
    assert det.locator(".mt").inner_text() == "Detective" and det.locator(".md").inner_text() == "Kept an eye on others..."
    assert det.locator(".mtier").inner_text().upper() == "SECRET" and det.locator(".md").evaluate("e => getComputedStyle(e).fontStyle") == "italic"
    assert det.locator("svg").get_attribute("width") == "72" and "grayscale" not in (det.locator("svg").evaluate("s => getComputedStyle(s).filter") or "")
    assert "Sluka" not in cards.nth(1).inner_text() and cards.nth(1).locator(".mt").inner_text() == "As old as Time"
    head.scroll_into_view_if_needed()
    shot(page, "secret-milestones")
    # Detective under your name.
    det.locator(".use").click()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'social/title' && b.key === 'detective')")
    view.locator(".mile.secret[data-key='detective'] .use[aria-pressed='true']").wait_for()
    page.locator(f"{root} .side .back").click()
    page.locator(f"{root} .room .prof .who .ttl").wait_for()
    assert page.locator(f"{root} .room .prof .who .ttl").inner_text() == "Detective"
    page.context.close()
    # None found: nothing of them at all.
    page, errors2 = open_page(browser, site, "?social=on&room=secrets2&secrets=none")
    open_side(page)
    page.locator(f"{root} .room .prof .who.clickable").click()
    view = page.locator(f"{root} .soc-view")
    profile_tab(view, "milestones")
    view.locator(".milegrid").first.wait_for()
    assert view.locator(".sechead, .milegrid.secrets, .mile.secret").count() == 0 and "Secret" not in view.inner_text()
    # Others': Lena's two; Tomas has found none; Kenji keeps his milestones -- and so his secrets -- to himself.
    page.locator(f"{root} .side .back").click()
    hub_tile(page, "Level ranking")
    for who, keys in (("Lena", ["detective", "old", "night-owl"]), ("Tomas", []), ("Kenji", None)):
        view.locator(".rank", has_text=who).click()
        page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.side .top h2').textContent === '{who}'")
        profile_tab(view, "milestones")
        if keys is None:
            assert view.locator(".mlock").count() == 1 and view.locator(".mile.secret").count() == 0
        else:
            assert [c.get_attribute("data-key") for c in view.locator(".mile.secret").all()] == keys
            assert view.locator(".mile.secret .use").count() == 0
        page.locator(f"{root} .side .back").click()
    assert not errors and not errors2, (errors, errors2)


def test_your_groups_above_the_big_buttons_as_big(browser, site):
    """0.20.9: in Groups & ranking, your groups first, above the four big buttons: rows the panel's width, each group's
    picture as big as the buttons' icons (a little bigger), its name in Sluka's type."""
    page, errors = social_page(browser, site, "hubrows")
    root = "sluka-desktop-dock"
    page.evaluate("() => fetch('/social/group-join?room=hubrows&licensed=1', { method: 'POST', body: JSON.stringify({ code: 'KANJ-1DAY' }) })")
    page.evaluate("() => fetch('/social/group-create?room=hubrows&licensed=1', { method: 'POST', body: JSON.stringify({ name: 'Manga club', public: true, join: 'open', size: 12, tags: ['Japanese', 'Manga'] }) })")
    open_hub(page)
    view = page.locator(f"{root} .soc-view")
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelectorAll('.soc-view .groups .grp').length === 2")
    time.sleep(0.5)  # (its widening)
    rows = view.locator(".groups .grp")
    tiles = view.locator(".hubtile")
    assert view.locator("h4", has_text="Your groups").bounding_box()["y"] < tiles.first.bounding_box()["y"]
    assert all(r.bounding_box()["y"] < tiles.first.bounding_box()["y"] for r in rows.all())
    hub_w = view.locator(".hubtiles").bounding_box()["width"]
    sizes = [(r.bounding_box()["width"], r.bounding_box()["height"]) for r in rows.all()]
    assert all(abs(w - hub_w) < 2 and h >= 80 for w, h in sizes), (sizes, hub_w)
    pic = rows.first.locator(".gpic").bounding_box()
    icon = tiles.first.locator(".hubic").bounding_box()
    assert pic["width"] >= icon["width"] and pic["width"] <= icon["width"] + 10
    assert rows.first.locator(".gn").evaluate("e => getComputedStyle(e).fontStyle") == "italic"
    assert int(rows.first.locator(".gn").evaluate("e => parseFloat(getComputedStyle(e).fontSize)")) >= 20
    shot(page, "hub-groups")
    assert not errors, errors



def test_milestones_by_difficulty_earned_first(browser, site):
    """0.20.10: the milestones in groups by difficulty -- Common to Legendary, each its heading and count -- what you
    have first in each; each rosette in its difficulty's colours (gray not yet), its difficulty named above its title;
    the secret ones last, apart, in the same rosettes."""
    page, errors = open_page(browser, site, "?social=on&room=tiers&secrets=all")
    root = "sluka-desktop-dock"
    open_side(page)
    page.locator(f"{root} .room .prof .who.clickable").click()
    view = page.locator(f"{root} .soc-view")
    profile_tab(view, "milestones")
    heads = view.locator("h5.mtierhead")
    assert heads.all_inner_texts() == ["COMMON · 6 OF 6", "UNCOMMON · 3 OF 6", "RARE · 0 OF 1", "EPIC · 0 OF 1", "LEGENDARY · 0 OF 1"]
    for grid in view.locator(".milegrid:not(.secrets)").all():
        got = [c.get_attribute("class") for c in grid.locator(".mile").all()]
        assert got == sorted(got, key=lambda c: "no" in c), got               # (earned first)
    uncommon = view.locator(".milegrid[data-tier='2'] .mile")
    assert uncommon.first.locator(".mtier").inner_text().upper() == "UNCOMMON"
    assert "rgb(91, 95, 214)" in uncommon.first.locator(".mtier").get_attribute("style").replace("#5b5fd6", "rgb(91, 95, 214)")
    assert view.locator(".mile[data-key='top-1'] .mtier").get_attribute("style") in ("", None)   # (not yet: gray, not its colour)
    assert view.locator(".mile[data-key='streak-100'].no").count() == 1
    # The secret ones: last, apart, the same rosettes (silver rimmed).
    assert view.locator(".sechead").bounding_box()["y"] > heads.last.bounding_box()["y"]
    assert view.locator(".milegrid.secrets .mile[data-tier='secret']").count() == 7
    view.locator("h5.mtierhead").first.scroll_into_view_if_needed()
    shot(page, "milestones-by-difficulty")
    view.locator(".sechead").scroll_into_view_if_needed()
    shot(page, "milestones-secret-rosettes")
    assert not errors, errors


def test_sluka_social_hidden_until_released(browser, site):
    """0.20.12: Sluka social's button hidden until Sluka social is released (and Sluka social as if off, however it was
    left): the other three buttons only; in the room above them, Sluka's own icon -- drawn sharp, 130 pixels across (its tile
    the panel's colour on the dark themes) -- and "Learn while you play"; at the panel's foot only Sluka's terms."""
    page, errors = open_page(browser, site, "?socialbtn=no&social=on")
    root = "sluka-desktop-dock"
    open_side(page)
    buttons = page.locator(f"{root} .home .buttons > *")
    assert buttons.count() == 3 and page.locator(f"{root} .long.social").count() == 0
    hello = page.locator(f"{root} .room .locked.hello")
    hello.wait_for()
    assert page.locator(f"{root} .room .prof, {root} .room .icon-lock").count() == 0      # (on, but as if off)
    icon = hello.locator(".sluka-icon")
    assert icon.get_attribute("aria-label") == "Sluka" and icon.locator("svg path").count() == 1      # (drawn: sharp)
    box = icon.bounding_box()
    assert round(box["width"]) == 130 and round(box["height"]) == 130
    # Its tile dark on Light; on the dark themes, the panel's own colour, no rim -- the mark on the panel itself.
    tile = lambda: icon.locator(".tile").evaluate("t => [getComputedStyle(t).fill, getComputedStyle(t).stroke]")
    theme = page.locator(f"{root} .side").get_attribute("data-theme")
    bg = page.locator(f"{root} .side").evaluate("s => getComputedStyle(s).backgroundColor")
    if theme == "dark":
        assert tile() == [bg, "none"]
    else:
        assert tile()[0] == "rgb(17, 17, 16)"
    page.locator(f"{root} .side").evaluate("s => { s.dataset.theme = s.dataset.theme === 'dark' ? 'light' : 'dark'; }")
    bg = page.locator(f"{root} .side").evaluate("s => getComputedStyle(s).backgroundColor")
    assert (tile() == [bg, "none"]) is (theme != "dark")
    shot(page, "social-hidden-other-theme")
    page.locator(f"{root} .side").evaluate("s => { s.dataset.theme = s.dataset.theme === 'dark' ? 'light' : 'dark'; }")
    assert hello.locator("p").inner_text() == "Learn while you play"
    legal = page.locator(f"{root} .side > .legal")
    assert legal.locator("a, button").count() == 1 and legal.inner_text().strip() == "Sluka’s terms ↗"
    shot(page, "social-hidden")
    # Shown: as before -- four buttons, the guidelines and policy at the foot.
    page2, errors2 = open_page(browser, site, "?social=off")
    open_side(page2)
    assert page2.locator(f"{root} .long.social").count() == 1 and page2.locator(f"{root} .room .icon-lock").count() == 1
    assert page2.locator(f"{root} .side > .legal").locator("a, button").count() == 3
    assert not errors and not errors2, (errors, errors2)


def test_how_many_bars_and_each_bar_s_tab(browser, site):
    """0.22.0: the floating subtitles' ⋯ -- how many bars, 1 to 5 (bars.py) -- and, with more than one, a tab for
    each above Game text's tabs: Bar 1's being those (its mark the origin's), each other's its language, its
    translator (Google, DeepL or Microsoft, the last two with the user's own key) and its last line."""
    page, errors = open_page(browser, site)
    root = "sluka-desktop-dock"
    open_side(page)
    more = page.locator(f"{root} .sub-more")
    more.wait_for(state="visible")
    assert page.locator(f"{root} .home .buttons > *").count() == 4   # (the ⋯ in the floating subtitles' own place)
    menu = page.locator(f"{root} .barsmenu")
    assert not menu.is_visible()
    more.click()
    menu.wait_for(state="visible")
    assert menu.locator("[aria-checked='true']").inner_text() == "1"
    menu.locator("[data-n='3']").click()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'bars/count' && b.count === 3)")
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.barsmenu [aria-checked=\"true\"]').textContent === '3'")
    shot(page, "bars-menu")
    # A click anywhere else puts it away; the floating subtitles' button still turns them on and off.
    page.locator(f"{root} .side .top").click()
    assert not menu.is_visible()
    page.locator(f"{root} .long.sub").click()
    page.wait_for_function("() => globalThis.__calls.some(([n]) => n === 'bar/toggle')")
    # Game text: Bar 1, Bar 2, Bar 3 above its own tabs; Bar 1's being those.
    page.locator(f"{root} .long.game").click()
    tabs = page.locator(f"{root} .bartabs button")
    tabs.first.wait_for()
    assert [t.inner_text().replace("\n", " ") for t in tabs.all()] == ["1 Bar 1", "2 Bar 2", "3 Bar 3"]
    assert tabs.first.locator(".mk.origin").count() == 1 and tabs.nth(1).locator(".mk.origin").count() == 0
    assert page.locator(f"{root} .panel .tabs[role='tablist']").first.is_visible()
    # Bar 2: its language and translator; the sources' tabs not there.
    tabs.nth(1).click()
    pane = page.locator(f"{root} .barpane")
    pane.wait_for(state="visible")
    assert not page.locator(f"{root} .panel > .tabs").is_visible()
    assert pane.locator("select").input_value() == "es"
    assert pane.locator("input[value='google']").is_checked()
    pane.locator("select").select_option("fr")
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'bars/set' && b.n === 2 && b.lang === 'fr')")
    pane.locator("input[value='deepl']").check()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'bars/set' && b.n === 2 && b.translator === 'deepl')")
    pane.locator(".keynote:has-text('No key yet')").wait_for()
    deepl = pane.locator("input[aria-label='DeepL key']")
    deepl.fill("short")
    deepl.press("Enter")
    pane.locator(".keynote:has-text('does not look like a DeepL key')").wait_for()
    deepl.fill("0123456789abcdef:fx")
    pane.locator(".translator").nth(0).get_by_role("button", name="Save").click()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'bars/keys' && b.deepl === '0123456789abcdef:fx')")
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector(\"input[aria-label='DeepL key']\").placeholder.includes(':fx')")
    assert deepl.input_value() == ""                                         # (never shown again, only its end)
    shot(page, "bars-tab-2")
    # Back to one bar: the tabs go, Game text as it was.
    tabs.first.click()
    assert not pane.is_visible() and page.locator(f"{root} .panel > .tabs").is_visible()
    page.evaluate("() => { globalThis.__bars.count = 1; }")
    page.locator(f"{root} .side .back").click()
    page.locator(f"{root} .long.game").click()
    page.wait_for_function(f"() => document.querySelector('{root}').shadowRoot.querySelector('.bartabs').hidden")
    assert not errors, errors


def test_one_bar_where_the_app_can_show_no_more(browser, site):
    """Where the app's windows can show only one bar (not Windows), or there is no such call: no ⋯ at all."""
    for query in ("?bars=no", "?bars=none"):
        page, errors = open_page(browser, site, query)
        open_side(page)
        time.sleep(0.4)
        assert not page.locator("sluka-desktop-dock .sub-more").is_visible()
        assert page.locator("sluka-desktop-dock .long.sub").is_visible()
        assert not errors, errors
