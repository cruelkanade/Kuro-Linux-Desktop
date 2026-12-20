# Module Responsibilities and Configuration Ownership

| Module | Responsibility | Main resources / settings it owns |
|---|---|---|
| KuroShell | GTK/VTE custom terminal | `~/Plugins/KuroShell`, `~/.local/bin/kuroshell`, user application launcher |
| KuroFrames | Folder icons and GTK context menus | `KuroFrames-Blue`, user systemd service, GTK 3 CSS |
| KuroCursor | Cursor editor and cursor themes | `~/Apps/KuroCursor`, `~/.icons`, `cursor-theme`, `cursor-size` |
| KuroSettings | GNOME Control Center styling and launch routing | User Settings desktop entry, GTK module, optional Firefox `userChrome.css` |

## Isolation rules

- KuroFrames owns folder icon assets and `icon-theme`. It must not change `cursor-theme` or `cursor-size`.
- KuroCursor owns cursor assets, `cursor-theme`, and `cursor-size`. It must not change `icon-theme`.
- KuroSettings owns GNOME Control Center styling injection and Settings launch routing. It must not rewrite KuroFrames GTK context-menu CSS.
- KuroShell owns its terminal application files and launcher. It must not silently replace GNOME Terminal, Bash, or global keyboard shortcuts.

Keep these boundaries intact when adding features or changing installation and recovery behavior.
