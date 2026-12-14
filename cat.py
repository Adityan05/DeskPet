#!/usr/bin/env python3
"""Desktop Cat: a little tabby that lives on your Linux desktop (X11, GTK 3).

Left-click: pet   ·   Drag: pick up and drop   ·   Double-click: follow the mouse
Right-click: menu (nap, sit, size, start at login, quit)
"""
import fcntl
import json
import math
import os
import random
import signal
import sys

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SPRITES = os.path.join(HERE, "sprites")
CONFIG_DIR = os.path.join(GLib.get_user_config_dir(), "desktop-cat")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")
AUTOSTART_FILE = os.path.join(GLib.get_user_config_dir(), "autostart", "desktop-cat.desktop")
LOCK_FILE = os.path.join(GLib.get_user_runtime_dir(), "desktop-cat.lock")

TICK_MS = 33              # ~30 updates a second
BASE_W, BASE_H = 96, 100  # logical canvas: widest frame + room above for hearts / zzz
WALK_SPEED = 1.3          # logical px per tick (~40 px/s at 1x)
FOLLOW_SPEED = 2.2
GRAVITY = 1.2
NOTICE_RADIUS = 160       # px: how close the mouse must be for the cat to notice it
NOTICE_COOLDOWN = 25.0    # s between "oh, a cursor!" moments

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
BUSY = {"held", "fall", "eat", "chew", "angry", "scratch", "sulk", "blink", "nap"}

HEART = [".##.##.", "#######", "#######", ".#####.", "..###..", "...#..."]
ZED = ["####", "...#", "..#.", ".#..", "####"]
ANGER = [".##.##.", "##...##", "#.....#", ".......", "#.....#", "##...##", ".##.##."]   # the manga "vein pop" mark

DESKTOP_ENTRY = """[Desktop Entry]
Type=Application
Name=Desktop Cat
Comment=A tabby cat that lives on your desktop
Exec=python3 "{script}"
Icon={icon}
Terminal=false
Categories=Amusement;
X-GNOME-Autostart-enabled=true
"""


def load_config():
    try:
        with open(CONFIG_FILE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_config(cfg):
    os.makedirs(CONFIG_DIR, exist_ok=True)
    tmp = CONFIG_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(cfg, f)
    os.replace(tmp, CONFIG_FILE)


def write_desktop_entry(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(DESKTOP_ENTRY.format(script=os.path.join(HERE, "cat.py"),
                                     icon=os.path.join(SPRITES, "front.png")))


class Frame:
    """One sprite, pre-scaled (nearest neighbour) for one size and facing."""

    def __init__(self, src, scale, mirror):
        w, h = src.get_width(), src.get_height()
        self.w, self.h = w * scale, h * scale
        self.surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, self.w, self.h)
        cr = cairo.Context(self.surface)
        if mirror:
            cr.translate(self.w, 0)
            cr.scale(-scale, scale)
        else:
            cr.scale(scale, scale)
        cr.set_source_surface(src, 0, 0)
        cr.get_source().set_filter(cairo.FILTER_NEAREST)
        cr.paint()
        self.surface.flush()
        self.bottom = self._lowest_opaque_row()

    def _lowest_opaque_row(self):
        data, stride = self.surface.get_data(), self.surface.get_stride()
        for y in range(self.h - 1, -1, -1):
            row = data[y * stride: y * stride + self.w * 4]
            if any(row[3::4]):          # alpha byte of each pixel (little-endian ARGB)
                return y + 1
        return self.h


def overlay_window(win):
    """Common setup: borderless, transparent, always on top, not in the taskbar."""
    win.set_decorated(False)
    win.set_resizable(False)
    win.set_keep_above(True)
    win.set_skip_taskbar_hint(True)
    win.set_skip_pager_hint(True)
    win.set_accept_focus(False)
    win.set_type_hint(Gdk.WindowTypeHint.UTILITY)
    win.set_app_paintable(True)
    win.stick()  # visible on every workspace
    visual = win.get_screen().get_rgba_visual()
    if visual is not None:
        win.set_visual(visual)


class ScratchLayer(Gtk.Window):
    """Claw marks "on your screen": a see-through window clicks pass straight through."""

    def __init__(self):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.set_title("Desktop Cat scratches")
        overlay_window(self)
        self.marks = []    # [x0, y0, x1, y1, born]
        self.scale = 1
        self.connect("draw", self.on_draw)
        self.connect("realize", lambda *_: self.input_shape_combine_region(cairo.Region()))

    def start(self, x, y, scale):
        """Begin a scratching session with the window's top-left at (x, y)."""
        self.scale = scale
        self.marks = []
        w, h = 150 * scale, 120 * scale
        self.set_size_request(w, h)
        self.resize(w, h)
        self.move(int(x), int(y))
        self.swipe(GLib.get_monotonic_time() / 1e6)   # first swipe straight away

    def swipe(self, now):
        if not self.get_visible():
            self.show()
        s = self.scale
        cx = random.uniform(15, 110) * s
        top = random.uniform(5, 40) * s
        length = random.uniform(45, 70) * s
        drift = random.uniform(-14, 14) * s
        for i in range(3):
            x0 = cx + i * 7 * s
            self.marks.append([x0, top + abs(i - 1) * 4 * s, x0 + drift, top + length, now])

    def tick(self, now):
        if not self.get_visible():
            return
        self.marks = [m for m in self.marks if now - m[4] < SCRATCH_LIFE]
        if not self.marks:
            self.hide()
        else:
            self.queue_draw()

    def on_draw(self, _w, cr):
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)
        now = GLib.get_monotonic_time() / 1e6
        s = self.scale
        px = 2 * s
        for x0, y0, x1, y1, born in self.marks:
            age = now - born
            grow = min(1.0, age / 0.15)                   # the claw drags down quickly
            alpha = min(1.0, (SCRATCH_LIFE - age) / 4.0)  # fades over the last 4 s
            steps = max(1, int(2 * math.hypot(x1 - x0, y1 - y0) / px * grow))
            cells = [(x0 + (x1 - x0) * k / steps * grow, y0 + (y1 - y0) * k / steps * grow)
                     for k in range(steps + 1)]
            cells = {(int(x // px) * px, int(y // px) * px) for x, y in cells}
            cr.set_source_rgba(0.12, 0.10, 0.10, 0.85 * alpha)
            for x, y in cells:
                cr.rectangle(x - s, y - s, px + 2 * s, px + 2 * s)
            cr.fill()
            cr.set_source_rgba(0.97, 0.96, 0.93, alpha)
            for x, y in cells:
                cr.rectangle(x, y, px, px)
            cr.fill()
        return False


class Cat(Gtk.Window):
    def __init__(self):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.cfg = load_config()
        self.scale = int(self.cfg.get("scale", 1))

        self.set_title("Desktop Cat")
        overlay_window(self)
        screen = self.get_screen()
        if screen.get_rgba_visual() is None or not screen.is_composited():
            print("Desktop Cat: no compositing, so the cat will sit in a box. "
                  "Turn on desktop effects in Cinnamon's settings.", file=sys.stderr)

        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK
                        | Gdk.EventMask.POINTER_MOTION_MASK)
        self.connect("draw", self.on_draw)
        self.connect("button-press-event", self.on_press)
        self.connect("button-release-event", self.on_release)
        self.connect("motion-notify-event", self.on_motion)
        self.connect("realize", lambda *_: self.apply_input_shape())

        self.sources = {}
        for name in os.listdir(SPRITES):
            if name.endswith(".png"):
                self.sources[name[:-4]] = cairo.ImageSurface.create_from_png(os.path.join(SPRITES, name))
        self.frames = {}
        self.build_frames()

        # where the cat is: window top-left, in root-window pixels
        area = self.workarea()
        self.y = float(area.y + area.height - self.win_h)
        self.x = float(self.cfg.get("x", area.x + area.width // 2))
        self.x = min(max(self.x, area.x), area.x + area.width - self.win_w)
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
        self.last_mask_key = None
        self.clock = 0               # ms since start, drives shakes and blinking marks

        # attention / mood
        self.ignored = 0.0           # seconds you've been at the computer without attention
        self.last_pointer = self.pointer()
        self.last_move = 0.0         # self.clock (s) when the mouse last moved
        self.next_demand = 0.0       # self.ignored value at which the next tantrum may start
        self.demand = None           # tantrum the cat is walking over to do: angry/chew/scratch
        self.demand_walk = 0.0
        self.sulk_pets = 0           # a furious cat needs two pets to forgive you
        self.scratches = ScratchLayer()
        self.swipe_acc = 0

        self.move(int(self.x), int(self.y))
        self.set_state("sit", 2.0)
        GLib.timeout_add(TICK_MS, self.tick)
        GLib.timeout_add_seconds(30, self.save_position)

    # ---------- geometry ----------

    @property
    def win_w(self):
        return BASE_W * self.scale

    @property
    def win_h(self):
        return BASE_H * self.scale

    def build_frames(self):
        self.frames.clear()
        for name, src in self.sources.items():
            for facing in (1, -1):
                self.frames[(name, facing)] = Frame(src, self.scale, mirror=(facing == -1))
        self.set_size_request(self.win_w, self.win_h)
        self.resize(self.win_w, self.win_h)
        self.last_mask_key = None

    def cat_monitor(self):
        display = Gdk.Display.get_default()
        cx, cy = int(self.x + self.win_w / 2), int(self.y + self.win_h / 2)
        return display.get_monitor_at_point(cx, cy) or display.get_primary_monitor() \
            or display.get_monitor(0)

    def workarea(self):
        if not hasattr(self, "x"):
            display = Gdk.Display.get_default()
            mon = display.get_primary_monitor() or display.get_monitor(0)
            return mon.get_workarea()
        return self.cat_monitor().get_workarea()

    def ground_y(self):
        a = self.workarea()
        return a.y + a.height - self.win_h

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
        return self.frames[self.frame_name()]

    def frame_origin(self, fr):
        """Top-left of the sprite inside the window: centred, feet on the bottom edge."""
        return (self.win_w - fr.w) // 2, self.win_h - fr.bottom

    def apply_input_shape(self):
        """Clicks only land on the cat's own pixels; everywhere else passes through."""
        key = self.frame_name()
        gdk_win = self.get_window()
        if gdk_win is None or key == self.last_mask_key:
            return
        self.last_mask_key = key
        fr = self.frames[key]
        ox, oy = self.frame_origin(fr)
        region = Gdk.cairo_region_create_from_surface(fr.surface)
        region.translate(ox, oy)
        self.input_shape_combine_region(region)

    # ---------- behaviour ----------

    def set_state(self, state, duration):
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
        if self.state == "angry" and self.mood() >= 3 and random.random() < 0.6:
            self.start_act("scratch")       # furious: glare, then go for the screen
            return
        e = self.energy
        options = [
            ("walk",  40 * e,           lambda: random.uniform(3, 9)),
            ("sit",   20,               lambda: random.uniform(3, 8)),
            ("flick", 8,                lambda: 1.3),
            ("groom", 14,               lambda: random.uniform(4, 9)),
            ("nap",   (4 + 30 * (1 - e)) * (self.mood() < 2),  # too cross to sleep
                      lambda: random.uniform(25, 70)),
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
        if act == "angry":
            self.set_state("angry", random.uniform(3.5, 5.5))
        elif act == "chew":
            self.set_state("chew", random.uniform(6, 9))
        elif act == "scratch":
            fr = self.frames[("back", 1)]
            _, oy = self.frame_origin(fr)
            cx = self.x + self.win_w / 2
            self.scratches.start(cx - 75 * self.scale, self.y + oy - 85 * self.scale, self.scale)
            self.swipe_acc = 0
            self.set_state("scratch", random.uniform(4, 6))

    # ---------- main loop ----------

    def tick(self):
        dt = TICK_MS / 1000.0
        self.clock += TICK_MS
        self.notice_cool = max(0.0, self.notice_cool - dt)
        area = self.workarea()
        left, right = area.x, area.x + area.width - self.win_w
        ground = self.ground_y()
        self.track_attention(dt)
        self.scratches.tick(GLib.get_monotonic_time() / 1e6)

        if self.state == "held":
            pass
        elif self.state == "fall":
            self.vy += GRAVITY * self.scale
            self.y += self.vy
            if self.y >= ground:
                self.y, self.vy = ground, 0.0
                self.set_state("sit", random.uniform(1.5, 3))
        elif self.following:
            self.follow_left -= dt
            self.do_follow(left, right)
            if self.follow_left <= 0:
                self.following = False
                self.set_state("sit", 3)
        else:
            self.y = ground  # stay on the floor even if the panel or resolution changes
            self.state_time -= dt
            if self.demand:                          # marching over to you, tail up
                self.demand_walk -= dt
                if self.walk_to_pointer(left, right, FOLLOW_SPEED) or self.demand_walk <= 0:
                    self.start_act(self.demand)
            elif self.state == "scratch":
                self.swipe_acc += TICK_MS
                if self.swipe_acc >= 900:
                    self.swipe_acc = 0
                    self.scratches.swipe(GLib.get_monotonic_time() / 1e6)
            elif self.state == "walk":
                self.x += self.facing * WALK_SPEED * self.scale
                self.energy = max(0.0, self.energy - 0.0015)
                if self.x <= left or self.x >= right:
                    self.x = min(max(self.x, left), right)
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

        self.x = min(max(self.x, left), right)

        names, ms = ANIMS[self.state]
        self.anim_acc += TICK_MS
        if self.anim_acc >= ms:
            self.anim_acc -= ms
            self.anim_i = (self.anim_i + 1) % len(names)

        for p in self.particles:
            p[3] += dt
        self.particles = [p for p in self.particles if p[3] < 2.0]

        self.move(int(self.x), int(self.y))
        self.apply_input_shape()
        self.queue_draw()
        return True

    def pointer(self):
        seat = Gdk.Display.get_default().get_default_seat()
        _, px, py = seat.get_pointer().get_position()
        return px, py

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
        if not self.walk_to_pointer(left, right, FOLLOW_SPEED):
            if self.state != "walk":
                self.set_state("walk", 999)
        elif self.state != "stare":
            self.set_state("stare", 999)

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

    def on_press(self, _w, ev):
        if ev.button == 1 and ev.type == Gdk.EventType._2BUTTON_PRESS:
            self.attention()
            self.following = not self.following
            self.follow_left = 20.0
            if not self.following:
                self.set_state("sit", 3)
            return True
        if ev.button == 1 and ev.type == Gdk.EventType.BUTTON_PRESS:
            self.press = (ev.x_root, ev.y_root, ev.x_root - self.x, ev.y_root - self.y)
            self.dragging = False
            return True
        if ev.button == 3:
            self.show_menu(ev)
            return True
        return False

    def on_motion(self, _w, ev):
        if not self.press:
            return False
        sx, sy, ox, oy = self.press
        if not self.dragging and math.hypot(ev.x_root - sx, ev.y_root - sy) > 5:
            self.dragging = True
            self.following = False
            self.attention()
            self.set_state("held", 999)
        if self.dragging:
            self.x = ev.x_root - ox
            self.y = ev.y_root - oy
            self.move(int(self.x), int(self.y))
        return True

    def on_release(self, _w, ev):
        if ev.button != 1 or not self.press:
            return False
        self.press = None
        if self.dragging:
            self.dragging = False
            self.vy = 0.0
            self.set_state("fall", 999)
        elif self.state == "nap":
            self.set_state("stare", 3)      # woken up
        else:
            self.pet()
        return True

    def show_menu(self, ev):
        menu = Gtk.Menu()

        def item(label, cb):
            mi = Gtk.MenuItem(label=label)
            mi.connect("activate", lambda *_: cb())
            menu.append(mi)

        mood = Gtk.MenuItem(label="Mood: " + MOODS[self.mood()])
        mood.set_sensitive(False)
        menu.append(mood)
        menu.append(Gtk.SeparatorMenuItem())
        item("Pet", self.pet)
        item("Feed", self.feed)
        follow = Gtk.CheckMenuItem(label="Follow me")
        follow.set_active(self.following)
        follow.connect("toggled", lambda w: self.set_following(w.get_active()))
        menu.append(follow)
        item("Sit", lambda: self.command("sit", 10))
        item("Groom", lambda: self.command("groom", 8))
        item("Nap", lambda: self.command("nap", 90))
        item("Go for a walk", lambda: self.command("walk", 8))

        size_item = Gtk.MenuItem(label="Size")
        size_menu = Gtk.Menu()
        group = None
        for s in (1, 2, 3):
            r = Gtk.RadioMenuItem.new_with_label_from_widget(group, "%d×" % s)
            group = group or r
            r.set_active(s == self.scale)
            r.connect("toggled", lambda w, s=s: w.get_active() and self.set_scale(s))
            size_menu.append(r)
        size_item.set_submenu(size_menu)
        menu.append(size_item)

        login = Gtk.CheckMenuItem(label="Start at login")
        login.set_active(os.path.exists(AUTOSTART_FILE))
        login.connect("toggled", lambda w: self.set_autostart(w.get_active()))
        menu.append(login)

        menu.append(Gtk.SeparatorMenuItem())
        item("Quit", self.quit)
        menu.show_all()
        menu.attach_to_widget(self)
        menu.popup_at_pointer(ev)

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
        if s == self.scale:
            return
        bottom = self.y + self.win_h
        self.scale = s
        self.build_frames()
        self.y = bottom - self.win_h
        self.cfg["scale"] = s
        save_config(self.cfg)

    def set_autostart(self, on):
        if on:
            write_desktop_entry(AUTOSTART_FILE)
        elif os.path.exists(AUTOSTART_FILE):
            os.remove(AUTOSTART_FILE)

    def save_position(self):
        self.cfg["x"] = int(self.x)
        self.cfg["scale"] = self.scale
        save_config(self.cfg)
        return True

    def quit(self):
        self.save_position()
        Gtk.main_quit()

    # ---------- drawing ----------

    def on_draw(self, _w, cr):
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)

        s = self.scale
        px = 2 * s  # particle "pixel" size, chunky like the sprite art
        fr = self.current_frame()
        ox, oy = self.frame_origin(fr)
        dx = 0
        if self.state == "angry" and (self.clock // 1000) % 2 == 0:
            dx = s if (self.clock // 66) % 2 else -s          # trembling with rage
        elif self.state == "scratch":
            dx = 3 * s if (self.clock // 225) % 2 else -3 * s  # swiping left, right, left
        cr.set_source_surface(fr.surface, ox + dx, oy)
        cr.paint()

        if self.state in ("angry", "chew", "scratch", "sulk") or self.demand:
            if (self.clock // 350) % 3:                       # pulsing anger mark
                self.draw_sprite(cr, ANGER, self.win_w // 2 + 12 * s + dx, oy + 2 * s, px,
                                 (0.86, 0.16, 0.18, 1.0), 1.0)

        for kind, _, _, age in self.particles:
            alpha = min(1.0, 2.0 - age)          # solid, then fades in the last second
            rise = int(age * 9) * s
            if kind == "heart":
                hx = self.win_w // 2 - 7 * px // 2
                self.draw_sprite(cr, HEART, hx, oy - 2 * s - rise, px,
                                 (0.93, 0.45, 0.52, alpha), alpha)
            else:
                # float up from the head end of the loaf
                zx = self.win_w // 2 + self.facing * (20 * s + int(age * 5) * s) - 2 * px
                self.draw_sprite(cr, ZED, zx, oy - 10 * s - rise, px,
                                 (0.96, 0.94, 0.90, alpha), alpha)
        return False

    @staticmethod
    def draw_sprite(cr, pattern, x, y, px, rgba, alpha):
        """Draw a tiny bitmap with a dark 1-pixel outline so it reads on any wallpaper."""
        cells = [(i, j) for j, row in enumerate(pattern) for i, c in enumerate(row) if c == "#"]
        cr.set_source_rgba(0.13, 0.10, 0.10, alpha)
        for i, j in cells:
            cr.rectangle(x + (i - 1) * px, y + (j - 1) * px, 3 * px, 3 * px)
        cr.fill()
        cr.set_source_rgba(*rgba)
        for i, j in cells:
            cr.rectangle(x + i * px, y + j * px, px, px)
        cr.fill()


def single_instance():
    """Return a lock handle, or None if another cat is already running."""
    handle = open(LOCK_FILE, "w")
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return None
    return handle


def main():
    lock = single_instance()
    if lock is None:
        print("Desktop Cat is already running.")
        return
    if not os.path.isdir(SPRITES):
        sys.exit("No sprites found. Run extract_sprites.py first.")
    cat = Cat()
    for sig in (signal.SIGINT, signal.SIGTERM):
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, sig, lambda *_: (cat.quit(), False)[1])
    cat.show_all()
    Gtk.main()


if __name__ == "__main__":
    main()
