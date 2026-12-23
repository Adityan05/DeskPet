"""Local SpriteCollab frame player. Asset provenance and terms are in PETS.md."""
import json
import math
import os
from collections import OrderedDict

from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pets")
# Display name, action, source sheet. All names here are trusted constants.
PETS = {
    "squirtle": ("Squirtle", "Water Gun", "Shoot"),
    "pikachu": ("Pikachu", "Thunderbolt", "Shock"),
    "charizard": ("Charizard", "Flamethrower", "Shoot"),
    "bulbasaur": ("Bulbasaur", "Razor Leaf", "Shoot"),
    "eevee": ("Eevee", "Tail Whip", "TailWhip"),
    "jigglypuff": ("Jigglypuff", "Sing", "Shoot"),
    "cat": ("Original cat", "Scratch", None),
}
CAST = 2.25
FLIGHT = 5.4
# Logical window size (at 1x) that keeps every displayed pose inside the window.
# The original cat keeps its 96x100 canvas; see desktop_cat.BASE_W/BASE_H.
CANVAS = {
    "squirtle": (104, 100),
    "pikachu": (106, 100),
    "charizard": (168, 128),
    "bulbasaur": (96, 100),
    "eevee": (96, 100),
    "jigglypuff": (96, 100),
    "cat": (96, 100),
}


def sound(name):
    """Play a short local cue asynchronously. None stops a cue on mute."""
    try:
        import winsound
        if name is None:
            winsound.PlaySound(None, 0)
        else:
            path = os.path.join(ROOT, name + ".wav")
            winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC |
                               winsound.SND_NODEFAULT)
    except (ImportError, OSError, RuntimeError):
        pass


def lift(elapsed):
    # Smooth takeoff and landing, with a shallow undulation between them.
    t = min(1.0, max(0.0, elapsed / FLIGHT))
    ramp = min(1.0, min(t, 1 - t) * 4)
    return (46 + 5 * math.sin(t * 6 * math.pi)) * ramp * ramp * (3 - 2 * ramp)


class Player:
    def __init__(self, name, frame_factory):
        self.name = name
        self.factory = frame_factory
        self.path = os.path.join(ROOT, name)
        with open(os.path.join(self.path, "frames.json"), encoding="ascii") as f:
            self.clips = json.load(f)
        self.cache = OrderedDict()
        self.sheet = self.key = None
        self.baselines = {}

    def cell(self, key, row, i):
        if key != self.key:
            with Image.open(os.path.join(self.path, key + ".png")) as im:
                self.sheet = im.convert("RGBA")
            self.key = key
        w, h, _ = self.clips[key]
        # Keep the whole cell: the character's position inside the cell is the
        # animation's anchor, so trimming it per frame would make the sprite jitter.
        return self.sheet.crop((i*w, row*h, (i+1)*w, (row+1)*h))

    def icon(self):
        image = self.cell("Idle", 0, 0)
        box = image.getchannel("A").getbbox()
        return image.crop(box) if box else image

    def pose(self, state, facing, seconds):
        side = 2 if facing == 1 else 6
        if state == "special":
            key = PETS[self.name][2]
            # Ease into the windup, linger on the release, then recover once.
            row = 0 if self.name == "jigglypuff" else side
            t = min(.9999, seconds / CAST)
            count = len(self.clips[key][2])
            if self.name in ("squirtle", "charizard", "jigglypuff"):
                start = {"squirtle": 3, "charizard": 2, "jigglypuff": 5}[self.name]
                if t < .2:
                    i = int(start*t/.2)
                elif t < .88:
                    i = start + int((t-.2)*14) % (count-1-start)
                else:
                    i = count-1
            else:
                i = int(t*count)
            return key, row, i
        if state == "fly":
            if seconds < .6:
                return "Hop", side, min(5, int(seconds*10))
            if seconds > FLIGHT-.5:
                return "Hop", side, min(9, 5+int((seconds-FLIGHT+.5)*10))
            if 2.1 <= seconds < 3.0:
                return "Swing", side, min(8, int((seconds-2.1)*10))
            return "Charge", side, int(seconds*10) % 10
        if state == "walk":
            key, row = "Walk", side
        elif state == "nap":
            key, row = "Sleep", 0
        elif state in ("eat", "groom") and "Eat" in self.clips:
            key, row = "Eat", 0
        else:
            key = "Idle"
            row = {"sit": side, "back": 4, "sulk": 4, "flick": side}.get(state, 0)
        ticks = self.clips[key][2]
        phase = seconds * (48 if key == "Walk" else 42) % sum(ticks)
        for i, delay in enumerate(ticks):
            if phase < delay:
                return key, row, i
            phase -= delay
        return key, row, 0

    def frame(self, state, facing, seconds, scale):
        pose = self.pose(state, facing, seconds)
        if pose not in self.cache:
            image = self.cell(*pose)
            zoom = 2 if self.name == "charizard" else 3
            # Preserve the original up/down motion inside walk and idle rows.
            # The lowest foot in each cycle touches the work-area boundary.
            key, row, i = pose
            bounce = 0
            if key in ("Idle", "Walk", "Charge"):
                pair = key, row
                if pair not in self.baselines:
                    w, h, delays = self.clips[key]
                    band = self.sheet.getchannel("A").crop((0,row*h,self.sheet.width,(row+1)*h))
                    bottoms = [band.crop((j*w,0,(j+1)*w,h)).getbbox()[3]
                               for j in range(len(delays))]
                    self.baselines[pair] = [max(bottoms)-b for b in bottoms]
                bounce = self.baselines[pair][i]
            # Pikachu's electric halo is wider than the others, so it uses a smaller
            # zoom inside its 106x100 logical window.
            if self.name == "pikachu":
                zoom = 2.4
            frame = self.factory(image, zoom * scale, False)
            frame.bottom += round(bounce * zoom * scale)
            self.cache[pose] = frame
            # Cache only a few scaled Tk photos. The current item is most recent.
            if len(self.cache) > 14:
                self.cache.popitem(last=False)
        self.cache.move_to_end(pose)
        return self.cache[pose]


def draw_move(c, name, t, direction, scale, width, height, centre=0.0):
    """Draw in a click-through layer with the pet at (120, 136), feet down.
    width/height/centre describe the visible pose (logical px, centre = offset from
    the window's horizontal centre) so effects start at the character's edge."""
    c.delete("all")
    if t < .2 or t >= .88:
        return
    u = (t-.2)/.68
    s = scale
    sign = direction
    cx = 120
    x = cx + sign * (width/2 - 5) + centre
    y = 136 - height * (.54 if name == "charizard" else .565)
    reach = min(1, u*5, (1-u)*6)
    phase = u * math.tau

    def line(points, color, size):
        c.create_line(*(round(v*s) for xy in points for v in xy), fill=color,
                      width=max(1, round(size*s)), capstyle="round", joinstyle="round")

    def dot(a, b, radius, color):
        c.create_oval(round((a-radius)*s), round((b-radius)*s),
                      round((a+radius)*s), round((b+radius)*s), fill=color, outline="")

    def star(a, b, radius, color):
        line([(a-radius,b), (a+radius,b)], color, 2)
        line([(a,b-radius), (a,b+radius)], color, 2)
        dot(a,b,1.8,"#fffbd9")

    if name == "squirtle":
        # Thin bright core, undulating stream and separated drops at the tip.
        path = [(x+sign*j*6*reach, y-10*math.sin(j*.23)*reach
                 + 1.6*math.sin(j*.8-phase*4)) for j in range(13)]
        for color, size in (("#1557b6",8), ("#29cafa",6), ("#defeff",2)):
            line(path, color, size)
        for j in range(9):
            a = (u*3+j/9) % 1
            px = path[-1][0] + sign*(a*10-3)
            py = path[-1][1] + math.sin(j*13)*a*19 + 8*a*a
            dot(px, py, 3-a, "#50d9ff")
            dot(px, py-1, 1, "#f3ffff")
    elif name == "charizard":
        for j in range(15, -1, -1):
            a = j/15
            px = x + sign*a*55*reach
            py = y - a*a*12 + 3*a*math.sin(j*1.4-phase*6)
            radius = 3 + reach*a*(10+3*math.sin(j-phase*6))
            for f, color in ((1,"#d53718"),(.76,"#ff8120"),(.43,"#ffeb62")):
                dot(px,py,radius*f,color)
        for j in range(7):
            a = (u*3+j*.15) % 1
            dot(x+sign*(30+j*5)*reach, y-7-31*a, 2.3-a, "#ffbd30")
    elif name == "pikachu":
        for side in (-1,1):
            a = cx + side*49
            p = [(a+side*17,13), (a-side*5,51), (a+side*12,47),
                 (a-side*9,83), (a+side*6,77), (a-side*14,119)]
            p = [(px+4*math.sin(phase*4+i*5),py) for i,(px,py) in enumerate(p)]
            line(p,"#b66b16",9)
            line(p,"#ffdd13",7)
            line(p,"#fffdd0",3)
            star(*p[-1], 6, "#ffe634")
    elif name == "bulbasaur":
        for j in range(8):
            a = (u*1.6+j/8) % 1
            px = cx + sign*(99*a-10)
            py = 91 - (23+j*4)*math.sin(a*math.pi) + a*16
            dx,dy = 8*math.cos(a*13),8*math.sin(a*13)
            line([(px-dx,py-dy),(px-dy*.38,py+dx*.38),(px+dx,py+dy)],"#18714f",5)
            line([(px-dx,py-dy),(px+dx,py+dy)],"#b5f64d",3)
    elif name == "eevee":
        for j in range(3):
            a = (u*2+j/3) % 1
            points = [(cx-sign*(29+24*a+17*math.sin(i*.32)), 123-i*6-15*a)
                      for i in range(11)]
            line(points,("#e29a51","#ffe3a9","#fff4d0")[j],4-2*a)
            star(*points[-1], 5, "#ffc552")
    elif name == "jigglypuff":
        for j in range(6):
            a = (u*1.35+j/6) % 1
            px = cx + (-1)**j * (27 + a*46 + 6*math.sin(phase*2+j))
            py = 103-76*a
            color = ("#ff71ac","#84e6fe","#c79afa")[j%3]
            for ink, size in (("#512656",5),(color,3)):
                line([(px,py),(px,py-15),(px+7,py-11)],ink,size)
                dot(px-3,py, size+1,ink)

