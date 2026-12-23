# Contributing to Desktop Pets

Thanks for taking a look. Contributions of all sizes are welcome: bug reports, fixes,
new behaviours, documentation improvements, new pets or refinements to the existing
ones.

You do **not** need permission to fork this repository or publish your own version.
The project code is released under the [MIT License](LICENSE). See
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for the Pokémon sprite and original
cat asset terms.

## Pull requests

1. Fork the repository (or create a branch if you already have write access).
2. Make a focused change, testing it manually as described below.
3. Open a pull request describing **what** changed, **why**, and how you tested it.
   Screenshots or a short clip are welcome for visual changes.

There is no CLA. By submitting a pull request you agree that your code, documentation
and original assets contributed to this project are released under the MIT License.
Do not contribute art, audio or code you do not have the right to share; include the
source, author credit and licence for any new third-party assets.

## Development setup

### Windows

```bat
python -m pip install pillow pystray
python windows\desktop_cat.py
```

- **Pillow** is required; **pystray** is optional (tray icon only).
- Python 3.7+ with Tkinter is the supported runtime.
- `python windows\desktop_cat.py` does not install anything or change startup settings.
- `windows\install.bat` creates a Start Menu shortcut and enables start-at-login;
  only run it if you want that, and use `install.bat --uninstall` to remove it.

### Linux original cat

```bash
python3 cat.py
```

Requires an X11 session with compositing, GTK 3 and Cairo (see
[`LINUX.md`](LINUX.md)). The Linux app is cat-only; please keep its existing behaviour
working if you touch shared assets.

## What to test

There is no automated runtime test suite, so a manual check goes a long way. Mention
your OS and Python version in the PR. Useful things to check for Windows changes:

- the app starts via `python desktop_cat.py` with the default Squirtle;
- switching pets and sizes (`1×`, `1.5×`, `2×`, `3×`) keeps the pet centred with its
  feet on the taskbar;
- walking, dragging/dropping, window perching and the tray icon still work;
- the affected pet's ability (random and menu-triggered), sound toggle and Charizard
  flight behave sensibly;
- the original cat still works and Linux files are untouched unless the PR is about
  them.

For pure logic or asset changes, at minimum run:

```bat
python -m py_compile windows\desktop_cat.py windows\pet_art.py
```

## Guidelines

- Match the surrounding code style: standard library plus Pillow, with pystray
  optional. Avoid adding mandatory dependencies unless clearly necessary.
- Keep changes consistent with the Linux original cat where behaviour is shared.
- Update the relevant docs when you change behaviour:
  - `README.md` — project overview and quick start;
  - `windows/README.md` — Windows setup, usage and troubleshooting;
  - `windows/PETS.md` — ability details, sources, hashes, credits and verification;
  - `LINUX.md` — original Linux cat guide.
- **New sprite sheets or sounds:** include the source, author credits, licence and
  provenance; if you add Pokémon sheets, add their `credits.txt` and update
  `windows/PETS.md`. Keep the non-commercial and attribution terms intact.
- **Do not commit generated files:** `windows/cat.ico`, `__pycache__/` and `*.pyc` are
  ignored by `.gitignore`. They are recreated by the installer or Python.
- In bug reports, include: your OS, Python version, the pet/action involved, steps to
  reproduce, and any terminal error text. For UI problems a screenshot helps.
