# KuroCursor v0.6.7

A small cursor-theme manager for Ubuntu / GNOME X11. Mix individual static and animated cursors from different themes, preview them at actual pixel size, and save your own cursor scheme.

[中文说明](README.zh-CN.md)


![Custom tools popup](docs/menu.png)

## Install

On Ubuntu 22.04 / GNOME, clone or extract this project, then run:

```bash
bash install.sh
```

The installer uses the system Python, Tkinter and Pillow. It asks before installing missing dependencies via APT. It installs for the current desktop user and preserves existing schemes and imported assets when upgrading. Do not run the installer as root.

```bash
kurocursor
```

Or open **KuroCursor** from the GNOME application menu. If the current terminal does not have `~/.local/bin` on PATH, use `~/.local/bin/kurocursor` or `export PATH="$HOME/.local/bin:$PATH"`. From the extracted source tree, `bash kurocursor` also works once dependencies are installed.

## Use

- Select a cursor role on the left, then click a cursor in the material library on the right. Mix different themes freely.
- Choose an actual cursor size (16–128 px), with animation and hotspots scaled together.
- **Save & apply** to generate a complete Xcursor theme. Saved schemes and materials are preserved across upgrades.
- Import `.cur`, `.ani`, `.ico`, or Xcursor files. Four Blue Archive themes are bundled with attribution; system themes are also available.
- Use the top-left scheme selector for saved schemes, Save as, and whole-theme replacement. The top-right ellipsis opens tools and restore commands. Custom rounded popups support keyboard navigation, scrolling, Escape and outside-click dismissal. The two main action buttons remain Import and Save & apply.

## Firefox / Chromium Snap

Close the browser and, after applying a scheme, run:

```bash
kurocursor snap check
kurocursor snap sync
```

Or use the top-right ellipsis menu to start synchronization in a terminal. The optional helper builds a local, unsigned, strictly confined content snap with cursor assets only, then connects the browser's `icon-themes` interface after confirmation. It may require sudo. It does not change browser data, disconnect existing providers, or disable sandboxing. Reopen the browser after synchronization. Repeat sync after changing the theme or size. Websites that deliberately supply their own CSS cursor images are not overridden.

`kurocursor snap remove` removes only the local provider. Compatibility is intended for GNOME X11; other desktops, Wayland and Flatpak are not guaranteed.

## Development

```bash
/usr/bin/python3 test_kurocursor.py
KUROCURSOR_NATIVE_TEST=1 /usr/bin/python3 test_kurocursor.py
xvfb-run -a /usr/bin/python3 test_gui.py
xvfb-run -a /usr/bin/python3 test_popups.py
```

The native test requires libXcursor; the GUI test requires Xvfb or an X11 session. Tests use temporary directories and mock desktop settings. Snap browser rendering must be verified on a real desktop.

## Uninstall

```bash
bash ~/Apps/KuroCursor/uninstall.sh
```

This removes the installed application and launcher while keeping user themes, saved schemes and imported files. Use the ellipsis menu to restore defaults before uninstalling if desired. Remove the optional Snap provider separately if installed.

## Credits and licensing

See [NOTICE.md](NOTICE.md). Bundled Blue Archive cursor files retain the original MIT notice by Maki. KuroCursor's own source-code license has not yet been selected; confirm the intended license and third-party asset redistribution rights before making the repository public.
