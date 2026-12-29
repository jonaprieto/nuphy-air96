import importlib.util
import os
import socket
import struct
import sys
import tempfile
import threading
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("nuphy", Path(__file__).parent / "jonaprieto.nuphy/nuphy.py")
nuphy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nuphy)


class Firmware:
    """Answers raw HID requests like the keyboard does."""

    def __init__(self):
        self.host, self.board = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
        self.settings = {7: 250, 22: 1, 26: 1, 27: 150}
        self.layers, self.default = 0, 1
        threading.Thread(target=self.serve, daemon=True).start()

    def serve(self):
        while message := self.board.recv(33):
            assert len(message) == 33 and message[0] == 0
            body = message[1:]
            if body[0] == nuphy.WATCH_CMD:
                reply = struct.pack("<BBII", body[0], 1, self.layers, self.default)
            else:
                qsid = struct.unpack_from("<H", body, 2)[0]
                layout = nuphy.SETTINGS[qsid]
                if body[1] == nuphy.SETTING_SET:
                    self.settings[qsid] = struct.unpack_from(layout, body, 4)[0]
                reply = b"\0" + struct.pack(layout, self.settings[qsid])
            self.board.send(reply.ljust(32, b"\0"))


class NuphyTest(unittest.TestCase):
    def setUp(self):
        self.firmware = Firmware()
        self.keyboard = nuphy.Keyboard()
        self.keyboard.raw = os.dup(self.firmware.host.fileno())

    def test_layer(self):
        for layers, default, expected in [
            (0, 1, (0, False)),
            (0, 1 << 2, (2, False)),
            (1 << 5, 1, (5, False)),
            (1 << 6 | 1 << 7, 1, (7, True)),
        ]:
            self.firmware.layers, self.firmware.default = layers, default
            state = self.keyboard.layer()
            self.assertEqual((state["layer"], state["latex"]), expected)

    def test_settings_round_trip(self):
        self.keyboard.set(7, 300)
        self.keyboard.set(26, 0)
        self.assertEqual(self.keyboard.settings, {7: 300, 22: 1, 26: 0, 27: 150})

    def test_typing_counts_keys_not_repeats(self):
        typing = nuphy.Metrics(Path(tempfile.mkdtemp()) / "metrics.json")
        read, write = os.pipe()
        self.keyboard.events[read] = "/dev/input/test"
        a, backspace = 30, 14
        for code, value in [(a, 1), (a, 2), (a, 0), (a, 1), (a, 0), (backspace, 1), (backspace, 0)]:
            os.write(write, nuphy.INPUT_EVENT.pack(0, 0, nuphy.EV_KEY, code, value))
        self.keyboard.feed(read, typing)
        self.assertEqual(typing.summary()["today_chars"], 2)
        self.assertEqual(typing.summary()["heat"][0x04], [2, 1])


if __name__ == "__main__":
    unittest.main()
