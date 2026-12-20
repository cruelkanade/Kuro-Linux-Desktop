#!/usr/bin/env bash
set -euo pipefail
echo "Close KuroShell windows first."
rm -f -- "$HOME/.local/bin/kuroshell" "$HOME/.local/share/applications/io.github.kanade.KuroShell.desktop"
echo "Launcher removed. Source and imported icons/settings preserved."
echo "If desired manually remove ~/Plugins/KuroShell, ~/.config/kuroshell and ~/.local/share/kuroshell."
