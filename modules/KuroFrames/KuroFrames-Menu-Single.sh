#!/bin/bash
# KuroFrames Sky · GTK 3 GtkMenu. Preview unless explicitly enabled.
set -eu
umask 077
exec /usr/bin/python3 -IB - "$@" <<'KURO_MENU_PY'
import hashlib
import os
from pathlib import Path
import re
import stat
import sys
import tempfile

PLAIN = b"""/* KuroShell sky palette. The menu paints the single outline. */
window.popup,
window.popup.background {
    background: transparent;
    border: none;
    border-radius: 12px;
    box-shadow: none;
}
window.popup decoration,
window.popup.background decoration,
window.popup.csd decoration {
    background: transparent;
    border: none;
    border-radius: 12px;
    box-shadow: 0 2px 6px rgba(12, 36, 64, 0.18);
}
menu,
menu.menu,
menu.context-menu {
    color: #233b59;
    background: #f8fbff;
    border: 1px solid #b6d2e6;
    box-shadow: none;
    border-radius: 12px;
    padding: 5px;
    text-shadow: none;
    -gtk-icon-shadow: none;
}
menu > menuitem {
    color: #233b59;
    background: transparent;
    border-radius: 7px;
    text-shadow: none;
    -gtk-icon-shadow: none;
}
menu > menuitem:hover,
menu > menuitem:focus {
    color: #153b60;
    background: #d7f3ff;
}
menu > menuitem:active {
    color: #153b60;
    background: #afeaff;
}
menu > menuitem:disabled {
    color: #71859b;
    background: transparent;
}
menu > menuitem label,
menu > menuitem arrow,
menu > menuitem image {
    color: inherit;
    text-shadow: none;
    -gtk-icon-shadow: none;
}
menu > separator {
    min-height: 1px;
    margin: 4px 8px;
    padding: 0;
    background: #ccdeed;
    border: none;
    box-shadow: none;
}
"""
ACCENT = PLAIN + b"""
/* Original KuroShell 36 x 5 accent. At each row, stripe edges move
   3 px left over 5 px of height. Normalized x + 0.6y ranges from 0 to 39. */
menu > menuitem:hover:not(:disabled),
menu > menuitem:focus:not(:disabled),
menu > menuitem:active:not(:disabled) {
    background-image: linear-gradient(120.963757deg,
        transparent 17.9487%, #ffe328 17.9487%,
        #ffe328 58.9744%, transparent 58.9744%,
        transparent 66.6667%, #00baf3 66.6667%,
        #00baf3 84.6154%, transparent 84.6154%);
    background-size: 36px 5px;
    background-repeat: no-repeat;
    background-origin: border-box;
    background-position: 0px 0px;
}

/* The popup window may sit between a parent menuitem and its submenu.
   A descendant selector crosses it and covers every deeper menu as well. */
menu menu > menuitem:hover:not(:disabled),
menu menu > menuitem:focus:not(:disabled),
menu menu > menuitem:active:not(:disabled) {
    background-image: none;
}
"""
GTK = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home()/".config")/"gtk-3.0/gtk.css"
TAG = b"/* KuroFrames SkyMenu "
END = b"/* End KuroFrames SkyMenu */"
RULE = re.compile(rb"\n" + re.escape(TAG) + rb"(keep|new) ([a-f0-9]{64}) \*/\n(.*?)" + re.escape(END) + rb"\n",re.S)

def checksum(b):
    return hashlib.sha256(b).hexdigest().encode()

def check_depth(Gtk,Gdk):
    # Compare both branches with the same GtkMenu nesting used by the preview.
    # This provider only exists in this process and never enters gtk.css.
    screen=Gdk.Screen.get_default()
    if screen is None:
        return
    probe=Gtk.CssProvider()
    probe.load_from_data(b"""
        menu > menuitem { transition: none; margin-left: 17px; }
        menu menu > menuitem { margin-left: 23px; }
    """)
    Gtk.StyleContext.add_provider_for_screen(screen,probe,Gtk.STYLE_PROVIDER_PRIORITY_USER+2)
    root=Gtk.Menu()
    def margin(item):
        ctx=item.get_style_context()
        return ctx.get_margin(ctx.get_state()).left
    try:
        pairs=[]
        for title,subtitles in (("New Document",("Empty File","Text Document")),
                                ("Arrange By...",("Name","Size","Type"))):
            branch=Gtk.MenuItem.new_with_label(title)
            root.append(branch)
            child=Gtk.Menu()
            branch.set_submenu(child)
            for name in subtitles:
                row=Gtk.MenuItem.new_with_label(name)
                child.append(row)
                pairs.append((branch,row))
            child.show_all()
        root.show_all()
        results=[(margin(a),margin(b)) for a,b in pairs]
        if any(result!=(17,23) for result in results):
            raise RuntimeError("此环境未能区分两级 GtkMenu，未写入斜纹。请保留纯浅蓝版。检测结果 "+str(results))
    finally:
        root.destroy()
        Gtk.StyleContext.remove_provider_for_screen(screen,probe)


def provider(css):
    import gi
    gi.require_version("Gtk","3.0")
    gi.require_version("Gdk","3.0")
    from gi.repository import Gtk,Gdk
    p=Gtk.CssProvider()
    errors=[]
    p.connect("parsing-error",lambda _,sec,err:errors.append(str(err)))
    p.load_from_data(css)
    if errors:
        raise RuntimeError("GTK 样式检查失败 "+str(errors[0]))
    if css == ACCENT:
        check_depth(Gtk,Gdk)
    return Gtk,Gdk,p

def preview():
    Gtk,Gdk,p=provider(ACCENT)
    if not Gtk.init_check()[0]:
        raise RuntimeError("请从图形桌面的终端打开预览。")
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),p,Gtk.STYLE_PROVIDER_PRIORITY_USER+1)
    w=Gtk.Window(title="KuroFrames · 单层菜单预览")
    w.set_border_width(18)
    w.connect("destroy",Gtk.main_quit)
    b=Gtk.Button(label="点击后移到 New Document，再试试子菜单")
    w.add(b)
    m=Gtk.Menu()
    for title in ("New Folder","New Document",None,"Paste","Undo",None,"Select All",None,
                  "Arrange Icons","Arrange By…",None,"Show Desktop in Files","Open in Terminal",
                  None,"Change Background…",None,"Desktop Icons Settings","Display Settings"):
        if title is None:
            m.append(Gtk.SeparatorMenuItem())
            continue
        row=Gtk.MenuItem.new_with_label(title)
        if title=="Paste":
            row.set_sensitive(False)
        if title in ("New Document","Arrange By…"):
            sub=Gtk.Menu()
            for word in (["Empty File","Text Document"] if title=="New Document" else ["Name","Size","Type"]):
                sub.append(Gtk.MenuItem.new_with_label(word))
            sub.show_all()
            row.set_submenu(sub)
        m.append(row)
    m.show_all()
    b.connect("clicked",lambda btn:m.popup_at_widget(btn,Gdk.Gravity.SOUTH_WEST,Gdk.Gravity.NORTH_WEST,Gtk.get_current_event()))
    w.show_all()
    Gtk.main()

def read():
    try:
        info=GTK.lstat()
    except FileNotFoundError:
        return None,b""
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_nlink!=1:
        raise RuntimeError("保留特殊文件或其他用户的文件 "+str(GTK))
    return stat.S_IMODE(info.st_mode),GTK.read_bytes()

def update(cmd):
    mode,old=read()
    match=RULE.search(old)
    if TAG in old or END in old:
        if (old.count(TAG)!=1 or old.count(END)!=1 or not match or
                checksum(match[3])!=match[2]):
            raise RuntimeError("菜单标记或样式已被手动修改，保留原文件。")
    if cmd=="status":
        state = "未启用"
        if match:
            state = "浅蓝＋一级菜单黄蓝斜纹" if match[3]==ACCENT else ("纯浅蓝" if match[3]==PLAIN else "之前的菜单版本")
        print("当前菜单样式",state,GTK)
        return
    keep=match[1]==b"keep" if match else mode is not None
    if cmd in ("on","plain"):
        css=ACCENT if cmd=="on" else PLAIN
        provider(css)
        block=b"\n"+TAG+(b"keep " if keep else b"new ")+checksum(css)+b" */\n"+css+END+b"\n"
    else:
        block=b""
    new=old[:match.start()]+block+old[match.end():] if match else old+block
    if old==new:
        print("已经是目标状态，没有改动。")
        return
    GTK.parent.mkdir(parents=True,exist_ok=True)
    if mode is not None and not match:
        backup=GTK.with_name("gtk.css.before-skymenu-"+checksum(old).decode()[:12])
        if backup.is_symlink() or (backup.exists() and (not backup.is_file() or backup.read_bytes()!=old)):
            raise RuntimeError("备份文件冲突，保留原配置。")
        if not backup.exists():
            with backup.open("xb") as f:
                f.write(old)
        print("原配置备份",backup)
    with tempfile.TemporaryDirectory(dir=GTK.parent) as tmp:
        pending=Path(tmp)/"gtk.css"
        pending.write_bytes(new)
        pending.chmod(mode if mode is not None else 0o600)
        if read()!=(mode,old):
            raise RuntimeError("gtk.css 已经变化，跳过写入。")
        if not keep and not new:
            GTK.unlink()
        else:
            pending.replace(GTK)
    print({"on":"已启用浅蓝菜单，黄蓝斜纹仅用于一级菜单。","plain":"已启用原版浅蓝菜单，未加斜纹。","off":"已撤销菜单样式。"}[cmd])
    print("新启动的 GTK 3 程序会加载更改。桌面菜单可在下次登录时查看。")

try:
    if os.geteuid()==0:
        raise RuntimeError("请使用当前桌面账户，不要加 sudo。")
    cmd=sys.argv[1] if len(sys.argv)>1 else "preview"
    if len(sys.argv)>2 or cmd not in ("preview","on","plain","off","status"):
        raise RuntimeError("用法  bash KuroFrames-Menu-Single.sh [preview | on | plain | off | status]")
    if cmd=="preview":
        preview()
    else:
        update(cmd)
except (RuntimeError,OSError,ImportError,ValueError) as err:
    sys.exit("KuroFrames · "+str(err))
KURO_MENU_PY
