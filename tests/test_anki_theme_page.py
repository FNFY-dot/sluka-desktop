"""A theme pack on Sluka's own popup in Anki's review screen (0.23.0, anki-page.js): the review screen stood in for by a
page served as Anki's little server serves the add-on's folder, the add-on's bridge to the app by a pycmd that answers
as the app does, Sluka's page script by one that makes a popup as Sluka's does (a host with an open shadow root, its
four sheets, its .panel opened by data-show); the pack served by themes.py from another address, as the app's is.

Skipped where there is no Chrome and Playwright to drive it.
"""

from __future__ import annotations

import functools
import mimetypes
import http.server
import json
import os
import shutil
import threading
import time
from pathlib import Path

import pytest

from fakes import APP as _APP  # noqa: F401  (puts the app on the path)

APP = Path(os.environ.get("SLUKA_APP", "/home/claude/work/sluka-desktop/app"))
WEB = APP / "web"
CHROME = shutil.which("google-chrome") or shutil.which("chromium")
playwright = pytest.importorskip("playwright.sync_api")
pytest.importorskip("PIL.Image")
if not CHROME:
    pytest.skip("no Chrome here", allow_module_level=True)

from sluka_desktop import themes  # noqa: E402

import test_theme_pack_page as P  # noqa: E402

FAKE_READER = r"""
(() => {
  // A popup as Sluka's content/ui.js makes one: a host, an open shadow root, its own four sheets (the last your popup
  // style's), .theme > .panel, opened by data-show, a hover preview by data-preview.
  const host = document.createElement('div');
  host.id = 'llr-host';
  document.body.append(host);
  const root = host.attachShadow({ mode: 'open' });
  for (const css of [':host { all: initial; } .panel { position: fixed; left: 200px; top: 60px; display: none; width: 360px; }'
      + ' .panel[data-show] { display: block; } .levels button { margin: 2px; }', ':host {}', '', '.panel { outline: 3px solid rgb(4, 5, 6); }']) {
    const s = document.createElement('style');
    s.textContent = css;
    root.append(s);
  }
  const theme = document.createElement('div');
  theme.className = 'theme';
  theme.dataset.theme = 'dark';
  theme.innerHTML = '<div class="panel" lang="en"><div class="head"><div class="who"><div class="word" lang="ja">運命</div>'
    + '<div class="reading">うんめい</div></div><div class="keys"><button class="close">✕</button></div></div>'
    + '<div class="body"><div class="defs"><ol><li>fate</li><li>destiny</li></ol></div></div>'
    + '<div class="levels"><button data-set="1">1</button><button data-set="2" data-active>2</button><button data-set="3">3</button>'
    + '<button data-set="4">4</button><button class="known">Known</button><button class="ignore">Ignore</button></div></div>';
  root.append(theme);
  window.__slukaBoot = { mod: { activeLanguage: () => 'ja' } };
})();
"""

STATS = """
export function localDayKey(d = new Date()) {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}
"""
STATS_DATA = """
import { localDayKey } from '../lib/stats.js';
export function invalidate() {}
export async function dayMap(id) { return id === 'ja' ? { [localDayKey()]: { read: 321, known: 5, anki: 9 }, '2020-01-01': { read: 1 } } : {}; }
"""

REVIEW = """<!doctype html><html><head><meta charset="utf-8"><title>review</title>
<script>
// Anki's bridge to Python, and the add-on and the app behind it: a page told to start, and its questions answered.
globalThis.__out = [];
window.pycmd = (msg, cb) => {
  if (msg === 'sluka-config') { cb && cb({ read_every_card: false }); return; }
  const m = JSON.parse(msg.slice(6));
  __out.push(m);
  const give = (x) => setTimeout(() => window.__slukaAnki.deliver(JSON.stringify(x)), 5);
  if (m.t === 'page' && m.state === 'open') give({ t: 'boot', to: m.client, boot: { id: 'sluka', manifest: {}, app: {}, js: ['fake-reader.js'], css: [] } });
  if (m.t === 'api') {
    const data = m.name === 'theme' ? (globalThis.__themeState || { on: false }) : {};
    give({ t: 'reply', to: m.client, id: m.id, ok: true, data });
  }
};
</script>
<script src="/_addons/sluka_desktop/web/anki-page.js"></script>
</head><body><div id="qa">運命と出会い</div></body></html>"""


class Anki(http.server.SimpleHTTPRequestHandler):
    """Anki's little server: the review screen, and the add-on's web/ (the app's scripts) and ext/ (Sluka's files)."""

    ext: Path = None
    # (the add-on's theme/: the app's packs, linked in by the app (0.23.0); None: an add-on without it)
    theme: Path = None

    def log_message(self, *args):
        pass

    def do_GET(self):  # noqa: N802
        path = self.path.split("?", 1)[0]
        if path == "/review.html":
            return self._send(REVIEW.encode(), "text/html; charset=utf-8")
        for prefix, root in (("/_addons/sluka_desktop/web/", WEB), ("/_addons/sluka_desktop/ext/", self.ext),
                             ("/_addons/sluka_desktop/theme/", self.theme)):
            if root is not None and path.startswith(prefix):
                f = root / path[len(prefix):]
                if f.is_file():
                    kind = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
                    if f.suffix == ".js":
                        kind = "text/javascript"
                    return self._send(f.read_bytes(), kind)
        self.send_error(404)

    def _send(self, body, kind):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class App(http.server.SimpleHTTPRequestHandler):
    """The app's host, as far as a pack's files go: themes.py's serve, its headers and all (the review screen's origin)."""

    themes: themes.Themes = None

    def log_message(self, *args):
        pass

    def do_GET(self):  # noqa: N802
        path = self.path.split("?", 1)[0]
        if not path.startswith("/__sluka__/theme/") or self.themes is None:
            return self.send_error(404)
        req = type("Req", (), {"headers": {k.lower(): v for k, v in self.headers.items()}})()
        got = self.themes.serve(path[len("/__sluka__/theme/"):], req)
        if got.status != 200:
            return self.send_error(404)
        body = Path(got.file[0]).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", got.content_type)
        self.send_header("Content-Length", str(len(body)))
        for k, v in got.headers.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)


def serve(cls):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(cls))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}"


@pytest.fixture
def anki(tmp_path):
    ext = tmp_path / "ext"
    (ext / "lib").mkdir(parents=True)
    (ext / "dashboard").mkdir()
    (ext / "fake-reader.js").write_text(FAKE_READER, encoding="utf-8")
    (ext / "lib" / "stats.js").write_text(STATS)
    (ext / "dashboard" / "stats-data.js").write_text(STATS_DATA)
    Anki.ext = ext
    Anki.theme = None
    t = themes.Themes(tmp_path / "data")
    t.put_folder(str(P.talk_pack(tmp_path / "packs" / "talk", big=False)))
    App.themes = t
    a, anki_site = serve(Anki)
    b, app_site = serve(App)
    yield anki_site, app_site, t
    a.shutdown()
    b.shutdown()


def test_a_theme_pack_on_sluka_s_popup_in_anki(anki):
    """The pack the app says is on, from the app's own address (the pictures readable by the review screen, no other
    site): its CSS in the popup's shadow root after Sluka's sheets, your popup style off under it; on the popup opened on
    a word, her figure drawn and her poses played, her talk display with today's numbers in the language read; on the
    hover preview, she is the CSS's own; the pack taken away, all as it was."""
    anki_site, app_site, t = anki
    state = t.state_for(app_site)
    assert state["base"] == f"{app_site}/__sluka__/theme/{state['rev']}/" and state["origin"] == app_site
    with playwright.sync_playwright() as p:
        chrome = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        page = chrome.new_page(viewport={"width": 1100, "height": 760})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.add_init_script("globalThis.__themeState = " + json.dumps(state)
                             + "; globalThis.Audio = function () { return { play: () => Promise.resolve(), pause() {}, addEventListener() {} }; };")
        page.goto(f"{anki_site}/review.html")
        page.wait_for_function("() => document.getElementById('llr-host')?.shadowRoot.getElementById('pack-style')", timeout=15000)
        assert any(m.get("t") == "api" and m.get("name") == "theme" for m in page.evaluate("() => __out"))
        root = "document.getElementById('llr-host').shadowRoot"
        sheets = page.evaluate(f"() => [...{root}.children].filter((c) => c.tagName === 'STYLE').map((s) => [s.id, s.media])")
        assert sheets[-1][0] == "pack-style" and sheets[3] == ["", "not all"]           # (your popup style off under it)
        css = page.evaluate(f"() => {root}.getElementById('pack-style').textContent")
        assert f'url("{app_site}/__sluka__/theme/{state["rev"]}/img/main-body.png")' in css and "@scope" not in css
        # Opened on a word: her figure drawn, the CSS's own not under it.
        page.evaluate(f"() => {root}.querySelector('.panel').setAttribute('data-show', '')")
        page.wait_for_function(f"() => {root}.querySelector('.panel > canvas.n-figure')?.dataset.frame", timeout=8000)
        panel = f"{root}.querySelector('.panel')"
        assert "n-drawn" in page.evaluate(f"() => {panel}.className")
        assert page.evaluate(f"() => getComputedStyle({panel}).outlineStyle") == "none"
        # A pose asked for: played, every frame.
        page.evaluate(f"""() => {{ const seen = (globalThis.__seen = []); let last = '';
          const rec = () => {{ const f = {panel}.querySelector('.n-figure')?.dataset.frame || ''; if (f !== last) {{ seen.push(f.split('/').pop()); last = f; }}
          requestAnimationFrame(rec); }}; rec(); }}""")
        box = page.evaluate(f"() => {{ const r = {panel}.querySelector('.levels [data-set=\"3\"]').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }}")
        page.mouse.move(*box)
        page.wait_for_function("() => globalThis.__seen.includes('book-enter-3.png') && globalThis.__seen.at(-1) === 'book-body.png'", timeout=8000)
        seen = page.evaluate("() => globalThis.__seen")
        assert seen[seen.index("book-enter-0.png"):] == ["book-enter-0.png", "book-enter-1.png", "book-enter-2.png", "book-enter-3.png", "book-body.png"]
        # Her talk display: today's numbers in the language read (Sluka's day records).
        page.evaluate(f"() => {panel}.querySelector('.n-talk-key').click()")
        page.wait_for_function(f"() => {panel}.classList.contains('n-talk')", timeout=5000)
        page.evaluate(f"() => {panel}.querySelector('.n-talk-asks .n-talk-ask').click()")
        page.wait_for_function(f"() => {panel}.querySelectorAll('.n-talk-log .n-talk-her').length === 2", timeout=5000)
        assert page.evaluate(f"() => [...{panel}.querySelectorAll('.n-talk-log .n-talk-her')].pop().textContent") == \
            "You read 321 words today, and learned 5; 9 cards."
        # Sluka's own popup made anew (innerHTML): what the pack's code put in it comes back.
        page.wait_for_function(f"() => !{panel}.querySelector('.n-talk-wipe')", timeout=5000)
        page.evaluate(f"() => {panel}.querySelector('.n-talk-key').click()")
        page.wait_for_function(f"() => !{panel}.classList.contains('n-talk')", timeout=5000)
        page.evaluate(f"() => {{ {panel}.innerHTML = {panel}.innerHTML.replace(/<canvas[^>]*><\\/canvas>/, ''); {panel}.querySelectorAll('.n-figure, .n-talk-key, .n-talk-box, .n-talk-over').forEach((n) => n.remove()); }}")
        page.wait_for_function(f"() => {panel}.querySelector(':scope > .n-figure') && {panel}.querySelector(':scope > .n-talk-key')", timeout=5000)
        # The hover preview (0.23.0): her figure drawn and played there too; no talk button (nothing can be pressed there).
        page.evaluate(f"() => {panel}.setAttribute('data-preview', '')")
        page.wait_for_function(f"() => !{panel}.querySelector('.n-talk-key')", timeout=5000)
        assert "n-drawn" in page.evaluate(f"() => {panel}.className") and page.evaluate(f"() => !{panel}.querySelector('.n-figure').hidden")
        page.evaluate(f"() => {panel}.removeAttribute('data-show')")
        page.wait_for_function(f"() => !{panel}.classList.contains('n-drawn')", timeout=5000)
        # Taken away: the next look finds it off, and the popup is Sluka's own again.
        page.evaluate("() => { globalThis.__themeState = { on: false }; }")
        page.wait_for_function(f"() => !{root}.getElementById('pack-style')", timeout=8000)
        assert page.evaluate(f"() => [...{root}.children].filter((c) => c.tagName === 'STYLE')[3].media") == ""
        assert page.evaluate(f"() => {panel}.querySelector('.n-figure, .n-talk-key')") is None
        assert not errors, errors
        chrome.close()


def test_the_pack_s_pictures_are_the_review_screen_s_to_read_and_no_other_site_s(tmp_path):
    """The pack's files say which pages may read them: a page of this computer's own little servers (Anki's review
    screen), and no site from elsewhere."""
    t = themes.Themes(tmp_path / "data")
    state = t.put_folder(str(P.make_pack(tmp_path / "p")))
    req = lambda origin: type("Req", (), {"headers": {"origin": origin} if origin else {}})()
    rel = f"{state['rev']}/img/main-body.png"
    assert t.serve(rel, req("http://127.0.0.1:40123")).headers["Access-Control-Allow-Origin"] == "http://127.0.0.1:40123"
    assert t.serve(rel, req("http://localhost:8765")).headers["Access-Control-Allow-Origin"] == "http://localhost:8765"
    for other in ("https://evil.example", "http://127.0.0.1.evil.example", "null", ""):
        assert "Access-Control-Allow-Origin" not in t.serve(rel, req(other)).headers, other


def test_the_pack_read_from_anki_s_own_address(anki, tmp_path):
    """Anki's review screen may read nothing from another address (as a user's did, so that the pack never came on): the
    pack is read from the add-on's theme folder -- the app's packs, linked in by the app -- at Anki's own address, its
    CSS's pictures there too; the app's address not needed at all; the app's log told where it came from."""
    anki_site, app_site, t = anki
    Anki.theme = t.folder
    App.themes = None                                     # (the app's address: nothing to be had from it)
    state = t.state_for(app_site)
    assert state["dir"] == f"pack-{state['rev']}"
    try:
        with playwright.sync_playwright() as p:
            chrome = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
            page = chrome.new_page(viewport={"width": 1100, "height": 760})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.add_init_script("globalThis.__themeState = " + json.dumps(state)
                                 + "; globalThis.Audio = function () { return { play: () => Promise.resolve(), pause() {}, addEventListener() {} }; };")
            page.goto(f"{anki_site}/review.html")
            root = "document.getElementById('llr-host').shadowRoot"
            page.wait_for_function("() => document.getElementById('llr-host')?.shadowRoot.getElementById('pack-style')", timeout=15000)
            here = f"{anki_site}/_addons/sluka_desktop/theme/{state['dir']}/"
            css = page.evaluate(f"() => {root}.getElementById('pack-style').textContent")
            assert f'url("{here}img/main-body.png")' in css and "/__sluka__/theme/" not in css
            panel = f"{root}.querySelector('.panel')"
            page.evaluate(f"() => {panel}.setAttribute('data-show', '')")
            page.wait_for_function(f"() => {panel}.querySelector('.n-figure')?.dataset.frame", timeout=8000)
            # (drawn: its pictures read from here -- the app's address has none to give)
            assert page.evaluate(f"() => {panel}.querySelector('.n-figure').dataset.frame").startswith("img/")
            assert page.evaluate(f"() => {panel}.classList.contains('n-drawn')")
            page.wait_for_function(f"() => {panel}.querySelector(':scope > .n-talk-key')", timeout=5000)
            said = [m.get("text", "") for m in page.evaluate("() => __out") if m.get("t") == "log"]
            assert any("Theme pack on Sluka's popup in Anki" in x and "(from the add-on)" in x for x in said), said
            assert not any(x.startswith("Theme pack in Anki:") for x in said), said
            assert not errors, errors
            chrome.close()
    finally:
        Anki.theme = None


def test_the_app_puts_its_packs_where_anki_reads_them(tmp_path):
    """The add-on's theme folder: a link to the app's packs (as Sluka's files are linked), made at each start; a pack put
    in while the app runs is there through it at once."""
    from sluka_desktop import install
    from sluka_desktop.config import Config

    config = Config(extension=tmp_path / "ext", data=tmp_path / "data")
    config.ensure_dirs()
    addon = tmp_path / "addons21" / "sluka_desktop"
    addon.mkdir(parents=True)
    done = install.put_anki_theme(config, addon, copying=False)
    assert done and (addon / "theme").is_symlink() and (addon / "theme").resolve() == (config.data_dir / "theme").resolve()
    assert install.put_anki_theme(config, addon, copying=False) == []        # (already so: nothing done)
    t = themes.Themes(config.data_dir)
    state = t.put_folder(str(P.make_pack(tmp_path / "packs" / "p")))
    assert (addon / "theme" / f"pack-{state['rev']}" / "theme.css").is_file()
    # Where Anki cannot follow a link (a Flatpak): copied, and kept in step.
    flat = tmp_path / ".var" / "app" / "net.ankiweb.Anki" / "addons21" / "sluka_desktop"
    flat.mkdir(parents=True)
    install.put_anki_theme(config, flat)
    assert not (flat / "theme").is_symlink() and (flat / "theme" / f"pack-{state['rev']}" / "theme.css").is_file()
