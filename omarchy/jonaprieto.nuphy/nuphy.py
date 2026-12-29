"""Keyboard side of the Omarchy plugin: active layer, tap-hold settings and typing metrics.

Prints the state as one JSON line whenever it changes. Reads commands on stdin:
open, close, and set QSID VALUE. Layer and settings need the USB cable.
"""

import json
import os
import select
import signal
import struct
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

from metrics import Metrics  # noqa: E402

CACHE = Path.home() / ".cache/nuphy-air96"
VIAL_LOCK = CACHE / "vial.lock"
USB_ID = ":000019F5:00003265"
RAW_HID = bytes.fromhex("0660ff")
WATCH_CMD, VIAL_PREFIX, SETTING_GET, SETTING_SET = 0x60, 0xFE, 0x0A, 0x0B
SETTINGS = {7: "<H", 22: "<B", 26: "<B", 27: "<H"}
INPUT_EVENT = struct.Struct("llHHi")
EV_KEY = 1

USAGES = {
    code: usage
    for start, codes in {
        0x04: [30, 48, 46, 32, 18, 33, 34, 35, 23, 36, 37, 38, 50, 49, 24, 25, 16, 19, 31, 20, 22, 47, 17, 45, 21, 44],
        0x1E: range(2, 12),
        0x28: [28, 1, 14, 15, 57, 12, 13, 26, 27, 43],
        0x33: [39, 40, 41, 51, 52, 53],
        0x54: [98, 55, 74, 78, 96, 79, 80, 81, 75, 76, 77, 71, 72, 73, 82, 83],
        0xE0: [29, 42, 56, 125, 97, 54, 100, 126],
    }.items()
    for usage, code in enumerate(codes, start)
}


def request(fd, *message):
    while select.select([fd], [], [], 0)[0]:
        os.read(fd, 32)
    os.write(fd, b"\0" + bytes(message).ljust(32, b"\0"))
    if not select.select([fd], [], [], 0.5)[0]:
        raise OSError("the keyboard did not answer")
    return os.read(fd, 32)


def read_settings(fd):
    values = {}
    for qsid, layout in SETTINGS.items():
        reply = request(fd, VIAL_PREFIX, SETTING_GET, *struct.pack("<H", qsid))
        if reply[0] == 0:
            values[qsid] = struct.unpack_from(layout, reply, 1)[0]
    return values


def write_setting(fd, qsid, value):
    request(fd, VIAL_PREFIX, SETTING_SET, *struct.pack("<H", qsid), *struct.pack(SETTINGS[qsid], value))


def read_layer(fd):
    reply = request(fd, WATCH_CMD)
    if reply[0] != WATCH_CMD:
        raise OSError("this firmware does not report its layer")
    on, default = struct.unpack_from("<II", reply, 2)
    return {"layer": max((on | default).bit_length() - 1, 0), "latex": on >> 6 & 3 == 3}


def raw_nodes():
    for node in Path("/sys/class/hidraw").iterdir():
        try:
            if (
                USB_ID in (node / "device/uevent").read_text()
                and (node / "device/report_descriptor").read_bytes().startswith(RAW_HID)
            ):
                yield f"/dev/{node.name}"
        except FileNotFoundError:
            continue


def event_nodes():
    for node in Path("/sys/class/input").glob("event*"):
        try:
            if "Air96" in (node / "device/name").read_text():
                yield f"/dev/input/{node.name}"
        except FileNotFoundError:
            continue


class Keyboard:
    def __init__(self):
        self.raw = None
        self.events = {}
        self.denied = False
        self.settings = None

    def _open(self, path, flags):
        try:
            return os.open(path, flags | os.O_CLOEXEC | os.O_NONBLOCK)
        except PermissionError:
            self.denied = True
        except (FileNotFoundError, OSError):
            pass
        return None

    def scan(self):
        self.denied = False
        for path in event_nodes():
            if path not in self.events.values() and (fd := self._open(path, os.O_RDONLY)) is not None:
                self.events[fd] = path
        if self.raw is None and not VIAL_LOCK.exists():
            for path in raw_nodes():
                self.raw = self._open(path, os.O_RDWR)
                if self.raw is not None:
                    self.refresh()
                    break

    def refresh(self):
        try:
            self.settings = read_settings(self.raw)
        except OSError:
            self.close_raw()

    def close_raw(self):
        if self.raw is not None:
            os.close(self.raw)
        self.raw = self.settings = None

    def set(self, qsid, value):
        if self.raw is None:
            return
        try:
            write_setting(self.raw, qsid, value)
        except OSError:
            self.close_raw()
        else:
            self.refresh()

    def layer(self):
        if self.raw is not None and VIAL_LOCK.exists():
            self.close_raw()
        if self.raw is None:
            return {"layer": 0, "latex": False}
        try:
            return read_layer(self.raw)
        except OSError:
            self.close_raw()
            return {"layer": 0, "latex": False}

    def feed(self, fd, typing):
        try:
            data = os.read(fd, INPUT_EVENT.size * 64)
        except OSError:
            os.close(fd)
            del self.events[fd]
            typing.down.clear()
            return
        for _, _, kind, code, value in INPUT_EVENT.iter_unpack(data):
            if kind == EV_KEY and value in (0, 1):
                typing.key(USAGES.get(code, 0), bool(value))


def run(keyboard, typing):
    pending = b""
    card_open = False
    shown = None
    scan_at = summary_at = 0.0
    summary = None
    while True:
        ready = select.select([0, *keyboard.events], [], [], 0.1 if keyboard.raw is not None else 2)[0]
        for fd in ready:
            if fd != 0:
                keyboard.feed(fd, typing)
                continue
            data = os.read(0, 4096)
            if not data:
                return
            *lines, pending = (pending + data).split(b"\n")
            for line in lines:
                match line.decode().split():
                    case ["open"]:
                        card_open, summary_at = True, 0.0
                    case ["close"]:
                        card_open = False
                    case ["set", qsid, value] if int(qsid) in SETTINGS:
                        keyboard.set(int(qsid), int(value))
        now = time.time()
        if now - scan_at >= 2:
            keyboard.scan()
            scan_at = now
        if card_open and now - summary_at >= 1:
            summary = {k: v for k, v in typing.summary(now).items() if k != "heat"}
            summary_at = now
        typing.save()
        state = {
            "usb": keyboard.raw is not None,
            "denied": keyboard.denied,
            "metrics": bool(keyboard.events),
            **keyboard.layer(),
            "settings": keyboard.settings,
            "typing": summary,
        }
        if state != shown:
            print(json.dumps(state), flush=True)
            shown = state


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit())
    CACHE.mkdir(parents=True, exist_ok=True)
    typing = Metrics(CACHE / "metrics.json")
    try:
        run(Keyboard(), typing)
    finally:
        typing.save(every=0)
