# Desktop Pets for Windows

`windows/desktop_cat.py` still runs the original pixel-art tabby cat, but it is no
longer the only pet. Squirtle is shown on first run, and the right-click menu can
switch between six Pokémon-style pets and the original cat. Each pet has a random
ability animation and (optionally) a sound cue; Charizard sometimes flies along the
taskbar.

> **Status:** the app has been launched and used manually on Windows with Python 3.13
> and ran correctly; the assets, timing data and frame layout were checked
> statically. There is no automated runtime test suite — see
> [Verification and limitations](#verification-and-limitations).

> **License and contributing:** project code and docs are MIT-licensed (see
> [`../LICENSE`](../LICENSE)); pull requests and forks are welcome (see
> [`../CONTRIBUTING.md`](../CONTRIBUTING.md)). The Pokémon sprite sheets remain under
> SpriteCollab's CC BY-NC 4.0 terms; see
> [`../THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md).

## Pets and abilities

| Menu name | Id | Ability (right-click menu label) | Source animation used | Sound file |
|---|---|---|---|---|
| Squirtle (default) | `squirtle` | Water Gun | `Shoot` | `pets/squirtle.wav` |
| Pikachu | `pikachu` | Thunderbolt | `Shock` | `pets/pikachu.wav` |
| Charizard | `charizard` | Flamethrower (+ Fly) | `Shoot`; flight uses `Hop`, `Charge`, `Swing` | `pets/charizard.wav` |
| Bulbasaur | `bulbasaur` | Razor Leaf | `Shoot` | `pets/bulbasaur.wav` |
| Eevee | `eevee` | Tail Whip | `TailWhip` | `pets/eevee.wav` |
| Jigglypuff | `jigglypuff` | Sing | `Shoot` | `pets/jigglypuff.wav` |
| Original cat | `cat` | Scratch (claw marks on screen) | original `../sprites` sheets | `pets/cat.wav` |

- **Choosing a pet:** right-click the pet -> **Pet / <name>** -> pick one. The choice
  is saved in `%APPDATA%\desktop-cat\config.json` as `"pet"`. An unknown or missing
  value falls back to `squirtle`.
- **Automatic abilities:** free pets play their ability on a random timer: first after
  12-28 s, then every 28-60 s. Abilities are not started while the pet is being
  dragged, falling, following the mouse, walking over to answer a tantrum, hidden, or
  already doing an ability or flight.
- **Manual abilities:** right-click -> the ability name. It is disabled while the pet
  is held or falling. The menu entry is always the selected pet's ability (for the
  original cat that is **Scratch**). Pokémon answer `"scratch"`/`"chew"` tantrum
  demands with their own ability instead of the cat's claw scratch.
- **Ability length:** `CAST = 2.25` s. The pet plays its pose animation for the whole
  cast; the procedural effect (water, lightning, fire, leaves, tail streaks, music
  notes) is drawn over a small click-through overlay from 20% to 88% of the cast.
  The overlay is one pet-sized rectangle, never a full-screen window.
- **Sound:** off by default. Right-click -> **Sound** toggles it and the setting is
  saved as `"sound": true/false`. Turning it on plays a preview cue; turning it off
  stops any cue that is playing. A cast's cue starts at 20% of the animation, in time
  with the effect. Hide and pet switching also stop playback. See
  [Sounds](#sounds) for what the WAVs are.

### Charizard flight

- Charizard flies automatically every 38-85 s (first flight after 16-36 s) when it is
  free: not perched on a window, not following, not being dragged, and not in a busy
  state. Right-click -> **Fly** starts a flight immediately.
- A flight lasts `FLIGHT = 5.4` s. The window lifts smoothly up to about 51 logical
  pixels (multiplied by the size setting) and comes back down to the same
  taskbar floor, moving sideways and turning at the work-area edges like walking.
- Poses: `Hop` for take-off (first 0.6 s) and landing (last 0.5 s), `Charge` for
  cruising, and `Swing` from 2.1-3.0 s for a wing beat. **There is no dedicated
  Charizard flight loop in the source pack**; `Hop`/`Charge`/`Swing` are stock
  animations reused for this. It is a short hop-and-glide effect, not a full flying
  cycle.
- Flight is disabled while Charizard is perched on a window. The **Fly** menu item is
  disabled there.

## Controls

Same controls as the original cat, plus the pet and sound entries:

| Input | Action |
|---|---|
| Left-click | Pet the pet (heart). While furious, the first click only makes it turn its back; pet again to make up. |
| Drag | Pick up and drop. Dropping over a window can land on it. |
| Double-click | Follow the mouse pointer for about 20 s. |
| Right-click | Open the pet menu (below). |

Right-click menu, top to bottom:

1. **Pet / <current>** submenu - choose any pet in the table above.
2. **<ability name>** - play this pet's ability now.
3. **Fly** - Charizard only; disabled while perched.
4. **Sound** - check toggle for the local sound cues.
5. **Mood: ...** - read-only mood display.
6. **Give attention** - resets the mood and pets.
7. **Feed** - eating animation (or the front idle pose for Charizard, which has no
   `Eat` sheet).
8. **Follow me** - check toggle.
9. **Sit**, **Groom** (original cat only), **Nap**, **Go for a walk**.
10. **Size** submenu - 1x, 1.5x, 2x, 3x.
11. **Climb on windows** - check toggle (Windows).
12. **Start at login** - check toggle (writes/removes the `DesktopCat` value under
    `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`).
13. **Hide (tray icon brings it back)** - only when the tray icon exists.
14. **Quit**.

Tray icon (needs `pystray`): click to show/hide, right-click for **Feed** and
**Quit**. While hidden, the pet stops updating, sound stops, and moods do not worsen.
The tray icon uses the pet's front idle frame and is updated when the pet changes.

Settings are stored in `%APPDATA%\desktop-cat\config.json` (`x`, `scale`, `climb`,
`pet`, `sound`). The position is saved on quit and every 30 s; `x` is the window's
left edge, so changing pet or size keeps the window's centre and bottom edge (where
the pet's feet sit) in place while the session is running. `scale` accepts `1`, `1.5`,
`2` or `3`; any other value falls back to the display-based default.

## Window, placement and sprites

- The original cat keeps its 96x100 logical window and is pixel-for-pixel unchanged.
  Pokémon use the same code path with a per-pet logical canvas
  (`pet_art.CANVAS`): Squirtle 104x100, Pikachu 106x100, Charizard 168x128, Bulbasaur,
  Eevee and Jigglypuff 96x100. The canvas is multiplied by the size setting. The
  larger canvases exist so the widest poses (Pikachu's electric halo, Squirtle's
  water-gun lean, Charizard's flame and `Swing` wingspan) are not cut off.
- Window setup is unchanged: borderless, always on top, `-transparentcolor` key
  colour, `WS_EX_TOOLWINDOW`; the ability overlay also gets `WS_EX_TRANSPARENT` so
  clicks pass through it. All sprites are drawn on a canvas in the same window.
- Each animation cell is kept at its original in-cell position (not trimmed to its
  own opaque bounds) and the scaled cell is centred in the window, with its lowest
  opaque row placed on the window's bottom edge. This preserves the original
  frame-to-frame motion inside walk cycles. The `Idle`, `Walk` and `Charge` rows add
  back the original vertical bounce so the lowest foot in a cycle is the one on the
  floor.
- The pet still walks on the work-area floor (just above the taskbar). Walking range
  is clamped to the monitor's work area, and the pet rides/follows perched windows as
  before. Climbing code is unchanged.
- The original cat's sprites in `../sprites` and the Linux app files (`../cat.py`,
  `../install.sh`) were not changed. Original Linux cat documentation lives in
  `../LINUX.md`. `cat.ico` is still generated from `../sprites/front.png` by
  `install.bat`.

## Dependencies and running

- **Tkinter** (ships with python.org Python), **Pillow** (required, `import PIL`),
  **pystray** (optional tray icon; the app still runs without it).
- Sound uses the Windows built-in `winsound` module; no extra package or audio file
  format support is needed.
- The app itself makes no network requests; everything is read from local files.

```bat
python -m pip install pillow pystray
python windows\desktop_cat.py
```

`DESKTOP_CAT_IMPATIENT=1` shortens mood timers for a demo. `--install` and
`--uninstall` are unchanged from the original cat:

- `install.bat` / `--install` installs Pillow and pystray with `pip` if needed,
  creates a **Desktop Cat** Start Menu shortcut, writes the `DesktopCat` autostart
  value, and launches the app with `pythonw.exe`. **It enables start-at-login.**
- `--uninstall` removes the shortcut and the autostart value; settings and files
  remain.

## Files in this folder

| Path | Purpose |
|---|---|
| `desktop_cat.py` | Original cat port plus pet selection, ability/flight/sound integration. |
| `pet_art.py` | Sprite-sheet player (`Player`), per-pet canvas table, `lift()` flight curve, `draw_move()` procedural effects and `sound()`. |
| `pets/<id>/<Sheet>.png` | Local SpriteCollab sheets copied unmodified from the source ZIPs. |
| `pets/<id>/frames.json` | Frame size and per-frame durations for each copied sheet, taken from the ZIP's `AnimData.xml`. |
| `pets/<id>/credits.txt` | Original credit lines for that pet, preserved from the source pack. |
| `pets/<id>.wav` | Original synthetic sound cue for that pet (see below). |
| `PETS.md` | This file: controls, sources, terms and limitations. |
| `README.md` | Windows setup and troubleshooting; points here for pets/abilities. |
| `install.bat`, `cat.ico` | Unchanged installer and generated Start Menu icon. `cat.ico` is not in the repo by default. |

## Sources, attribution and terms

### SpriteCollab sprites

The Pokémon sheets come from **PMD SpriteCollab**:

- Site: <https://sprites.pmdcollab.org/>
- Repository: <https://github.com/PMDCollab/SpriteCollab>
- Use policy in its README: contributors permit copying, redistribution, remixing and
  building on the material for **non-commercial** use with **appropriate credit**,
  under **CC BY-NC 4.0** (<https://creativecommons.org/licenses/by-nc/4.0/>).
- License file: <https://github.com/PMDCollab/SpriteCollab/blob/master/LICENSE.md>

Local source ZIPs (in `C:\Users\raimn\Downloads\` at the time of the work):

| Source ZIP | SHA-256 |
|---|---|
| `squirtle-sprites.zip` | `85344D038CDFF36A3ABD14919A3C55B3CBA54E9565B7EF0DBFAA77B455CD9A4B` |
| `pikachu-sprites.zip` | `A5851301D1BD09380B43DDB32158884D4A7CDB314DC2EFD0F5246CCCF3FADEE4` |
| `charizard-sprites.zip` | `4D7BF2563BF7DADEFC3BAC1219E955698F0D9F548E7CA15D1721AAB2FAE11B2D` |
| `bulbasaur-sprites.zip` | `51CA9611CE0EF6D4E818F7E280573FA82D4A8C7B23DDE7207ECD679CC1E3444E` |
| `eevee-sprites.zip` | `743EC7BCA815B0EE0A3160CF131553E16F2C6A7C485AA6B23530C4883CE5762C` |
| `jigglypuff-sprites.zip` | `74105D1BB46C71CC90FEEF622F623CB6D974975FFD618298F8D37E9637C92E86` |

Each copied PNG was checked to have the same SHA-256 as the matching
`<Sheet>-Anim.png` entry inside its ZIP. The clips used per pet are:

| Pet | Sheets copied |
|---|---|
| Squirtle | `Idle`, `Walk`, `Sleep`, `Eat`, `Shoot` |
| Pikachu | `Idle`, `Walk`, `Sleep`, `Eat`, `Shock` |
| Charizard | `Idle`, `Walk`, `Sleep`, `Shoot`, `Hop`, `Charge`, `Swing` |
| Bulbasaur | `Idle`, `Walk`, `Sleep`, `Eat`, `Shoot` |
| Eevee | `Idle`, `Walk`, `Sleep`, `Eat`, `TailWhip` |
| Jigglypuff | `Idle`, `Walk`, `Sleep`, `Eat`, `Shoot` |

`frames.json` holds `[frame_width, frame_height, [durations...]]` and was checked
against the corresponding `<Anim>` entries in each ZIP's `AnimData.xml`. Rows used
are the standard 8-direction order: row 0 faces the viewer, row 2 faces right, row 4
shows the back, row 6 faces left. Jigglypuff's `Shoot` (`Sing`) uses the front row 0.

### Credits recorded

`pets/<id>/credits.txt` contains the original credit lines (timestamp, contributor,
license/status field, animations). Summary:

- **CHUNSOFT** is credited on all six pets (2020-10-07 lines, "Unspecified" license
  field) for the base animation sets.
- **Charizard** additionally credits Discord ID `<@!237286997645983744>`
  (recorded as **Emboarger** in SpriteCollab's `credit_names.txt`) for
  `PMDCollab_1` work on `Charge, Double, Faint, Hop, Hurt, Rotate, Shoot, Sleep,
  Strike, Swing` and a `Faint` revision.
- **Jigglypuff** additionally credits Discord ID `<@!702275233125630042>`
  (recorded as **JFain** in SpriteCollab's `credit_names.txt`) for
  `CC_BY-NC_4` work on `EventSleep, Wake, Eat, Tumble, Pose, Pull, Pain, Float,
  DeepBreath, Nod, Sit, LookUp, Sink, Trip, Laying, LeapForth, Head, Cringe,
  LostBalance, TumbleBack, HitGround, Faint` and a `Nod` revision.
- Squirtle, Pikachu, Bulbasaur and Eevee only have the CHUNSOFT line locally.

Keep those `credits.txt` files with the sheets if you redistribute them, and cite
SpriteCollab. Attribution alone is not a license to the Pokémon franchise (below).

### Pokémon rights

The sprites depict Pokémon characters. Those characters, names and designs are
intellectual property of Nintendo / Creatures Inc. / GAME FREAK inc. / The Pokémon
Company. SpriteCollab's CC BY-NC terms come from its contributors and do not grant
rights to the franchise itself. Pokémon Support's article
"Can I use Pokémon images or materials?" (<https://support.pokemon.com/hc/en-us/articles/360000634094-Can-I-use-Pok%C3%A9mon-images-or-materials>)
states that it does not review such requests and asks people not to use the
intellectual property in or associate it with their projects. Treat this as a
**non-commercial fan project with unresolved legal risk**; do not sell or redistribute
it as an official Pokémon product, and remove the Pokémon assets if you need a
rights-clean build (the original cat remains available).

### Sounds

All `pets/*.wav` files are **original synthetic sound effects generated locally for
this project**. They are not recordings from the games, anime or films, and they are
not authentic Pokémon cries.

Authentic cries from <https://github.com/PokeAPI/cries> were considered and **not
used**: that repository's `LICENSE` says the audio files are "Copyright The Pokémon
Company" even though the repository text is CC0. The WAVs here are mono, 16-bit PCM,
22,050 Hz: Squirtle 1.03 s, Pikachu 1.03 s, Charizard 1.03 s, Bulbasaur 1.03 s,
Eevee 0.81 s, Jigglypuff 1.38 s, cat 0.37 s. Playback uses `winsound.PlaySound` with
`SND_FILENAME | SND_ASYNC | SND_NODEFAULT`; `None` stops the cue.

## Verification and limitations

**Manual run (Windows, Python 3.13):** `python desktop_cat.py` was launched and used;
the pet rendered and behaved correctly in normal use. Task Manager showed about 27 MB
at idle, and a later PowerShell check while the app was active showed about 39 MB
working set / 32 MB private memory. These are single observations, not a benchmark.

**Static checks:**

- `python -m py_compile windows/desktop_cat.py windows/pet_art.py` passed (syntax).
- PNG SHA-256 values match the source ZIP `-Anim.png` entries; all 32 copied sheets
  parse as 8-bit RGBA PNGs; `frames.json` dimensions and durations match
  `AnimData.xml`.
- 1,248 sprite cells were decoded and their opaque bounds measured. An exact Pillow
  layout check of every row/frame used by `Player.pose` (1,520 placed frames across
  1x, 1.5x, 2x and 3x) found zero clipping against the per-pet canvases. Pikachu's
  canvas is 106x100 so its wider halo fits at all sizes; Charizard's flame reach is
  55 logical pixels so the tip stays inside the 240x136 ability overlay. The overlay
  effect extents fit that overlay for every pet.
- Rows 0/2/4/6 of four sheets were rendered to a contact sheet and visually checked:
  front, right, back, left. Ability rows were also inspected visually against the
  windup/loop/recovery frame ranges used by `Player.pose`.
- A pose-grid check across states, facings and timestamps found no out-of-range
  row/frame selections, including Charizard flight and ability casts.
- WAV headers are valid 22,050 Hz mono 16-bit PCM with non-zero samples.

**Not covered by automated tests:** `install.bat` / `--install` / `--uninstall`,
autostart registry writes, tray icon creation, `winsound` playback, DWM transparency
and click-through edge cases, and rendering of the ability overlay and flight lift on
every display scaling. These need manual checking on the target machine. Manual use
also confirmed that the default pet runs correctly; every pet/ability, sound and
installer path has not been recorded as individually tested.

**Memory:** the goal was about 20-30 MB of RAM. Observed use was about 27 MB at idle
in Task Manager and roughly 32-39 MB while active; no formal benchmark was done.
Contributors are the cached scaled sprite photos (at most 14 per pet), one loaded
sheet at a time, Tk's own overhead, and (when installed) pystray.
