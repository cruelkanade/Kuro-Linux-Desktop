> Historical notes for 0.1.0 only. See README.md and installer/README.md for the current release.

# Architecture and audit notes

## Separation

KuroShell, KuroFrames, KuroCursor, and KuroSettings remain independently installable. Their installers and recovery behavior differ, so a global installer is not yet safe.

## KuroFrames

The Light/Dark link script installs a **systemd user service** (`kuroframes-light-link.service`) attached to `graphical-session.target`. It uses Gio/GSettings change notifications and a short settle debounce; it is not a high-frequency polling loop. This is a user-session background process and should be documented as such.

The Rabbit Sky asset installer backs up the previous `KuroFrames-Blue` theme under the KuroFrames data directory and uses a directory exchange/rollback path. Do not delete that backup until a full restore test on the target machine is complete.

## KuroSettings

KuroSettings 0.1.3 injects a GTK module into the GNOME Control Center launcher path and retains a user-level backup of the original launcher. It also contains Firefox `userChrome.css` integration. These are separate integration surfaces and must be tested independently.

## KuroCursor

KuroCursor 0.6.7 is the accepted baseline. `snap_bridge.py.bak` has been moved to `archive/KuroCursor/`. The changelog's duplicated 0.6.7 entry was deduplicated without changing application code.

## Environment isolation

No global installer is supplied in this snapshot. Any future orchestrator must avoid changing Python/CUDA/MuJoCo/GPU/OpenGL settings, user wallpapers, or existing development environments.
