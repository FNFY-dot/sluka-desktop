"""A game controller for mpv and the floating subtitles (app/sluka_desktop/pad.py): the controllers read (XInput's
buttons, the kernel's joystick devices) and named by where each button is, as Sluka names them; each press sent to the
player it is for -- an mpv player in front, else the floating subtitles over a game -- and nowhere while one of the
app's own windows is in front; a held D-pad repeating as Sluka's does; and the bridge keeping whether mpv's window has
the focus."""

from __future__ import annotations

import os
import struct

import pytest

from fakes import APP  # noqa: F401  (puts the app on the path)
from sluka_desktop import pad
from sluka_desktop.mpvbridge import Player


# ---------------------------------------------------------------- reading

def test_xinput_buttons_by_where_they_are():
    stick = set()
    # A, B, X, Y: the bottom, right, left and top face buttons.
    assert pad.xinput_held((0x1000 | 0x2000 | 0x4000 | 0x8000, 0, 0, 0, 0), stick) == {"south", "east", "west", "north"}
    assert pad.xinput_held((0x0001 | 0x0008 | 0x0100 | 0x0200 | 0x0010 | 0x0020 | 0x0400, 0, 0, 0, 0), stick) == \
        {"up", "right", "l", "r", "start", "select", "home"}
    # The triggers past XInput's own threshold.
    assert pad.xinput_held((0, 31, 30, 0, 0), stick) == {"zl"}
    # The stick as the D-pad: pushed past 0.6 to count, back under 0.35 to let go (XInput's up is a positive y).
    assert pad.xinput_held((0, 0, 0, 0, 25000), stick) == {"up"}
    assert pad.xinput_held((0, 0, 0, 0, 15000), stick) == {"up"}
    assert pad.xinput_held((0, 0, 0, 0, 10000), stick) == set()
    assert pad.xinput_held((0, 0, 0, 15000, 0), stick) == set()
    assert pad.xinput_held((0, 0, 0, -32768, 0), stick) == {"left"}


def test_xinput_pads_are_looked_for_now_and_then():
    asked = []
    states = {1: (0x1000, 0, 0, 0, 0)}

    def get(index):
        asked.append(index)
        return states.get(index)

    pads = pad.XInputPads(get_state=get)
    assert pads.read(0.0) == {2: {"south"}}
    assert asked == [0, 1, 2, 3]
    asked.clear()
    # Between looks for new ones, only the one there is asked.
    states[3] = (0x2000, 0, 0, 0, 0)
    assert pads.read(0.5) == {2: {"south"}} and asked == [1]
    assert pads.read(pad.SCAN_SECONDS + 0.1) == {2: {"south"}, 4: {"east"}}


def js(fd, kind, number, value):
    os.write(fd, struct.pack("<IhBB", 0, value, kind, number))


@pytest.fixture
def device():
    made = []

    def make(name, buttons, axes, driver=""):
        r, w = os.pipe()
        os.set_blocking(r, False)
        made.append((r, w))
        return pad.Joystick(r, name, buttons, axes, driver), w

    yield make
    for r, w in made:
        for fd in (r, w):
            try:
                os.close(fd)
            except OSError:
                pass


XPAD_BUTTONS = [0x130, 0x131, 0x133, 0x134, 0x136, 0x137, 0x13A, 0x13B, 0x13C, 0x13D, 0x13E]
XPAD_AXES = [0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x10, 0x11]


def test_an_xbox_pad_on_linux(device):
    joy, w = device("Microsoft X-Box 360 pad", XPAD_BUTTONS, XPAD_AXES, driver="xpad")
    assert joy.kind == "xpad"
    # The init events first, as the kernel sends them on opening; then A, X (on the left), Y (at the top).
    for n in range(len(XPAD_BUTTONS)):
        js(w, pad.JS_BUTTON | pad.JS_INIT, n, 0)
    for n in range(len(XPAD_AXES)):
        js(w, pad.JS_AXIS | pad.JS_INIT, n, -32767 if n in (2, 5) else 0)
    joy.drain()
    assert joy.held() == set()
    js(w, pad.JS_BUTTON, 0, 1)
    js(w, pad.JS_BUTTON, 2, 1)
    js(w, pad.JS_BUTTON, 3, 1)
    js(w, pad.JS_BUTTON, 8, 1)
    joy.drain()
    assert joy.held() == {"south", "west", "north", "home"}
    # The D-pad as its hat, the left trigger pressed, the stick pushed right.
    js(w, pad.JS_AXIS, 6, -32767)
    js(w, pad.JS_AXIS, 7, 32767)
    js(w, pad.JS_AXIS, 2, 0)
    js(w, pad.JS_AXIS, 0, 30000)
    joy.drain()
    assert {"left", "down", "zl", "right"} <= joy.held()


def test_a_pad_whose_driver_names_its_buttons(device):
    # A PlayStation pad (hid-playstation): triangle is BTN_NORTH, square BTN_WEST, as the kernel's gamepad.rst has it.
    joy, w = device("Sony Interactive Entertainment Wireless Controller",
                    [0x130, 0x131, 0x133, 0x134, 0x136, 0x137, 0x138, 0x139, 0x13A, 0x13B, 0x13C], [0, 1, 2, 3, 4, 5, 0x10, 0x11])
    assert joy.kind == "gamepad"
    js(w, pad.JS_BUTTON, 2, 1)
    js(w, pad.JS_BUTTON, 3, 1)
    js(w, pad.JS_BUTTON, 6, 1)
    joy.drain()
    assert joy.held() == {"north", "west", "zl"}


def test_an_8bitdo_in_its_d_input_mode(device):
    # Its buttons only numbered (hid-generic), from BTN_GAMEPAD on: Sluka's own table for it (lib/pad.js EIGHTBITDO_RAW).
    joy, w = device("8BitDo Zero 2 gamepad", list(range(0x130, 0x13F)), [0, 1, 0x10, 0x11])
    assert joy.kind == "raw"
    for n, name in ((0, "east"), (1, "south"), (3, "north"), (4, "west"), (6, "l"), (11, "start")):
        js(w, pad.JS_BUTTON, n, 1)
        joy.drain()
        assert name in joy.held()
        js(w, pad.JS_BUTTON, n, 0)
        joy.drain()


def test_a_device_gone_is_let_go_of(tmp_path):
    opened = []

    class Gone(pad.Joystick):
        def drain(self):
            raise OSError(19, "No such device")

    def opener(path):
        opened.append(path)
        return Gone(-1, "pad", [], [])

    (tmp_path / "js0").write_bytes(b"")
    pads = pad.LinuxPads(pattern=str(tmp_path / "js*"), opener=opener)
    assert pads.read(0.0) == {}
    assert opened == [str(tmp_path / "js0")] and pads.devices == {}


def test_a_device_that_cannot_be_read_is_said_once(tmp_path, caplog):
    (tmp_path / "js1").write_bytes(b"")

    def opener(path):
        raise PermissionError(13, "Permission denied")

    pads = pad.LinuxPads(pattern=str(tmp_path / "js*"), opener=opener)
    with caplog.at_level("INFO", logger="sluka.pad"):
        pads.read(0.0)
        pads.read(pad.SCAN_SECONDS + 1)
    assert sum("cannot be read" in r.getMessage() for r in caplog.records) == 1


# ---------------------------------------------------------------- whom for

class FakePads:
    def __init__(self):
        self.now = {}

    def read(self, now):
        return {n: set(h) for n, h in self.now.items()}

    def close(self):
        pass


class FakePlayer:
    def __init__(self, key, pid=0, focused=None):
        self.key, self.pid, self.focused = key, pid, focused
        self.said_hello, self.alive = True, True


class FakeMpv:
    def __init__(self, *players):
        self.players = {p.key: p for p in players}
        self.got = []

    def incoming(self, player, message):
        self.got.append((player.key, dict(message)))


class FakeBar:
    def __init__(self, shown=True):
        self.on = shown
        self._last_text = "ある春の日" if shown else ""
        self.player = FakePlayer("bar")
        self.got = []

    def page_alive(self):
        return True

    def tell_engine(self, message):
        self.got.append(dict(message))
        return True


class Host:
    def __init__(self, mpv=None, bar=None):
        self.mpv, self.bar = mpv, bar


class Config:
    pad_only = 0
    pad_bar = True


class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


def controller(host, front=None, config=Config):
    pads = FakePads()
    clock = Clock()
    c = pad.Controller(config, host, pads=pads, front=front or (lambda: None), now=clock)
    return c, pads, clock


def press(c, pads, *names, number=1):
    pads.now[number] = set(names)
    c.step()


def test_a_press_goes_to_the_mpv_player_in_front():
    mpv = FakeMpv(FakePlayer("mpv:1", pid=11), FakePlayer("mpv:2", pid=22))
    bar = FakeBar()
    front = ["pid", 22]
    c, pads, _clock = controller(Host(mpv, bar), front=lambda: tuple(front))
    press(c, pads, "south")
    press(c, pads)
    assert mpv.got == [("mpv:2", {"t": "pad", "button": "south", "down": True}),
                       ("mpv:2", {"t": "pad", "button": "south", "down": False})]
    # A game in front: the floating subtitles, showing its line.
    mpv.got.clear()
    front[:] = ["pid", 999]
    press(c, pads, "right")
    press(c, pads)
    assert mpv.got == [] and [m["button"] for m in bar.got] == ["right", "right"]
    # The floating subtitles' own window, clicked: theirs too.
    bar.got.clear()
    front[:] = ["bar", 0]
    press(c, pads, "east")
    assert bar.got == [{"t": "pad", "button": "east", "down": True}]
    press(c, pads)


def test_nothing_while_the_apps_own_window_is_in_front():
    mpv = FakeMpv(FakePlayer("mpv:1", pid=11))
    bar = FakeBar()
    for kind in ("app", "own"):
        c, pads, _clock = controller(Host(mpv, bar), front=lambda kind=kind: (kind, 0))
        press(c, pads, "south")
        press(c, pads)
    assert mpv.got == [] and bar.got == []


def test_the_floating_subtitles_only_with_a_line_and_where_config_lets_them():
    bar = FakeBar(shown=False)
    c, pads, _clock = controller(Host(None, bar), front=lambda: ("pid", 5))
    press(c, pads, "south")
    press(c, pads)
    assert bar.got == []

    class NoBar(Config):
        pad_bar = False

    bar = FakeBar()
    c, pads, _clock = controller(Host(None, bar), front=lambda: ("pid", 5), config=NoBar)
    press(c, pads, "south")
    assert bar.got == []


def test_where_nothing_tells_what_is_in_front_mpv_says_whether_its_window_has_the_focus():
    one, two = FakePlayer("mpv:1", focused=False), FakePlayer("mpv:2", focused=True)
    mpv = FakeMpv(one, two)
    c, pads, _clock = controller(Host(mpv))
    press(c, pads, "south")
    press(c, pads)
    assert [k for k, _m in mpv.got] == ["mpv:2", "mpv:2"]
    # One player, of an mpv that says nothing of its focus: it.
    mpv = FakeMpv(FakePlayer("mpv:3"))
    c, pads, _clock = controller(Host(mpv))
    press(c, pads, "south")
    assert [k for k, _m in mpv.got] == ["mpv:3"]
    # Two such: which, nothing says -- neither.
    mpv = FakeMpv(FakePlayer("mpv:4"), FakePlayer("mpv:5"))
    c, pads, _clock = controller(Host(mpv))
    press(c, pads, "south")
    assert mpv.got == []
    # The app's own window in use: nothing.
    mpv = FakeMpv(FakePlayer("mpv:6", focused=True))
    c, pads, _clock = controller(Host(mpv), front=lambda: ("app", 0))
    press(c, pads, "south")
    assert mpv.got == []


def test_a_held_d_pad_repeats_as_sluka_s_does():
    mpv = FakeMpv(FakePlayer("mpv:1", pid=11))
    c, pads, clock = controller(Host(mpv), front=lambda: ("pid", 11))
    press(c, pads, "right", "south")
    clock.t += pad.REPEAT_DELAY - 0.01
    c.step()
    assert len(mpv.got) == 2
    clock.t += 0.02
    c.step()
    clock.t += pad.REPEAT_EVERY
    c.step()
    clock.t += pad.REPEAT_EVERY
    c.step()
    repeats = [m for _k, m in mpv.got if m.get("repeat")]
    # The D-pad only: a face button held is one press.
    assert [m["button"] for m in repeats] == ["right", "right", "right"]
    press(c, pads)
    assert [m for _k, m in mpv.got if m["down"] is False] == [
        {"t": "pad", "button": "right", "down": False}, {"t": "pad", "button": "south", "down": False}]


def test_a_press_is_let_go_where_it_went_and_stops_repeating_when_the_window_changes():
    mpv = FakeMpv(FakePlayer("mpv:1", pid=11), FakePlayer("mpv:2", pid=22))
    front = ["pid", 11]
    c, pads, clock = controller(Host(mpv), front=lambda: tuple(front))
    press(c, pads, "left")
    front[:] = ["pid", 22]
    clock.t += 1
    c.step()
    press(c, pads)
    assert mpv.got == [("mpv:1", {"t": "pad", "button": "left", "down": True}), ("mpv:1", {"t": "pad", "button": "left", "down": False})]


def test_two_controllers_holding_one_button_are_one_press_and_one_gone_lets_go():
    mpv = FakeMpv(FakePlayer("mpv:1", pid=11))
    c, pads, _clock = controller(Host(mpv), front=lambda: ("pid", 11))
    pads.now = {1: {"south"}, 2: {"south"}}
    c.step()
    pads.now = {2: {"south"}}
    c.step()
    assert len(mpv.got) == 1
    pads.now = {}
    c.step()
    assert mpv.got[-1] == ("mpv:1", {"t": "pad", "button": "south", "down": False})


def test_one_controller_only_where_config_says_so():
    class Second(Config):
        pad_only = 2

    mpv = FakeMpv(FakePlayer("mpv:1", pid=11))
    c, pads, _clock = controller(Host(mpv), front=lambda: ("pid", 11), config=Second)
    pads.now = {1: {"south"}}
    c.step()
    assert mpv.got == []
    pads.now = {1: {"south"}, 2: {"east"}}
    c.step()
    assert mpv.got == [("mpv:1", {"t": "pad", "button": "east", "down": True})]


def test_not_started_where_config_says_no():
    class Off:
        pad_enabled = False

    assert pad.start(Off, Host(FakeMpv())) is None


# ---------------------------------------------------------------- the bridge

def test_the_bridge_keeps_whether_mpv_s_window_has_the_focus():
    got = []

    class Bridge:
        def incoming(self, player, message):
            got.append(message)

    player = Player.__new__(Player)
    player.bridge, player.key, player.said_hello, player.pid, player.focused = Bridge(), "mpv:1", False, 0, None
    hello = b'{"event":"client-message","args":["sluka-mpv","{\\"t\\":\\"hello\\",\\"v\\":2,\\"pid\\":42,\\"focused\\":true}"]}'
    player._line(hello)
    assert player.pid == 42 and player.focused is True and got[-1]["t"] == "hello"
    player._line(b'{"event":"client-message","args":["sluka-mpv","{\\"t\\":\\"focus\\",\\"on\\":false}"]}')
    # The app's own: the engine is not told.
    assert player.focused is False and got[-1]["t"] == "hello"


class Toggle(Config):
    pad_bar_how = "toggle"


def test_sluka_mode_lets_the_floating_subtitles_take_presses(caplog):
    bar = FakeBar()
    modes = []
    bar.set_pad_mode = modes.append
    c, pads, clock = controller(Host(None, bar), front=lambda: ("pid", 5), config=Toggle)
    with caplog.at_level("INFO", logger="sluka.pad"):
        press(c, pads, "right")
        press(c, pads)
    assert bar.got == []
    assert any("nowhere (Sluka mode is off" in r.getMessage() for r in caplog.records)
    # View and Menu together: Sluka mode on, neither sent on.
    press(c, pads, "select")
    press(c, pads, "select", "start")
    press(c, pads)
    assert c.sluka_mode and modes == [True] and bar.got == []
    press(c, pads, "right")
    press(c, pads)
    assert [m["button"] for m in bar.got] == ["right", "right"]
    # View alone, held past the moment Menu could come: sent on, as itself.
    bar.got.clear()
    press(c, pads, "select")
    clock.t += pad.MODE_WITHIN + 0.01
    c.step()
    press(c, pads)
    assert bar.got == [{"t": "pad", "button": "select", "down": True}, {"t": "pad", "button": "select", "down": False}]
    # Tapped quicker than that: sent on all the same.
    bar.got.clear()
    press(c, pads, "start")
    press(c, pads)
    assert [m["down"] for m in bar.got] == [True, False]
    # Both again: off.
    press(c, pads, "start", "select")
    press(c, pads)
    assert not c.sluka_mode and modes == [True, False]


def test_mpv_takes_presses_whatever_sluka_mode_is(caplog):
    mpv = FakeMpv(FakePlayer("mpv:1", pid=11))
    c, pads, _clock = controller(Host(mpv, FakeBar()), front=lambda: ("pid", 11), config=Toggle)
    with caplog.at_level("INFO", logger="sluka.pad"):
        press(c, pads, "south")
    assert [k for k, _m in mpv.got] == ["mpv:1"]
    assert any("south -> mpv (mpv:1, process 11)" in r.getMessage() for r in caplog.records)
