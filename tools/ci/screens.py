# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Run inside an isolated Xvfb screen, at least 1280x800, without a window manager."""
import ctypes
import re
import json
import os
import socket
import subprocess
import tempfile
import time
import tomllib
from contextlib import contextmanager
from pathlib import Path

import jsonschema
from PIL import ImageColor, ImageGrab


@contextmanager
def process(env, *args):
    child = subprocess.Popen(args, env=env)
    try:
        yield child
    finally:
        child.terminate()
        child.wait(timeout=5)


def until(procs, check):
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        for proc in procs:
            if proc.poll() is not None:
                raise RuntimeError(f"{proc.args} exited with {proc.returncode}")
        result = check()
        if result:
            return result
        time.sleep(0.1)
    raise TimeoutError(check.__name__)


class VirtualInput:
    """Supply focus normally provided by a window manager on the private Xvfb screen."""

    def __init__(self):
        self.x = ctypes.CDLL("libX11.so.6")
        self.test = ctypes.CDLL("libXtst.so.6")
        self.x.XOpenDisplay.restype = ctypes.c_void_p
        self.display = ctypes.c_void_p(self.x.XOpenDisplay(None))
        assert self.display
        tree = subprocess.check_output(["xwininfo", "-root", "-tree"], text=True)
        match = re.search(r'(0x[0-9a-f]+) "ro.bin".*1280x800', tree)
        assert match, tree
        self.x.XSetInputFocus(self.display, ctypes.c_ulong(int(match[1], 16)), 1, 0)
        self.x.XSync(self.display, 0)

    def click(self, x, y):
        self.test.XTestFakeMotionEvent(self.display, -1, x, y, 0)
        for down in (1, 0):
            self.test.XTestFakeButtonEvent(self.display, 1, down, 0)
        self.x.XFlush(self.display)

    def key(self, symbol):
        code = self.x.XKeysymToKeycode(self.display, symbol)
        for down in (1, 0):
            self.test.XTestFakeKeyEvent(self.display, code, down, 0)
        self.x.XFlush(self.display)


def screenshot(name, theme, runtime):
    env = dict(os.environ, LIBGL_ALWAYS_SOFTWARE="1", GDK_BACKEND="wayland",
               XDG_RUNTIME_DIR=runtime, GTK_A11Y="none", GSK_RENDERER="cairo",
               ROBIN_MODE="dark", ROBIN_EDITIONS=str(Path("editions").resolve()))
    env.pop("WAYLAND_DISPLAY", None)
    destination = Path("target/screens")
    destination.mkdir(parents=True, exist_ok=True)
    surface = ImageColor.getrgb(theme["dark"]["surface"])
    accent = ImageColor.getrgb(theme["dark"]["accent"])
    row = {"min": 20, "win": 775, "gin": 38}[name]

    def panel_ready():
        image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).crop((0, 0, 1280, 800))
        band = image.crop((0, row, 1280, row+1))
        if list(band.getdata()).count(accent) < 10:
            return None
        if (image.getpixel((640, row)) == surface) != (name != "gin"):
            return None
        if name != "gin" or list(band.getdata())[980:].count(surface) > 40:
            return image
        return None

    with process(env, "target/debug/robin-comp", "--backend", "winit") as comp:
        until([comp], lambda: Path(runtime, "robin-comp.sock").is_socket())
        env["WAYLAND_DISPLAY"] = "wayland-1"
        with process(env, "target/debug/robin-panel", name) as panel:
            first = until([comp, panel], panel_ready)
            first.save(destination / f"{name}.png")
            with socket.socket(socket.AF_UNIX) as control:
                control.settimeout(3)
                control.connect(str(Path(runtime, "robin-comp.sock")))
                control.sendall(b'{"command":"get-theme"}\n')
                effects = json.load(control.makefile())["effects"]
                assert effects.pop("squircle") == (theme["shape"] == "squircle")
                assert effects == {k: theme[k] for k in ("radius","shadow","blur_radius","blur_passes")}

            def launcher_ready():
                image = panel_ready()
                if not image:
                    return None
                area = image.crop((0, 100, 1280, 730))
                counts = dict((pixel, n) for n, pixel in area.getcolors(100000))
                if counts.get(surface, 0) > 70000 and counts.get((255, 255, 255), 0) < 3000:
                    return image
                return None

            controls = VirtualInput()
            band = first.crop((0, row, 1280, row+1))
            start = list(band.getdata()).index(accent)
            controls.click(start + 16, row)
            until([comp, panel], launcher_ready).save(destination / f"{name}-search.png")
            controls.key(0xff1b)
            until([comp, panel], lambda: not launcher_ready() and panel_ready())
            until([comp, panel], lambda: str(panel.pid) not in subprocess.check_output(["ps", "-eo", "ppid="], text=True).split())
            controls.key(0xffeb)  # Super_L
            until([comp, panel], launcher_ready)
            controls.key(0xff1b)
            until([comp, panel], lambda: not launcher_ready() and panel_ready())
            controls.x.XCloseDisplay(controls.display)
    print(f"ro.{name} layout, effects and launcher OK")


if __name__ == "__main__":
    schema = json.loads(Path("editions/theme.schema.json").read_text())
    for edition in ("min", "win", "gin"):
        tokens = tomllib.loads(Path("editions", edition, "theme.toml").read_text())
        jsonschema.validate(tokens, schema)
        with tempfile.TemporaryDirectory() as directory:
            screenshot(edition, tokens, directory)
