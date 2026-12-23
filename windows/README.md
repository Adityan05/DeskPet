# Desktop Pets for Windows

This folder is the Windows version of Desktop Cat. It still runs the original
pixel-art tabby cat (using the shared `../sprites` folder), and it now also includes
six selectable Pokémon-style pets: **Squirtle (the default)**, Pikachu, Charizard,
Bulbasaur, Eevee and Jigglypuff. Each has an ability animation that plays on its own
and from the right-click menu, an optional sound effect, and (for Charizard) an
occasional flight above the taskbar.

The original cat remains available under **Pet -> Original cat** with all of its old
behaviour: walking, sitting, grooming, napping, staring at the mouse, tantrums,
climbing on windows, and the tray icon. Nothing in the Linux files (`../cat.py`,
`../install.sh`) was changed.

**Full details — controls, pet/ability list, flight, sound, sources, attribution,
licence terms and limitations — are in [`PETS.md`](PETS.md).** Please read the
licence/IP notes there before sharing the Pokémon assets.

> **Status:** the app has been launched and used manually on Windows with Python 3.13,
> where it ran and rendered correctly. Asset integrity, timing data and frame layout
> were also checked statically. There is no automated runtime test suite; see
> [Verification and limitations](PETS.md#verification-and-limitations).

> **License and contributing:** the project code and docs are MIT-licensed (see
> [`../LICENSE`](../LICENSE)); pull requests, forks and your own versions are welcome
> (see [`../CONTRIBUTING.md`](../CONTRIBUTING.md)). The Pokémon sheets in `pets/`
> remain under SpriteCollab's CC BY-NC 4.0 terms — see
> [`../THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md).

## Setting it up

**What you need:** Windows 10 or 11 and Python 3.7 or newer from
[python.org](https://www.python.org/downloads/). In the Python installer tick
**"Add python.exe to PATH"** (tcl/tk is included by default).

1. Keep this folder inside the project folder so `windows\` and `sprites\` sit side by
   side. The Pokémon sheets are already inside `windows\pets\`; nothing else needs to
   be downloaded.
2. Choose one of the two ways below.

**Try it without changing startup settings.** Open a terminal in `windows\` and run:

```bat
python -m pip install pillow pystray
python desktop_cat.py
```

`pystray` is optional (tray icon only); Pillow is required. Press `Ctrl+C` in the
terminal to stop it. Squirtle appears the first time; right-click it to choose
another pet. Demo mode (moods arrive after 20/40/60 s):

```bat
set DESKTOP_CAT_IMPATIENT=1 && python desktop_cat.py
```

**Or install it.** Double-click **`install.bat`**. It installs Pillow and pystray with
`pip` if needed, creates a **Desktop Cat** Start Menu shortcut, makes it start when
you log in (a `DesktopCat` value under
`HKCU\Software\Microsoft\Windows\CurrentVersion\Run`), and launches the app.

## Using it

| Input | What it does |
|---|---|
| Left-click | Pet it. While furious, the first click only makes it turn its back. |
| Drag | Pick it up and drop it. Drop it over a window to land on the window. |
| Double-click | Follow your mouse for about 20 seconds. |
| Right-click | Open the pet menu. |

The right-click menu has: **Pet / <current>** (choose Squirtle, Pikachu, Charizard,
Bulbasaur, Eevee, Jigglypuff or Original cat), the current pet's **ability**
(Water Gun, Thunderbolt, Flamethrower, Razor Leaf, Tail Whip, Sing or Scratch),
**Fly** (Charizard only), **Sound** (toggle), **Mood**, **Give attention**, **Feed**,
**Follow me**, **Sit**, **Groom** (original cat only), **Nap**, **Go for a walk**,
**Size** (1x/1.5x/2x/3x), **Climb on windows**, **Start at login**, **Hide** (when a tray
icon is available), and **Quit**.

- **Pets and abilities:** Squirtle is the default; the choice is remembered in
  `%APPDATA%\desktop-cat\config.json`. Abilities play randomly every 28-60 seconds
  when the pet is free (first after 12-28 s), and immediately when picked from the
  menu. The effect is drawn on a small click-through overlay around the pet, not a
  full-screen window.
- **Sound:** off by default. Tick **Sound** in the right-click menu to enable the
  short synthetic cue for that pet; untick it to stop and mute. The setting is saved.
  The WAVs are original synthetic effects, not game recordings or real Pokémon cries.
- **Charizard flight:** every 38-85 seconds (first after 16-36 s) when Charizard is
  free on the taskbar, it lifts up to about 51 logical pixels, glides for 5.4 seconds
  and comes back down. **Fly** in the menu starts it immediately. It is disabled while
  Charizard is perched on a window. The flight reuses the stock `Hop`, `Charge` and
  `Swing` animations; see `PETS.md`.
- **Size:** the per-pet window is sized so the widest pose fits (Squirtle
  104x100, Pikachu 106x100, Charizard 168x128, the others and the cat 96x100 at 1x),
  multiplied by the size setting (1x, 1.5x, 2x or 3x). Changing pet or size keeps the
  window's centre and bottom edge (the pet's feet) in place. Sprites stay crisp pixel
  art; 1.5x uses nearest-neighbour scaling without smoothing.

Same as before (see [`../LINUX.md`](../LINUX.md#playing-with-the-cat) for the
original cat): left-click to pet, drag to pick up, double-click to follow. **On top
of windows:** drag the pet and
let go above a window, and it lands on the window's top edge; it rides along if the
window moves and falls when the window is minimised, closed or covered. It never
lands on maximised or fullscreen windows. Untick **Climb on windows** to keep it on
the taskbar.

**Tray icon:** left-click the icon to show or hide the pet; right-click it for
**Feed** and **Quit**. While hidden its mood doesn't get worse and any ability/sound
stops. If you can't see the icon, click the **^** arrow next to the clock.

## Stopping and removing

| What | How |
|---|---|
| Stop | Right-click the pet or the tray icon -> **Quit** |
| Hide for a while | Click the tray icon (click again to bring the pet back) |
| Don't start at login | Right-click the pet -> untick **Start at login** |
| Remove | Quit the pet, then run `install.bat --uninstall` in a terminal in this folder |

`--uninstall` removes the Start Menu shortcut and the start-at-login value; settings
in `%APPDATA%\desktop-cat` stay. If you move the project folder, run `install.bat`
again from the new place.

## Differences from the Linux version

| | Linux (`cat.py`) | Windows (`windows/desktop_cat.py`) |
|---|---|---|
| Default pet | Original cat | Squirtle (original cat still selectable) |
| Other pets | Original cat only | Six SpriteCollab pets with abilities, optional sound and Charizard flight |
| Window toolkit | GTK 3 + Cairo | Tkinter + Pillow |
| See-through window | Compositor, per-pixel alpha | A "transparent colour" key; clicks pass through it |
| Soft sprite edges | Smooth | Hard (each pixel is either pet or not) |
| Hearts and "z"s | Fade out | Blink out |
| Scratch marks | Each fades on its own | All fade together, 25 s after the last swipe |
| Lives on | The bottom panel, every workspace | Just above the taskbar |
| Settings | `~/.config/desktop-cat/config.json` | `%APPDATA%\desktop-cat\config.json` |
| Start at login | `~/.config/autostart/desktop-cat.desktop` | Registry: `HKCU\...\CurrentVersion\Run\DesktopCat` |
| One instance at a time | Lock file | Named mutex |
| Finding windows to stand on | Wnck | `EnumWindows` + DWM frame bounds |
| Tray icon | AyatanaAppIndicator (or GTK StatusIcon) | pystray |
| Sound | None | Optional per-pet synthetic WAV cues (`winsound`) |

## Files

| Path | What it is |
|---|---|
| `desktop_cat.py` | The Windows program: original cat port plus pet selection, abilities, flight and sound toggle. |
| `pet_art.py` | Pokémon sprite player, per-pet canvas sizes, flight curve, ability effects and sound playback. |
| `pets/` | Local SpriteCollab sheets, `frames.json` timing, `credits.txt` credits, and the original synthetic `*.wav` cues. |
| `PETS.md` | Controls, pet/ability table, sources, hashes, attribution, licence/IP notes and limitations. |
| `install.bat` | Unchanged installer (`--uninstall` removes the shortcut and autostart value). |
| `cat.ico` | Start Menu icon, generated from `../sprites/front.png` during install. |

## Troubleshooting

| Problem | Fix |
|---|---|
| `install.bat` says Python wasn't found | Install Python from python.org with "Add python.exe to PATH" ticked |
| "Desktop Cat needs Pillow" | `python -m pip install pillow` |
| No tray icon | `python -m pip install pystray`, then restart the pet. Also check the **^** overflow next to the clock |
| Hid the pet and lost the tray icon | Open Task Manager, end the **pythonw.exe** task, and start Desktop Cat from the Start Menu: it starts visible |
| Dropping it on a window doesn't work | Right-click -> make sure **Climb on windows** is ticked; it won't land on maximised windows |
| Pet doesn't appear | Run `python desktop_cat.py` in a terminal in `windows\` to see the error |
| Pet is tiny on a high-resolution screen | Right-click -> Size -> 1.5x, 2x or 3x |
| Pet hides behind the taskbar after you click it | It pops back on top within 10 seconds |
| A pink box around the pet | You're not on Windows: on Linux use `../cat.py` |
| No sound | Right-click -> tick **Sound** (it is off by default), check the system volume, and note that `winsound` only works on Windows |
| Wrong or no Pokémon after updating | Right-click -> **Pet** to pick one; the selection is saved as `"pet"` in `%APPDATA%\desktop-cat\config.json` |
| Pokémon assets are missing | Keep the whole `windows\pets\` folder next to `desktop_cat.py`; `PETS.md` lists the expected sheets |
| Curious about sources or reuse | Read `PETS.md`: SpriteCollab sheets are CC BY-NC 4.0 with credits in `pets/*/credits.txt`; Pokémon IP rights remain with their owners, so this is a non-commercial fan project |
