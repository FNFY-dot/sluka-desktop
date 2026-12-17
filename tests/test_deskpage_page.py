"""Your page style where Sluka leaves it out, in the app (deskpage.js; its switches in Desktop themes, deskthemes.js):
Sluka's real dashboard and book page from Sluka 0.7.7 on, served by the app's host with its shim.

- Settings: plain as it comes (Sluka's own way); its switch on, the style there too; even a style that hides them leaves
  Sluka's Page style card and the app's Desktop themes card shown and clickable; Settings opened with Shift held plain
  for that visit; elsewhere in the dashboard as Sluka has it.
- The book page: the style on its shelf as it comes, off with its switch, and off while its start is not shown.

Skipped where there is no Chrome and Playwright, or no Sluka extension with page styles (SLUKA_EXTENSION_FULL, 0.7.7 on).
"""

from __future__ import annotations

import os
import shutil
import time
from pathlib import Path

import pytest

EXTENSION = Path(os.environ.get("SLUKA_EXTENSION_FULL", "/home/claude/untrusted/ext077/sluka-extension"))
CHROME = shutil.which("google-chrome") or shutil.which("chromium")
playwright = pytest.importorskip("playwright.sync_api")
if not CHROME:
    pytest.skip("no Chrome here", allow_module_level=True)
if not (EXTENSION / "lib" / "page-styles.js").is_file():
    pytest.skip("no Sluka extension with page styles (0.7.7 on)", allow_module_level=True)

from sluka_desktop.config import Config  # noqa: E402
from sluka_desktop.devserver import make_host  # noqa: E402
from sluka_desktop.httpd import Server  # noqa: E402

# A page style that would hide the ways to take it off, and marks itself where it is on.
CSS = """/* probe */
body { --probe-on: yes; }
#pageStyleCard, #desktopThemesCard { display: none !important; }
#start { outline: 3px solid rgb(230, 15, 35); }"""

MEDIA = "() => document.getElementById('slukaPageStyle')?.media ?? 'none'"
PROBE = "() => getComputedStyle(document.body).getPropertyValue('--probe-on').trim()"


class Bar:
    def __init__(self):
        self.told = []

    def send(self, message):
        self.told.append(message)


def closed(page):
    for _ in range(12):
        if not page.evaluate("() => { const o = [...document.querySelectorAll('dialog[open]')]; o.forEach((d) => d.close()); return o.length; }"):
            return
        time.sleep(0.4)


@pytest.fixture
def served(tmp_path):
    config = Config(extension=EXTENSION, data=tmp_path / "data")
    config.ensure_dirs()
    config.write_default_config()
    host = make_host(config, as_extension=True)
    host.boot_extra = {"shell": "test", "folders": True}
    host.bar = Bar()
    server = Server(host, 0)
    server.start()
    try:
        with playwright.sync_playwright() as p:
            chrome = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
            page = chrome.new_page(viewport={"width": 1280, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(f"{server.origin}/dashboard/dashboard.html#home")
            page.wait_for_selector("#homeWidgets", timeout=20000)
            page.evaluate("async (css) => { const s = (await chrome.storage.local.get('settings')).settings || {}; s.pageCss = css; await chrome.storage.local.set({ settings: s }); }", CSS)
            page.reload()
            page.wait_for_selector("#homeWidgets", timeout=20000)
            page.wait_for_function("() => globalThis.__slukaDeskPage", timeout=10000)
            yield server, page, errors
            chrome.close()
    finally:
        server.shutdown()


def test_the_page_style_in_settings_with_its_switch(served):
    server, page, errors = served
    page.wait_for_function(f"() => ({MEDIA})() === 'all'", timeout=12000)
    assert page.evaluate(PROBE) == "yes"
    # Settings: plain as it comes, as Sluka has it.
    page.evaluate("() => { location.hash = '#settings/appearance'; }")
    page.wait_for_selector("#desktopThemesCard #deskPageSettings", state="attached", timeout=20000)
    closed(page)
    page.wait_for_function(f"() => ({MEDIA})() === 'not all'", timeout=12000)
    assert page.evaluate(PROBE) == ""
    card = page.locator("#desktopThemesCard")
    assert card.locator("#deskPageLabel").inner_text() == "Your page style in Sluka Desktop"
    assert not card.locator("#deskPageSettings").is_checked()
    assert card.locator("#deskPageLibraries").is_checked()
    # On: the style in Settings too; the two cards that take it off still shown, though it hides them.
    closed(page)
    card.locator("#deskPageSettings").evaluate("b => b.click()")
    page.wait_for_function(f"() => ({MEDIA})() === 'all'", timeout=12000)
    assert page.evaluate(PROBE) == "yes"
    assert page.evaluate("() => chrome.storage.local.get('slukaDesktopPageStyle').then((s) => s.slukaDesktopPageStyle)") == {"settings": True, "libraries": True}
    assert page.locator("#pageStyleCard").is_visible() and card.is_visible()
    assert page.evaluate("() => document.head.lastElementChild.id") == "slukaDeskPageGuard"
    card.locator("#deskPageSettings").scroll_into_view_if_needed()
    closed(page)
    hit = page.evaluate("() => { const r = document.getElementById('deskPageSettings').getBoundingClientRect(); const e = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2); return e && e.closest('#desktopThemesCard') ? true : (e ? e.tagName + '#' + e.id + '.' + e.className + ' in ' + (e.parentElement?.id || e.parentElement?.className) + ' r=' + JSON.stringify(r) : 'nothing'); }")
    assert hit is True, hit
    # Elsewhere: as Sluka has it, the guard away.
    page.evaluate("() => { location.hash = '#home'; }")
    page.wait_for_function("() => !document.getElementById('slukaDeskPageGuard')", timeout=12000)
    assert page.evaluate(MEDIA) == "all"
    # Settings with Shift held: plain for that visit.
    closed(page)
    page.keyboard.down("Shift")
    page.locator("header.topbar a.tab:visible", has_text="Settings").first.click()
    page.keyboard.up("Shift")
    page.wait_for_function("() => /^#settings/.test(location.hash)", timeout=12000)
    page.wait_for_function(f"() => ({MEDIA})() === 'not all'", timeout=12000)
    assert len(page.context.pages) == 1
    # Back again without it: the style.
    page.evaluate("() => { location.hash = '#home'; }")
    time.sleep(0.3)
    page.evaluate("() => { location.hash = '#settings/appearance'; }")
    page.wait_for_function(f"() => ({MEDIA})() === 'all'", timeout=12000)
    # Off again: plain.
    closed(page)
    page.locator("#deskPageSettings").evaluate("b => b.click()")
    page.wait_for_function(f"() => ({MEDIA})() === 'not all'", timeout=12000)
    assert not errors, errors


def test_the_page_style_on_the_book_page(served):
    server, page, errors = served
    page.goto(f"{server.origin}/books/books.html")
    page.wait_for_function("() => globalThis.__slukaDeskPage", timeout=10000)
    page.wait_for_function(f"() => ({MEDIA})() === 'all'", timeout=10000)
    assert page.evaluate("() => getComputedStyle(document.getElementById('start')).outlineColor") == "rgb(230, 15, 35)"
    assert page.evaluate("() => document.head.lastElementChild.id") == "slukaPageStyle"
    # Its start not shown (a book being read): off.
    page.evaluate("() => { document.getElementById('start').hidden = true; }")
    page.wait_for_function(f"() => ({MEDIA})() === 'not all'", timeout=12000)
    page.evaluate("() => { document.getElementById('start').hidden = false; }")
    page.wait_for_function(f"() => ({MEDIA})() === 'all'", timeout=12000)
    # Its switch off: off.
    page.evaluate("() => chrome.storage.local.set({ slukaDesktopPageStyle: { settings: false, libraries: false } })")
    page.wait_for_function(f"() => ({MEDIA})() === 'not all'", timeout=12000)
    page.evaluate("() => chrome.storage.local.set({ slukaDesktopPageStyle: { settings: false, libraries: true } })")
    page.wait_for_function(f"() => ({MEDIA})() === 'all'", timeout=12000)
    assert not errors, errors


def test_the_switches_when_slukas_page_style_card_comes_in_later(served):
    """Desktop themes placed while Sluka's page is still being drawn, before its Page style card is there: once that card
    is, Desktop themes moves after it and gets the two switches (they were missing for a user whose Sluka drew it late)."""
    server, page, errors = served
    page.evaluate("() => { location.hash = '#settings/appearance'; }")
    page.wait_for_selector("#desktopThemesCard #deskPageSettings", state="attached", timeout=20000)
    page.evaluate("""() => {
      globalThis.__page = document.getElementById('pageStyleCard');
      globalThis.__page.remove();
      document.getElementById('desktopThemesCard').remove();
      globalThis.__slukaDeskThemes = false;
      const s = document.createElement('script');
      s.src = '/__sluka__/deskthemes.js?again';
      document.head.append(s);
    }""")
    page.wait_for_selector("#desktopThemesCard", state="attached", timeout=10000)
    assert page.evaluate("() => document.getElementById('popupStyleCard').nextElementSibling.id") == "desktopThemesCard"
    assert page.locator("#desktopThemesCard .desk-page-style").count() == 0
    page.evaluate("() => document.getElementById('popupStyleCard').after(globalThis.__page)")
    page.wait_for_selector("#desktopThemesCard #deskPageSettings", state="attached", timeout=10000)
    assert page.evaluate("() => document.getElementById('pageStyleCard').nextElementSibling.id") == "desktopThemesCard"
    assert page.locator("#desktopThemesCard .desk-page-style").count() == 1
    assert not errors, errors
