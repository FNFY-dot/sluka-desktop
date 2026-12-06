"""The Audio tab of the game text menu (web/dock.js), in a real Chromium: what it needs said before anything is
downloaded; the engines and models, the Japanese one only for a learner of Japanese; a download's progress, Stop and
Resume; Remove and Remove everything, each at a second click; listening to a game, and what it heard.

The app's side is the stand-in of the menu's tests (web/dock-stub.js), with speech.py's state.  Skipped where there is
no Chrome and Playwright.
"""

from __future__ import annotations

from test_dock_page import browser, calls, change, open_game, open_page, shot, site  # noqa: F401  (fixtures)

ROOT = "sluka-desktop-dock"


def audio_tab(page):
    open_game(page)
    panel = page.locator(f"{ROOT} .panel")
    panel.wait_for(state="visible")
    panel.locator(".tabs [data-mode='audio']").click()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/mode' && b.mode === 'audio')")
    pane = panel.locator("[data-pane='audio']")
    pane.wait_for(state="visible")
    return panel, pane


def row(pane, item_id):
    return pane.locator(f".dl[data-id='{item_id}']")


def look(page, pane, name, at=None):
    """A picture of the tab, scrolled to ``at`` (a selector in it) where given."""
    if at:
        pane.locator(at).first.evaluate("e => e.scrollIntoView({block: 'start'})")
    shot(page, name)


def test_before_anything_is_downloaded_what_it_needs_is_said(browser, site):  # noqa: F811
    page, errors = open_page(browser, site, "?audio=en")
    panel, pane = audio_tab(page)
    assert panel.page.locator("sluka-desktop-dock .side .pill").inner_text() == "not listening"
    needs = pane.locator(".needs")
    text = " ".join(needs.inner_text().split())
    for words in ("Windows 10 (version 2004) or later", "With an NVIDIA graphics card", "GTX 1660",
                  "Without one", "4 MB for the processor engine", "460 MB for the NVIDIA one", "32 to 574 MB",
                  "1 to 3 seconds", "mishears"):
        assert words in text, words
    # This PC: no NVIDIA card, so the processor engine is the one for it.
    assert "not NVIDIA’s, so the processor engine is the one for this PC" in text
    assert row(pane, "engine-cpu").locator(".tag").inner_text() == "For this PC"
    # Nothing to listen with yet: said, and no game to choose.
    assert pane.locator(".note:has-text('Download a speech engine and a model (below), then choose the game.')").is_visible()
    assert not pane.locator("select[aria-label='The game to listen to']").is_visible()
    # The models: the general one the default; smaller ones for weaker PCs; no Japanese one for a learner of English.
    models = pane.locator(".dl[data-id]:visible")
    assert [row(pane, i).is_visible() for i in ("general", "small", "base", "tiny", "kotoba")] == [True, True, True, True, False]
    assert row(pane, "general").locator(".tag").inner_text() == "Default"
    assert row(pane, "general").locator(".size").inner_text() == "574 MB"
    assert row(pane, "tiny").get_by_role("button", name="Download (32 MB)").is_visible()
    assert "Whisper large-v3-turbo (q5_0) — by OpenAI" in row(pane, "general").locator(".src").inner_text()
    assert "MIT" in row(pane, "general").locator(".src").inner_text()
    assert models.count() == 7
    # Nothing downloaded: nothing to remove.
    assert not pane.get_by_role("button", name="Remove everything").is_visible()
    assert pane.locator(".small:has-text('Nothing downloaded yet')").is_visible()
    look(page, pane, "audio-first")
    look(page, pane, "audio-models", ".dl[data-id='general']")
    assert not errors, errors


def test_the_japanese_model_for_a_learner_of_japanese(browser, site):  # noqa: F811
    page, errors = open_page(browser, site, "?audio=ja&card=nvidia")
    panel, pane = audio_tab(page)
    kotoba = row(pane, "kotoba")
    assert kotoba.is_visible() and kotoba.locator(".tag").inner_text() == "Japanese"
    assert "Kotoba-Whisper v2.0 (q5_0)" in kotoba.inner_text() and "Apache-2.0" in kotoba.locator(".src").inner_text()
    # An NVIDIA card here: its engine is the one for it.
    assert row(pane, "engine-nvidia").locator(".tag").inner_text() == "For your card"
    assert "NVIDIA GeForce GTX 1660 — the NVIDIA engine is the one for it" in pane.locator(".needs").inner_text()
    # The language listened for: Sluka's, the languages learnt, found from what is said, then the rest.
    langs = pane.locator("select[aria-label='Language listened for'] option").evaluate_all("os => os.map((o) => o.textContent)")
    assert langs[:4] == ["Sluka’s language (Japanese)", "Japanese", "English", "Found from what is said"]
    look(page, pane, "audio-japanese", ".dl[data-id='kotoba']")
    assert not errors, errors


def test_downloads_their_progress_stop_resume_and_remove(browser, site):  # noqa: F811
    page, errors = open_page(browser, site, "?audio=ja&card=nvidia")
    page.evaluate("() => { globalThis.__audioStep = 250; }")
    panel, pane = audio_tab(page)
    nv = row(pane, "engine-nvidia")
    nv.get_by_role("button", name="Download (457 MB)").click()
    assert calls(page, "games/audio-download")[-1] == {"id": "engine-nvidia"}
    nv.locator(".st:has-text(' of 457 MB · 13 MB/s')").wait_for()
    assert nv.locator(".bar").is_visible()
    look(page, pane, "audio-downloading", ".dl[data-id='engine-nvidia']")
    # Stopped: what came is kept, and Resume goes on from there.
    nv.get_by_role("button", name="Stop").click()
    nv.locator(".st:has-text('Resume goes on from there')").wait_for()
    assert calls(page, "games/audio-stop-download")[-1] == {"id": "engine-nvidia"}
    nv.get_by_role("button", name="Resume").click()
    nv.locator(".st:has-text('Downloaded')").wait_for(timeout=10000)
    # The speech detector came with it.
    row(pane, "vad").locator(".st:has-text('Downloaded')").wait_for(timeout=10000)
    # A model.
    page.evaluate("() => { globalThis.__audioStep = 40; }")
    row(pane, "general").get_by_role("button", name="Download (574 MB)").click()
    row(pane, "general").locator(".st:has-text('Downloaded · chosen')").wait_for(timeout=10000)
    assert row(pane, "general").get_by_role("button", name="Chosen").is_disabled()
    assert row(pane, "general").locator(".tag").inner_text() == "In use"
    # Ready: the game chosen next.
    pane.locator("select[aria-label='The game to listen to']").wait_for()
    assert not pane.locator(".note:has-text('Download a')").is_visible()
    # Remove: at a second click.
    remove = row(pane, "general").get_by_role("button", name="Remove")
    remove.click()
    row(pane, "general").get_by_role("button", name="Click again to remove").click()
    page.wait_for_function("() => globalThis.__calls.some(([n, b]) => n === 'games/audio-remove' && b.id === 'general')")
    row(pane, "general").get_by_role("button", name="Download (574 MB)").wait_for()
    # Remove everything: at a second click too.
    everything = pane.get_by_role("button", name="Remove everything")
    everything.click()
    look(page, pane, "audio-remove-everything", ".row:has(button:has-text('Click again to remove everything'))")
    assert not calls(page, "games/audio-remove-all")
    pane.get_by_role("button", name="Click again to remove everything").click()
    page.wait_for_function("() => globalThis.__calls.some(([n]) => n === 'games/audio-remove-all')")
    row(pane, "engine-nvidia").get_by_role("button", name="Download (457 MB)").wait_for()
    pane.locator(".small:has-text('Nothing downloaded yet')").wait_for()
    # A second click that does not come: the first forgotten.
    row(pane, "engine-cpu").get_by_role("button", name="Download (3.8 MB)").click()
    row(pane, "engine-cpu").locator(".st:has-text('Downloaded')").wait_for(timeout=10000)
    row(pane, "engine-cpu").get_by_role("button", name="Remove").click()
    page.wait_for_timeout(4300)
    assert row(pane, "engine-cpu").get_by_role("button", name="Remove").is_visible()
    assert not [b for b in calls(page, "games/audio-remove") if b["id"] == "engine-cpu"]
    assert not errors, errors


def test_a_download_that_failed_says_why(browser, site):  # noqa: F811
    page, errors = open_page(browser, site, "?audio=en")
    page.evaluate("() => { globalThis.__audioFail = 'What came is not the one expected (its SHA-256 checksum is not the one its publisher gives), so it was deleted.  Try again.'; }")
    panel, pane = audio_tab(page)
    row(pane, "base").get_by_role("button", name="Download (60 MB)").click()
    row(pane, "base").locator(".st[data-tone='bad']:has-text('SHA-256 checksum')").wait_for()
    assert row(pane, "base").get_by_role("button", name="Try again").is_visible()
    # The Japanese model, asked for without Japanese among Sluka's languages: refused, and why.
    assert not errors, errors


def test_listening_to_a_game(browser, site):  # noqa: F811
    page, errors = open_page(browser, site, "?audio=ja")
    page.evaluate("() => { globalThis.__audioStep = 30; }")
    panel, pane = audio_tab(page)
    row(pane, "engine-cpu").get_by_role("button", name="Download (3.8 MB)").click()
    row(pane, "small").get_by_role("button", name="Download (190 MB)").click()
    row(pane, "small").locator(".st:has-text('Downloaded · chosen')").wait_for(timeout=10000)
    # (as speech.py does: a model downloaded while the one chosen is not there becomes the one chosen)
    assert page.evaluate("() => globalThis.__S.settings.audio_model") == "small"
    # The general model chosen again, not downloaded: the one that is listened with, and why, said.
    change(page, "S.settings.audio_model = 'general'; globalThis.__audio.audioState()")
    pane.locator(".note:has-text('Listening with the Small model: the General model is not downloaded.')").wait_for()
    games = pane.locator("select[aria-label='The game to listen to']")
    games.wait_for()
    games.select_option("4242")
    pane.get_by_role("button", name="Listen", exact=True).click()
    assert calls(page, "games/audio-listen")[-1] == {"pid": 4242}
    card = pane.locator(".card:has(.name:has-text('桜の詩 — sakura.exe'))")
    card.locator(".how:has-text('Listening · Small model on the processor · Japanese')").wait_for()
    card.locator(".read:has-text('今日はいい天気ですね')").wait_for()
    assert "written down in 0.8 s" in card.inner_text()
    assert panel.page.locator("sluka-desktop-dock .side .pill").inner_text() == "listening"
    look(page, pane, "audio-listening")
    card.get_by_role("button", name="Stop").click()
    card.get_by_role("button", name="Listen again").wait_for()
    assert panel.page.locator("sluka-desktop-dock .side .pill").inner_text() == "not listening"
    # Chosen by clicking its window.
    pane.get_by_role("button", name="Or click on the game’s window").click()
    assert calls(page, "games/audio-pick")
    assert not errors, errors


def test_where_audio_subtitles_cannot_be(browser, site):  # noqa: F811
    page, errors = open_page(browser, site, "?audio=nowin")
    panel, pane = audio_tab(page)
    assert pane.locator(".card:has-text('Audio subtitles need Windows')").is_visible()
    assert not pane.locator(".needs").is_visible() and not pane.locator(".dl").first.is_visible()
    assert not errors, errors


def test_the_licences_and_where_each_comes_from(browser, site):  # noqa: F811
    page, errors = open_page(browser, site, "?audio=ja")
    panel, pane = audio_tab(page)
    legal = pane.locator("details:has(summary:has-text('Licences, and where each comes from'))")
    legal.locator("summary").click()
    text = " ".join(legal.inner_text().split())
    for words in ("None of these comes with Sluka Desktop", "checked against the checksum its publisher gives",
                  "uninstalling Sluka Desktop takes them away too", "whisper.cpp — Georgi Gerganov",
                  "NVIDIA’s CUDA licence", "Kotoba-Whisper v2.0 (q5_0) — Kotoba Technologies and Asahi Ushio. Licence: Apache-2.0",
                  "ReazonSpeech", "article 30-4", "Whisper large-v3-turbo (q5_0) — OpenAI", "Speech detector",
                  "none of it is written to disk or sent anywhere"):
        assert words in text, words
    look(page, pane, "audio-licences", "details:has(summary:has-text('Licences'))")
    assert not errors, errors


def test_line_timing_and_test_my_pc(browser, site):  # noqa: F811
    page, errors = open_page(browser, site, "?audio=ja&card=nvidia")
    page.evaluate("() => { globalThis.__audioStep = 30; }")
    panel, pane = audio_tab(page)
    settings = pane.locator("details:has(summary:has-text('Audio settings'))")
    settings.locator("summary").click()
    # Line timing, as every PC needs: the defaults.
    pause = settings.locator(".field:has-text('A line ends after a pause of') select")
    assert pause.input_value() == "0.9"
    assert pause.evaluate("s => [...s.options].map((o) => o.value)") == ["0.45", "0.7", "0.9", "1.2", "1.5"]
    assert settings.locator(".field:has-text('Longest line') select").input_value() == "10"
    window = settings.locator(".field:has-text('Window each line is heard in') select")
    assert window.input_value() == "30"
    assert window.evaluate("s => [...s.options].map((o) => o.textContent)") == ["30 s (most accurate)", "15 s", "5 s (quickest)"]
    assert settings.locator(".field:has-text('Skip a line that comes later than') select").input_value() == "20"
    assert settings.locator("label:has-text('Join the pieces of a sentence') input").is_checked()
    pause.select_option("1.2")
    assert calls(page, "games/settings")[-1] == {"settings": {"audio_pause": "1.2"}}
    settings.locator("label:has-text('Join the pieces of a sentence') input").uncheck()
    assert calls(page, "games/settings")[-1] == {"settings": {"audio_join": False}}
    look(page, pane, "audio-timing", ".sec:has-text('Line timing')")
    # Test my PC: only with something to test with.
    test = pane.get_by_role("button", name="Test my PC")
    assert test.is_disabled()
    row(pane, "engine-nvidia").get_by_role("button", name="Download (457 MB)").click()
    row(pane, "general").get_by_role("button", name="Download (574 MB)").click()
    row(pane, "general").locator(".st:has-text('Downloaded · chosen')").wait_for(timeout=15000)
    row(pane, "engine-nvidia").locator(".st:has-text('Downloaded')").wait_for(timeout=15000)
    test.click()
    pane.locator(".dl:has-text('How quick is this PC?') .small:has-text('A 3-second line takes about 4.2 s in the 30-second "
                 "window, 2.2 s in the 15-second one, 0.8 s in the 5-second one (General model)')").wait_for()
    assert "built this NVIDIA engine for older cards" in pane.locator(".dl:has-text('How quick is this PC?')").inner_text()
    # The 5-second window keeps up here: chosen at a click.
    pane.get_by_role("button", name="Use the 5-second window").click()
    assert calls(page, "games/settings")[-1] == {"settings": {"audio_window": "5"}}
    look(page, pane, "audio-test-1660", ".dl:has-text('How quick is this PC?')")
    # A quick card: the whole 30 seconds offered, and chosen at a click.
    page.evaluate("() => { globalThis.__benchQuick = true; }")
    pane.get_by_role("button", name="Test again").click()
    pane.get_by_role("button", name="Use the 30-second window").click()
    assert calls(page, "games/settings")[-1] == {"settings": {"audio_window": "30"}}
    # Listening: the card it really runs on.
    games = pane.locator("select[aria-label='The game to listen to']")
    games.select_option("4242")
    pane.get_by_role("button", name="Listen", exact=True).click()
    pane.locator(".how:has-text('General model on the NVIDIA card (GeForce GTX 1660)')").wait_for()
    assert pane.get_by_role("button", name="Test again").is_disabled()
    assert not errors, errors


def test_karaoke_s_settings_are_in_its_own_menu_not_the_tabs(browser, site):  # noqa: F811
    page, errors = open_page(browser, site, "?audio=ja")
    open_game(page)
    panel = page.locator(f"{ROOT} .panel:not(.kara-view)")
    panel.wait_for(state="visible")
    for mode in ("game", "screen", "clipboard", "audio"):
        panel.locator(f".tabs [data-mode='{mode}']").click()
        panel.locator(f"[data-pane='{mode}']").wait_for(state="visible")
        assert panel.locator(f"[data-pane='{mode}'] label:has-text('Karaoke')").count() == 0, mode
        assert panel.locator(f"[data-pane='{mode}'] label:has-text('karaoke')").count() == 0, mode
    assert not errors, errors
