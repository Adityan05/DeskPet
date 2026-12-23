#!/usr/bin/env python3
"""Windows desktop pets. See PETS.md for controls, sources and limitations.

The Linux version (../cat.py) uses GTK, which is awkward to install on Windows, so this is
a separate port. It shares the sprite images in ../sprites and behaves the same way.

Left-click: pet   ·   Drag: pick up and drop   ·   Double-click: follow the mouse
Right-click: menu (pet + ability, fly for Charizard, sound, mood, feed, nap, sit, size,
             climb on windows, hide, start at login, quit)
Tray icon: show / hide the pet, feed it, quit (needs pystray)

    python desktop_cat.py              run the pet (Squirtle by default)
    python desktop_cat.py --install    Start Menu shortcut + start at login, then run it
    python desktop_cat.py --uninstall  remove both (settings are kept)
"""
import ctypes
import json
import math
import os
import queue
import random
import signal
import subprocess
import sys
import threading
import time
import tkinter as tk

try:
    from PIL import Image, ImageOps, ImageTk
except ImportError:
    sys.exit("Desktop Cat needs Pillow. Install it with:  python -m pip install pillow")
try:
    import pystray          # tray icon; optional
except Exception:           # ImportError, or no tray backend on this system
    pystray = None

import pet_art

IS_WINDOWS = sys.platform == "win32"

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.abspath(__file__)
SPRITES = os.path.join(os.path.dirname(HERE), "sprites")   # shared with the Linux version
ICON_FILE = os.path.join(HERE, "cat.ico")
CONFIG_DIR = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "desktop-cat")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_NAME = "DesktopCat"
START_MENU_LINK = os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows",
                               "Start Menu", "Programs", "Desktop Cat.lnk")

TICK_MS = 33              # ~30 updates a second
SCALES = (1, 1.5, 2, 3)   # size menu choices
BASE_W, BASE_H = 96, 100  # original cat's canvas; pets use pet_art.CANVAS instead
WALK_SPEED = 1.3          # logical px per tick (~40 px/s at 1x)
FOLLOW_SPEED = 2.2
GRAVITY = 1.2
NOTICE_RADIUS = 160       # px: how close the mouse must be for the cat to notice it
NOTICE_COOLDOWN = 25.0    # s between "oh, a cursor!" moments
WINDOW_POLL_TICKS = 2     # look at the open windows every this many ticks

# Attention. Ignored time only counts while you're at the computer (mouse moved recently).
# Mood: 0 happy -> 1 annoyed (angry stares) -> 2 angry (+ eats your "application")
#       -> 3 furious (+ scratches your screen). Petting, feeding, picking up or playing resets it.
if os.environ.get("DESKTOP_CAT_IMPATIENT"):   # quick demo: moods change within a minute
    MOOD_AFTER = (20, 40, 60)                  # seconds ignored before mood 1, 2, 3
    DEMAND_EVERY = (6, 10)                     # seconds between tantrums
else:
    MOOD_AFTER = (5 * 60, 10 * 60, 15 * 60)
    DEMAND_EVERY = (40, 80)
AWAY_AFTER = 180          # s without mouse movement = you're away, so the cat stops counting
SCRATCH_LIFE = 25.0       # s scratch marks stay on screen
MOODS = ["😺 Happy", "😾 Annoyed", "😠 Angry", "🙀 Furious"]

# Windows draws every pixel of this colour as "not there" (and clicks pass through it).
# Sprites have soft edges, so a pixel counts as part of the cat once it's at least half opaque.
KEY = "#ff00ff"
ALPHA_CUT = 128

# state -> frame names, frame duration (ms)
# Frames whose art faces right get mirrored when the cat faces left.
ANIMS = {
    "walk":   (["walk_0", "walk_1", "walk_2", "walk_3"], 140),
    "sit":    (["sit"], 1000),
    "flick":  (["front", "tail_flick", "front", "tail_flick", "front"], 260),
    "groom":  (["lick_0", "lick_1", "lick_0", "lick_1", "wipe", "wipe"], 260),
    "nap":    (["loaf"], 1000),
    "stare":  (["stare", "stare", "stare", "stare", "blink", "stare"], 600),
    "blink":  (["blink"], 1000),
    "back":   (["back"], 1000),
    "held":   (["stare"], 1000),
    "fall":   (["stare"], 1000),
    "eat":    (["eat_0", "eat_1", "eat_0", "eat_1", "eat_2"], 230),
    "chew":   (["chew_0", "chew_1", "chew_0", "chew_1", "chew_2"], 230),
    "angry":  (["front"], 1000),
    "scratch": (["back"], 225),
    "sulk":   (["back"], 1000),
}
# states a tantrum won't interrupt
BUSY = {"special", "fly", "held", "fall", "eat", "chew", "angry", "scratch", "sulk", "blink", "nap"}

HEART = [".##.##.", "#######", "#######", ".#####.", "..###..", "...#..."]
ZED = ["####", "...#", "..#.", ".#..", "####"]
ANGER = [".##.##.", "##...##", "#.....#", ".......", "#.....#", "##...##", ".##.##."]

OUTLINE = "#211a1a"
HEART_COLOUR = "#ed7385"
ZED_COLOUR = "#f5f0e6"
ANGER_COLOUR = "#db292e"
SCRATCH_DARK = "#1f1a1a"
SCRATCH_LIGHT = "#f7f5ed"


# ---------- Windows helpers (all no-ops elsewhere, so the logic can be tried on any OS) ----------

if IS_WINDOWS:
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    class MONITORINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                    ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]

    user32.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
    user32.MonitorFromPoint.restype = wintypes.HMONITOR
    user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(MONITORINFO)]
    user32.GetMonitorInfoW.restype = wintypes.BOOL
    user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
    user32.GetAncestor.restype = wintypes.HWND
    user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetWindowLongW.restype = ctypes.c_long
    user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
    user32.SetWindowLongW.restype = ctypes.c_long
    kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    kernel32.CreateMutexW.restype = wintypes.HANDLE

    dwmapi = ctypes.WinDLL("dwmapi")
    WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]
    for _name in ("IsWindowVisible", "IsIconic", "IsZoomed", "GetWindowTextLengthW"):
        getattr(user32, _name).argtypes = [wintypes.HWND]
    user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    dwmapi.DwmGetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p,
                                             wintypes.DWORD]
    dwmapi.DwmGetWindowAttribute.restype = ctypes.c_long

GWL_EXSTYLE = -20
WS_EX_TRANSPARENT = 0x00000020   # clicks go through the whole window
WS_EX_TOOLWINDOW = 0x00000080    # not in Alt+Tab
WS_EX_LAYERED = 0x00080000


def make_dpi_aware():
    """Use real screen pixels, so the pixel art stays sharp on high-DPI screens."""
    if not IS_WINDOWS:
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)   # per-monitor (Windows 8.1+)
    except (AttributeError, OSError):
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except (AttributeError, OSError):
            pass


def system_scale():
    """A sensible first-run size: 2x on a 200% display, and so on."""
    if not IS_WINDOWS:
        return 1
    try:
        dpi = ctypes.windll.user32.GetDpiForSystem()
    except (AttributeError, OSError):
        return 1
    return max(1, min(3, round(dpi / 96)))


def add_ex_style(widget, flags):
    if not IS_WINDOWS:
        return
    widget.update_idletasks()
    hwnd = user32.GetAncestor(widget.winfo_id(), 2) or widget.winfo_id()   # GA_ROOT
    style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | flags)


class Area:
    def __init__(self, x, y, width, height):
        self.x, self.y, self.width, self.height = x, y, width, height


def workarea_at(root, x, y):
    """The usable part (without the taskbar) of the monitor nearest to (x, y)."""
    if IS_WINDOWS:
        hmon = user32.MonitorFromPoint(wintypes.POINT(int(x), int(y)), 2)  # DEFAULTTONEAREST
        info = MONITORINFO()
        info.cbSize = ctypes.sizeof(MONITORINFO)
        if hmon and user32.GetMonitorInfoW(hmon, ctypes.byref(info)):
            r = info.rcWork
            return Area(r.left, r.top, r.right - r.left, r.bottom - r.top)
    return Area(0, 0, root.winfo_screenwidth(), root.winfo_screenheight())


SKIP_CLASSES = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"}


def open_windows():
    """Open app windows, topmost first: (hwnd, x, y, width, height) of their visible part."""
    if not IS_WINDOWS:
        return []
    me = os.getpid()
    out = []

    def visit(hwnd, _):
        try:
            if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd) or user32.IsZoomed(hwnd):
                return True
            if user32.GetWindowLongW(hwnd, GWL_EXSTYLE) & WS_EX_TOOLWINDOW:
                return True
            if not user32.GetWindowTextLengthW(hwnd):
                return True
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value == me:
                return True
            cloaked = ctypes.c_int(0)      # hidden Store apps and windows on other desktops
            if dwmapi.DwmGetWindowAttribute(hwnd, 14, ctypes.byref(cloaked), 4) == 0 and cloaked.value:
                return True
            name = ctypes.create_unicode_buffer(64)
            user32.GetClassNameW(hwnd, name, 64)
            if name.value in SKIP_CLASSES:
                return True
            r = wintypes.RECT()            # the visible frame, without the invisible resize border
            if dwmapi.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(r), ctypes.sizeof(r)) != 0:
                user32.GetWindowRect(hwnd, ctypes.byref(r))
            if r.right - r.left >= 50 and r.bottom - r.top >= 50:
                out.append((hwnd, r.left, r.top, r.right - r.left, r.bottom - r.top))
        except OSError:
            pass
        return True

    user32.EnumWindows(WNDENUMPROC(visit), 0)
    return out


def single_instance():
    """Return a handle to keep, or None if another cat is already running."""
    if not IS_WINDOWS:
        return True
    handle = kernel32.CreateMutexW(None, False, "Local\\DesktopCatMutex")
    if ctypes.get_last_error() == 183:   # ERROR_ALREADY_EXISTS
        return None
    return handle


def pythonw():
    """pythonw.exe runs the cat without a console window."""
    exe = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    return exe if os.path.exists(exe) else sys.executable


def autostart_enabled():
    if not IS_WINDOWS:
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.QueryValueEx(key, RUN_NAME)
        return True
    except OSError:
        return False


def set_autostart(on):
    if not IS_WINDOWS:
        return
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        if on:
            winreg.SetValueEx(key, RUN_NAME, 0, winreg.REG_SZ, '"%s" "%s"' % (pythonw(), SCRIPT))
        else:
            try:
                winreg.DeleteValue(key, RUN_NAME)
            except OSError:
                pass


def load_config():
    try:
        with open(CONFIG_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_config(cfg):
    os.makedirs(CONFIG_DIR, exist_ok=True)
    tmp = CONFIG_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f)
    os.replace(tmp, CONFIG_FILE)


# ---------- sprites ----------

class Frame:
    """One sprite, pre-scaled (nearest neighbour) for one size and facing."""

    def __init__(self, src, scale, mirror):
        img = src.resize((round(src.width * scale), round(src.height * scale)), Image.NEAREST)
        if mirror:
            img = ImageOps.mirror(img)
        mask = img.getchannel("A").point(lambda a: 255 if a >= ALPHA_CUT else 0)
        img.putalpha(mask)      # fully on or fully off: the key colour does the rest
        self.w, self.h = img.size
        box = mask.getbbox()
        self.bbox = box if box else (0, 0, self.w, self.h)
        self.bottom = self.bbox[3]
        self.photo = ImageTk.PhotoImage(img)


def overlay_window(win):
    """Common setup: borderless, see-through, always on top, not in the taskbar."""
    win.overrideredirect(True)
    win.attributes("-topmost", True)
    win.configure(bg=KEY)
    if IS_WINDOWS:
        win.attributes("-transparentcolor", KEY)


def draw_pixels(canvas, cells, x, y, px, colour, tag):
    for i, j in cells:
        canvas.create_rectangle(x + i * px, y + j * px, x + (i + 1) * px, y + (j + 1) * px,
                                fill=colour, outline="", width=0, tags=tag)


def draw_sprite(canvas, pattern, x, y, px, colour, tag="fx"):
    """Draw a tiny bitmap with a dark 1-pixel outline so it reads on any wallpaper."""
    cells = [(i, j) for j, row in enumerate(pattern) for i, c in enumerate(row) if c == "#"]
    for i, j in cells:
        canvas.create_rectangle(x + (i - 1) * px, y + (j - 1) * px, x + (i + 2) * px,
                                y + (j + 2) * px, fill=OUTLINE, outline="", width=0, tags=tag)
    draw_pixels(canvas, cells, x, y, px, colour, tag)


def tray_image(player):
    """A square copy of the face-on sprite for the tray."""
    img = player.icon() if player else Image.open(os.path.join(SPRITES, "front.png")).convert("RGBA")
    side = max(img.size)
    square = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    square.paste(img, ((side - img.width) // 2, (side - img.height) // 2))
    return square.resize((64, 64), Image.NEAREST)


class Tray:
    """Tray icon: hide or show the cat, feed it, quit. pystray runs it in its own thread,
    so clicks are queued here and handled by the cat's own loop (Tk isn't thread-safe)."""

    def __init__(self, cat):
        self.cat = cat
        self.todo = queue.SimpleQueue()
        self.icon = None
        if pystray is None:
            return
        say = lambda what: (lambda: self.todo.put(what))   # noqa: E731
        menu = pystray.Menu(
            pystray.MenuItem(lambda _item: "Show the cat" if cat.hidden else "Hide the cat",
                             say("toggle"), default=True),     # default = left-click
            pystray.MenuItem("Feed", say("feed")),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quit", say("quit")))
        try:
            self.icon = pystray.Icon("desktop-cat", tray_image(cat.player), cat.pet_label(), menu)
            threading.Thread(target=self.icon.run, daemon=True).start()
        except Exception as e:      # no tray on this system: carry on without one
            print("Desktop Cat: no tray icon:", e, file=sys.stderr)
            self.icon = None

    @property
    def available(self):
        return self.icon is not None

    def poll(self):
        while True:
            try:
                what = self.todo.get_nowait()
            except queue.Empty:
                return
            if what == "toggle":
                self.cat.set_hidden(not self.cat.hidden)
            elif what == "feed":
                self.cat.set_hidden(False)
                self.cat.feed()
            elif what == "quit":
                self.cat.quit()
                return

    def change_pet(self):
        if self.icon is not None:
            try:
                self.icon.icon = tray_image(self.cat.player)
                self.icon.title = self.cat.pet_label()
            except Exception:
                pass

    def update(self):
        if self.icon is not None:
            try:
                self.icon.update_menu()
            except Exception:
                pass

    def stop(self):
        if self.icon is not None:
            try:
                self.icon.stop()
            except Exception:
                pass


class ScratchLayer:
    """Claw marks "on your screen": a see-through window clicks pass straight through."""

    def __init__(self, root):
        self.win = tk.Toplevel(root)
        self.win.title("Desktop Cat scratches")
        overlay_window(self.win)
        self.canvas = tk.Canvas(self.win, bg=KEY, highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True)
        self.win.withdraw()
        self.visible = False
        self.marks = []    # [x0, y0, x1, y1, born]
        self.scale = 1
        self.dirty = False

    def start(self, x, y, scale):
        """Begin a scratching session with the window's top-left at (x, y)."""
        self.scale = scale
        self.marks = []
        w, h = 150 * scale, 120 * scale
        self.win.geometry("%dx%d+%d+%d" % (w, h, int(x), int(y)))
        self.swipe(time.monotonic())   # first swipe straight away

    def swipe(self, now):
        if not self.visible:
            self.visible = True
            self.win.attributes("-alpha", 1.0)
            self.win.deiconify()
            self.win.attributes("-topmost", True)
            add_ex_style(self.win, WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW)
        s = self.scale
        cx = random.uniform(15, 110) * s
        top = random.uniform(5, 40) * s
        length = random.uniform(45, 70) * s
        drift = random.uniform(-14, 14) * s
        for i in range(3):
            x0 = cx + i * 7 * s
            self.marks.append([x0, top + abs(i - 1) * 4 * s, x0 + drift, top + length, now])

    def tick(self, now):
        if not self.visible:
            return
        # Windows can only fade a whole window, so all the marks fade out together,
        # SCRATCH_LIFE seconds after the last swipe.
        last = max((m[4] for m in self.marks), default=0)
        left = SCRATCH_LIFE - (now - last)
        if left <= 0:
            self.marks = []
            self.visible = False
            self.win.withdraw()
            return
        if left < 4.0:
            self.win.attributes("-alpha", max(0.05, left / 4.0))
        if any(now - m[4] < 0.2 for m in self.marks) or self.dirty:   # a claw still dragging
            self.dirty = any(now - m[4] < 0.2 for m in self.marks)
            self.draw(now)

    def draw(self, now):
        c = self.canvas
        c.delete("all")
        s = self.scale
        px = 2 * s
        for x0, y0, x1, y1, born in self.marks:
            grow = min(1.0, (now - born) / 0.15)     # the claw drags down quickly
            steps = max(1, int(2 * math.hypot(x1 - x0, y1 - y0) / px * grow))
            cells = [(x0 + (x1 - x0) * k / steps * grow, y0 + (y1 - y0) * k / steps * grow)
                     for k in range(steps + 1)]
            cells = {(int(x // px) * px, int(y // px) * px) for x, y in cells}
            for x, y in cells:
                c.create_rectangle(x - s, y - s, x + px + s, y + px + s,
                                   fill=SCRATCH_DARK, outline="", width=0)
            for x, y in cells:
                c.create_rectangle(x, y, x + px, y + px, fill=SCRATCH_LIGHT, outline="", width=0)


class Cat:
    def __init__(self, root):
        self.root = root
        self.cfg = load_config()
        if not isinstance(self.cfg, dict):
            self.cfg = {}
        scale = self.cfg.get("scale")
        self.scale = scale if type(scale) in (int, float) and scale in SCALES else system_scale()
        name = self.cfg.get("pet")
        self.pet_id = name if isinstance(name, str) and name in pet_art.PETS else "squirtle"
        self.sound_on = self.cfg.get("sound") is True
        self.popup = None
        self.move_visible = False
        self.cue_pending = False
        self.next_move = random.uniform(12, 28)
        self.next_flight = random.uniform(16, 36)

        root.title(self.pet_label())
        overlay_window(root)
        if not IS_WINDOWS:
            print("Desktop Cat (Windows version): not on Windows, so the cat sits in a "
                  "pink box. Use ../cat.py on Linux.", file=sys.stderr)
        self.canvas = tk.Canvas(root, bg=KEY, highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True)
        self.sprite_item = self.canvas.create_image(0, 0, anchor="nw")

        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<Double-Button-1>", self.on_double)
        self.canvas.bind("<B1-Motion>", self.on_motion)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.canvas.bind("<ButtonPress-3>", self.show_menu)

        self.sources = {}
        self.frames = {}
        self.load_art()

        # where the cat is: window top-left, in screen pixels
        px, py = self.pointer()
        area = workarea_at(root, px, py)
        saved_x = self.cfg.get("x")
        self.x = float(saved_x if type(saved_x) is int and abs(saved_x) < 1000000
                       else area.x + area.width // 2)
        self.y = float(area.y + area.height - self.win_h)
        area = workarea_at(root, self.x, self.y)       # the monitor the saved spot is on
        self.y = float(area.y + area.height - self.win_h)
        self.x = min(max(self.x, area.x), area.x + area.width - self.win_w)
        self.placed = None
        self.build_frames()

        self.vy = 0.0
        self.facing = 1          # 1 = right, -1 = left
        self.state = None
        self.state_time = 0.0    # seconds left in the current state
        self.anim_i = 0
        self.anim_acc = 0
        self.energy = 1.0        # drops while walking, refills while napping
        self.following = False
        self.follow_left = 0.0
        self.notice_cool = 5.0
        self.particles = []      # hearts and zzz: [kind, x, y, age]
        self.zzz_acc = 0.0
        self.press = None        # (x_root, y_root, offset_x, offset_y) while button 1 is down
        self.dragging = False
        self.clock = 0           # ms since start, drives shakes and blinking marks

        # attention / mood
        self.ignored = 0.0
        self.last_pointer = self.pointer()
        self.last_move = 0.0
        self.next_demand = 0.0
        self.demand = None
        self.demand_walk = 0.0
        self.sulk_pets = 0
        self.scratches = ScratchLayer(root)
        self.swipe_acc = 0

        # climbing on windows
        self.can_climb = IS_WINDOWS
        self.climb = bool(self.cfg.get("climb", True))
        self.windows, self.win_by_id = [], {}
        self.perch = None            # hwnd of the window the cat stands on; None = the taskbar
        self.perch_wx = 0            # that window's x last tick, to ride along when it moves

        self.hidden = False
        self.tray = Tray(self)

        self.place()
        add_ex_style(root, WS_EX_TOOLWINDOW)
        self.set_state("sit", 2.0)
        root.after(TICK_MS, self.tick)
        root.after(30000, self.save_position_loop)
        root.after(10000, self.stay_on_top)

    # ---------- geometry ----------

    @property
    def win_w(self):
        return pet_art.CANVAS.get(self.pet_id, (BASE_W, BASE_H))[0] * self.scale

    @property
    def win_h(self):
        return pet_art.CANVAS.get(self.pet_id, (BASE_W, BASE_H))[1] * self.scale

    def pet_label(self):
        return pet_art.PETS[self.pet_id][0]

    def load_art(self):
        self.sources.clear()
        self.frames.clear()
        if self.pet_id == "cat":
            self.player = None
            for name in os.listdir(SPRITES):
                if name.endswith(".png"):
                    with Image.open(os.path.join(SPRITES, name)) as img:
                        self.sources[name[:-4]] = img.convert("RGBA")
        else:
            self.player = pet_art.Player(self.pet_id, Frame)

    def switch_pet(self, name):
        if name == self.pet_id:
            return
        self.stop_move()
        self.scratches.marks.clear()
        self.scratches.visible = False
        self.scratches.win.withdraw()
        self.scratches.win.attributes("-alpha", 1.0)
        if self.sound_on:
            pet_art.sound(None)
        falling = self.state == "fall"
        self.attention()
        self.following = False
        self.particles.clear()
        cx, bottom = self.x + self.win_w / 2, self.y + self.win_h
        self.pet_id = name
        self.load_art()
        self.build_frames()
        self.x, self.y = cx - self.win_w / 2, bottom - self.win_h
        self.root.title(self.pet_label())
        self.tray.change_pet()
        self.next_move = random.uniform(12, 28)
        self.next_flight = random.uniform(16, 36)
        self.set_state("fall" if falling else "sit", 999 if falling else 2)
        self.cfg["pet"] = name
        self.place()
        self.draw()
        self.save_position()

    def toggle_sound(self):
        self.sound_on = self.sound_var.get()
        self.cfg["sound"] = self.sound_on
        self.cue_pending = False
        pet_art.sound(self.pet_id if self.sound_on else None)
        self.save_position()

    def play_move(self, manual=False):
        if manual:
            self.attention()
            self.following = False
        self.next_move = random.uniform(28, 60)
        if self.player is None:
            self.start_act("scratch")
        else:
            self.demand = None
            self.notice_cool = NOTICE_COOLDOWN
            area = self.workarea()
            mid = self.x + self.win_w / 2
            if mid - area.x < 120*self.scale:
                self.facing = 1
            elif area.x + area.width - mid < 120*self.scale:
                self.facing = -1
            self.set_state("special", pet_art.CAST)
        if self.sound_on:
            if self.player:
                self.cue_pending = True
            else:
                pet_art.sound(self.pet_id)

    def fly(self, manual=True):
        if self.pet_id != "charizard" or self.perch is not None or self.state in ("held", "fall"):
            return
        if manual:
            self.attention()
            self.following = False
        self.next_flight = random.uniform(38, 85)
        self.set_state("fly", pet_art.FLIGHT)

    def auto_moves(self, dt):
        if not self.player:
            return
        self.next_move -= dt
        self.next_flight -= dt
        if self.following or self.demand or self.state in BUSY or self.press:
            return
        if self.pet_id == "charizard" and self.perch is None and self.next_flight <= 0:
            self.fly(manual=False)
        elif self.next_move <= 0:
            self.play_move()

    def stop_move(self):
        self.cue_pending = False
        if self.move_visible:
            self.scratches.canvas.delete("all")
            self.scratches.win.withdraw()
            self.move_visible = False

    def draw_move(self, fr):
        # Reuse the existing small click-through overlay, never the whole screen.
        layer = self.scratches
        s = self.scale
        x, y = self.x + self.win_w/2 - 120*s, self.y + self.win_h - 136*s
        layer.win.geometry("%dx%d+%d+%d" % (240*s, 136*s, int(x), int(y)))
        if not self.move_visible:
            layer.win.attributes("-alpha", 1.0)
            layer.win.deiconify()
            layer.win.attributes("-topmost", True)
            add_ex_style(layer.win, WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW)
            self.move_visible = True
        if self.cue_pending and self.elapsed >= pet_art.CAST * .2:
            self.cue_pending = False
            if self.sound_on:
                pet_art.sound(self.pet_id)
        bx0, by0, bx1, by1 = fr.bbox
        pet_art.draw_move(layer.canvas, self.pet_id, self.elapsed/pet_art.CAST,
                          self.facing, s, (bx1 - bx0)/s, (by1 - by0)/s,
                          ((bx0 + bx1)/2 - fr.w/2)/s)

    def build_frames(self):
        self.frames.clear()
        if self.player:
            self.player.cache.clear()
        self.placed = None

    def cat_frame(self, name, facing):
        key = name, facing
        if key not in self.frames:
            if len(self.frames) >= 14:
                self.frames.pop(next(iter(self.frames)))
            self.frames[key] = Frame(self.sources[name], self.scale, mirror=(facing == -1))
        return self.frames[key]

    def place(self):
        offset = pet_art.lift(self.elapsed)*self.scale if self.state == "fly" else 0
        geo = (self.win_w, self.win_h, int(self.x), int(self.y-offset))
        if geo != self.placed:
            self.placed = geo
            self.root.geometry("%dx%d+%d+%d" % geo)

    def workarea(self):
        return workarea_at(self.root, self.x + self.win_w / 2, self.y + self.win_h / 2)

    def ground_y(self):
        a = self.workarea()
        return a.y + a.height - self.win_h

    def stay_on_top(self):
        """Clicking the taskbar can push the cat behind it; lift it back up now and then."""
        if not self.dragging:
            self.root.attributes("-topmost", True)
        self.root.after(10000, self.stay_on_top)

    # ---------- sprites ----------

    def frame_name(self):
        names, _ = ANIMS[self.state]
        name = names[self.anim_i % len(names)]
        if name == "sit":
            name = "sit_right" if self.facing == 1 else "sit_left"
            return name, 1   # these two have their own art, no mirroring
        if name.startswith("eat_"):   # the eating art has its own left/right versions
            return "eat_%s_%s" % ("r" if self.facing == 1 else "l", name[-1]), 1
        if name in ("front", "tail_flick", "stare", "blink", "back") or name.startswith("chew_"):
            return name, 1
        return name, self.facing

    def current_frame(self):
        if self.player:
            return self.player.frame(self.state, self.facing, self.elapsed, self.scale)
        return self.cat_frame(*self.frame_name())

    def frame_origin(self, fr):
        """Top-left of the sprite inside the window: centred, feet on the bottom edge."""
        return (self.win_w - fr.w) // 2, self.win_h - fr.bottom

    # ---------- behaviour ----------

    def set_state(self, state, duration):
        self.stop_move()
        self.elapsed = 0.0
        self.state = state
        self.state_time = duration
        self.anim_i = 0
        self.anim_acc = 0

    def choose_next(self):
        """Pick what to do next. Tired cats nap more, rested cats roam more."""
        if self.state in ("blink", "eat"):  # just petted or fed: linger and look at you
            if self.state == "eat":
                self.particles.append(["heart", 0, 0, 0.0])
            self.set_state("stare", random.uniform(2.5, 4))
            return
        if self.player and self.state in ("special", "fly"):
            self.set_state("walk", random.uniform(3, 9))
            return
        if not self.player and self.state == "angry" and self.mood() >= 3 and random.random() < 0.6:
            self.start_act("scratch")       # furious: glare, then go for the screen
            return
        e = self.energy
        high = self.perch is not None            # cats love a high spot for a nap
        options = [
            ("walk",  40 * e,           lambda: random.uniform(3, 9)),
            ("sit",   20,               lambda: random.uniform(3, 8)),
            ("flick", 8,                lambda: 1.3),
            ("groom", 14,               lambda: random.uniform(4, 9)),
            ("nap",   (4 + 30 * (1 - e)) * (self.mood() < 2) * (1.8 if high else 1),
                      lambda: random.uniform(25, 70)),          # too cross to sleep
            ("stare", 6,                lambda: random.uniform(3, 6)),
            ("back",  5,                lambda: random.uniform(3, 7)),
        ]
        total = sum(w for _, w, _ in options)
        r = random.uniform(0, total)
        for state, weight, dur in options:
            r -= weight
            if r <= 0:
                break
        if state == "walk" and random.random() < 0.5:
            self.facing = -self.facing
        self.set_state(state, dur())

    # ---------- attention & tantrums ----------

    def mood(self):
        return sum(self.ignored >= t for t in MOOD_AFTER)

    def attention(self):
        """You did something with the cat: all is forgiven."""
        self.ignored = 0.0
        self.next_demand = 0.0
        self.demand = None
        self.sulk_pets = 0

    def track_attention(self, dt):
        p = self.pointer()
        now = self.clock / 1000.0
        if p != self.last_pointer:
            self.last_pointer = p
            self.last_move = now
        if now - self.last_move < AWAY_AFTER:      # you're here, just not playing with me
            self.ignored += dt

    def maybe_tantrum(self):
        mood = self.mood()
        if mood == 0 or self.demand or self.following or self.state in BUSY:
            return
        if self.ignored < self.next_demand:
            return
        self.next_demand = self.ignored + random.uniform(*DEMAND_EVERY)
        acts = {1: ["angry"], 2: ["angry", "chew", "chew"], 3: ["angry", "chew", "scratch", "scratch"]}
        self.demand = random.choice(acts[mood])
        self.demand_walk = 12.0                     # give up walking after this and just do it
        self.set_state("walk", 999)

    def walk_to_pointer(self, left, right, speed):
        """Step toward the mouse along the floor. True once the cat is under it."""
        px, _ = self.pointer()
        target = min(max(px - self.win_w / 2, left), right)
        dx = target - self.x
        if abs(dx) <= 12 * self.scale:
            return True
        self.facing = 1 if dx > 0 else -1
        self.x += self.facing * min(abs(dx), speed * self.scale)
        return False

    def start_act(self, act):
        self.demand = None
        self.notice_cool = NOTICE_COOLDOWN
        if self.player and act in ("scratch", "chew"):
            self.play_move()
        elif act == "angry":
            self.set_state("angry", random.uniform(3.5, 5.5))
        elif act == "chew":
            self.set_state("chew", random.uniform(6, 9))
        elif act == "scratch":
            fr = self.cat_frame("back", 1)
            _, oy = self.frame_origin(fr)
            cx = self.x + self.win_w / 2
            self.scratches.start(cx - 75 * self.scale, self.y + oy - 85 * self.scale, self.scale)
            self.swipe_acc = 0
            self.set_state("scratch", random.uniform(4, 6))

    # ---------- main loop ----------

    def tick(self):
        try:
            self.step()
        finally:
            if not getattr(self, "closing", False):
                self.root.after(TICK_MS, self.tick)

    def step(self):
        dt = TICK_MS / 1000.0
        self.clock += TICK_MS
        self.tray.poll()
        if self.hidden:          # tucked away in the tray: nothing happens, and no grudges
            return
        self.notice_cool = max(0.0, self.notice_cool - dt)
        area = self.workarea()
        left, right = area.x, area.x + area.width - self.win_w
        ground = area.y + area.height - self.win_h
        self.elapsed += dt
        self.auto_moves(dt)
        self.track_attention(dt)
        self.scratches.tick(time.monotonic())
        if (self.clock // TICK_MS) % WINDOW_POLL_TICKS == 0:
            self.refresh_windows()
        if self.perch is not None and self.state not in ("held", "fall"):
            walkable = self.ride_perch(area)
            if walkable:
                left, right = walkable

        if self.state == "held":
            pass
        elif self.state == "fall":
            feet = self.y + self.win_h
            self.vy += GRAVITY * self.scale
            self.y += self.vy
            win = self.landing(self.x + self.win_w / 2, feet, self.y + self.win_h)
            if win:
                self.land_on(win)
            elif self.y >= ground:
                self.y, self.vy = ground, 0.0
                self.set_state("sit", random.uniform(1.5, 3))
        elif self.following:
            self.follow_left -= dt
            self.do_follow(left, right)
            if self.follow_left <= 0:
                self.following = False
                self.set_state("sit", 3)
        else:
            if self.perch is None:
                self.y = ground  # stay on the floor even if the taskbar or resolution changes
            self.state_time -= dt
            if self.demand:                          # marching over to you, tail up
                self.demand_walk -= dt
                if self.perch is not None and self.off_edge_toward_pointer(left, right):
                    self.step_off()                  # you're over there: hop down
                elif self.walk_to_pointer(left, right, FOLLOW_SPEED) or self.demand_walk <= 0:
                    self.start_act(self.demand)
            elif self.state == "scratch":
                self.swipe_acc += TICK_MS
                if self.swipe_acc >= 900:
                    self.swipe_acc = 0
                    self.scratches.swipe(time.monotonic())
            elif self.state in ("walk", "fly"):
                self.x += self.facing * WALK_SPEED * self.scale
                self.energy = max(0.0, self.energy - 0.0015)
                if self.x <= left or self.x >= right:
                    self.x = min(max(self.x, left), right)
                    if self.perch is not None and random.random() < 0.35:
                        self.step_off()              # end of the window: hop down
                    else:
                        self.facing = -self.facing
            elif self.state == "nap":
                self.energy = min(1.0, self.energy + 0.0012)
                self.zzz_acc += dt
                if self.zzz_acc > 1.6:
                    self.zzz_acc = 0
                    self.particles.append(["z", 0, 0, 0.0])
            if not self.demand:
                self.maybe_notice_mouse()
                self.maybe_tantrum()
            if self.state_time <= 0 and not self.demand:
                self.choose_next()

        if self.state == "fall":
            left, right = area.x, area.x + area.width - self.win_w
        if self.state != "held":
            self.x = min(max(self.x, left), right)

        if not self.player:
            names, ms = ANIMS[self.state]
            self.anim_acc += TICK_MS
            if self.anim_acc >= ms:
                self.anim_acc -= ms
                self.anim_i = (self.anim_i + 1) % len(names)

        for p in self.particles:
            p[3] += dt
        self.particles = [p for p in self.particles if p[3] < 2.0]

        self.place()
        self.draw()

    def pointer(self):
        return self.root.winfo_pointerxy()

    def maybe_notice_mouse(self):
        if self.notice_cool > 0 or self.state not in ("sit", "walk", "back", "flick"):
            return
        px, py = self.pointer()
        cx, cy = self.x + self.win_w / 2, self.y + self.win_h * 0.6
        if math.hypot(px - cx, py - cy) < NOTICE_RADIUS * self.scale:
            self.notice_cool = NOTICE_COOLDOWN
            if random.random() < 0.75:          # cats don't always care
                self.set_state("stare", random.uniform(3, 6))

    def do_follow(self, left, right):
        if self.perch is not None and self.off_edge_toward_pointer(left, right):
            self.step_off()
            return
        if not self.walk_to_pointer(left, right, FOLLOW_SPEED):
            if self.state != "walk":
                self.set_state("walk", 999)
        elif self.state != "stare":
            self.set_state("stare", 999)

    # ---------- climbing on windows ----------

    def refresh_windows(self):
        self.windows = self.list_windows() if self.climb else []   # topmost first
        self.win_by_id = {w[0]: w for w in self.windows}

    def perch_range(self, win):
        """Cat x positions (window left edge) that keep its middle on top of this window."""
        _, wx, _, ww, _ = win
        m = 16 * self.scale
        return wx - self.win_w / 2 + m, wx + ww - self.win_w / 2 - m

    def top_free(self, win, cx):
        """True if the cat can stand on this window's top edge at screen x = cx."""
        wid, wx, wy, ww, _ = win
        if not wx <= cx <= wx + ww:
            return False
        lo, hi = self.perch_range(win)
        area = self.workarea()
        if lo > hi or wy - self.win_h < area.y or wy >= area.y + area.height:
            return False    # too narrow, no room above it (maximised), or behind the panel
        spots = ((cx, wy + 2), (cx, wy - 20 * self.scale))   # the edge, and where the cat sits
        for other in self.windows:                           # windows stacked above this one
            if other[0] == wid:
                return True
            _, ox, oy, ow, oh = other
            if any(ox <= x <= ox + ow and oy <= y <= oy + oh for x, y in spots):
                return False
        return False

    def landing(self, cx, feet_from, feet_to):
        """The highest window top the cat's feet pass while dropping from feet_from to feet_to."""
        best = None
        for win in self.windows:
            if feet_from < win[2] <= feet_to and self.top_free(win, cx):
                if best is None or win[2] < best[2]:
                    best = win
        return best

    def land_on(self, win):
        self.perch, self.perch_wx = win[0], win[1]
        self.y, self.vy = win[2] - self.win_h, 0.0
        self.set_state("sit", random.uniform(1.5, 3))

    def drop(self):
        """Lose the floor: fall to whatever is below (another window or the panel)."""
        self.perch = None
        self.vy = 0.0
        self.set_state("fall", 999)

    def step_off(self):
        self.x += self.facing * 20 * self.scale      # paws over the edge
        self.drop()

    def ride_perch(self, area):
        """Stay on the window under the cat as it moves. Returns the walkable range, or None."""
        win = self.win_by_id.get(self.perch)
        if win is None:                              # closed, minimised, other workspace
            self.drop()
            return None
        self.x += win[1] - self.perch_wx             # the window was dragged: ride along
        self.perch_wx = win[1]
        self.y = win[2] - self.win_h
        lo, hi = self.perch_range(win)
        lo, hi = max(lo, area.x), min(hi, area.x + area.width - self.win_w)
        self.x = min(max(self.x, lo), hi)
        if lo > hi or not self.top_free(win, self.x + self.win_w / 2):
            self.drop()                              # covered by another window, or too small
            return None
        return lo, hi

    def off_edge_toward_pointer(self, left, right):
        """Perched at the end of a window while the mouse is well past it."""
        px, _ = self.pointer()
        target = px - self.win_w / 2
        s = self.scale
        return ((target < left - 30 * s and self.x <= left + 12 * s)
                or (target > right + 30 * s and self.x >= right - 12 * s))

    def set_climb(self, on):
        self.climb = on
        self.cfg["climb"] = on
        save_config(self.cfg)
        if not on:
            self.refresh_windows()
            if self.perch is not None:
                self.drop()

    def list_windows(self):
        return open_windows()

    # ---------- hiding in the tray ----------

    def set_hidden(self, hidden):
        if hidden == self.hidden:
            return
        self.hidden = hidden
        if hidden:
            self.stop_move()
            if self.sound_on:
                pet_art.sound(None)
            self.press, self.dragging = None, False
            if self.state == "held":
                self.drop()
            self.scratches.visible = False
            self.scratches.marks = []
            self.scratches.win.withdraw()
            self.root.withdraw()
        else:
            self.root.deiconify()
            self.root.attributes("-topmost", True)
            add_ex_style(self.root, WS_EX_TOOLWINDOW)
            self.placed = None
            self.place()
        self.tray.update()

    # ---------- interaction ----------

    def pet(self):
        self.following = False
        self.notice_cool = 8.0
        if self.mood() >= 3 and self.sulk_pets == 0:
            # furious: the first pet only gets you a turned back. Pet again to make up.
            self.sulk_pets = 1
            self.demand = None
            self.set_state("sulk", 4)
            return
        self.attention()
        self.set_state("blink", 1.4)
        self.particles.append(["heart", 0, 0, 0.0])

    def feed(self):
        self.following = False
        self.attention()
        self.set_state("eat", random.uniform(7, 10))

    def on_press(self, ev):
        top = self.placed[3] if self.placed else self.y
        self.press = (ev.x_root, ev.y_root, ev.x_root - self.x, ev.y_root - top)
        self.dragging = False

    def on_double(self, _ev):
        self.press = None           # the release that follows isn't a pet
        self.attention()
        self.following = not self.following
        self.follow_left = 20.0
        if not self.following:
            self.set_state("sit", 3)

    def on_motion(self, ev):
        if not self.press:
            return
        sx, sy, ox, oy = self.press
        if not self.dragging and math.hypot(ev.x_root - sx, ev.y_root - sy) > 5:
            self.dragging = True
            self.following = False
            self.attention()
            self.perch = None
            self.set_state("held", 999)
        if self.dragging:
            self.x = ev.x_root - ox
            self.y = ev.y_root - oy
            self.place()

    def on_release(self, _ev):
        if not self.press:
            return
        self.press = None
        if self.dragging:
            self.dragging = False
            self.vy = 0.0
            self.set_state("fall", 999)
        elif self.state == "nap":
            self.set_state("stare", 3)      # woken up
        else:
            self.pet()

    def show_menu(self, ev):
        if self.popup is not None:
            self.popup.destroy()
        self.popup = menu = tk.Menu(self.root, tearoff=0)
        pets = tk.Menu(menu, tearoff=0)
        self.pet_var = tk.StringVar(value=self.pet_id)
        for name, (label, _, _) in pet_art.PETS.items():
            pets.add_radiobutton(label=label, value=name, variable=self.pet_var,
                                 command=lambda n=name: self.switch_pet(n))
        menu.add_cascade(label="Pet  /  " + self.pet_label(), menu=pets)
        available = "disabled" if self.state in ("held", "fall") else "normal"
        menu.add_command(label=pet_art.PETS[self.pet_id][1], state=available,
                         command=lambda: self.play_move(manual=True))
        if self.pet_id == "charizard":
            menu.add_command(label="Fly", command=self.fly,
                             state="disabled" if self.perch is not None else available)
        self.sound_var = tk.BooleanVar(value=self.sound_on)
        menu.add_checkbutton(label="Sound", variable=self.sound_var, command=self.toggle_sound)
        menu.add_separator()
        menu.add_command(label="Mood: " + MOODS[self.mood()], state="disabled")
        menu.add_separator()
        menu.add_command(label="Give attention", command=self.pet)
        menu.add_command(label="Feed", command=self.feed)
        self.follow_var = tk.BooleanVar(value=self.following)
        menu.add_checkbutton(label="Follow me", variable=self.follow_var,
                             command=lambda: self.set_following(self.follow_var.get()))
        menu.add_command(label="Sit", command=lambda: self.command("sit", 10))
        if not self.player:
            menu.add_command(label="Groom", command=lambda: self.command("groom", 8))
        menu.add_command(label="Nap", command=lambda: self.command("nap", 90))
        menu.add_command(label="Go for a walk", command=lambda: self.command("walk", 8))

        size_menu = tk.Menu(menu, tearoff=0)
        self.size_var = tk.StringVar(value="%g" % self.scale)
        for s in SCALES:
            value = "%g" % s
            size_menu.add_radiobutton(label=value + "×", value=value, variable=self.size_var,
                                      command=lambda s=s: self.set_scale(s))
        menu.add_cascade(label="Size", menu=size_menu)

        if self.can_climb:
            self.climb_var = tk.BooleanVar(value=self.climb)
            menu.add_checkbutton(label="Climb on windows", variable=self.climb_var,
                                 command=lambda: self.set_climb(self.climb_var.get()))

        if IS_WINDOWS:
            self.login_var = tk.BooleanVar(value=autostart_enabled())
            menu.add_checkbutton(label="Start at login", variable=self.login_var,
                                 command=lambda: set_autostart(self.login_var.get()))
        menu.add_separator()
        if self.tray.available:
            menu.add_command(label="Hide (tray icon brings it back)",
                             command=lambda: self.set_hidden(True))
        menu.add_command(label="Quit", command=self.quit)
        try:
            self.root.focus_force()     # lets the menu close when you click elsewhere
            menu.tk_popup(ev.x_root, ev.y_root)
        finally:
            menu.grab_release()

    def command(self, state, duration):
        self.following = False
        self.attention()
        self.set_state(state, duration)

    def set_following(self, on):
        self.attention()
        self.following = on
        self.follow_left = 20.0 if on else 0
        if not on:
            self.set_state("sit", 3)

    def set_scale(self, s):
        if s not in SCALES or s == self.scale:
            return
        cx, bottom = self.x + self.win_w / 2, self.y + self.win_h
        self.scale = s
        self.build_frames()
        self.x, self.y = cx - self.win_w / 2, bottom - self.win_h
        self.cfg["scale"] = s
        save_config(self.cfg)
        self.place()

    def save_position(self):
        self.cfg["x"] = int(self.x)
        self.cfg["scale"] = self.scale
        try:
            save_config(self.cfg)
        except OSError as e:
            print("Desktop Cat: could not save settings:", e, file=sys.stderr)

    def save_position_loop(self):
        self.save_position()
        self.root.after(30000, self.save_position_loop)

    def quit(self):
        self.save_position()
        self.tray.stop()
        self.closing = self.hidden = True
        self.root.destroy()

    # ---------- drawing ----------

    def draw(self):
        c = self.canvas
        s = self.scale
        px = 2 * s  # particle "pixel" size, chunky like the sprite art
        fr = self.current_frame()
        ox, oy = self.frame_origin(fr)
        dx = 0
        if self.state == "angry" and (self.clock // 1000) % 2 == 0:
            dx = s if (self.clock // 66) % 2 else -s          # trembling with rage
        elif self.state == "scratch":
            dx = 3 * s if (self.clock // 225) % 2 else -3 * s  # swiping left, right, left
        c.itemconfigure(self.sprite_item, image=fr.photo)
        c.coords(self.sprite_item, ox + dx, oy)
        if self.state == "special":
            self.draw_move(fr)

        c.delete("fx")
        if self.state in ("angry", "chew", "scratch", "sulk") or self.demand:
            if (self.clock // 350) % 3:                       # pulsing anger mark
                draw_sprite(c, ANGER, self.win_w // 2 + 12 * s + dx, oy + 2 * s, px, ANGER_COLOUR)

        for kind, _, _, age in self.particles:
            if age > 1.7 and int(age * 10) % 2:   # no see-through on Windows: blink out instead
                continue
            rise = int(age * 9) * s
            if kind == "heart":
                hx = self.win_w // 2 - 7 * px // 2
                draw_sprite(c, HEART, hx, oy - 2 * s - rise, px, HEART_COLOUR)
            else:
                # float up from the head end of the loaf
                zx = self.win_w // 2 + self.facing * (20 * s + int(age * 5) * s) - 2 * px
                draw_sprite(c, ZED, zx, oy - 10 * s - rise, px, ZED_COLOUR)


# ---------- install / uninstall ----------

def make_icon():
    img = Image.open(os.path.join(SPRITES, "front.png")).convert("RGBA")
    side = max(img.size)
    square = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    square.paste(img, ((side - img.width) // 2, (side - img.height) // 2))
    square.resize((256, 256), Image.NEAREST).save(
        ICON_FILE, sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])


def ps_quote(s):
    return "'" + s.replace("'", "''") + "'"


def install():
    if not IS_WINDOWS:
        sys.exit("--install is for Windows. On Linux use ../install.sh")
    make_icon()
    script = ("$s = (New-Object -ComObject WScript.Shell).CreateShortcut(%s); "
              "$s.TargetPath = %s; $s.Arguments = %s; $s.WorkingDirectory = %s; "
              "$s.IconLocation = %s; $s.Description = 'A tabby cat that lives on your desktop'; "
              "$s.Save()") % (ps_quote(START_MENU_LINK), ps_quote(pythonw()),
                              ps_quote('"%s"' % SCRIPT), ps_quote(HERE), ps_quote(ICON_FILE))
    os.makedirs(os.path.dirname(START_MENU_LINK), exist_ok=True)
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
                   check=True)
    set_autostart(True)
    print("Installed. Find 'Desktop Cat' in the Start Menu; it will also start when you log in.")
    flags = 0x00000008 | 0x00000200   # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    subprocess.Popen([pythonw(), SCRIPT], cwd=HERE, creationflags=flags, close_fds=True)


def uninstall():
    if not IS_WINDOWS:
        sys.exit("--uninstall is for Windows. On Linux use ../install.sh --uninstall")
    set_autostart(False)
    for path in (START_MENU_LINK, ICON_FILE):
        if os.path.exists(path):
            os.remove(path)
    print("Removed the Start Menu shortcut and start-at-login. Settings remain in", CONFIG_DIR)
    print("If the cat is still running, right-click it and choose Quit.")


def main():
    if "--install" in sys.argv:
        return install()
    if "--uninstall" in sys.argv:
        return uninstall()
    if not os.path.isdir(SPRITES):
        sys.exit("No sprites found in %s. Keep the windows folder inside the Cat folder." % SPRITES)
    lock = single_instance()
    if lock is None:
        print("Desktop Cat is already running.")
        return
    make_dpi_aware()
    root = tk.Tk()
    cat = Cat(root)
    # Ctrl+C in the console: Tk keeps running Python every tick, so the handler gets its turn
    signal.signal(signal.SIGINT, lambda *_: root.after(0, cat.quit))
    root.mainloop()
    del lock


if __name__ == "__main__":
    main()
