# Desktop Pets 🐾

Pixel-art companions that live along the bottom of your screen: **Squirtle**,
**Pikachu**, **Charizard**, **Bulbasaur**, **Eevee**, **Jigglypuff** and the
**original tabby cat**.

![Desktop Pets lineup: Squirtle, Pikachu, Charizard, Bulbasaur, Eevee, Jigglypuff and the original cat](images/pets_lineup.png)

The main app is for **Windows 10/11** (Python, Tkinter and Pillow). It walks along
the taskbar, can be petted, picked up and dropped, and can perch and walk on top of
your open windows. Each Pokémon has its own ability animation with an optional sound
effect, and Charizard sometimes takes off for a short flight. The original
Linux/X11 tabby cat is still included, unchanged.

- [Highlights](#highlights)
- [Pets and abilities](#pets-and-abilities)
- [Quick start on Windows](#quick-start-on-windows)
- [Controls](#controls)
- [Project structure](#project-structure)
- [Original Linux cat](#original-linux-cat)
- [Contributing](#contributing)
- [Attribution, terms and reuse](#attribution-terms-and-reuse)

## Highlights

- **Seven selectable pets** — six Pokémon-style pets plus the original cat. Squirtle
  is the default; the choice is remembered between runs.
- **Daily desktop life** — walking, sitting, grooming (original cat), napping,
  staring at the mouse, moods, tantrums, petting and dragging.
- **Abilities on demand or randomly** — Water Gun, Thunderbolt, Flamethrower, Razor
  Leaf, Tail Whip, Sing or the cat's Scratch. Effects are drawn on a small
  click-through overlay around the pet, never on a full-screen window.
- **Optional sound** — off by default; toggle it from the right-click menu. The WAV
  cues are original synthetic effects, not game recordings or official cries.
- **Charizard flight** — Charizard periodically hops, glides above the taskbar and
  lands again. You can also trigger it from the menu.
- **Climb on windows** — drop the pet onto an open window's top edge and it walks,
  naps and rides along on top of that window.
- **Sizes** — 1×, 1.5×, 2× and 3× with crisp nearest-neighbour pixel scaling.
- **Tray icon and startup** — hide/show the pet from the system tray, and optionally
  start it automatically when you log in.
- **Open source** — the project code is [MIT licensed](LICENSE); pull requests,
  forks and your own versions are welcome.
- **Local and lightweight** — no network access or account needed. During manual use
  it used about 27 MB at idle in Task Manager, and roughly 32–39 MB while active
  (not a formal benchmark).

## Pets and abilities

| Pet | Ability | Ability animation | Notes |
|---|---|---|---|
| **Squirtle** (default) | Water Gun | `Shoot` | Stream and droplets |
| **Pikachu** | Thunderbolt | `Shock` | Electric bolts on both sides |
| **Charizard** | Flamethrower | `Shoot` | Also has **Fly** |
| **Bulbasaur** | Razor Leaf | `Shoot` | Flying leaves |
| **Eevee** | Tail Whip | `TailWhip` | Tail streaks and sparkles |
| **Jigglypuff** | Sing | `Shoot` (front row) | Floating music notes |
| **Original cat** | Scratch | Original cat sheets | Claw marks on screen |

- **Random abilities:** a free pet plays its ability after 12–28 seconds, then every
  28–60 seconds while it is idle on the taskbar. Abilities pause while the pet is
  dragged, falling, following the mouse, busy, hidden, or already casting/flying.
- **Manual abilities:** right-click the pet and choose its ability name (or **Fly**
  for Charizard). The entry is disabled while the pet is held or falling.
- **Sound:** right-click → **Sound** enables the cues and saves the choice. A cast's
  cue plays in time with its effect; turning sound off stops playback.
- **Charizard flight:** automatically every 38–85 seconds (first after 16–36 s) when
  Charizard is free on the taskbar, or immediately with **Fly**. A flight lasts
  5.4 seconds and lifts the pet up to about 51 logical pixels. It reuses the stock
  `Hop`, `Charge` and `Swing` animations; there is no dedicated flight loop in the
  source sprite pack.

## Quick start on Windows

**Requirements:** Windows 10 or 11 and Python 3.7+ from
[python.org](https://www.python.org/downloads/). Tick **"Add python.exe to PATH"**
during installation; leave **tcl/tk and IDLE** ticked (it is on by default).
**Pillow** is required; **pystray** is optional (only for the tray icon).

### Try it without installing

Open a terminal in `windows\`:

```bat
python -m pip install pillow pystray
python desktop_cat.py
```

Squirtle appears above the taskbar. Right-click it to switch pets, try abilities or
change the size. Press `Ctrl+C` in the terminal to stop it. This does not enable
start-at-login.

To preview the mood timers quickly, use demo mode (moods after 20/40/60 seconds):

```bat
set DESKTOP_CAT_IMPATIENT=1 && python desktop_cat.py
```

### Install as an app (Start Menu shortcut + optional start at login)

Quit any copy that is already running, then open `windows\` and double-click
**`install.bat`**. It:

- checks Python, Tkinter, Pillow and pystray (installing either package with `pip`
  if missing),
- creates a **Desktop Cat** shortcut in the Start Menu that launches with
  `pythonw.exe` (no console window),
- adds `DesktopCat` under `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` so
  the pet starts when you log in,
- launches the pet.

You can also untick **Start at login** in the right-click menu later. To remove the
shortcut, startup entry and generated icon, quit the pet and run:

```bat
install.bat --uninstall
```

Settings in `%APPDATA%\desktop-cat\config.json` are kept. If you move the project
folder, run `install.bat` again from the new location. Only one instance runs at a
time.

## Controls

| Input | Action |
|---|---|
| **Left-click** | Pet the pet (heart). A furious cat first turns its back; pet again to make up. |
| **Drag** | Pick the pet up and drop it. Dropping over a window can land on it. |
| **Double-click** | Follow the mouse pointer for about 20 seconds. |
| **Right-click** | Open the menu (pets, abilities, flight, sound, mood, feeding, tricks, size, climbing, startup, quit). |
| **Tray icon** | Left-click to show/hide; right-click for **Feed** and **Quit** (requires `pystray`). |

The right-click menu includes: **Pet / <current>** (Squirtle, Pikachu, Charizard,
Bulbasaur, Eevee, Jigglypuff, Original cat), the current pet's **ability**,
**Fly** (Charizard only), **Sound**, **Mood**, **Give attention**, **Feed**,
**Follow me**, **Sit**, **Groom** (original cat only), **Nap**, **Go for a walk**,
**Size** (1×, 1.5×, 2×, 3×), **Climb on windows**, **Start at login**, **Hide** and
**Quit**.

- **Size:** each pet has its own logical canvas so wide poses are not cut off
  (Squirtle 104×100, Pikachu 106×100, Charizard 168×128, the others and the original
  cat 96×100 at 1×), multiplied by the selected size. Changing pet or size keeps the
  pet centred with its feet in place.
- **Climb on windows:** enabled by default on Windows. Drag the pet and drop it over
  an open window; it falls and lands on the window's top edge, then walks, sits or
  naps along it. The pet rides along when the window moves, and falls if the window
  is closed, minimised, covered or too small. It does not land on maximised or
  fullscreen windows. Turning **Climb on windows** off drops it back to the taskbar.
  Charizard cannot fly while perched on a window.
- **Moods and tantrums:** ignoring the pet for 5, 10 or 15 minutes makes it annoyed,
  angry or furious. It marches over, glares, chews paper or scratches the screen.
  Petting, feeding or picking it up resets its mood. Tantrums stop counting if the
  mouse has not moved for 3 minutes. For Pokémon, `scratch`/`chew` demands are
  answered with the pet's own ability instead of claw marks.
- **Hiding:** while hidden in the tray, the pet stops updating, sound stops and its
  mood does not worsen.
- **Settings:** stored in `%APPDATA%\desktop-cat\config.json` (`x`, `scale`, `climb`,
  `pet`, `sound`). `scale` accepts `1`, `1.5`, `2` or `3`; the file is saved on quit
  and every 30 seconds.

## Project structure

```text
desktopPet/
├─ windows/                 Windows app (Windows 10/11)
│  ├─ desktop_cat.py        Main app: Tkinter window, behaviour, menu, installation
│  ├─ pet_art.py            Pokémon sprite player, canvases, effects, flight curve, WAV playback
│  ├─ pets/                 Local sprite sheets, frames.json, credits.txt and synthetic WAV cues
│  ├─ install.bat           Installs deps, Start Menu shortcut and start-at-login
│  ├─ README.md             Windows setup, usage, differences and troubleshooting
│  └─ PETS.md               Detailed pet/ability docs, asset hashes, credits, terms and checks
├─ sprites/                 Original tabby cat sprites (24 PNG frames)
├─ images/                  Preview GIFs and the pets lineup banner
├─ cat.py                   Original Linux/X11 Desktop Cat (GTK 3 + Cairo)
├─ LINUX.md                 Original Linux cat documentation
├─ LICENSE                  MIT License for the project code and docs
├─ CONTRIBUTING.md          How to report issues, fork and open pull requests
├─ THIRD_PARTY_NOTICES.md   Terms for Pokémon sprites and original cat art
├─ install.sh               Linux installer / uninstaller
├─ extract_sprites.py       One-time extractor for the original cat sprite sheet
└─ README.md                This file
```

More documentation:

- [`windows/README.md`](windows/README.md) — Windows setup, controls, differences from
  Linux and troubleshooting.
- [`windows/PETS.md`](windows/PETS.md) — full ability/flight/sound details, source
  ZIP hashes, attribution, licence/IP notes and verification notes.
- [`LINUX.md`](LINUX.md) — the original Linux tabby cat guide.
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — development setup, testing and PR guidance.
- [`LICENSE`](LICENSE) — MIT License.
- [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) — third-party sprite and asset
  terms.

## Original Linux cat

The original `cat.py` is still included for Linux (X11, GTK 3 + Cairo). It is
cat-only, with walking, grooming, napping, staring, tantrums, window climbing, tray
icon and its own installer. It requires an X11/Xorg session with compositing
enabled; it does not work under Wayland.

```bash
python3 cat.py              # try it
bash install.sh             # app-menu entry + start at login
bash install.sh --uninstall # remove them
```

<p align="center">
  <img src="images/walk_right.gif" alt="Original tabby cat walking right" width="220">
  <img src="images/groom.gif" alt="Original tabby cat grooming" width="160">
</p>

See [`LINUX.md`](LINUX.md) for requirements, setup, behaviour, how it works and
troubleshooting.

## Contributing

Pull requests, forks and your own versions are welcome — no permission or CLA needed.
By opening a PR you agree that your contributions to the code and docs are released
under the [MIT License](LICENSE). See [`CONTRIBUTING.md`](CONTRIBUTING.md) for
development setup, manual checks and PR tips.

If your fork or version redistributes the Pokémon sheets, keep their credit files and
non-commercial terms (below). For a rights-clean version, remove `windows/pets/` or
replace them with your own art.

## Attribution, terms and reuse

**Please read this before sharing, redistributing or publishing the repository.**

### Pokémon sprites

The Pokémon sheets in `windows/pets/` come from **PMD SpriteCollab**:

- Site: <https://sprites.pmdcollab.org/>
- Repository: <https://github.com/PMDCollab/SpriteCollab>
- Terms: contributors permit copying, redistribution, remixing and building on the
  material for **non-commercial** use with **appropriate credit**, under
  **CC BY-NC 4.0** (<https://creativecommons.org/licenses/by-nc/4.0/>).

Keep the per-pet `credits.txt` files with the sheets. Summary of credits:

- **CHUNSOFT** — base animation sets on all six Pokémon (from the source credit
  files).
- **Emboarger** (Discord ID `237286997645983744`) — additional Charizard animations
  including `Charge`, `Hop`, `Sleep`, `Shoot` and `Swing`.
- **JFain** (Discord ID `702275233125630042`) — additional Jigglypuff animations
  including `Eat`, `EventSleep`, `Wake` and others.

`windows/PETS.md` lists the exact source ZIP SHA-256 hashes, copied sheets and full
credit lines; `windows/pets/<name>/credits.txt` has the original credit text.

### Pokémon IP

The sprites depict Pokémon characters, whose names and designs are intellectual
property of Nintendo / Creatures Inc. / GAME FREAK inc. / The Pokémon Company.
SpriteCollab's CC BY-NC licence comes from its contributors and does not grant
rights to the franchise. This is a **non-commercial fan project** and is not
affiliated with or endorsed by The Pokémon Company. Pokémon Support's article
["Can I use Pokémon images or materials?"](https://support.pokemon.com/hc/en-us/articles/360000634094-Can-I-use-Pok%C3%A9mon-images-or-materials)
asks people not to use the company's intellectual property in projects. Use and
share the Pokémon assets at your own discretion; to get a rights-clean build, remove
`windows/pets/` (the original cat remains selectable and works on its own).

### Sounds

All `windows/pets/*.wav` files are **original synthetic sound effects generated for
this project**. They are not recordings from the games, anime or films and are not
official Pokémon cries.

### Project code and license

The original project code (`cat.py`, `windows/desktop_cat.py`, `windows/pet_art.py`,
`install.bat`, `install.sh`, `extract_sprites.py`), documentation and original
synthetic sound effects are released under the [MIT License](LICENSE)
(© 2026 desktopPet contributors). You may use, copy, modify, merge, publish, fork,
sublicense and sell copies of them, including for your own version, as long as the
MIT copyright and permission notice is included.

This does **not** relicense third-party assets:

- **Pokémon sprite sheets** in `windows/pets/` remain under SpriteCollab's
  CC BY-NC 4.0 terms and the Pokémon IP caveats above. Remove `windows/pets/` if you
  need a rights-clean build.
- **Original tabby cat art** in `sprites/` and preview images in `images/` came from
  the original Desktop Cat project without a separate recorded licence; check the
  original sprite source's terms before reusing that art outside this project.
  `images/pets_lineup.png` also contains Pokémon sprites.

See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) and
[`windows/PETS.md`](windows/PETS.md) for the complete third-party details.
