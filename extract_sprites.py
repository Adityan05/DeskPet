#!/usr/bin/env python3
"""Pull the transparent sprite frames out of the saved "Tabby sprite set" HTML page.

Usage:  python3 extract_sprites.py "/path/to/Tabby cat pixel sprites - Tabby sprite set.html"

Writes PNGs into ./sprites next to this script. Only needs the standard library.
"""
import base64
import gzip
import json
import os
import re
import sys

# alt text on the page -> file names we use (in page order when an alt repeats)
NAMES = {
    "Front": ["front"],
    "Stare": ["stare"],
    "Slow blink": ["blink"],
    "Tail flick": ["tail_flick"],
    "Back": ["back"],
    "Side left": ["sit_left"],
    "Side right": ["sit_right"],
    "Loaf": ["loaf"],
    "Lick": ["lick_0", "lick_1"],
    "Wipe": ["wipe"],
    "Frame 1": ["walk_0"],
    "Frame 2": ["walk_1"],
    "Frame 3": ["walk_2"],
    "Frame 4": ["walk_3"],
}


def script_block(html, kind):
    m = re.search(r'<script type="__bundler/%s"[^>]*>(.*?)</script>' % kind, html, re.S)
    if not m:
        sys.exit("Could not find the %s block: is this the right HTML file?" % kind)
    return m.group(1)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    html = open(sys.argv[1], encoding="utf-8").read()
    manifest = json.loads(script_block(html, "manifest"))
    template = script_block(html, "template")
    if template.strip().startswith('"'):
        template = json.loads(template)

    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sprites")
    os.makedirs(out_dir, exist_ok=True)

    # walk the <img> tags in page order so repeated alts ("Lick") keep their order
    used = {k: 0 for k in NAMES}
    written = []
    for m in re.finditer(r'<img src=\\?"([0-9a-f-]{36})\\?"[^>]*?alt=\\?"([^"\\]*)', template):
        uid, alt = m.group(1), m.group(2)
        entry = manifest.get(uid)
        if alt not in NAMES or not entry or entry["mime"] != "image/png":
            continue
        if used[alt] >= len(NAMES[alt]):
            continue
        name = NAMES[alt][used[alt]]
        used[alt] += 1
        data = base64.b64decode(entry["data"])
        if entry.get("compressed"):
            data = gzip.decompress(data)
        with open(os.path.join(out_dir, name + ".png"), "wb") as f:
            f.write(data)
        written.append(name)

    missing = [n for names in NAMES.values() for n in names if n not in written]
    print("Wrote %d frames to %s" % (len(written), out_dir))
    if missing:
        sys.exit("Missing frames: " + ", ".join(missing))
    slice_extra_strip(out_dir)


# The second sprite strip (chewing paper + eating from a bowl): nine 96x80 frames in a row.
EXTRA_STRIP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images", "extra_sprites_strip.png")
EXTRA_NAMES = ["chew_0", "chew_1", "chew_2",
               "eat_r_0", "eat_r_1", "eat_r_2", "eat_l_0", "eat_l_1", "eat_l_2"]


def slice_extra_strip(out_dir):
    if not os.path.exists(EXTRA_STRIP):
        print("No %s, so skipping the eating/chewing frames." % EXTRA_STRIP)
        return
    import cairo
    strip = cairo.ImageSurface.create_from_png(EXTRA_STRIP)
    w, h = strip.get_width() // len(EXTRA_NAMES), strip.get_height()
    for i, name in enumerate(EXTRA_NAMES):
        frame = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        cr = cairo.Context(frame)
        cr.set_source_surface(strip, -i * w, 0)
        cr.paint()
        frame.write_to_png(os.path.join(out_dir, name + ".png"))
    print("Wrote %d eating/chewing frames to %s" % (len(EXTRA_NAMES), out_dir))


if __name__ == "__main__":
    main()
