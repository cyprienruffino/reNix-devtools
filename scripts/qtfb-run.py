"""Runs a native AppLoad app (one that draws in AppLoad's framebuffer, qtfb)
on a PC, without a display.

  qtfb-run [--screenshot FILE.png] [--] APP [ARG...]

Stands in for AppLoad: gives the app a framebuffer of the size and format it
asks for, and prints each area it refreshes and each refresh-mode change, as
rm-qtfb-trace does on the tablet (qtfb-summary adds them up). Ends with the
app. Commands, one per line on the standard input, play the user:

  touch X Y            a tap with a finger
  pen X Y              a tap with the pen
  drag X1 Y1 X2 Y2     a line with the pen
  key KEY              a key of AppLoad's on-screen keyboard: a character,
                       enter, backspace, escape, tab, left, right, up, down,
                       or a Qt key's number
  type GAP TEXT        each character of TEXT, GAP seconds apart
  rotate 0|90|180|270  turns the screen, clockwise
  wait SECONDS         before the next command
  mark TEXT            prints TEXT among the refreshes
  screenshot FILE.png  saves what the screen shows
  quit                 stops the app

Coordinates are the framebuffer's pixels. Linux only.
"""
import argparse
import collections
import datetime
import mmap
import os
import selectors
import signal
import socket
import struct
import subprocess
import sys
import time
import zlib

SOCKET = "/tmp/qtfb.sock"  # where apps look for AppLoad
KEY = 4242
# AppLoad's formats: width, height, bytes per pixel
FORMATS = {
    0: (1404, 1872, 2),
    1: (1620, 2160, 3), 2: (1620, 2160, 4), 3: (1620, 2160, 2),
    4: (954, 1696, 3), 5: (954, 1696, 4), 6: (954, 1696, 2),
}
MODES = {0: "ufast", 1: "fast", 2: "animate", 3: "content", 4: "UI"}
# AppLoad's rotations, by the screen's
ROTATIONS = {"0": 0, "90": 2, "180": 3, "270": 1}
KEYS = {
    "escape": 0x01000000, "tab": 0x01000001, "backspace": 0x01000003,
    "enter": 0x01000004, "left": 0x01000012, "up": 0x01000013,
    "right": 0x01000014, "down": 0x01000015, "space": 0x20,
}
TOUCH, PEN, VIRTUAL_KEY = 0x10, 0x20, 0x40  # presses; +1 releases, +2 moves


def say(text):
    print(f"{datetime.datetime.now():%H:%M:%S.%f} {text}", flush=True)


def complain(text):
    print(f"qtfb-run: {text}", file=sys.stderr, flush=True)


class Framebuffer:
    def __init__(self, kind, width=None, height=None):
        w, h, self.depth = FORMATS[kind]
        self.width, self.height = width or w, height or h
        self.size = self.width * self.height * self.depth
        self.path = f"/dev/shm/qtfb_{KEY}"
        fd = os.open(self.path, os.O_RDWR | os.O_CREAT | os.O_TRUNC, 0o600)
        os.ftruncate(fd, self.size)
        self.pixels = mmap.mmap(fd, self.size)
        os.close(fd)
        self.pixels[:] = b"\xff" * self.size

    def save(self, path):
        data = self.pixels[:]
        rgb = bytearray(self.width * self.height * 3)
        if self.depth == 2:  # RGB565, its high bits repeated in the low ones
            low, high = data[0::2], data[1::2]
            rgb[0::3] = high.translate(bytes(b & 0xF8 | b >> 5 for b in range(256)))
            rgb[2::3] = low.translate(bytes((b & 31) << 3 | (b & 31) >> 2 for b in range(256)))
            top = high.translate(bytes((b & 7) << 5 | (b & 7) >> 1 for b in range(256)))
            bottom = low.translate(bytes(b >> 3 & 0x1C for b in range(256)))
            both = int.from_bytes(top, "little") | int.from_bytes(bottom, "little")
            rgb[1::3] = both.to_bytes(len(top), "little")
        else:
            for c in range(3):
                rgb[c::3] = data[c::self.depth]
        row = self.width * 3
        lines = b"".join(b"\0" + rgb[i:i + row] for i in range(0, len(rgb), row))

        def chunk(name, body):
            return struct.pack(">I", len(body)) + name + body + struct.pack(">I", zlib.crc32(name + body))

        with open(path, "wb") as f:
            f.write(b"\x89PNG\r\n\x1a\n")
            f.write(chunk(b"IHDR", struct.pack(">2I5B", self.width, self.height, 8, 2, 0, 0, 0)))
            f.write(chunk(b"IDAT", zlib.compress(lines, 1)) + chunk(b"IEND", b""))
        say(f"saved {path}")


class Runner:
    def __init__(self, app):
        self.app = app
        self.fb = None
        self.clients = []
        self.todo = collections.deque()  # (seconds to wait first, action)
        self.due = None  # when the first of them is

    # To the app

    def send(self, message):
        for client in list(self.clients):
            try:
                client.send(message)
            except OSError:
                pass  # gone: its end is read next

    def input(self, kind, device, x, y, d=0):
        self.send(struct.pack("<B7x5i4x", 4, kind, device, x, y, d))

    # Commands

    def later(self, action, delay=0.0):
        if not self.todo:
            self.due = time.monotonic() + delay
        self.todo.append((delay, action))

    def press_key(self, key):
        self.later(lambda: self.input(VIRTUAL_KEY, 0, key, 0))
        self.later(lambda: self.input(VIRTUAL_KEY + 1, 0, key, 0))

    def command(self, line):
        name, _, rest = line.strip().partition(" ")
        if not name or name.startswith("#"):
            return
        args = rest.split()
        if name == "touch":
            x, y = map(int, args)
            self.later(lambda: self.input(TOUCH, 1, x, y))
            self.later(lambda: self.input(TOUCH + 1, 1, x, y), 0.05)
        elif name == "pen":
            x, y = map(int, args)
            self.later(lambda: self.input(PEN, 0, x, y, 2000))
            self.later(lambda: self.input(PEN + 1, 0, x, y), 0.05)
        elif name == "drag":
            x1, y1, x2, y2 = map(int, args)
            self.later(lambda: self.input(PEN, 0, x1, y1, 2000))
            for i in range(1, 11):
                x, y = x1 + (x2 - x1) * i // 10, y1 + (y2 - y1) * i // 10
                self.later(lambda x=x, y=y: self.input(PEN + 2, 0, x, y, 2000), 0.03)
            self.later(lambda: self.input(PEN + 1, 0, x2, y2))
        elif name == "key":
            (key,) = args
            if key.lower() in KEYS:
                self.press_key(KEYS[key.lower()])
            elif len(key) == 1:
                self.press_key(ord(key.upper()))  # as Qt's
            else:
                self.press_key(int(key, 0))
        elif name == "type":
            gap, _, text = rest.partition(" ")
            gap = float(gap)
            for c in text:
                self.press_key(ord(c.upper()))
                self.later(lambda: None, gap)
        elif name == "rotate":
            rotation = ROTATIONS[args[0]]
            self.later(lambda: self.send(struct.pack("<B7xii16x", 7, 0, rotation)))
        elif name == "wait":
            self.later(lambda: None, float(args[0]))
        elif name == "mark":
            self.later(lambda: say(f"mark {rest}"))
        elif name == "screenshot":
            self.later(lambda: self.screenshot(rest))
        elif name == "quit":
            self.later(self.app.terminate)
        else:
            raise ValueError

    def screenshot(self, path):
        if self.fb:
            self.fb.save(path)
        else:
            complain("no screenshot: the app has drawn nothing yet")

    def run_due(self):
        while self.todo and time.monotonic() >= self.due:
            self.todo.popleft()[1]()
            if self.todo:
                self.due = time.monotonic() + self.todo[0][0]

    # From the app

    def message(self, client, data):
        kind = data[0]
        if kind in (0, 2):  # its framebuffer, asked for
            if not self.fb:
                size = struct.unpack_from("<2H", data, 10) if kind == 2 else ()
                if data[8] not in FORMATS:
                    complain(f"unknown framebuffer format {data[8]}")
                    self.app.terminate()
                    return
                self.fb = Framebuffer(data[8], *size)
                say(f"framebuffer {self.fb.width}x{self.fb.height}, format {data[8]}")
            client.send(struct.pack("<B7xi4xQ8x", 0, KEY, self.fb.size))
            client.send(struct.pack("<B7xii16x", 8, 0, 0))  # rotation 0
        elif kind == 1 and self.fb:
            what, x, y, w, h = struct.unpack_from("<5i", data, 4)
            if what == 0:  # everything: the rest isn't set
                x, y, w, h = 0, 0, self.fb.width, self.fb.height
            share = 100 * w * h / (self.fb.width * self.fb.height)
            say(f"update {'partial' if what == 1 else 'all'} {x},{y} {w}x{h} ({share:.0f}%)")
        elif kind == 5:
            mode = struct.unpack_from("<i", data, 4)[0]
            say(f"refresh mode {MODES.get(mode, mode)}")
        elif kind == 6:
            say("full refresh requested")


def main():
    parser = argparse.ArgumentParser(prog="qtfb-run", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter, usage=argparse.SUPPRESS)
    parser.add_argument("--screenshot", metavar="FILE.png", help="saves what the screen shows when the app ends")
    parser.add_argument("app", metavar="APP")
    parser.add_argument("args", metavar="ARG", nargs=argparse.REMAINDER)
    options = parser.parse_args()
    if not sys.platform.startswith("linux"):
        sys.exit("qtfb-run: only works on Linux (AppLoad's sockets don't exist elsewhere)")

    if os.path.exists(SOCKET):
        probe = socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET)
        try:
            probe.connect(SOCKET)
            sys.exit(f"qtfb-run: {SOCKET} is in use: AppLoad, or another qtfb-run, is running")
        except ConnectionRefusedError:
            os.unlink(SOCKET)  # left by one that was killed
        finally:
            probe.close()
    server = socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    server.bind(SOCKET)
    server.listen(4)

    env = dict(os.environ, QTFB_KEY=str(KEY))
    for name in ("DISPLAY", "WAYLAND_DISPLAY"):  # it draws here, not there
        env.pop(name, None)
    runner = None
    try:
        # Its output goes with the errors, apart from the refreshes
        app = subprocess.Popen([options.app, *options.args], env=env, stdin=subprocess.DEVNULL, stdout=sys.stderr)
        runner = Runner(app)
        signal.signal(signal.SIGTERM, lambda *_: app.terminate())
        signal.signal(signal.SIGINT, lambda *_: app.terminate())
        selector = selectors.DefaultSelector()
        selector.register(server, selectors.EVENT_READ)
        typed = b""
        try:
            selector.register(0, selectors.EVENT_READ)
        except (PermissionError, ValueError, OSError):  # a file, or closed
            try:
                typed = os.read(0, 1 << 20) + b"\n"
            except OSError:
                pass
        while app.poll() is None:
            *lines, typed = typed.split(b"\n")
            for line in lines:
                try:
                    runner.command(line.decode())
                except (ValueError, KeyError, IndexError):
                    complain(f"not a command: {line.decode(errors='replace')}")
            runner.run_due()
            wait = min(0.2, max(0, runner.due - time.monotonic())) if runner.todo else 0.2
            for key, _ in selector.select(wait):
                if key.fileobj is server:
                    client, _ = server.accept()
                    runner.clients.append(client)
                    selector.register(client, selectors.EVENT_READ)
                elif key.fileobj == 0:
                    data = os.read(0, 65536)
                    typed += data
                    if not data:
                        selector.unregister(0)
                        typed += b"\n"
                else:
                    client = key.fileobj
                    try:
                        data = client.recv(64)
                    except OSError:
                        data = b""
                    if data:
                        runner.message(client, data)
                    else:
                        selector.unregister(client)
                        runner.clients.remove(client)
                        client.close()
        say(f"the app ended ({app.returncode})")
        if options.screenshot:
            runner.screenshot(options.screenshot)
        return 0 if app.returncode in (0, -signal.SIGTERM) else 1
    except FileNotFoundError:
        sys.exit(f"qtfb-run: no such app: {options.app}")
    finally:
        os.unlink(SOCKET)
        if runner and runner.fb:
            os.unlink(runner.fb.path)


sys.exit(main())
