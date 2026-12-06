"""Sluka social's numbers, as Sluka's engine works them out (mpv-engine.js socialStats, appAsk): with the real
extension's own modules -- Progress's day records, every device's put together, the known words, the time spent --
against records seeded into a stand-in chrome.storage, in a real Chromium."""

from __future__ import annotations

import http.server
import json
import os
import threading
from pathlib import Path

import pytest

import fakes  # noqa: F401
from test_dock_page import browser  # noqa: F401  (fixture)

APP = Path(os.environ.get("SLUKA_APP", "/home/claude/work/sluka-desktop/app"))
ENGINE = APP / "web" / "mpv-engine.js"
EXTENSION = Path(os.environ.get("SLUKA_EXTENSION_FULL", "/home/claude/untrusted/sluka-ext-0.7.4-full/sluka-extension"))
START = "// ------------------------------------------------------------ the app's own questions"
END = "async function handle({ player: key, msg }) {"

PAGE = """<!doctype html><meta charset="utf-8"><title>social</title><body>
<script type="module">
const store = structuredClone(globalThis.__seed || {});
const heard = [];
globalThis.chrome = {
  storage: {
    local: {
      get: async (keys) => {
        if (keys == null) return structuredClone(store);
        const list = typeof keys === 'string' ? [keys] : Array.isArray(keys) ? keys : Object.keys(keys);
        return Object.fromEntries(list.filter((k) => k in store).map((k) => [k, structuredClone(store[k])]));
      },
      set: async (items) => { for (const [k, v] of Object.entries(items)) store[k] = structuredClone(v); globalThis.__writes = (globalThis.__writes || 0) + 1; },
      remove: async (keys) => { for (const k of [].concat(keys)) delete store[k]; globalThis.__writes = (globalThis.__writes || 0) + 1; },
    },
    onChanged: { addListener: (f) => heard.push(f), removeListener: () => {} },
    sync: { get: async () => ({}), set: async () => {} },
  },
  runtime: { getURL: (p) => new URL(p, location.origin).href, sendMessage: async () => ({ ok: true }), id: 'test', lastError: null,
    onMessage: { addListener: () => {} } },
};
const replies = (globalThis.__replies = []);
async function api(name, body) { if (name === 'mpv/reply') replies.push(structuredClone(body)); return { ok: true }; }
const report = (err) => { (globalThis.__errors ||= []).push(String(err?.stack || err)); };
/*ENGINE*/
globalThis.__ask = appAsk;
globalThis.__ready = true;
</script>
"""


def engine_part() -> str:
    text = ENGINE.read_text(encoding="utf-8")
    return text[text.index(START):text.index(END)]


@pytest.fixture(scope="module")
def site():
    class Site(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):  # noqa: N802
            path = self.path.split("?", 1)[0]
            if path == "/test.html":
                return self._send(PAGE.replace("/*ENGINE*/", engine_part()).encode("utf-8"), "text/html; charset=utf-8")
            file = (EXTENSION / path.lstrip("/")).resolve()
            if EXTENSION.resolve() in file.parents and file.is_file():
                kind = "text/javascript" if file.suffix in (".js", ".mjs") else "application/json" if file.suffix == ".json" else "application/octet-stream"
                return self._send(file.read_bytes(), kind)
            self.send_error(404)

        def _send(self, body, kind):
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Site)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()


H = 3_600_000
SEED = {
    "settings": {"activeLang": "ja", "activeLanguages": ["ja", "ko"]},
    # This PC's days, Japanese: reading, listening (and a book's audio heard while reading), Anki with its time.
    "stats:ja": {
        "2026-03-02": {"saved": 3, "known": 2, "read": 1000, "listenedMs": H, "anki": 100, "ankiMs": 800_000},
        "2026-11-20": {"saved": 0, "known": 1, "read": 500, "listenedMs": 0, "timed": {"ms": 600_000, "words": 500, "along": 0}},
    },
    # Another device's day, put together with this PC's.
    "peerStats:ja": {"phone": {"2026-11-20": {"saved": 0, "known": 0, "read": 250, "listenedMs": 1_800_000, "anki": 20}}},
    "stats:ko": {"2026-10-01": {"saved": 0, "known": 0, "read": 40, "listenedMs": 0}},
    # Not a language ticked as learnt: not counted, as Progress leaves it out.
    "stats:fr": {"2026-10-01": {"saved": 0, "known": 0, "read": 99999, "listenedMs": 0}},
    # Words: 3 known Japanese, 1 learning, 1 ignored; 1 known Korean.
    "words:ja": {"猫": 5, "犬": 5, "本": 5, "水": 2, "の": 6},
    "words:ko": {"고양이": 5},
}


def test_the_numbers_as_progress_counts_them(browser, site):  # noqa: F811
    context = browser.new_context()
    context.add_init_script(f"globalThis.__seed = {json.dumps(SEED)};")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"{site}/test.html")
    page.wait_for_function("() => globalThis.__ready", timeout=15000)
    page.evaluate("() => globalThis.__ask({ t: 'social-stats', id: 7 })")
    page.wait_for_function("() => globalThis.__replies.length === 1", timeout=15000)
    reply = page.evaluate("() => globalThis.__replies[0]")
    assert reply["player"] == "app"
    msg = reply["msg"]
    assert msg["ok"] is True, (msg, page.evaluate("() => globalThis.__errors || []"))
    assert msg["id"] == 7 and msg["name"] == ""
    langs = {l["id"]: l for l in msg["langs"]}
    assert set(langs) == {"ja", "ko"}  # (French is not ticked)
    ja = langs["ja"]
    assert ja["read"] == 1750 and ja["listenedMs"] == H + 1_800_000 and ja["anki"] == 120 and ja["known"] == 3
    # The time: listening 1.5 h, the book's 10 minutes, Anki's 800 s timed and 20 reviews at the pace the timed ones took.
    assert ja["learnMs"] == pytest.approx(H + 1_800_000 + 600_000 + 800_000 + 20 * 8000, abs=2)
    assert ja["first"] == "2026-03-02"
    # Reading as Sluka's clock has it (the book's 10 minutes); no licence here.
    assert ja["readMs"] == 600_000 and msg["licensed"] is False
    # A day's bests (every device's put together), the days learned, the streak as Progress counts it.
    assert ja["bestRead"] == 1000 and ja["bestListenMs"] == H and ja["bestAnki"] == 100 and ja["daysActive"] == 2
    assert ja["streak"] == 0 and ja["bestStreak"] >= 1
    assert set(ja["recent"]) <= {"2026-03-02", "2026-11-20"}
    # Each day (the last ten weeks'): its time, words read, ms listened, Anki reviews, words that became known (0.18.9).
    assert all(len(row) == 5 for row in ja["recent"].values())
    # Every week (its Monday) and month since the first day (0.20.2): [words read, ms listened, Anki, words known, ms learning].
    assert all(len(row) == 5 for row in ja["weeks"].values()) and ja["months"]["2026-11"][4] > 0
    assert ja["months"]["2026-03"][0] >= 1000 and ja["months"]["2026-11"][:3] == [750, 1_800_000, 20]
    assert ja["weeks"]["2026-03-02"][0] >= 1000 and ja["weeks"]["2026-11-16"][:3] == [750, 1_800_000, 20]
    if "2026-11-20" in ja["recent"]:
        assert ja["recent"]["2026-11-20"][1:] == [750, 1_800_000, 20, 1]
    assert langs["ko"]["read"] == 40 and langs["ko"]["known"] == 1
    # (0.20.6) The longest time away, from every language's days together (March to October: Korean's day; then
    # November); no day of both records -- not 30 days learned yet.  The same for each language.
    from datetime import date
    away = (date(2026, 10, 1) - date(2026, 3, 2)).days - 1
    assert ja["comeback"] == away and langs["ko"]["comeback"] == away and ja["frenzy"] == 0
    # Nothing written: Sluka's records are only read.
    assert page.evaluate("() => globalThis.__writes || 0") == 0
    # A question it does not know.
    page.evaluate("() => globalThis.__ask({ t: 'what', id: 8 })")
    page.wait_for_function("() => globalThis.__replies.length === 2")
    assert page.evaluate("() => globalThis.__replies[1].msg") == {"id": 8, "ok": False, "error": "no such question: what"}
    assert not errors, errors
    context.close()


def _stats_for(browser, site, seed):
    context = browser.new_context()
    context.add_init_script(f"globalThis.__seed = {json.dumps(seed)};")
    page = context.new_page()
    page.goto(f"{site}/test.html")
    page.wait_for_function("() => globalThis.__ready", timeout=15000)
    page.evaluate("() => globalThis.__ask({ t: 'social-stats', id: 1 })")
    page.wait_for_function("() => globalThis.__replies.length === 1", timeout=15000)
    msg = page.evaluate("() => globalThis.__replies[0].msg")
    context.close()
    return {l["id"]: l for l in msg["langs"]}


def test_sluka_frenzy_a_day_of_both_records_after_thirty(browser, site):  # noqa: F811
    """0.20.6: "Sluka Frenzy" -- after 30 days learned, a day that beats your best day ever both for words read and for
    time listened (every language's day put together); one of them alone is not enough."""
    from datetime import date, timedelta

    days = {(date(2026, 9, 1) + timedelta(days=n)).isoformat(): {"saved": 0, "known": 0, "read": 100 + n, "listenedMs": 60_000 + n}
            for n in range(30)}
    only_read = dict(days)
    only_read["2026-10-05"] = {"saved": 0, "known": 0, "read": 5000, "listenedMs": 1000}
    got = _stats_for(browser, site, {"settings": {"activeLang": "ja", "activeLanguages": ["ja", "ko"]}, "stats:ja": only_read})
    assert got["ja"]["frenzy"] == 0 and got["ja"]["comeback"] == 4
    both = dict(days)
    # Reading in Japanese, listening in Korean, on the one day: both records together.
    both["2026-10-05"] = {"saved": 0, "known": 0, "read": 5000, "listenedMs": 0}
    got = _stats_for(browser, site, {"settings": {"activeLang": "ja", "activeLanguages": ["ja", "ko"]}, "stats:ja": both,
                                     "stats:ko": {"2026-10-05": {"saved": 0, "known": 0, "read": 0, "listenedMs": 3_600_000}}})
    assert got["ja"]["frenzy"] == 1 and got["ko"]["frenzy"] == 1
    # Before 30 days learned: a record day is not one yet.
    early = {k: v for k, v in list(days.items())[:20]}
    early["2026-10-05"] = {"saved": 0, "known": 0, "read": 5000, "listenedMs": 3_600_000}
    got = _stats_for(browser, site, {"settings": {"activeLang": "ja", "activeLanguages": ["ja"]}, "stats:ja": early})
    assert got["ja"]["frenzy"] == 0
