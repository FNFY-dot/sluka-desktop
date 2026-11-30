# SPDX-License-Identifier: LicenseRef-Sluka
# Copyright (c) 2026 Sluka. Part of Sluka Desktop; see LICENSE.txt.
"""A game controller for Sluka's subtitles in mpv and for the floating subtitles over a game.

Sluka reads a controller itself where its own pages are (lib/pad.js, in a browser, in the Android app and in this
app's windows), and its layouts are those of Settings → Game controller.  mpv is another program, and the floating
subtitles sit over a game that has the front: neither page is ever the one a browser would hand a controller to.  So
the app reads the controller here, and sends each button going down and up to Sluka's engine (web/mpv-engine.js) as a
message of the player it is for, which names it by the layout for videos -- SlukaCC's, hold buttons and all -- and has
the player do it (mpv/sluka.lua handlers.pad, web/bar.js onPad).

Which player a press is for:

  * an mpv player whose window is in front;
  * else the floating subtitles, while they show a line and a game or any other program has the front -- or the
    floating subtitles' own window, clicked;
  * nothing while one of the app's own windows is in front: its pages read the controller themselves (lib/pad.js),
    and Sluka Vision's buttons are the controller's own (Steam Input and the like) -- nor while nothing is to be had.

On Windows the controllers are XInput's (an Xbox pad, an 8BitDo in its X-input mode, anything Steam Input shows as
one); elsewhere the kernel's joystick devices (/dev/input/js*), as Chromium reads them.  Buttons are named by where
they are, as Sluka names them: ``south`` is the bottom face button (an Xbox pad's A, an 8BitDo's B).

Sluka mode: a game played with the controller sees every press too, so the floating subtitles take presses only
while Sluka mode is on -- View and Menu (Select and Start) pressed together switch it on and off, and the bar shows a
badge while it is.  mpv is not a game, and always gets them.

Each press is written in the log: where it went, or why nowhere.

[controller] in config.ini: ``enabled = no`` stops it; ``pad = 2`` listens to the second controller only (XInput's
second, the second joystick device), so that a first one plays the game; ``bar = yes`` has the floating subtitles
take presses without Sluka mode (a second controller of their own), ``bar = no`` never.
"""

from __future__ import annotations

import ctypes
import errno
import glob
import logging
import os
import struct
import sys
import threading
import time

log = logging.getLogger("sluka.pad")

WINDOWS = sys.platform == "win32"

#: The D-pad, which repeats while held (lib/pad.js DIRECTIONS).
DIRECTIONS = ("up", "down", "left", "right")
#: How long a held D-pad waits before repeating, and then how often (lib/pad.js REPEAT_DELAY, REPEAT_EVERY).
REPEAT_DELAY = 0.38
REPEAT_EVERY = 0.11
#: How often the controllers are read while there is something to send to, and while there is none.
POLL_SECONDS = 1 / 60
IDLE_SECONDS = 0.25
#: How often every place a controller may be in is looked at for one plugged in since (an empty one is slow to ask).
SCAN_SECONDS = 2.0
#: How far a stick is pushed before it counts as the D-pad, and how far back before it lets go (lib/pad.js).
STICK_ON = 0.6
STICK_OFF = 0.35
#: A trigger counts as pressed past this, of 255 (XInput's own XINPUT_GAMEPAD_TRIGGER_THRESHOLD, as Chromium has it).
TRIGGER_ON = 30
#: Sluka mode's switch: View and Menu pressed together, the second within this of the first (neither then sent on).
MODE_BUTTONS = ("select", "start")
MODE_WITHIN = 0.15


def _stick(x: float, y: float, held: set) -> set:
    """The D-pad directions a stick at (x, y) gives, -1 to 1 with down positive; ``held`` is what it gave last time,
    so that a thumb resting between STICK_OFF and STICK_ON keeps what it had (lib/pad.js heldOn)."""
    lean = lambda name, v: v > (STICK_OFF if name in held else STICK_ON)  # noqa: E731
    out = {name for name, v in (("left", -x), ("right", x), ("up", -y), ("down", y)) if lean(name, v)}
    held.clear()
    held.update(out)
    return out


# ---------------------------------------------------------------- Windows: XInput

#: XInput's buttons (XINPUT_GAMEPAD_*), by where they are; 0x0400 is the guide button, which only
#: XInputGetStateEx tells of.
XINPUT_BUTTONS = (
    (0x0001, "up"), (0x0002, "down"), (0x0004, "left"), (0x0008, "right"),
    (0x0010, "start"), (0x0020, "select"), (0x0100, "l"), (0x0200, "r"), (0x0400, "home"),
    (0x1000, "south"), (0x2000, "east"), (0x4000, "west"), (0x8000, "north"),
)


class _Gamepad(ctypes.Structure):
    _fields_ = [("wButtons", ctypes.c_uint16), ("bLeftTrigger", ctypes.c_ubyte), ("bRightTrigger", ctypes.c_ubyte),
                ("sThumbLX", ctypes.c_int16), ("sThumbLY", ctypes.c_int16), ("sThumbRX", ctypes.c_int16),
                ("sThumbRY", ctypes.c_int16), ("dwPaddingReserved", ctypes.c_uint32)]


class _PadState(ctypes.Structure):
    _fields_ = [("dwPacketNumber", ctypes.c_uint32), ("Gamepad", _Gamepad)]


def xinput_held(state: tuple, stick: set) -> set:
    """The buttons held on one XInput pad: ``state`` is (buttons, left trigger, right trigger, stick x, stick y)."""
    buttons, left, right, x, y = state
    held = {name for bit, name in XINPUT_BUTTONS if buttons & bit}
    if left > TRIGGER_ON:
        held.add("zl")
    if right > TRIGGER_ON:
        held.add("zr")
    # XInput's stick is up for a positive y; Sluka's, as a browser's, is down for one.
    held |= _stick(max(-1.0, x / 32767), max(-1.0, -y / 32767), stick)
    return held


class XInputPads:
    """Up to four XInput controllers."""

    def __init__(self, get_state=None):
        self._get = get_state
        self._places: list[int] = []
        self._next_scan = 0.0
        self._sticks: dict[int, set] = {}
        if self._get is None and WINDOWS:
            try:
                self._get = self._load()
            except Exception:
                log.exception("game controllers cannot be read")
                self._get = None
        self.available = self._get is not None

    @staticmethod
    def _load():
        for name in ("xinput1_4", "xinput1_3", "xinput9_1_0"):
            try:
                dll = ctypes.WinDLL(name)
            except OSError:
                continue
            f = None
            # XInputGetStateEx (by number only): XInputGetState as well as the guide button.
            if name != "xinput9_1_0":
                try:
                    f = dll[100]
                except (AttributeError, OSError):
                    f = None
            if f is None:
                try:
                    f = dll.XInputGetState
                except AttributeError:
                    continue
            f.restype = ctypes.c_uint32
            f.argtypes = [ctypes.c_uint32, ctypes.POINTER(_PadState)]

            def get(index, f=f):
                state = _PadState()
                if f(index, ctypes.byref(state)) != 0:
                    return None
                p = state.Gamepad
                return (int(p.wButtons), int(p.bLeftTrigger), int(p.bRightTrigger), int(p.sThumbLX), int(p.sThumbLY))

            log.info("game controllers are read through %s", name)
            return get
        return None

    def read(self, now: float) -> dict:
        """Each controller there, by its number from 1, and the buttons held on it."""
        if self._get is None:
            return {}
        if now >= self._next_scan:
            self._next_scan = now + SCAN_SECONDS
            places = range(4)
        else:
            places = self._places
        out, seen = {}, []
        for index in places:
            state = self._get(index)
            if state is None:
                self._sticks.pop(index, None)
                continue
            seen.append(index)
            out[index + 1] = xinput_held(state, self._sticks.setdefault(index, set()))
        self._places = seen
        return out

    def close(self) -> None:
        pass


# ---------------------------------------------------------------- elsewhere: the kernel's joystick devices

JS_EVENT = struct.Struct("<IhBB")
JS_BUTTON, JS_AXIS, JS_INIT = 0x01, 0x02, 0x80
JSIOCGAXES = 0x80016A11
JSIOCGBUTTONS = 0x80016A12
JSIOCGAXMAP = 0x80406A32
JSIOCGBTNMAP = 0x84006A34


def _jsiocgname(length: int) -> int:
    return 0x80006A13 | (length << 16)


#: A pad whose driver says what each button is (the kernel's gamepad.rst): by its code.
GAMEPAD_CODES = {
    0x130: "south", 0x131: "east", 0x133: "north", 0x134: "west",
    0x136: "l", 0x137: "r", 0x138: "zl", 0x139: "zr", 0x13A: "select", 0x13B: "start", 0x13C: "home",
    0x220: "up", 0x221: "down", 0x222: "left", 0x223: "right",
}
#: An Xbox pad (the xpad driver, which an 8BitDo in X-input mode is under too): its X, on the left, is BTN_X, and Y,
#: at the top, BTN_Y -- the other way round from gamepad.rst -- and some send the D-pad as four buttons of their own.
XPAD_CODES = {**GAMEPAD_CODES, 0x133: "west", 0x134: "north", 0x2C0: "left", 0x2C1: "right", 0x2C2: "up", 0x2C3: "down"}
#: The browser's standard order (lib/pad.js STANDARD), for a pad that only numbers its buttons.
STANDARD = ("south", "east", "west", "north", "l", "r", "zl", "zr", "select", "start", None, None,
            "up", "down", "left", "right", "home")
#: An 8BitDo in its D-input (Android) mode, by the number of its button (lib/pad.js EIGHTBITDO_RAW).
EIGHTBITDO_RAW = {0: "east", 1: "south", 3: "north", 4: "west", 6: "l", 7: "r", 8: "zl", 9: "zr",
                  10: "select", 11: "start", 12: "home"}
ABS_X, ABS_Y, ABS_Z, ABS_RZ, ABS_GAS, ABS_BRAKE, ABS_HAT0X, ABS_HAT0Y = 0x00, 0x01, 0x02, 0x05, 0x09, 0x0A, 0x10, 0x11


class Joystick:
    """One of the kernel's joystick devices, read without waiting."""

    def __init__(self, fd: int, name: str = "", buttons: list | None = None, axes: list | None = None, driver: str = ""):
        self.fd = fd
        self.name = name
        #: The key code of each button (JSIOCGBTNMAP) and the axis code of each axis (JSIOCGAXMAP); empty where unknown.
        self.button_codes = list(buttons or [])
        self.axis_codes = list(axes or [])
        self.pressed: dict[int, bool] = {}
        self.values: dict[int, int] = {}
        self.stick: set = set()
        codes = set(self.button_codes)
        xpad = driver == "xpad" or any(word in name.lower() for word in ("x-box", "xbox", "xinput"))
        if xpad:
            self.names = {i: XPAD_CODES.get(code) for i, code in enumerate(self.button_codes)}
            self.kind = "xpad"
        elif codes and (0x132 in codes or 0x135 in codes or not codes & set(GAMEPAD_CODES)):
            # Buttons only numbered (hid-generic): the browser's order, an 8BitDo's own.
            raw = EIGHTBITDO_RAW if "8bitdo" in name.lower() else dict(enumerate(STANDARD))
            # A gamepad's buttons are numbered from BTN_GAMEPAD, a joystick's from its first.
            first = 0x130 if min(codes) >= 0x130 else min(codes)
            self.names = {i: raw.get(code - first) for i, code in enumerate(self.button_codes)}
            self.kind = "raw"
        elif codes:
            self.names = {i: GAMEPAD_CODES.get(code) for i, code in enumerate(self.button_codes)}
            self.kind = "gamepad"
        else:
            self.names = dict(enumerate(STANDARD))
            self.kind = "unknown"
        self.xpad = xpad

    @classmethod
    def open(cls, path: str, sysfs: str = "/sys/class/input"):
        import fcntl

        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
        try:
            def ask(request: int, size: int) -> bytes:
                buf = bytearray(size)
                fcntl.ioctl(fd, request, buf, True)
                return bytes(buf)

            count = lambda request: ask(request, 1)[0]  # noqa: E731
            try:
                nb, na = count(JSIOCGBUTTONS), count(JSIOCGAXES)
                buttons = list(struct.unpack("<512H", ask(JSIOCGBTNMAP, 1024)))[:nb]
                axes = list(ask(JSIOCGAXMAP, 64))[:na]
            except OSError:
                buttons, axes = [], []
            try:
                name = ask(_jsiocgname(128), 128).split(b"\0", 1)[0].decode("utf-8", "replace")
            except OSError:
                name = ""
            driver = ""
            try:
                link = os.path.join(sysfs, os.path.basename(path), "device", "device", "driver")
                driver = os.path.basename(os.path.realpath(link)) if os.path.exists(link) else ""
            except OSError:
                driver = ""
        except Exception:
            os.close(fd)
            raise
        return cls(fd, name, buttons, axes, driver)

    def drain(self) -> None:
        """Every event waiting; OSError once the device is gone."""
        while True:
            try:
                data = os.read(self.fd, JS_EVENT.size * 64)
            except BlockingIOError:
                return
            except OSError as err:
                if err.errno in (errno.EAGAIN, errno.EINTR):
                    return
                raise
            if not data:
                return
            for at in range(0, len(data) - JS_EVENT.size + 1, JS_EVENT.size):
                _time, value, kind, number = JS_EVENT.unpack_from(data, at)
                if kind & JS_BUTTON:
                    self.pressed[number] = value != 0
                elif kind & JS_AXIS:
                    self.values[number] = value

    def _axis(self, code: int, number: int) -> int | None:
        if self.axis_codes:
            for i, c in enumerate(self.axis_codes):
                if c == code:
                    return self.values.get(i, 0)
            return None
        return self.values.get(number, 0) if number in (0, 1) else None

    def held(self) -> set:
        held = {self.names.get(i) for i, down in self.pressed.items() if down} - {None}
        x, y = self._axis(ABS_X, 0), self._axis(ABS_Y, 1)
        held |= _stick((x or 0) / 32767, (y or 0) / 32767, self.stick)
        hx, hy = self._axis(ABS_HAT0X, -1), self._axis(ABS_HAT0Y, -1)
        if hx:
            held.add("left" if hx < 0 else "right")
        if hy:
            held.add("up" if hy < 0 else "down")
        # Triggers rest at -32767 as joydev hands them over: pressed past XInput's threshold of their travel.
        for code, name in ((ABS_BRAKE, "zl"), (ABS_GAS, "zr")) + (((ABS_Z, "zl"), (ABS_RZ, "zr")) if self.xpad else ()):
            v = self._axis(code, -1)
            if v is not None and (v + 32767) / 65534 > TRIGGER_ON / 255:
                held.add(name)
        return held

    def close(self) -> None:
        try:
            os.close(self.fd)
        except OSError:
            pass


class LinuxPads:
    """The kernel's joystick devices, /dev/input/js0 and on."""

    def __init__(self, pattern: str = "/dev/input/js*", opener=Joystick.open):
        self.pattern = pattern
        self._open = opener
        self.devices: dict[str, Joystick] = {}
        self._refused: set[str] = set()
        self._next_scan = 0.0
        self.available = True

    @staticmethod
    def number(path: str) -> int:
        digits = "".join(ch for ch in os.path.basename(path) if ch.isdigit())
        return int(digits) + 1 if digits else 0

    def read(self, now: float) -> dict:
        if now >= self._next_scan:
            self._next_scan = now + SCAN_SECONDS
            for path in sorted(glob.glob(self.pattern)):
                if path in self.devices:
                    continue
                try:
                    device = self._open(path)
                except OSError as err:
                    if path not in self._refused:
                        self._refused.add(path)
                        log.info("game controller %s cannot be read: %s", path, err)
                    continue
                self._refused.discard(path)
                self.devices[path] = device
                log.info("game controller %s: %s (%s)", path, device.name or "no name", device.kind)
        out = {}
        for path, device in list(self.devices.items()):
            try:
                device.drain()
            except OSError:
                device.close()
                del self.devices[path]
                log.info("game controller %s gone", path)
                continue
            out[self.number(path)] = device.held()
        return out

    def close(self) -> None:
        for device in self.devices.values():
            device.close()
        self.devices.clear()


# ---------------------------------------------------------------- what is in front

_user32 = None


def windows_front():
    """What has the front, for a Windows without the app's own windows to tell apart: ("own", 0) for a window of this
    app, ("pid", n) for another program's, None where nothing does."""
    global _user32
    try:
        if _user32 is None:
            user32 = ctypes.WinDLL("user32")
            user32.GetForegroundWindow.restype = ctypes.c_void_p
            user32.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
            user32.GetWindowThreadProcessId.restype = ctypes.c_uint32
            _user32 = user32
        hwnd = _user32.GetForegroundWindow()
        if not hwnd:
            return None
        pid = ctypes.c_uint32(0)
        _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    except Exception:
        return None
    return ("own", 0) if int(pid.value) == os.getpid() else ("pid", int(pid.value))


# ---------------------------------------------------------------- the presses, to whom they are for

class Controller:
    """The controllers read, and each press sent to the player it is for (see the top of this file)."""

    def __init__(self, config, host, pads=None, front=None, now=time.monotonic):
        self.host = host
        self._now = now
        self.only = int(getattr(config, "pad_only", 0) or 0)
        self.bar_too = bool(getattr(config, "pad_bar", True))
        how = getattr(config, "pad_bar_how", None)
        self.bar_how = how if how in ("toggle", "always", "off") else ("always" if self.bar_too else "off")
        #: Sluka mode: the floating subtitles take presses (bar_how "toggle").
        self.sluka_mode = False
        #: View or Menu just pressed: name -> until when it waits for the other (Sluka mode's switch).
        self._pending: dict[str, float] = {}
        #: Buttons that made the switch: their release not sent on.
        self._swallowed: set[str] = set()
        if pads is None:
            pads = XInputPads() if WINDOWS else LinuxPads()
        self.pads = pads
        #: What has the front (the shell's pad_front); None asks Windows itself, or, elsewhere, nothing.
        self.front = front if front is not None else (windows_front if WINDOWS else (lambda: None))
        self._last: dict = {}
        #: name -> how many controllers hold it (two may hold the same button: one press).
        self._held: dict[str, int] = {}
        #: name -> where its press went (None: nowhere), for its release and its repeats.
        self._went: dict[str, object] = {}
        self._repeat_at: dict[str, float] = {}
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._failed = False

    # ------------------------------------------------------------ life

    def start(self) -> None:
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._run, name="sluka-pad", daemon=True)
        self._thread.start()

    def close(self) -> None:
        self._stop.set()
        thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=2)
        self.pads.close()

    def _run(self) -> None:
        while not self._stop.wait(POLL_SECONDS if self._busy() else IDLE_SECONDS):
            try:
                self.step()
                self._failed = False
            except Exception:
                if not self._failed:
                    log.exception("the game controller could not be read")
                self._failed = True

    def _busy(self) -> bool:
        return bool(self._went) or self._possible()

    # ------------------------------------------------------------ one look at the controllers

    def step(self) -> None:
        now = self._now()
        found = self.pads.read(now)
        if self.only:
            found = {n: held for n, held in found.items() if n == self.only}
        for number, held in found.items():
            before = self._last.get(number, set())
            for name in sorted(held - before):
                self._set(name, True, now)
            for name in sorted(before - held):
                self._set(name, False, now)
            self._last[number] = set(held)
        # A controller gone -- asleep, out of range, unplugged -- lets go of what it held.
        for number in [n for n in self._last if n not in found]:
            for name in sorted(self._last.pop(number)):
                self._set(name, False, now)
        for name, due in sorted(self._pending.items()):
            if now >= due:
                del self._pending[name]
                self._press(name, now)
        for name, due in sorted(self._repeat_at.items()):
            if now < due:
                continue
            target = self._went.get(name)
            # The window left while it was held: it stops here, and a press is needed again (lib/pad.js).
            if target is None or self._target()[0] is not target:
                del self._repeat_at[name]
                continue
            self._send(target, {"t": "pad", "button": name, "down": True, "repeat": True})
            self._repeat_at[name] = now + REPEAT_EVERY

    def _set(self, name: str, down: bool, now: float) -> None:
        count = self._held.get(name, 0)
        if down:
            self._held[name] = count + 1
            if count:
                return
            if self.bar_how == "toggle" and name in MODE_BUTTONS:
                other = MODE_BUTTONS[1] if name == MODE_BUTTONS[0] else MODE_BUTTONS[0]
                if other in self._pending:
                    # Both together: Sluka mode switched, and neither sent on.
                    del self._pending[other]
                    self._swallowed |= {name, other}
                    self._switch_mode()
                    return
                if other not in self._held:
                    self._pending[name] = now + MODE_WITHIN
                    return
            self._press(name, now)
            return
        if count > 1:
            self._held[name] = count - 1
            return
        self._held.pop(name, None)
        if name in self._swallowed:
            self._swallowed.discard(name)
            return
        if name in self._pending:
            # Let go of before the other came: pressed after all, and let go.
            del self._pending[name]
            self._press(name, now)
        self._repeat_at.pop(name, None)
        target = self._went.pop(name, None)
        if target is not None:
            self._send(target, {"t": "pad", "button": name, "down": False})

    def _press(self, name: str, now: float) -> None:
        target, why = self._target()
        self._went[name] = target
        log.info("controller: %s -> %s", name, self._where(target) if target is not None else f"nowhere ({why})")
        if target is None:
            return
        self._send(target, {"t": "pad", "button": name, "down": True})
        if name in DIRECTIONS:
            self._repeat_at[name] = now + REPEAT_DELAY

    @staticmethod
    def _where(target) -> str:
        if getattr(target, "key", "") == "bar":
            return "the floating subtitles"
        pid = getattr(target, "pid", 0)
        return f"mpv ({getattr(target, 'key', '?')}{f', process {pid}' if pid else ''})"

    def _switch_mode(self) -> None:
        self.sluka_mode = not self.sluka_mode
        log.info("controller: Sluka mode %s", "on: the floating subtitles take presses" if self.sluka_mode else "off")
        bar = getattr(self.host, "bar", None)
        if bar is not None and hasattr(bar, "set_pad_mode"):
            try:
                bar.set_pad_mode(self.sluka_mode)
            except Exception:
                log.exception("the floating subtitles could not be told of Sluka mode")

    # ------------------------------------------------------------ whom for

    def _players(self) -> list:
        mpv = getattr(self.host, "mpv", None)
        if mpv is None:
            return []
        lock = getattr(mpv, "_lock", None)
        if lock is None:
            players = list(mpv.players.values())
        else:
            with lock:
                players = list(mpv.players.values())
        return [p for p in players if getattr(p, "key", "") not in ("bar", "vision") and getattr(p, "said_hello", False)
                and getattr(p, "alive", True)]

    def _bar_why(self, mode: bool = True):
        """The floating subtitles' player, while they show a line (and, with ``mode``, while Sluka mode lets them
        take presses); else None and why not."""
        bar = getattr(self.host, "bar", None)
        if bar is None or self.bar_how == "off":
            return None, "not mpv in front, and the floating subtitles are left out ([controller] bar = no)"
        if not bar.on or not bar.page_alive():
            return None, "not mpv in front, and the floating subtitles are off"
        if not getattr(bar, "_last_text", ""):
            return None, "not mpv in front, and the floating subtitles show no line"
        player = bar.player
        if player is None or not player.alive or not player.said_hello:
            return None, "the floating subtitles have not met Sluka's engine yet"
        if mode and self.bar_how == "toggle" and not self.sluka_mode:
            return None, "Sluka mode is off: View and Menu together switch it on"
        return player, ""

    def _bar(self):
        return self._bar_why()[0]

    def _possible(self) -> bool:
        return bool(self._players()) or self._bar_why(mode=False)[0] is not None

    def _target(self):
        """Whom a press is for, and, for none, why."""
        front = self.front()
        players = self._players()
        if front is not None:
            kind, pid = front
            if kind == "pid":
                for player in players:
                    if player.pid and player.pid == pid:
                        return player, ""
                # A player whose process the app does not know (a sandbox's): by what mpv says of its window.
                for player in players:
                    if not player.pid and getattr(player, "focused", None) is True:
                        return player, ""
                return self._bar_why()
            if kind == "bar":
                return self._bar_why()
            return None, "one of Sluka's own windows is in front" if kind in ("app", "own") else f"{kind} in front"
        # Nothing tells what is in front (Linux): mpv says whether its window has the focus.
        focused = [p for p in players if getattr(p, "focused", None) is True]
        if focused:
            return focused[0], ""
        unknown = [p for p in players if getattr(p, "focused", None) is None]
        if len(unknown) == 1 and len(players) == 1:
            return unknown[0], ""
        return None, "no mpv window has the focus" if players else "no mpv player is open"

    def _send(self, target, message: dict) -> None:
        if getattr(target, "key", "") == "bar":
            bar = getattr(self.host, "bar", None)
            if bar is not None:
                bar.tell_engine(message)
            return
        mpv = getattr(self.host, "mpv", None)
        if mpv is not None:
            mpv.incoming(target, message)


def start(config, host, front=None) -> Controller | None:
    """The controller read for mpv and the floating subtitles, where config.ini lets it be; None otherwise."""
    if not getattr(config, "pad_enabled", True):
        log.info("the game controller is not read ([controller] enabled = no)")
        return None
    if getattr(host, "mpv", None) is None and getattr(host, "bar", None) is None:
        return None
    try:
        controller = Controller(config, host, front=front)
    except Exception:
        log.exception("the game controller could not be set up")
        return None
    if not getattr(controller.pads, "available", True):
        log.info("no game controller can be read on this computer")
        return None
    if controller.bar_how == "toggle":
        bar = getattr(host, "bar", None)
        if bar is not None and hasattr(bar, "set_pad_mode"):
            bar.set_pad_mode(False)
    controller.start()
    return controller
