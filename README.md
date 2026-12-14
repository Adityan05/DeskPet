# Desktop Cat 🐈

A pixel-art tabby cat that lives along the bottom of your screen on Linux Mint (Cinnamon, X11).
It walks, sits, grooms, naps, stares at your mouse, and reacts when you pet it or pick it up.
**Ignore it for too long and it gets cross:** it glares at you, eats your work, and scratches your screen.

<p align="center">
  <img src="images/walk_left.gif" alt="Cat walking left" width="240">
  <img src="images/walk_right.gif" alt="Cat walking right" width="240">
</p>
<p align="center">
  <img src="images/groom.gif" alt="Cat grooming" width="180">
  <img src="images/stare.gif" alt="Cat staring with sparkly eyes" width="160">
</p>
<p align="center"><i>Walking · Grooming · Staring at you</i></p>
<p align="center">
  <img src="images/eat.gif" alt="Cat eating from its bowl" width="200">
  <img src="images/chew_paper.gif" alt="Cat chewing your paper" width="170">
</p>
<p align="center"><i>Eating when you feed it · Eating your work when you ignore it</i></p>

---

## 0. Setting it up on a new computer

### What you need
- **Linux with an X11 session.** Linux Mint Cinnamon works out of the box. Other desktops
  (Ubuntu, Xfce, MATE, KDE) work too, as long as you log in to an **X11 / Xorg** session.
  The cat does **not** work under Wayland.
- **Desktop effects (compositing) turned on.** On Cinnamon they are on by default.
  Without them the cat appears inside a black box.
- **Python 3 with GTK 3 and Cairo bindings.** Mint already has these.

### Steps

**1. Copy the folder.** Put the whole `Cat` folder somewhere it will stay, for example
`~/Desktop/Cat` or `~/Apps/Cat`. It must include `cat.py`, `install.sh` and the
`sprites/` folder.

**2. Check you're on X11.** Run this in a terminal:

```bash
echo $XDG_SESSION_TYPE
```

It should print `x11`. If it prints `wayland`, log out, choose an X11/Xorg session
on the login screen (on Mint, "Cinnamon" rather than "Cinnamon on Wayland"),
and log back in.

**3. Install the dependencies.** You can skip this on Linux Mint, where they're
usually already installed; running it is harmless. On Ubuntu/Debian-based systems:

```bash
sudo apt install python3 python3-gi python3-gi-cairo gir1.2-gtk-3.0
```

On Fedora: `sudo dnf install python3-gobject python3-cairo gtk3`
On Arch: `sudo pacman -S python-gobject python-cairo gtk3`

**4. Try the cat once.** Open a terminal in the folder and run:

```bash
python3 cat.py
```

A cat should appear at the bottom of the screen. Press `Ctrl+C` in the terminal to stop it.

**5. Install it.** This adds "Desktop Cat" to the app menu, makes it start at every login,
and launches it now:

```bash
bash install.sh
```

That's it. To remove it later, run `bash install.sh --uninstall`.

### If the `sprites/` folder is missing
Get the original sprite page ("Tabby cat pixel sprites - Tabby sprite set.html") and run:

```bash
python3 extract_sprites.py "/path/to/Tabby cat pixel sprites - Tabby sprite set.html"
```

This recreates all 24 frame images in `sprites/`: 15 from the HTML page, plus the 9
eating/chewing frames cut from `images/extra_sprites_strip.png`. Then continue from step 4.

### Sharing it with someone
Zip the folder and send it. Leave out nothing except `__pycache__` if it exists:

```bash
cd ~/Desktop && zip -r DesktopCat.zip Cat -x "Cat/__pycache__/*"
```

They unzip it and follow the steps above.

---

## 1. Starting the cat

Only one cat runs at a time. Starting it again while it's running does nothing.

| Way | How |
|---|---|
| Automatically | It starts by itself every time you log in. |
| App menu | Open the Menu and search **Desktop Cat** (also under Amusement/Games). |
| Terminal | `python3 ~/Desktop/Cat/cat.py &` |

## 2. Stopping the cat

| Way | How |
|---|---|
| Normal | Right-click the cat and choose **Quit**. It saves its position first. |
| Terminal | `pkill -f Desktop/Cat/cat.py` (also saves its position) |
| Don't start at login | Right-click the cat and untick **Start at login**. |
| Remove completely | `bash ~/Desktop/Cat/install.sh --uninstall` stops the cat and removes the menu entry and start-at-login. The files in this folder stay. |

To install again (menu entry + start at login + launch it now):

```bash
bash ~/Desktop/Cat/install.sh
```

---

## 3. Playing with the cat

| You do | The cat does |
|---|---|
| Nothing | Walks, sits, grooms, flicks its tail, turns its back, naps (more often when tired) |
| Move the mouse near it | Sometimes stops and stares at you, with an occasional slow blink |
| Left-click | Slow blink and a heart, then looks at you for a moment |
| Left-click while it naps | Wakes up and stares |
| Drag | Picks it up; let go and it falls back down to the panel |
| Double-click | Follows your mouse along the panel for 20 seconds (double-click again to stop) |
| Right-click | Menu: Mood, Pet, Feed, Follow me, Sit, Groom, Nap, Go for a walk, Size 1×/2×/3×, Start at login, Quit |
| Right-click → **Feed** | A food bowl appears and it eats happily, then a heart |
| Ignore it for 5+ minutes | It gets cross. See "When you ignore the cat" below |

Clicks just beside the cat go through to whatever is underneath, so it never gets in your way.
It shows on every workspace.

### When you ignore the cat 😾

The cat keeps track of how long you've been **at the computer without paying it any attention**.
Attention means petting, feeding, picking it up, double-clicking or choosing something from
its menu. Its mood gets worse step by step:

| Ignored for | Mood | What it does (every 40–80 seconds) |
|---|---|---|
| 0–5 min | 😺 Happy | Normal cat life |
| 5 min | 😾 Annoyed | Marches over to below your mouse pointer, a red anger mark 💢 pops up, and it glares at you, trembling |
| 10 min | 😠 Angry | Also **eats your work**: walks over and chews a sheet of paper |
| 15 min | 🙀 Furious | Also **scratches your screen**: turns to the screen and claws at it, leaving white scratch marks that fade after 25 seconds. Too cross to nap. |

**Making up:** pet it once and all is forgiven (blink + heart). A **furious** cat sulks
with its back to you after the first pet, so **pet it a second time** to make up.
Feeding it also works.

Right-click shows its current **Mood** at the top of the menu.

The scratches are only drawn on top of the screen. Nothing underneath is touched, and you can
click straight through them.

If you haven't moved the mouse for 3 minutes, the cat assumes you're away and stops counting,
so it won't tear the place apart while you're at lunch.

**Want to see it right away?** Start it in demo mode, where the moods arrive after
20, 40 and 60 seconds instead of 5, 10 and 15 minutes:

```bash
pkill -f Desktop/Cat/cat.py; DESKTOP_CAT_IMPATIENT=1 python3 ~/Desktop/Cat/cat.py &
```

---

## 4. Technology used

Everything comes with Linux Mint. Nothing extra had to be installed.

| Piece | What it does here |
|---|---|
| **Python 3** | The language the cat is written in |
| **GTK 3** (`python3-gi`) | Creates the cat's window and handles mouse clicks |
| **Cairo** (`python3-gi-cairo`) | Draws the sprite frames, hearts, "z"s, anger marks and scratch marks |
| **X11** | Mint's display system. It lets a program place and move a window anywhere on screen. (Wayland, the default on Ubuntu, does not allow that.) |
| **Cinnamon compositor** | The part of the desktop that makes see-through windows possible |

---

## 5. How it works

### 5.1 The sprites
The sprite-set HTML page had every PNG image packed inside it as encoded text.
`extract_sprites.py` decoded them into 15 files in `sprites/`:

`front, stare, blink, tail_flick, back, sit_left, sit_right, loaf, lick_0, lick_1, wipe, walk_0 … walk_3`

A second sprite strip (`images/extra_sprites_strip.png`, nine 96×80 frames side by side) is cut into:

`chew_0 … chew_2` (chewing paper, facing you) · `eat_r_0 … eat_r_2` / `eat_l_0 … eat_l_2` (eating from the bowl, right/left)

The eating frames have their own left and right art, so those aren't mirrored.

Most frames face right. The cat makes left-facing versions at runtime by mirroring them
(walking left is the walk-right frames flipped). Each frame is enlarged with
nearest-neighbour scaling so the pixels stay sharp. Each frame is lined up by its lowest
visible pixel, so the paws always touch the floor.

To extract them again (for example if the `sprites` folder is lost):

```bash
python3 ~/Desktop/Cat/extract_sprites.py "/path/to/Tabby cat pixel sprites - Tabby sprite set.html"
```

### 5.2 The invisible window
The cat is a small window (96×100 px at 1×) that:
- has no title bar or border,
- has a fully transparent background, so only the cat is visible,
- stays above other windows and is left out of the taskbar and Alt+Tab,
- appears on every workspace,
- has a click area shaped exactly like the cat's pixels (an X11 "input shape"),
  so clicks just beside it reach whatever is underneath.

### 5.3 The animation loop
About 30 times a second (every 33 ms) the program:
1. moves the window a little when the cat is walking,
2. switches to the next animation frame when it's due (for example every 140 ms while walking),
3. redraws the cat, plus any hearts or "z"s floating up,
4. keeps the cat sitting on top of your panel, even if the panel or screen resolution changes.

Moving the cat means moving the whole window, which is how it walks across the screen.

### 5.4 Behaviour
The cat is always in one **state**:

`walk · sit · groom · flick (tail) · nap · stare · back · blink · held · fall · eat · angry · chew · scratch · sulk`

Each state lasts a random time. When it ends, the cat picks the next one by weighted chance:

- **Energy:** walking uses it up and napping refills it, so a tired cat is more likely to nap.
- **Edges:** it turns around at the sides of the screen.
- **Your mouse:** if the pointer comes within 160 px, there's a 75% chance it stops and
  stares. After that it ignores the mouse for 25 seconds, so it doesn't stare all the time.
- **After petting:** it always lingers and looks at you for a moment.

### 5.5 Attention and tantrums
- Every update, the cat checks whether the mouse has moved. If it moved in the last 3 minutes
  you count as "here", and the `ignored` timer goes up.
- Mood = how many of the thresholds (5, 10, 15 min) the timer has passed.
- Once mood is above 0, every 40–80 seconds of being ignored it picks a **tantrum** suited
  to its mood (angry stare / chew paper / scratch screen), walks over to below your pointer
  (giving up after 12 s), then does it.
- **Scratch marks** live in a second invisible window placed above the cat. Its input shape
  is empty, so every click passes through it. Each swipe adds three claw lines that are drawn
  quickly downward, stay for 25 s, and fade out over the last 4 s.
- Any attention calls `attention()`, which resets the timer and mood to 0.

### 5.6 Your input
| Event | What happens in the code |
|---|---|
| Click (press and release without moving) | `pet()` → blink state + heart |
| Press and move more than 5 px | "held" state; the window follows your pointer |
| Release after dragging | "fall" state; gravity pulls it down to the panel, then it sits |
| Double-click | Follow mode: it walks toward the mouse's horizontal position for 20 s |
| Right-click | A GTK pop-up menu |
| Click a furious cat | First click: "sulk" (back turned). Second click: forgiven |

### 5.7 What it remembers
Size and position are saved in `~/.config/desktop-cat/config.json`
every 30 seconds and when it quits.
A lock file in `/run/user/<id>/desktop-cat.lock` stops a second copy from starting.

---

## 6. Files

| Path | What it is |
|---|---|
| `~/Desktop/Cat/cat.py` | The cat program (window, behaviour, drawing) |
| `~/Desktop/Cat/sprites/` | The 24 frame images the program uses |
| `~/Desktop/Cat/images/` | Preview GIFs for this README, and `extra_sprites_strip.png` (source of the eating/chewing frames) |
| `~/Desktop/Cat/extract_sprites.py` | One-time tool that pulled the frames out of the HTML page |
| `~/Desktop/Cat/install.sh` | Installer (`--uninstall` removes it) |
| `~/.config/autostart/desktop-cat.desktop` | Starts the cat at login |
| `~/.local/share/applications/desktop-cat.desktop` | App menu entry |
| `~/.config/desktop-cat/config.json` | Saved size and position |

⚠️ Keep this folder where it is: the menu entry and start-at-login point to it.
If you move the folder, run `bash install.sh` again from the new place.

---

## 7. Settings you can change

These are at the top of `cat.py`. Restart the cat after editing.

| Setting | Default | What it changes |
|---|---|---|
| `WALK_SPEED` | 1.3 | Walking speed |
| `FOLLOW_SPEED` | 2.2 | Speed when following your mouse |
| `NOTICE_RADIUS` | 160 | How close (in px) the mouse must come before it notices |
| `NOTICE_COOLDOWN` | 25 | Seconds before it notices the mouse again |
| `TICK_MS` | 33 | Time between updates in ms (lower = smoother, uses slightly more CPU) |
| `MOOD_AFTER` | 5, 10, 15 min | How long you can ignore it before it becomes annoyed / angry / furious |
| `DEMAND_EVERY` | 40–80 s | Time between tantrums once it's cross |
| `AWAY_AFTER` | 180 s | No mouse movement for this long = you're away, so it stops counting |
| `SCRATCH_LIFE` | 25 s | How long scratch marks stay on screen |

How often it does each activity is set in `choose_next()`. For example, raise the
"nap" number for a lazier cat or the "walk" number for a busier one.

---

## 8. Troubleshooting

| Problem | Fix |
|---|---|
| Black box around the cat | Desktop effects are off: System Settings → Effects → turn them on |
| Cat doesn't appear | Run `python3 ~/Desktop/Cat/cat.py` in a terminal to see the error |
| "No sprites found" | Run `extract_sprites.py` (section 5.1) |
| Hidden behind a fullscreen video or game | Normal: fullscreen apps sit above everything |
| Cat is too small | Right-click → Size → 2× or 3× |
| The cat is too needy | Raise `MOOD_AFTER` in `cat.py` (for example to 20, 40, 60 minutes) |
| It's angry and won't calm down | Pet it twice, or right-click → Feed |
| Doesn't work after switching to a Wayland session | The cat needs X11: pick "Cinnamon" (not Wayland) on the login screen |

---

## 9. Possible add-ons later
- Walking and napping on top of open windows (needs `sudo apt install gir1.2-wnck-3.0`)
- More than one cat
- A tray icon for show/hide

# IF YOU WANT ANY OTHER PET DO IT YOURSELF I AM NOT GONNA DO IT
# desktopPet
