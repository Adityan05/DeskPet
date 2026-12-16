# Desktop Cat for Windows 🐈

This folder is the Windows version of Desktop Cat. It uses the same cat sprites
(`../sprites`) and does everything the Linux version does: it walks, sits, grooms and naps,
stares at your mouse, and has the same moods and tantrums. The Linux files (`../cat.py`,
`../install.sh`) are untouched; this folder is all that Windows needs added.

Why a separate program? The Linux cat uses GTK, which is hard to install on Windows.
This one uses **Tkinter** (comes with Python) and **Pillow** (installed for you).

## Setting it up

**What you need:** Windows 10 or 11 and Python 3.7 or newer from
[python.org](https://www.python.org/downloads/). In the Python installer tick
**"Add python.exe to PATH"** (tcl/tk is included by default).

1. Copy the whole `Cat` folder somewhere it will stay, for example `C:\Users\you\Apps\Cat`.
   It must contain `sprites\` and this `windows\` folder side by side.
2. Open the `Cat\windows` folder and double-click **`install.bat`**.

That installs Pillow if needed, adds **Desktop Cat** to the Start Menu, makes it start
when you log in, and starts the cat.

To try it without installing, open a terminal in this folder and run:

```bat
python -m pip install pillow
python desktop_cat.py
```

Press `Ctrl+C` in the terminal to stop it. Demo mode (moods arrive after 20/40/60 s):

```bat
set DESKTOP_CAT_IMPATIENT=1 && python desktop_cat.py
```

## Using it

Same as on Linux (see `../README.md`, section 3): left-click to pet, drag to pick it up,
double-click to have it follow your mouse, right-click for the menu
(Mood, Pet, Feed, Follow me, Sit, Groom, Nap, Go for a walk, Size, Start at login, Quit).

## Stopping and removing

| What | How |
|---|---|
| Stop | Right-click the cat → **Quit** |
| Don't start at login | Right-click the cat → untick **Start at login** |
| Remove | Quit the cat, then run `install.bat --uninstall` in a terminal in this folder |

If you move the `Cat` folder, run `install.bat` again from the new place.

## Differences from the Linux version

| | Linux (`cat.py`) | Windows (`windows/desktop_cat.py`) |
|---|---|---|
| Window toolkit | GTK 3 + Cairo | Tkinter + Pillow |
| See-through window | Compositor, per-pixel alpha | A "transparent colour" key; clicks pass through it |
| Soft sprite edges | Smooth | Hard (each pixel is either cat or not) |
| Hearts and "z"s | Fade out | Blink out |
| Scratch marks | Each fades on its own | All fade together, 25 s after the last swipe |
| Lives on | The bottom panel, every workspace | Just above the taskbar |
| Settings | `~/.config/desktop-cat/config.json` | `%APPDATA%\desktop-cat\config.json` |
| Start at login | `~/.config/autostart/desktop-cat.desktop` | Registry: `HKCU\...\CurrentVersion\Run\DesktopCat` |
| One cat at a time | Lock file | Named mutex |

## Files

| Path | What it is |
|---|---|
| `desktop_cat.py` | The Windows cat program |
| `install.bat` | Installer (`--uninstall` removes it) |
| `cat.ico` | Start Menu icon, made from `../sprites/front.png` during install |

## Troubleshooting

| Problem | Fix |
|---|---|
| `install.bat` says Python wasn't found | Install Python from python.org with "Add python.exe to PATH" ticked |
| "Desktop Cat needs Pillow" | `python -m pip install pillow` |
| Cat doesn't appear | Run `python desktop_cat.py` in a terminal in this folder to see the error |
| Cat is tiny on a high-resolution screen | Right-click → Size → 2× or 3× |
| Cat hides behind the taskbar after you click it | It pops back on top within 10 seconds |
| A pink box around the cat | You're not on Windows: on Linux use `../cat.py` |
