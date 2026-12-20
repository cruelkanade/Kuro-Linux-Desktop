# Kuro-Desktop

[简体中文](README.md)

**A Millennium-inspired Ubuntu desktop customization suite — making Ubuntu a little less boring.**

![A playful Linux-themed Arona meme](README.zh-CN/%E5%86%B0%E8%93%9D%E5%8F%91%E5%B0%91%E5%A5%B3%E7%9A%84%E4%BF%8F%E7%9A%AE%20Linux%20%E6%A0%87%E8%AF%AD.png)

Kuro-Desktop brings four independent desktop components together under one visual language inspired by Blue Archive's Millennium Science School: ice-blue surfaces, navy typography, cyan accents, and restrained yellow highlights.

> **Version:** `0.2.1-rc1`
> **Tested environment:** Ubuntu 22.04.5 LTS · GNOME Shell 42.9 · GNOME Control Center 41.7 · GTK 3 · X11

## Modules

### KuroShell — A customized terminal

![KuroShell terminal](README.zh-CN/image-20261220144755483.png)

KuroShell is a GTK/VTE-based terminal with a custom visual style and a user-level launcher. It is designed to coexist with the system terminal rather than silently replace GNOME Terminal, Bash, or global keyboard shortcuts.

The terminal's academy badge can also be customized:

![KuroShell academy badge options](README.zh-CN/image-20261220144911161.png)

**Check dependencies and installation readiness:**

```bash
bash modules/KuroShell/install.sh --check
```

**Install:**

```bash
bash modules/KuroShell/install.sh --install
```

**Remove the launcher:**

```bash
bash modules/KuroShell/uninstall.sh
```

Removing the launcher does not automatically delete user settings or imported terminal resources.

### KuroFrames — Folder icons and GTK context menus

![KuroFrames RABBIT Sky Blue folder theme](README.zh-CN/image-20261220145101704.png)

KuroFrames manages the `KuroFrames-Blue` icon theme, the approved **RABBIT Sky Blue** folder design, Light/Dark icon-theme synchronization, and an optional GTK 3 context-menu style.

The RABBIT Sky Blue design features:
- A consistent sky-blue folder body and dark navy rear tab.
- A yellow, white, and cyan diagonal accent stripe.
- A small white-and-ice-blue RABBIT emblem.
- A tilted cyan-blue halo above the folder.
- Dedicated glyphs for common special directories.

**Install the folder icons:**

```bash
bash modules/KuroFrames/KuroFrames-Rabbit-Sky.sh install
```

**Enable Light/Dark icon-theme synchronization:**

```bash
bash modules/KuroFrames/KuroFrames-Light-Fix.sh install
```

**Check synchronization status:**

```bash
bash modules/KuroFrames/KuroFrames-Light-Fix.sh status
```

**Enable the GTK 3 context-menu style:**

```bash
bash modules/KuroFrames/KuroFrames-Menu-Single.sh on
```

Each integration can be restored independently:

```bash
bash modules/KuroFrames/KuroFrames-Light-Fix.sh restore
bash modules/KuroFrames/KuroFrames-Rabbit-Sky.sh restore
bash modules/KuroFrames/KuroFrames-Menu-Single.sh off
```

KuroFrames owns folder icon assets and the GNOME `icon-theme` setting. It must not change the cursor theme or cursor size.

### KuroCursor — Cursor theme manager

![KuroCursor interface](README.zh-CN/image-20261220145517169.png)

KuroCursor is the cursor configuration application. The accepted application baseline is **0.6.7 Stable**.

Features include:
- Browsing and configuring individual cursor roles.
- Previewing cursor assets and animation frames.
- Importing custom cursor resources.
- Saving, loading, and managing local cursor schemes.
- Applying the cursor theme and cursor size.
- Optional Snap browser theme synchronization.

The currently accepted desktop cursor size is **72 px**.

**Install without automatically launching the application:**

```bash
bash modules/KuroCursor/install.sh --no-launch
```

**Launch:**

```bash
kurocursor
```

**Check the version:**

```bash
kurocursor --version
```

**Uninstall the application:**

```bash
bash modules/KuroCursor/uninstall.sh
```

The application uninstaller is intended to preserve cursor themes and saved user schemes. Review its output before manually removing any remaining cursor assets.

### KuroSettings — GNOME Settings styling

![KuroSettings light appearance](README.zh-CN/image-20261220145354932.png)

![KuroSettings navigation and selected-row styling](README.zh-CN/image-20261220145003892.png)

KuroSettings applies the Millennium light appearance to the GTK 3 GNOME Control Center.

The styling includes:
- Ice-blue surfaces and navy typography.
- A coordinated header bar and navigation sidebar.
- Cyan switches and controls.
- Yellow/cyan accent details on the selected primary navigation row.
- Reduced in-window transitions to address the observed page-switch flicker.

The accepted styling baseline is **KuroSettings 0.1.3 with the 0.1.2 flicker fix**. The right-corner Settings launch route was separately tested with `KuroSettings-Route-0.1.sh`.

KuroSettings is currently targeted at the tested GNOME Control Center 41.7 / GTK 3 environment. Re-test its GTK module injection and Settings launch routing after GNOME upgrades. Optional Firefox `userChrome.css` styling is a separate integration.

## Unified installation and recovery

The unified installer is an integration candidate. Read `installer/README.md` before using it.

**Inspect module status:**

```bash
bash installer/status.sh
```

**Create a backup:**

```bash
bash installer/backup.sh
```

**Install all modules:**

```bash
bash installer/install-all.sh
```

**Restore from a backup:**

```bash
bash installer/restore-all.sh
```

Backups are stored under:

```text
~/.local/state/kuro-desktop/backups/
```

Keep both the backup archive and its `.metadata` sidecar. The complete four-module installation and restoration workflow must be validated on the target Ubuntu account before treating it as a production-ready migration tool.

## Environment protection

Kuro-Desktop is designed to stay separate from simulation and development workloads. Its installers must not modify:
- CUDA or Torch installations.
- MuJoCo projects or simulation data.
- Python virtual environments.
- GPU drivers or OpenGL configuration.
- User wallpapers.
- Codex data or unrelated development projects.

Installers must not automatically log out, reboot, or restart GNOME Shell.
