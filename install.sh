#!/usr/bin/env bash
# Installs Desktop Cat for the current user: app-menu launcher + start at login.
# Run again any time after moving this folder. Use --uninstall to remove both entries.
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP="$HOME/.local/share/applications/desktop-cat.desktop"
AUTO="$HOME/.config/autostart/desktop-cat.desktop"

if [[ "${1:-}" == "--uninstall" ]]; then
  pkill -f "$DIR/cat.py" || true
  rm -f "$APP" "$AUTO"
  echo "Removed launcher and autostart entry. Settings remain in ~/.config/desktop-cat."
  exit 0
fi

if [[ ! -d "$DIR/sprites" ]]; then
  echo "No sprites folder. First run: python3 \"$DIR/extract_sprites.py\" \"/path/to/Tabby sprite set.html\"" >&2
  exit 1
fi
python3 -c 'import gi, cairo; gi.require_version("Gtk", "3.0"); from gi.repository import Gtk' 2>/dev/null || {
  echo "Missing GTK bindings. Install with: sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0" >&2
  exit 1
}

entry() {
  cat <<EOF
[Desktop Entry]
Type=Application
Name=Desktop Cat
Comment=A tabby cat that lives on your desktop
Exec=python3 "$DIR/cat.py"
Icon=$DIR/sprites/front.png
Terminal=false
Categories=Amusement;
X-GNOME-Autostart-enabled=true
EOF
}
mkdir -p "$(dirname "$APP")" "$(dirname "$AUTO")"
entry > "$APP"
entry > "$AUTO"
chmod +x "$DIR/cat.py"
echo "Installed. Find 'Desktop Cat' in the menu; it will also start when you log in."
nohup python3 "$DIR/cat.py" >/dev/null 2>&1 &
