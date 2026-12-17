"""Settings → Game controller in Sluka's real dashboard, served by the app's host, with the app's tab in it (paddesk.js):
"mpv and the bar" beside Sluka's layouts, its rows listing what Sluka's "With SlukaCC on" layout may do, the app's own
choices kept (in the app's storage, apart from Sluka's settings); Sluka's rows back when one of its layouts is picked.
With Sluka 0.7.7 on, which names the buttons itself as the controller kind chosen (8BitDo or Xbox): the rows go by its
names by default, with the app's own Button names -- PlayStation's, Nintendo's, Xbox's -- to choose instead.  Sluka
mode's pair (View and Menu together) named in the app's tab, as a row of its own.  With Sluka before it: the app's names, Xbox's by default.

Skipped where there is no Chrome and Playwright, or no Sluka extension whole (SLUKA_EXTENSION_FULL).
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest

EXTENSION = Path(os.environ.get("SLUKA_EXTENSION_FULL", "/home/claude/untrusted/sluka-ext-0.7.4-full/sluka-extension"))
CHROME = shutil.which("google-chrome") or shutil.which("chromium")
playwright = pytest.importorskip("playwright.sync_api")
if not CHROME:
    pytest.skip("no Chrome here", allow_module_level=True)
if not (EXTENSION / "dashboard" / "controller-settings.js").is_file():
    pytest.skip("no Sluka extension with its controller settings", allow_module_level=True)

from sluka_desktop.config import Config  # noqa: E402
from sluka_desktop.devserver import make_host  # noqa: E402
from sluka_desktop.httpd import Server  # noqa: E402

PICK = """(value) => { const i = document.querySelector(`#padLayouts input[value="${value}"]`); i.checked = true;
  i.dispatchEvent(new Event('change', { bubbles: true })); }"""


def test_the_apps_controller_tab_in_slukas_settings(tmp_path):
    config = Config(extension=EXTENSION, data=tmp_path / "data")
    config.ensure_dirs()
    config.write_default_config()
    host = make_host(config, as_extension=True)
    host.boot_extra = {"shell": "test", "folders": True}
    server = Server(host, 0)
    server.start()
    try:
        with playwright.sync_playwright() as p:
            chrome = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
            page = chrome.new_page(viewport={"width": 1280, "height": 1000})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(f"{server.origin}/dashboard/dashboard.html#settings/controller")
            page.wait_for_function("() => globalThis.__slukaPadDeskReady", timeout=20000)
            newer = page.evaluate("() => !!document.querySelector('input[name=\"padProfile\"]')")
            assert page.locator("#padLayouts input[value='slukaDesktop']").count() == 1
            page.evaluate(PICK, "slukaDesktop")
            page.wait_for_function("() => document.querySelectorAll('#slukaPadRows [data-button]').length === 15", timeout=10000)
            assert page.evaluate("() => document.getElementById('padRows').hidden")
            sel = lambda b: page.locator(f"#slukaPadRows [data-button='{b}'] select")  # noqa: E731
            # The app's layout as it comes: the D-pad's up "Known", down out of the video, left and right the words.
            assert [sel(b).input_value() for b in ("up", "down", "left", "right")] == ["videoKnown", "videoExit", "prev", "next"]
            groups = sel("up").evaluate("s => [...s.querySelectorAll('optgroup')].map((g) => g.children.length)")
            assert len(groups) >= 3 and sum(groups) > 40
            assert sel("up").evaluate("s => s.options[0].value") == ""
            name = lambda b: page.locator(f"#slukaPadRows [data-button='{b}'] > span").evaluate("s => s.firstChild.data")  # noqa: E731
            if newer:
                # Sluka's names by default, as its controller kind has them -- and the app's own names to choose
                # instead, PlayStation's among them (Sluka's own choice has 8BitDo and Xbox only).
                assert page.locator("#slukaPadNames").is_visible()
                kinds = page.eval_on_selector_all("#slukaPadNames input", "i => i.map((x) => [x.value, x.checked])")
                assert kinds == [["sluka", True], ["xbox", False], ["nintendo", False], ["playstation", False]]
                # (Sluka names its rows once its settings are read: the app's follow, a moment after)
                page.wait_for_function("""() => { const own = (q) => document.querySelector(q)?.firstChild?.data?.trim();
                  const s = own('#padRows [data-button="east"] .pad-row-name'); return !!s && s === own("#slukaPadRows [data-button='east'] > span"); }""", timeout=5000)
                assert page.locator("#padResetLayout").is_hidden()
                page.locator("#slukaPadNames input[value='playstation']").evaluate("i => i.click()")
                page.wait_for_function("""() => document.querySelector("#slukaPadRows [data-button='east'] > span")?.firstChild?.data === '○ (right)'""", timeout=5000)
                assert name("south") == "✕ (bottom)" and name("l") == "L1"
                # Sluka's own rows keep its own names
                assert page.evaluate("""() => document.querySelector('#padRows [data-button="east"] .pad-row-name').firstChild.data.trim()""") != "○ (right)"
            else:
                assert page.locator("#slukaPadNames").is_visible()
                assert name("east") == "B (right)"
            # Sluka mode's pair, named in the app's tab (always View and Menu together: the bar takes the controller).
            chord = page.locator("#slukaPadChord")
            assert "Sluka mode" in chord.inner_text()
            assert chord.locator("span").first.inner_text().startswith(("Create + Options", "View + Menu"))
            import pathlib
            pathlib.Path("/home/claude/verify/pad").mkdir(parents=True, exist_ok=True)
            page.add_style_tag(content="dialog { display: none !important; }")
            page.locator("#slukaPadChord").scroll_into_view_if_needed()
            page.screenshot(path="/home/claude/verify/pad/controller-tab.png", full_page=False)
            # A choice of the app's, kept by the app; Sluka's settings untouched.
            sel("up").select_option("next")
            page.wait_for_function("() => chrome.storage.local.get('slukaDesktopPad').then((s) => s.slukaDesktopPad?.video?.up === 'next')", timeout=5000)
            # Back to one of Sluka's: its rows again, the app's away.
            page.evaluate(PICK, "reading")
            page.wait_for_function("() => !document.getElementById('padRows').hidden && document.getElementById('slukaPadRows').hidden", timeout=5000)
            if newer:
                assert page.locator("#padResetLayout").is_visible()
                assert page.locator("#slukaPadNames").is_hidden()      # (the app's names: for the app's tab)
            page.evaluate(PICK, "slukaDesktop")
            page.wait_for_function("() => document.querySelector('#slukaPadRows [data-button=\"up\"] select')?.value === 'next'", timeout=5000)
            assert not errors, errors
            chrome.close()
    finally:
        server.shutdown()
