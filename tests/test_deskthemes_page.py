"""Settings → Appearance → Desktop themes (0.23.0, deskthemes.js): the real dashboard of the Sluka extension, served by the
app's real host, with the app's card under Sluka's Popup style; a theme pack chosen there (the folder window answered
with a pack's folder, as folders.py's would be) or given as a zip, and taken away.

Skipped where there is no Chrome and Playwright, or no Sluka extension whole (SLUKA_EXTENSION_FULL).
"""

from __future__ import annotations

import os
import shutil
import time
from pathlib import Path

import pytest

from fakes import APP as _APP  # noqa: F401  (puts the app on the path)

EXTENSION = Path(os.environ.get("SLUKA_EXTENSION_FULL", "/home/claude/untrusted/sluka-ext-0.7.4-full/sluka-extension"))
CHROME = shutil.which("google-chrome") or shutil.which("chromium")
SHOTS = Path("/home/claude/verify/theme")
playwright = pytest.importorskip("playwright.sync_api")
if not CHROME:
    pytest.skip("no Chrome here", allow_module_level=True)
if not (EXTENSION / "dashboard" / "popup-style.js").is_file():
    pytest.skip("no Sluka extension with a popup style to try it with (0.7.6 on)", allow_module_level=True)

from sluka_desktop.config import Config  # noqa: E402
from sluka_desktop.devserver import make_host  # noqa: E402
from sluka_desktop.httpd import Server  # noqa: E402

from test_themes import make_pack, zipped  # noqa: E402


class Bar:
    """The floating subtitles, as far as the host tells them of a theme pack."""

    def __init__(self):
        self.told = []

    def to_page(self, m):
        self.told.append(m)

    def api(self, name, req, respond):
        from sluka_desktop.host import json_response
        respond(json_response({"on": False}))


def test_desktop_themes_in_settings_appearance(tmp_path):
    pack = make_pack(tmp_path / "out" / "packs" / "utaha", name="Utaha (breathing)")
    config = Config(extension=EXTENSION, data=tmp_path / "data")
    config.ensure_dirs()
    config.write_default_config()
    host = make_host(config, as_extension=True)
    host.boot_extra = {"shell": "test", "folders": True}
    bar = Bar()
    host.bar = bar
    asked = []
    host.folders.picker = lambda title, remember="": asked.append(remember) or str(pack)
    server = Server(host, 0)
    server.start()
    try:
        with playwright.sync_playwright() as p:
            chrome = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
            ctx = chrome.new_context(viewport={"width": 1280, "height": 900})
            errors = []
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(f"{server.origin}/dashboard/dashboard.html#settings/appearance")
            card = page.locator("#desktopThemesCard")
            card.wait_for(state="attached", timeout=20000)
            # (Sluka's first-start dialogs -- its interface language, Firefox's notice -- out of the way)
            page.add_style_tag(content="dialog { display: none !important; }")
            # Under Sluka's Popup style, in Sluka's own look; Sluka's own cards as they are.
            # Under Popup style -- after Sluka's Page style card where it has one (0.7.7 on), Sluka's two kept together.
            assert page.evaluate("() => (document.getElementById('pageStyleCard') || document.getElementById('popupStyleCard')).nextElementSibling.id") == "desktopThemesCard"
            assert card.locator("h2").inner_text() == "Desktop themes"
            assert card.get_attribute("class") == "card"
            assert page.evaluate("() => document.querySelector('section[data-cat=appearance]').contains(document.getElementById('desktopThemesCard'))")
            card.locator(".desk-theme-on").wait_for()
            assert "None" in card.locator(".desk-theme-on").inner_text()
            assert card.locator("#deskThemeRemove").count() == 0
            page.evaluate("() => document.querySelectorAll('dialog[open]').forEach((d) => d.close())")
            card.scroll_into_view_if_needed()
            time.sleep(0.4)
            SHOTS.mkdir(parents=True, exist_ok=True)
            card.screenshot(path=str(SHOTS / "desktop-themes-none.png"))
            # Its folder, chosen in the folder window: on, said so, and the pages told.
            card.locator("#deskThemeFolder").evaluate("b => b.click()")
            card.locator(".desk-theme-on strong", has_text="Utaha (breathing)").wait_for()
            assert asked == ["theme-pack"] and host.themes.state()["name"] == "Utaha (breathing)"
            assert "8 pictures · her animations · 1 voice" in card.inner_text()
            assert "is on the word panels over games now" in card.locator("#deskThemeNote").inner_text()
            assert bar.told == [{"t": "theme"}]
            time.sleep(0.2)
            page.evaluate("() => document.querySelectorAll('dialog[open]').forEach((d) => d.close())")
            card.screenshot(path=str(SHOTS / "desktop-themes-on.png"))
            # Taken away, then a zip.
            card.locator("#deskThemeRemove").evaluate("b => b.click()")
            card.locator(".desk-theme-on", has_text="None").wait_for()
            assert not host.themes.state()["on"]
            card.locator("input[type=file]").set_input_files({"name": "pack.zip", "mimeType": "application/zip",
                                                              "buffer": zipped(make_pack(tmp_path / "z", name="From a zip"))})
            card.locator(".desk-theme-on strong", has_text="From a zip").wait_for()
            # A zip that is not a pack: said why.
            card.locator("input[type=file]").set_input_files({"name": "x.zip", "mimeType": "application/zip", "buffer": b"nope"})
            card.locator("#deskThemeNote.warn", has_text="not a zip").wait_for()
            assert host.themes.state()["name"] == "From a zip"
            assert not errors, errors
            chrome.close()
    finally:
        server.shutdown()
        host.close()
