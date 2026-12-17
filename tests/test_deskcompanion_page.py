"""Settings → Appearance → Sluka companion (0.23.0, deskcompanion.js): the real dashboard of the Sluka extension, served
by the app's real host (as on Windows), with the app's card after Desktop themes; her pack chosen there (the folder
window answered) or given as a zip, switched off and on, and taken away.  Elsewhere than Windows, no card.

Skipped where there is no Chrome and Playwright, or no Sluka extension whole (SLUKA_EXTENSION_FULL).
"""

from __future__ import annotations

import time

import pytest

import test_deskthemes_page as T
from test_companions import make_panel, zipped

playwright = pytest.importorskip("playwright.sync_api")

from sluka_desktop import host as host_module  # noqa: E402
from sluka_desktop.config import Config  # noqa: E402
from sluka_desktop.devserver import make_host  # noqa: E402
from sluka_desktop.httpd import Server  # noqa: E402


def serve(tmp_path, pack):
    config = Config(extension=T.EXTENSION, data=tmp_path / "data")
    config.ensure_dirs()
    config.write_default_config()
    host = make_host(config, as_extension=True)
    host.boot_extra = {"shell": "test", "folders": True}
    host.bar = T.Bar()
    asked = []
    host.folders.picker = lambda title, remember="": asked.append(remember) or str(pack)
    server = Server(host, 0)
    server.start()
    return host, server, asked


def test_sluka_companion_in_settings_appearance(tmp_path, monkeypatch):
    monkeypatch.setattr(host_module, "COMPANION", True)
    host, server, asked = serve(tmp_path, make_panel(tmp_path / "out" / "panels" / "utaha"))
    try:
        with playwright.sync_playwright() as p:
            chrome = p.chromium.launch(executable_path=T.CHROME, args=["--no-sandbox"])
            page = chrome.new_page(viewport={"width": 1280, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(f"{server.origin}/dashboard/dashboard.html#settings/appearance")
            card = page.locator("#deskCompanionCard")
            card.wait_for(state="attached", timeout=20000)
            page.add_style_tag(content="dialog { display: none !important; }")
            page.wait_for_function("() => document.getElementById('desktopThemesCard')?.nextElementSibling?.id === 'deskCompanionCard'",
                                   timeout=10000)
            assert card.locator("h2").inner_text() == "Sluka companion" and card.get_attribute("class") == "card"
            card.locator(".desk-theme-on", has_text="None").wait_for()
            assert card.locator("#deskCompanionShown").is_disabled()
            card.locator("#deskCompanionFolder").evaluate("b => b.click()")
            card.locator(".desk-theme-on strong", has_text="Utaha").wait_for()
            assert asked == ["companion-pack"] and host.companions.state()["shown"]
            assert "12 pictures · 1 voice · moods: angry" in card.inner_text()
            assert card.locator("#deskCompanionShown").is_checked()
            # her out-of-panel notifications: off at first, switched on and kept
            assert not card.locator("#deskCompanionNotify").is_checked()
            card.locator("label[for=deskCompanionNotify]").evaluate("l => l.click()")
            page.wait_for_function("() => document.getElementById('deskCompanionNotify').checked")
            time.sleep(0.3)
            assert host.companions.state()["notify"] is True
            # her lines in Japanese: chosen here, kept by the app -- her pack's four languages (en, ja, es, de) in a
            # list, so they never run out of the card (up to three: Sluka's segmented switch)
            lang = card.locator("select#deskCompanionLang")
            assert lang.evaluate("s => [...s.options].map(o => o.value)") == ["en", "ja", "es", "de"]
            assert lang.input_value() == "en"
            lang.select_option("ja")
            time.sleep(0.3)
            assert host.companions.state()["lang"] == "ja"
            assert card.locator("select#deskCompanionLang").input_value() == "ja"
            fits = card.evaluate("c => c.querySelector('#deskCompanionLang').getBoundingClientRect().right"
                                 " <= c.getBoundingClientRect().right")
            assert fits
            T.SHOTS.mkdir(parents=True, exist_ok=True)
            card.scroll_into_view_if_needed()
            card.screenshot(path=str(T.SHOTS / "sluka-companion-on.png"))
            card.locator("label[for=deskCompanionShown]").evaluate("l => l.click()")
            page.wait_for_function("() => !document.getElementById('deskCompanionShown').checked")
            time.sleep(0.3)
            assert host.companions.state()["shown"] is False
            assert card.locator("#deskCompanionNotify").is_disabled()       # (she is hidden: no notifications)
            card.scroll_into_view_if_needed()
            T.SHOTS.mkdir(parents=True, exist_ok=True)
            card.screenshot(path=str(T.SHOTS / "sluka-companion.png"))
            card.locator("input[type=file]").set_input_files({"name": "her.zip", "mimeType": "application/zip",
                                                              "buffer": zipped(make_panel(tmp_path / "z", name="Zipped"))})
            card.locator(".desk-theme-on strong", has_text="Zipped").wait_for()
            assert card.locator("#deskCompanionShown").is_checked()
            card.locator("#deskCompanionRemove").evaluate("b => b.click()")
            card.locator(".desk-theme-on", has_text="None").wait_for()
            assert not host.companions.state()["on"]
            assert not errors, errors
            chrome.close()
    finally:
        server.shutdown()
        host.close()


def test_no_card_but_on_windows(tmp_path, monkeypatch):
    monkeypatch.setattr(host_module, "COMPANION", False)
    host, server, _ = serve(tmp_path, tmp_path)
    try:
        with playwright.sync_playwright() as p:
            chrome = p.chromium.launch(executable_path=T.CHROME, args=["--no-sandbox"])
            page = chrome.new_page()
            page.goto(f"{server.origin}/dashboard/dashboard.html#settings/appearance")
            page.locator("#desktopThemesCard").wait_for(state="attached", timeout=20000)
            time.sleep(1)
            assert page.locator("#deskCompanionCard").count() == 0
            chrome.close()
    finally:
        server.shutdown()
        host.close()
