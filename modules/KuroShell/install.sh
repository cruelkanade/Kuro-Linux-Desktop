#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
DEST="$HOME/Plugins/KuroShell"
MODE="${1:---check}"
if [[ "$MODE" != "--check" && "$MODE" != "--install" ]]; then
  echo "Usage: bash install.sh --check|--install"; exit 2
fi
if ! /usr/bin/python3 - <<'PY'
import gi, cairo
gi.require_version("Gtk","3.0")
gi.require_version("Vte","2.91")
from gi.repository import Gtk, Vte
print("GTK:",Gtk.get_major_version(),Gtk.get_minor_version())
print("VTE:",Vte.get_major_version(),Vte.get_minor_version(),Vte.get_micro_version())
if not hasattr(Vte.Terminal,"set_clear_background"): raise RuntimeError("VTE 0.52+ required")
PY
then
  echo "Missing dependencies. Install using:"
  echo "sudo apt install python3-gi python3-gi-cairo python3-cairo gir1.2-gtk-3.0 gir1.2-vte-2.91"
  exit 1
fi
/usr/bin/python3 -m compileall -q "$ROOT/src"
echo "Check passed. Install destination: $DEST"
[[ "$MODE" == "--install" ]] || exit 0
mkdir -p "$DEST" "$HOME/.local/bin" "$HOME/.local/share/applications"
if [[ "$ROOT" != "$(cd "$DEST" && pwd)" ]]; then
  cp -a "$ROOT/src" "$ROOT/assets" "$ROOT/tests" "$ROOT/README.md" "$ROOT/install.sh" "$ROOT/uninstall.sh" "$DEST/"
fi
/usr/bin/python3 - "$DEST" <<'PY'
import pathlib,sys,shlex,os
dest=pathlib.Path(sys.argv[1])
home=pathlib.Path.home()
wrapper=home/".local/bin/kuroshell"
wrapper.write_text("#!/bin/sh\nexec /usr/bin/python3 "+shlex.quote(str(dest/"src/kuroshell.py"))+' "$@"\n')
wrapper.chmod(0o755)
exe=str(wrapper).replace("\\","\\\\").replace('"','\\"').replace('%','%%').replace('$','\\$').replace('`','\\`')
desktop=home/".local/share/applications/io.github.kanade.KuroShell.desktop"
desktop.write_text('[Desktop Entry]\nType=Application\nName=KuroShell\nComment=Local terminal\nExec="'+exe+'"\nIcon=utilities-terminal\nTerminal=false\nCategories=System;TerminalEmulator;\nStartupNotify=true\n')
PY
echo "Installed. Start: $HOME/.local/bin/kuroshell"
echo "GNOME Terminal, Bash and global shortcuts were not changed."
