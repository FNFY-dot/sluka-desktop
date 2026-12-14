"""Settings → Game controller in the app (web/paddesk.js, over Sluka's own dashboard/controller-settings.js): the
app's own layout for mpv and the bar as a tab beside Sluka's, kept in the app's storage apart from Sluka's settings;
and the buttons' names, Xbox's by default, Nintendo's or PlayStation's.

Skipped where there is no Chrome and Playwright, or no Sluka extension whole (SLUKA_EXTENSION_FULL).
"""

from __future__ import annotations

import functools
import http.server
import mimetypes
import os
import shutil
import threading
from pathlib import Path

import pytest

APP = Path(os.environ.get("SLUKA_APP", "/home/claude/work/sluka-desktop/app"))
EXTENSION = Path(os.environ.get("SLUKA_EXTENSION_FULL", "/home/claude/untrusted/sluka-ext-0.7.4-full/sluka-extension"))
CHROME = shutil.which("google-chrome") or shutil.which("chromium")

playwright = pytest.importorskip("playwright.sync_api")
if not CHROME:
    pytest.skip("no Chrome here", allow_module_level=True)
if not (EXTENSION / "dashboard" / "controller-settings.js").is_file():
    pytest.skip("no Sluka extension with its controller settings", allow_module_level=True)
if (EXTENSION / "lib" / "pad-profile.js").is_file():
    # (Sluka 0.7.7 on draws its card from markup of its own this page does not have: test_pad_tab_dashboard.py tries
    # the app's tab in its real Settings page instead)
    pytest.skip("Sluka's controller card of 0.7.7 on: see test_pad_tab_dashboard.py", allow_module_level=True)

PAGE = """<!doctype html><meta charset="utf-8">
<div id="padButtonsCard">
  <div class="segmented" id="padLayouts">
    <label class="seg"><input type="radio" name="padLayout" value="reading" />While reading</label>
    <label class="seg"><input type="radio" name="padLayout" value="video" />With SlukaCC on</label>
    <label class="seg"><input type="radio" name="padLayout" value="book" />In a book</label>
  </div>
  <select id="padHold1"></select><select id="padHold2"></select>
  <div class="segmented" id="padHoldTabs">
    <label class="seg"><input type="radio" name="padHoldTab" value="0" />No button held</label>
    <label class="seg" data-hold-tab="1"><input type="radio" name="padHoldTab" value="1" /><span data-hold-name></span></label>
    <label class="seg" data-hold-tab="2"><input type="radio" name="padHoldTab" value="2" /><span data-hold-name></span></label>
  </div>
  <p id="padStatus"></p>
  <div class="keys pad-rows" id="padRows"></div>
  <button type="button" id="padReset">Back to the defaults</button>
</div>
<script>
const store = (globalThis.__store = {});
const heard = [];
globalThis.chrome = { storage: { local: {
  get: async (k) => Object.fromEntries([].concat(k).filter((x) => x in store).map((x) => [x, structuredClone(store[x])])),
  set: async (items) => { const c = {}; for (const [k, v] of Object.entries(items)) { store[k] = structuredClone(v); c[k] = { newValue: v }; } for (const f of heard) f(c, 'local'); },
}, onChanged: { addListener: (f) => heard.push(f) } } };
</script>
<script type="module">
const { DEFAULT_SETTINGS } = await import('/lib/constants.js');
const { mountController } = await import('/dashboard/controller-settings.js');
const settings = { pad: structuredClone(DEFAULT_SETTINGS.pad) };
globalThis.__saved = [];
mountController({ settings: () => settings, save: (p, v) => globalThis.__saved.push([p, v]), labels: {} });
const s = document.createElement('script');
s.src = '/__sluka__/paddesk.js';
document.head.append(s);
</script>
"""


class Site(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, body, kind):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802
        path = self.path.split("?", 1)[0]
        if path == "/test.html":
            return self._send(PAGE.encode("utf-8"), "text/html; charset=utf-8")
        if path.startswith("/__sluka__/"):
            file = APP / "web" / path[len("/__sluka__/"):]
        else:
            file = EXTENSION / path.lstrip("/")
        if not file.is_file():
            self.send_error(404)
            return
        kind = "text/javascript" if file.suffix in (".js", ".mjs") else (mimetypes.guess_type(file.name)[0] or "application/octet-stream")
        self._send(file.read_bytes(), kind)


@pytest.fixture
def page():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Site))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with playwright.sync_playwright() as p:
        chrome = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        tab = chrome.new_page()
        errors = []
        tab.on("pageerror", lambda e: errors.append(str(e)))
        tab.goto(f"http://127.0.0.1:{server.server_port}/test.html")
        tab.wait_for_function("() => globalThis.__slukaPadDeskReady", timeout=20000)
        yield tab
        assert not errors, errors
        chrome.close()
    server.shutdown()


def name_of(page, rows, button):
    return page.locator(f"#{rows} [data-button='{button}'] > span").first.evaluate("(s) => s.firstChild.data")


def test_xbox_names_by_default_and_the_others_on_asking(page):
    assert page.locator("#slukaPadNames input[value='xbox']").is_checked()
    assert "8BitDo Ultimate 2" in page.locator("#slukaPadTested").inner_text()
    assert name_of(page, "padRows", "south") == "A (bottom)"
    assert name_of(page, "padRows", "east") == "B (right)"
    assert name_of(page, "padRows", "r") == "RB"
    assert page.locator("#padHold1 option[value='r']").inner_text() == "RB"
    page.click("#slukaPadNames input[value='playstation']")
    page.wait_for_timeout(100)
    assert name_of(page, "padRows", "south") == "✕ (bottom)"
    assert page.evaluate("() => globalThis.__store.slukaDesktopPad.names") == "playstation"
    page.click("#slukaPadNames input[value='nintendo']")
    page.wait_for_timeout(100)
    assert name_of(page, "padRows", "south") == "B (bottom)"
    # Sluka's own settings untouched.
    assert page.evaluate("() => globalThis.__saved") == []


def test_the_apps_own_layout_kept_apart_from_sluka_s(page):
    page.click("#padLayouts input[value='slukaDesktop']")
    assert page.locator("#padRows").is_hidden() and page.locator("#padReset").is_hidden()
    assert page.locator("#slukaPadRows").is_visible() and page.locator("#slukaPadReset").is_visible()
    value = lambda b: page.locator(f"#slukaPadRows [data-button='{b}'] select").input_value()  # noqa: E731
    assert (value("north"), value("zl"), value("zr"), value("select"), value("l"), value("r")) == \
        ("ccWordBig", "cycleGrade", "ankiPick", "askWord", "ccAutoPause", "")
    page.select_option("#slukaPadRows [data-button='r'] select", "say")
    page.wait_for_timeout(100)
    kept = page.evaluate("() => globalThis.__store.slukaDesktopPad")
    assert kept["video"]["r"] == "say" and kept["video"]["zr"] == "ankiPick"
    assert page.evaluate("() => globalThis.__saved") == []
    # R held: its own tab.
    page.click("#padHoldTabs [data-hold-tab='1'] input")
    page.wait_for_timeout(100)
    assert value("south") == "ignore" and value("west") == "translate"
    assert page.locator("#slukaPadRows [data-button='r'] select").is_disabled()
    # Back to Sluka Desktop's layout; and Sluka's own layouts come back.
    page.click("#slukaPadReset")
    page.wait_for_timeout(100)
    assert "video" not in page.evaluate("() => globalThis.__store.slukaDesktopPad")
    page.click("#padHoldTabs input[value='0']")
    page.click("#padLayouts input[value='video']")
    assert page.locator("#padRows").is_visible() and page.locator("#slukaPadRows").is_hidden()
    assert page.locator("#padRows [data-button='north'] select").input_value() == "ccReplay"
