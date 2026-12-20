#!/bin/bash
# KuroFrames 0.2.0 · GTK 3 · user installation
set -euo pipefail
if (( EUID == 0 )); then echo '请直接以桌面用户身份执行，不要使用 sudo。' >&2; exit 1; fi
if (( $# > 0 )); then echo '安装请直接运行此文件。管理已安装的样式请使用 ~/Scripts/kuro-frames' >&2; exit 2; fi
umask 077
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
mkdir -p "$stage/styles"
cat > "$stage/manager.py" <<'KURO_SOURCE_0'
#!/usr/bin/python3
# KuroFrames user installer and controller. No root privileges required.
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile

from gi.repository import Gio

VERSION = "0.2.0"
UUID = "kuroframes@cruelkanade.github.io"
BASE = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
LEGACY = BASE / "gnome-shell" / "extensions" / UUID
TOOL = Path.home() / "Scripts" / "kuro-frames"
OWN = ".kuroframes-manifest"
EXT = BASE / "kuroframes"
USAGE = "用法  ~/Scripts/kuro-frames  status | on | bars | off | folders on|off | uninstall"


def check_desktop():
    info = subprocess.check_output(["gnome-shell", "--version"], text=True).strip()
    if not re.search(r"(?<![.\d])42(?:\.\d+)*(?![.\d])", info):
        raise RuntimeError(f"检测到 {info}。此版本按 Ubuntu 22.04、GNOME Shell 42 和 GTK 3 适配。")


def settings(name):
    schema = Gio.SettingsSchemaSource.get_default().lookup(name, True)
    if not schema:
        raise RuntimeError(f"找不到 {name}，请在 GNOME 桌面终端中执行。")
    return Gio.Settings.new_full(schema, None, None)


def detach_legacy():
    # The v0.1 extension owns only this UUID. Leave all other entries in order.
    shell = settings("org.gnome.shell")
    shell.delay()
    for key in ("enabled-extensions", "disabled-extensions"):
        old = shell.get_strv(key)
        if UUID in old:
            if not shell.is_writable(key) or not shell.set_strv(key, [x for x in old if x != UUID]):
                shell.revert()
                raise RuntimeError(f"无法移除旧扩展设置 {key}。")
    shell.apply()
    Gio.Settings.sync()
    if UUID in shell.get_strv("enabled-extensions"):
        raise RuntimeError("未能停用旧扩展。")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def manifest(folder, tool):
    entries = {"manager": digest(tool)}
    for path in folder.rglob("*"):
        if path.is_symlink() or not (path.is_dir() or path.is_file()):
            raise RuntimeError(f"发现非安装包文件，已保留 {path}")
        if path.is_file() and path != folder / OWN:
            entries[str(path.relative_to(folder))] = digest(path)
    return entries


def existing():
    if any(path.is_symlink() for path in (EXT, LEGACY, TOOL)):
        raise RuntimeError("检测到同名符号链接，已保留原文件。")
    found = [p for p in (EXT, LEGACY) if p.exists()]
    if not found and not TOOL.exists():
        return None
    if len(found) != 1 or not TOOL.is_file():
        raise RuntimeError("目标已存在或安装不完整，已保留原文件。")
    path = found[0]
    stamp = path / OWN
    if not stamp.is_file() or stamp.is_symlink() or json.loads(stamp.read_text()) != manifest(path, TOOL):
        raise RuntimeError("安装内容有本地改动，已保留文件。可运行 ~/Scripts/kuro-frames off 临时停用。")
    return path


CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
GTK = CONFIG / "gtk-3.0/gtk.css"
ICON_NAME = "KuroFrames-Blue"
ICONS = BASE / "icons" / ICON_NAME
STAMP = b"/* KuroFrames Nautilus "
BLOCK = re.compile(rb"\n/\* KuroFrames Nautilus (new|keep) ([0-9a-f]{64}) \*/\n(.*?)"
                   rb"/\* End KuroFrames Nautilus \*/\n", re.S)
EMBLEMS = {
    "folder": "",
    "folder-documents": "M25 25h10l5 5v15H25zM35 25v6h5M29 35h7m-7 5h7",
    "folder-download": "M32 25v14m-6-6 6 6 6-6M23 41v4h18v-4",
    "folder-music": "M30 41V29l11-3v12M30 41a4 3 0 1 1-4-3h4M41 38a4 3 0 1 1-4-3h4",
    "folder-pictures": "M21 27h22v17H21zM22 42l6-6 4 3 5-7 6 7M27 32h1",
    "folder-videos": "M21 28h14v14H21zM35 33l8-5v14l-8-5",
    "folder-templates": "M23 26h18v18H23zM23 32h18m-12 0v12",
    "folder-publicshare": "M23 36l16-9M23 36l16 7M23 36h1m15-9h1m-1 16h1",
    "user-desktop": "M21 26h22v15H21zM32 41v4m-6 0h12",
    "user-home": "M21 35l11-10 11 10M24 33v11h16V33M30 44v-7h4v7",
}


def files_theme(mode):
    enabled = mode != "off"
    # The original bytes, including any CSS added later, are retained on removal.
    if GTK.is_symlink() or (GTK.exists() and
       (not GTK.is_file() or GTK.stat().st_nlink != 1 or GTK.stat().st_uid != os.getuid())):
        raise RuntimeError(f"保留特殊文件 {GTK}，跳过文件管理器配色。")
    existed = GTK.exists()
    before = GTK.read_bytes() if existed else b""
    match = BLOCK.search(before)
    if STAMP in before and (not match or before.count(STAMP) != 1 or
            hashlib.sha256(match[3]).hexdigest().encode() != match[2]):
        raise RuntimeError(f"配色标记有本地改动，已保留 {GTK}。")
    keep = match[1] == b"keep" if match else existed
    bare = before[:match.start()] + before[match.end():] if match else before
    if not enabled and not match:
        return
    if enabled:
        rules = (EXT / "header.css").read_bytes()
        if mode == "on":
            rules += (EXT / "files.css").read_bytes()
        block = (b"\n" + STAMP + (b"keep " if keep else b"new ") +
                 hashlib.sha256(rules).hexdigest().encode() + b" */\n" +
                 rules + b"/* End KuroFrames Nautilus */\n")
        after = (before[:match.start()] + block + before[match.end():]
                 if match else bare + block)
    else:
        after = bare
    if after == before:
        return
    GTK.parent.mkdir(parents=True, exist_ok=True)
    if existed and enabled and not match and before:
        backup = GTK.parent / ("gtk.css.before-kuroframes-" + hashlib.sha256(before).hexdigest()[:12])
        if not backup.exists():
            with backup.open("xb") as f:
                os.fchmod(f.fileno(), 0o600)
                f.write(before)
        print("已保留原配色备份", backup)
    with tempfile.TemporaryDirectory(dir=GTK.parent) as tmp:
        pending = Path(tmp) / "gtk.css"
        pending.write_bytes(after)
        pending.chmod(stat.S_IMODE(GTK.stat().st_mode) if existed else 0o600)
        if GTK.is_symlink() or GTK.exists() != existed or (existed and GTK.read_bytes() != before):
            raise RuntimeError("gtk.css 正在被其他程序修改，已跳过。")
        if not after and not keep:
            GTK.unlink()
        else:
            pending.replace(GTK)


def folder_theme(enabled):
    # This optional overlay inherits the user's current icons. Never select
    # an unrelated theme if the user has since changed the system preference.
    interface = settings("org.gnome.desktop.interface")
    current = interface.get_string("icon-theme")
    marker = ICONS / ".kuroframes-folders.json"
    if ICONS.is_symlink() or marker.is_symlink():
        raise RuntimeError("已保留同名图标链接。")
    if ICONS.exists():
        if not marker.is_file():
            raise RuntimeError("同名图标目录已存在，未覆盖。")
        record = json.loads(marker.read_text())
        if enabled and current == ICON_NAME:
            return
        if enabled:
            raise RuntimeError("图标主题已手动切换。请先运行 ~/Scripts/kuro-frames folders off 清理旧图标。")
        if current == ICON_NAME:
            if not interface.is_writable("icon-theme"):
                raise RuntimeError("图标主题已被锁定，未删除文件。")
            if record["default"]:
                interface.reset("icon-theme")
            elif not interface.set_string("icon-theme", record["parent"]):
                raise RuntimeError("无法恢复图标，未删除文件。")
            Gio.Settings.sync()
            if interface.get_string("icon-theme") == ICON_NAME:
                raise RuntimeError("原图标未恢复，已保留文件。")
        actual = icon_hashes(ICONS)
        if actual == record.get("hashes"):
            shutil.rmtree(ICONS)
        else:
            print("图标文件有本地改动，保留目录", ICONS)
        return
    if not enabled:
        return
    if current == ICON_NAME or not current or any(x in current for x in "\r\n,;/"):
        raise RuntimeError("不能安全继承当前图标主题。")
    if not interface.is_writable("icon-theme"):
        raise RuntimeError("图标主题已被锁定。")
    ICONS.parent.mkdir(exist_ok=True, parents=True)
    svg = (EXT / "folder.svg").read_text()
    with tempfile.TemporaryDirectory(dir=ICONS.parent) as d:
        stage = Path(d) / ICON_NAME
        places = stage / "scalable/places"
        places.mkdir(parents=True)
        for name,path in EMBLEMS.items():
            emblem = (f'<path d="{path}" fill="none" stroke="#f4fdff" stroke-width="2.4" '
                      'stroke-linecap="round" stroke-linejoin="round"/>') if path else ""
            (places / (name + ".svg")).write_text(svg.replace("<!-- emblem -->", emblem))
        (stage / "index.theme").write_text(
            "[Icon Theme]\nName=KuroFrames Blue\nComment=Blue folders\nInherits=" +
            current + "\nDirectories=scalable/places\n\n[scalable/places]\nSize=64\n"
            "MinSize=8\nMaxSize=512\nType=Scalable\nContext=Places\n")
        (stage / marker.name).write_text(json.dumps({
            "parent":current,"default":interface.get_user_value("icon-theme") is None,
            "hashes":icon_hashes(stage)}))
        stage.rename(ICONS)
    if not interface.set_string("icon-theme", ICON_NAME):
        raise RuntimeError("切换失败，可用 folders off 清理图标。")
    Gio.Settings.sync()


def icon_hashes(directory):
    values = {}
    for p in directory.rglob("*"):
        if p.is_symlink() or not (p.is_dir() or p.is_file()):
            raise RuntimeError(f"保留未识别文件 {p}")
        if p.name != ".kuroframes-folders.json":
            values[str(p.relative_to(directory))] = "dir" if p.is_dir() else digest(p)
    return values


def install():
    check_desktop()
    prior = existing()
    source = Path(__file__).resolve().parent / "styles"
    if not (source / "header.css").is_file():
        raise RuntimeError("请使用完整安装包。")
    EXT.parent.mkdir(parents=True, exist_ok=True)
    TOOL.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=EXT.parent, prefix=".kf-") as tmp, \
         tempfile.TemporaryDirectory(dir=TOOL.parent, prefix=".kf-") as tooltmp:
        work = Path(tmp)
        stage = work / "new"
        cli = Path(tooltmp) / "new"
        stage.mkdir()
        for name in ("header.css", "files.css", "folder.svg"):
            shutil.copyfile(source / name, stage / name)
        shutil.copyfile(__file__, cli)
        cli.chmod(0o700)
        (stage / OWN).write_text(json.dumps(manifest(stage, cli), sort_keys=True))
        backup = work / "old"
        old_cli = Path(tooltmp) / "old"
        if prior:
            shutil.copy2(TOOL, old_cli)
            if prior == LEGACY:
                detach_legacy()
            prior.rename(backup)
        try:
            stage.rename(EXT)
            cli.replace(TOOL)
            files_theme("on")
        except BaseException:
            if not stage.exists() and EXT.exists():
                EXT.rename(stage)
            if backup.exists():
                backup.rename(prior)
            if old_cli.exists():
                old_cli.replace(TOOL)
            elif not prior and not cli.exists():
                TOOL.unlink(missing_ok=True)
            raise
    if prior == LEGACY:
        print("已移除 KuroFrames 旧外框扩展。")
    print("KuroFrames", VERSION, "已应用原生栏位和文件管理器浅色样式。")
    print("保存工作后注销再登录一次，让运行中的程序加载样式。")
    print("只保留标题栏样式可运行 ~/Scripts/kuro-frames bars")


def main(argv):
    if os.geteuid() == 0:
        raise RuntimeError("请以桌面用户身份执行，无需 sudo。")
    command = argv[0] if argv else "status"
    if command == "install" and len(argv) == 1:
        install()
        return 0
    if not (EXT / OWN).is_file():
        raise RuntimeError("未找到 KuroFrames 0.2 安装。")
    if command == "folders" and len(argv) == 2 and argv[1] in ("on","off"):
        folder_theme(argv[1] == "on")
        print("当前图标主题", settings("org.gnome.desktop.interface").get_string("icon-theme"))
        return 0
    if len(argv) > 1 or command not in ("status","bars","on","off","uninstall"):
        print(USAGE)
        return 2
    if command == "status":
        print("KuroFrames", VERSION)
        block = BLOCK.search(GTK.read_bytes()) if GTK.is_file() else None
        print("当前模式", ("浅色文件管理器" if b"Files 42 content" in block[3] else "仅标题栏") if block else "已停用")
        print("图标主题", settings("org.gnome.desktop.interface").get_string("icon-theme"))
        print("旧外框是否仍在启用列表", UUID in settings("org.gnome.shell").get_strv("enabled-extensions"))
        return 0
    if command == "uninstall" and existing() != EXT:
        raise RuntimeError("无法核对当前安装。")
    if command in ("off","uninstall"):
        if (ICONS / ".kuroframes-folders.json").is_file():
            folder_theme(False)
        files_theme("off")
    else:
        files_theme(command)
    if command == "uninstall":
        shutil.rmtree(EXT)
        TOOL.unlink()
        print("已移除 KuroFrames，保留原有 GTK 配置和备份。")
    print("已更新样式。重新启动对应应用或注销后登录生效。")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print("KuroFrames ·", exc, file=sys.stderr)
        sys.exit(1)
KURO_SOURCE_0
cat > "$stage/styles/header.css" <<'KURO_SOURCE_1'
/* Native header bars only. No Shell actors or extra decoration. */
.nautilus-window headerbar,
terminal-window headerbar,
.nautilus-window .titlebar:not(headerbar) {
    background: linear-gradient(110deg, #f8fbff 0%, #eff6fd 65%, #d7efff 100%);
    color: #203959;
    border-color: #c4d9ea;
    box-shadow: inset 0 -1px #c4d9ea;
    text-shadow: none;
    -gtk-icon-shadow: none;
}
.nautilus-window headerbar button,
terminal-window headerbar button,
.nautilus-window headerbar .linked button,
terminal-window headerbar .linked button,
.nautilus-window headerbar .nautilus-path-bar > button {
    background: #f7fbff;
    color: #284766;
    border-color: #c9daea;
    box-shadow: none;
    -gtk-icon-shadow: none;
    text-shadow: none;
}
.nautilus-window headerbar image,
terminal-window headerbar image,
.nautilus-window headerbar label,
terminal-window headerbar label {
    color: inherit;
    -gtk-icon-shadow: none;
    text-shadow: none;
}
.nautilus-window headerbar .nautilus-path-bar scrolledwindow,
.nautilus-window headerbar .nautilus-path-bar viewport,
.nautilus-window headerbar .path-buttons-box,
.nautilus-window headerbar .path-buttons-box button,
.nautilus-window headerbar entry,
terminal-window headerbar entry {
    background: #ffffff;
    border-color: #bfd3e6;
    box-shadow: none;
    color: #203959;
    caret-color: #203959;
}
.nautilus-window .nautilus-path-bar scrolledwindow undershoot {
    background: none;
}
.nautilus-window headerbar button:disabled,
terminal-window headerbar button:disabled {
    color: #96a9b9;
}
.nautilus-window headerbar button:hover,
terminal-window headerbar button:hover,
.nautilus-window headerbar .linked button:hover,
terminal-window headerbar .linked button:hover,
.nautilus-window headerbar .path-buttons-box button:not(.current-dir):hover,
.nautilus-window headerbar button:checked,
terminal-window headerbar button:checked {
    background: #d3f3ff;
    color: #164363;
    box-shadow: inset 0 -2px #00baf3;
}
.nautilus-window headerbar .path-buttons-box button.current-dir,
.nautilus-window headerbar .nautilus-path-bar button.current-dir {
    background: linear-gradient(106deg, #ffe328 0px, #ffe328 6px, #2e496b 7px, #2e496b 89%, #405f84 90%);
    color: #ffffff;
    border-radius: 4px;
    box-shadow: none;
    padding-left: 12px;
    padding-right: 12px;
}
.nautilus-window headerbar button.titlebutton,
terminal-window headerbar button.titlebutton {
    background: transparent;
    color: #294762;
    border: 1px solid transparent;
    box-shadow: none;
    border-radius: 999px;
}
.nautilus-window headerbar button.titlebutton:hover,
terminal-window headerbar button.titlebutton:hover {
    background: #cae4f6;
}
.nautilus-window headerbar button.titlebutton.close,
terminal-window headerbar button.titlebutton.close {
    background: #9ce7fc;
    color: #193958;
}
.nautilus-window headerbar button.titlebutton.close:hover,
terminal-window headerbar button.titlebutton.close:hover {
    background: #d74360;
    color: white;
}

terminal-window headerbar .title {
    color: #233955;
    font-weight: bold;
    background: linear-gradient(106deg, transparent 3px, #ffe328 4px, #ffe328 9px, #daefff 10px, #daefff 95%, transparent 96%);
    padding: 3px 14px;
}
.nautilus-window headerbar:backdrop,
terminal-window headerbar:backdrop {
    background: #edf2f7;
    color: #53687e;
}
.nautilus-window headerbar:backdrop .path-buttons-box button.current-dir {
    background: #d7e4f0;
    color: #354e68;
}
KURO_SOURCE_1
cat > "$stage/styles/files.css" <<'KURO_SOURCE_2'
/* Files 42 content area. Keep non-Files windows alone. */
.nautilus-window,
.nautilus-window.background,
.nautilus-window > box,
.nautilus-window notebook,
.nautilus-window notebook > stack,
.nautilus-window notebook scrolledwindow,
.nautilus-window notebook scrolledwindow > widget,
.nautilus-window notebook scrolledwindow > layout,
.nautilus-window notebook viewport,
.nautilus-window notebook .view,
.nautilus-window notebook treeview.view,
.nautilus-window notebook flowbox,
.nautilus-window notebook iconview,
.nautilus-window .nautilus-list-view,
.nautilus-window .nautilus-list-view .view:not(:drop(active)) {
    background: #ffffff;
    color: #233955;
    border-color: #e2edf6;
    text-shadow: none;
}
.nautilus-window .nautilus-canvas-item,
.nautilus-window .nautilus-canvas-item.label-text,
.nautilus-window notebook .icon-ui-labels-box label {
    color: #233955;
    text-shadow: none;
}
.nautilus-window .nautilus-canvas-item.dim-label {
    color: #526986;
}
.nautilus-window .nautilus-canvas-item:selected,
.nautilus-window .nautilus-canvas-item.label-text:selected,
.nautilus-window notebook .view:selected,
.nautilus-window notebook treeview.view:selected,
.nautilus-window .nautilus-list-view .view:selected:not(:drop(active)),
.nautilus-window notebook flowboxchild:selected .icon-ui-labels-box,
.nautilus-window notebook flowboxchild:selected .icon-ui-labels-box label {
    background: #c3ecff;
    color: #123759;
    border-color: #5abce9;
    text-shadow: none;
}
.nautilus-window .nautilus-canvas-item.label-text:selected {
    border-radius: 5px;
}
.nautilus-window notebook .view rubberband,
.nautilus-window rubberband {
    background: rgba(0,186,243,0.18);
    border: 1px solid #00a4de;
}
.nautilus-window notebook treeview.view header button,
.nautilus-window notebook > header,
.nautilus-window notebook > header tab {
    background: #f7fbff;
    color: #284766;
    border-color: #c9daea;
    box-shadow: none;
    -gtk-icon-shadow: none;
    text-shadow: none;
}
.nautilus-window notebook > header tab label,
.nautilus-window notebook treeview.view header button label {
    color: inherit;
    -gtk-icon-shadow: none;
    text-shadow: none;
}
.nautilus-window notebook > header tab:checked,
.nautilus-window notebook treeview.view header button:hover {
    background: #d3f3ff;
    color: #164363;
    box-shadow: inset 0 -2px #00baf3;
}
.nautilus-window placessidebar,
.nautilus-window placessidebar viewport,
.nautilus-window placessidebar list,
.nautilus-window .sidebar,
.nautilus-window .sidebar list,
.nautilus-window .sidebar-row,
.nautilus-window placessidebar row {
    background: #eff5fb;
    color: #294360;
    border-color: #d2e0ed;
    box-shadow: none;
    text-shadow: none;
}
.nautilus-window .sidebar-row label,
.nautilus-window .sidebar-row image,
.nautilus-window placessidebar row label,
.nautilus-window placessidebar row image {
    color: #294360;
    text-shadow: none;
    -gtk-icon-shadow: none;
}
.nautilus-window placessidebar row:hover,
.nautilus-window .sidebar-row:hover {
    background: #dbeefa;
}
.nautilus-window placessidebar row:selected,
.nautilus-window .sidebar-row:selected {
    background: linear-gradient(105deg, #ffe328 0px, #ffe328 6px, #2e496b 7px, #2e496b 85%, #3b587b 86%);
    border-radius: 4px;
    color: #ffffff;
}
.nautilus-window .sidebar-row:selected label,
.nautilus-window .sidebar-row:selected image,
.nautilus-window placessidebar row:selected label,
.nautilus-window placessidebar row:selected image {
    color: #ffffff;
}
.nautilus-window paned > separator,
.nautilus-window placessidebar separator {
    background: #d5e3ee;
}
.nautilus-window .floating-bar {
    background: #e4f3fc;
    border-color: #b6d2e9;
    color: #1b3853;
}
.nautilus-window .floating-bar label {
    color: #1b3853;
}
KURO_SOURCE_2
cat > "$stage/styles/folder.svg" <<'KURO_SOURCE_3'
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <defs>
    <linearGradient id="front" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0" stop-color="#75d9ff"/><stop offset="1" stop-color="#2997ee"/>
    </linearGradient>
  </defs>
  <rect x="4" y="21" width="56" height="36" rx="6" fill="#264770" opacity=".14"/>
  <path d="M4 14q0-5 5-5h15l6 5h24q6 0 6 6v27q0 7-7 7H11q-7 0-7-7Z" fill="#277fc9"/>
  <rect x="7" y="16" width="50" height="24" rx="3" fill="#e1f8ff"/>
  <rect x="4" y="19" width="56" height="36" rx="6" fill="#197bcf"/>
  <rect x="4" y="18" width="56" height="35" rx="6" fill="url(#front)"/>
  <path d="M4 24q0-6 6-6h44q6 0 6 6v1q0-5-6-5H10q-6 0-6 5Z" fill="#b5ecff"/>
  <path d="M54 19h-9L26 53h9zM60 26v6L48 53h-4z" fill="#ffffff" opacity=".09"/>
  <!-- emblem -->
</svg>
KURO_SOURCE_3
/usr/bin/python3 "$stage/manager.py" install
