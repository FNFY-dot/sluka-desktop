"""0.20.11: what tells Sluka social a moment (its secret milestones): the engine that answers mpv (a word clicked; subtitles
watched) and the pages' shim (a word looked up by Sluka: on an Anki card, else on one of the app's pages) -- each part
taken from its file as it is and run in Node with a stand-in for the app; each moment at most once in five minutes, and
never which word."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

APP = Path(os.environ.get("SLUKA_APP", "/home/claude/work/sluka-desktop/app"))
NODE = shutil.which("node")
if not NODE:
    pytest.skip("no Node here", allow_module_level=True)


def part(text: str, start: str, end: str) -> str:
    i = text.index(start)
    return text[i:text.index(end, i)]


def run(js: str) -> list:
    out = subprocess.run([NODE, "-e", js], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def test_the_mpv_engine_tells_of_a_click_and_of_watching():
    text = (APP / "web" / "mpv-engine.js").read_text(encoding="utf-8")
    helper = part(text, "const momentAt = new Map();", "function kindOf(player) {")
    handle = part(text, "  } else if (msg.t === 'line') {", "  else if (msg.t === 'grade')")
    js = f"""
    const sent = [];
    let now = 1000000;
    Date.now = () => now;
    const api = (name, body) => {{ sent.push([name, body]); return Promise.resolve({{}}); }};
    {helper}
    const kindOf = (p) => p.kind;
    const line = async () => {{}};
    const lookup = async () => {{}};
    async function step(player, msg) {{
      if (false) {{
{handle}
    }}
    (async () => {{
      const mpv = {{ kind: 'mpv' }}, bar = {{ kind: 'bar' }};
      await step(mpv, {{ t: 'line' }});
      await step(mpv, {{ t: 'line' }});
      await step(mpv, {{ t: 'lookup', pin: false }});       // (a hover: not a click)
      await step(mpv, {{ t: 'lookup', pin: true, word: 'secret' }});
      await step(bar, {{ t: 'lookup', pin: true }});
      now += 5 * 60 * 1000;
      await step(mpv, {{ t: 'line' }});
      console.log(JSON.stringify(sent));
    }})();
    """
    sent = run(js)
    assert sent == [["social/moment", {"name": "mpv-watch"}], ["social/moment", {"name": "mpv-lookup"}],
                    ["social/moment", {"name": "learn"}], ["social/moment", {"name": "mpv-watch"}]]


def test_the_shim_tells_of_a_word_looked_up_on_an_anki_card_or_a_page():
    text = (APP / "web" / "shim.js").read_text(encoding="utf-8")
    helper = part(text, "  const momentAt = new Map();", "  const runtime = {")
    js = f"""
    const sent = [];
    let now = 1000000;
    Date.now = () => now;
    const api = (name, body) => {{ sent.push([name, body]); return Promise.resolve({{}}); }};
    function make(REMOTE) {{
{helper}
      return noteMoment;
    }}
    const anki = make({{ kind: 'anki' }}), page = make(null), other = make({{ kind: 'elsewhere' }});
    for (const note of [anki, page, other]) {{
      note({{ type: 'lookup', text: 'secret' }});
      note({{ type: 'lookup', text: 'again' }});
      note({{ type: 'settings' }});
      note(null);
    }}
    now += 5 * 60 * 1000;
    anki({{ type: 'lookup' }});
    console.log(JSON.stringify(sent));
    """
    sent = run(js)
    assert sent == [["moment", {"name": "anki-lookup"}], ["social/moment", {"name": "learn"}], ["moment", {"name": "anki-lookup"}]]
    assert "secret" not in json.dumps(sent)


def test_anki_may_tell_only_its_own_moments():
    import sys
    sys.path.insert(0, str(APP))
    from sluka_desktop import ankibridge
    from types import SimpleNamespace
    told = []
    bridge = ankibridge.AnkiBridge(SimpleNamespace(), SimpleNamespace(social=SimpleNamespace(moment=told.append)))
    replies = []
    link = SimpleNamespace(send=replies.append)
    for name in ("anki-lookup", "mpv-lookup", "learn", "nonsense"):
        bridge._call(link, {"name": "moment", "client": "c", "id": 1, "body": {"name": name}})
    assert told == ["anki-lookup", "learn"] and all(r["ok"] for r in replies)
    assert "moment" in ankibridge.REMOTE_CALLS
