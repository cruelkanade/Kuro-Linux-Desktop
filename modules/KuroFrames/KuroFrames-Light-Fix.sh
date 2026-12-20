#!/usr/bin/env bash
set -eu
exec /usr/bin/python3 - "$0" "${1:-status}" <<'PY'
import os,sys,json,subprocess,tempfile,time
from pathlib import Path
from gi.repository import Gio,GLib
home=Path.home()
folder=home/'.local/share/kuroframes-light-link'
script=folder/'link.sh'
state=folder/'original.json'
name='kuroframes-light-link.service'
unit=Path(os.environ.get('XDG_CONFIG_HOME') or home/'.config')/'systemd/user'/name
target='KuroFrames-Blue'
icons=Path(os.environ.get('XDG_DATA_HOME') or home/'.local/share')/'icons'/target
g=Gio.Settings.new('org.gnome.desktop.interface')
key='icon-theme'
def current():return g.get_string(key)
def yaru(x):return x=='Yaru' or x.startswith('Yaru-')
def valid():
    try:
        meta=json.loads((icons/'.kuroframes-folders.json').read_text())
        return (not icons.is_symlink() and (icons/'scalable/places/folder.svg').is_file()
                and 'Inherits='+meta['parent'] in (icons/'index.theme').read_text().splitlines()
                and meta['parent']!=target)
    except (OSError,ValueError,TypeError,KeyError):return False
def write(value):
    if not g.is_writable(key):raise RuntimeError('图标主题已锁定')
    if value is None:g.reset(key)
    elif not g.set_string(key,value):raise RuntimeError('图标主题写入失败')
    Gio.Settings.sync()
    if value is not None and current()!=value:raise RuntimeError('图标主题写入后校验失败')
def ctl(*args,check=True):
    return subprocess.run(['systemctl','--user',*args],check=check).returncode
service="""[Unit]
Description=KuroFrames folder icon theme link
PartOf=graphical-session.target
After=graphical-session-pre.target

[Service]
Type=exec
ExecStart=/usr/bin/bash "%h/.local/share/kuroframes-light-link/link.sh" watch
Restart=on-failure
RestartSec=5

[Install]
WantedBy=graphical-session.target
"""
def watch():
    # Keep the pre-transition icon through either ordering of GNOME notifications.
    pending=0
    before=current()
    appearance=False
    def settle():
        nonlocal pending,before,appearance
        pending=0
        now=current()
        repair=appearance and before==target and yaru(now)
        appearance=False
        before=now
        if repair and valid() and current()==now:
            try:
                write(target)
                print('已恢复蓝色文件夹',flush=True)
            except RuntimeError as err:print(err,file=sys.stderr,flush=True)
            before=current()
        return False
    def changed(settings,k):
        nonlocal pending,appearance
        if k!=key:appearance=True
        if pending:GLib.source_remove(pending)
        pending=GLib.timeout_add(1000,settle)
    for k in (key,'color-scheme','gtk-theme'):
        g.connect('changed::'+k,changed)
        g.get_string(k)
    GLib.MainLoop().run()
def main(cmd):
    if cmd=='watch':return watch()
    if cmd=='status':
        print('外观',g.get_string('color-scheme'),'图标',current(),'蓝色文件夹资源', '正常' if valid() else '缺失或不匹配')
        if state.exists():ctl('is-active',name,check=False)
        else:print('未安装联动。可用 install / restore / status')
        return
    if cmd not in ('install','restore'):raise RuntimeError('可用 install / restore / status')
    if os.getuid()==0:raise RuntimeError('请用普通桌面用户运行，不要使用 sudo')
    if any(p.is_symlink() for p in (folder,unit,state,script)):raise RuntimeError('目标路径为链接，已停止')
    if unit.exists() and unit.read_text()!=service:raise RuntimeError('已有其他同名服务，已保留')
    if cmd=='restore':
        if not state.exists():print('没有待恢复的安装记录');return
        old=json.loads(state.read_text())['value']
        if unit.exists():
            ctl('disable','--now',name)
            unit.unlink()
        ctl('daemon-reload')
        if current()==target:write(old)
        if script.exists():script.unlink()
        state.unlink()
        if not any(folder.iterdir()):folder.rmdir()
        print('已移除联动，当前图标',current())
        return
    if not valid():raise RuntimeError('未找到完整的 KuroFrames 0.2.0 蓝色文件夹资源。未修改设置。')
    if current()!=target and not yaru(current()):raise RuntimeError('已保留手选图标主题 '+current())
    if not g.is_writable(key):raise RuntimeError('图标主题已锁定')
    src=Path(sys.argv[1]).read_bytes()
    if not state.exists() and (script.exists() or unit.exists()):raise RuntimeError('同名文件缺少安装记录，未覆盖')
    if script.exists() and script.read_bytes()!=src:raise RuntimeError('已安装脚本有差异，请先 restore')
    ctl('daemon-reload')
    folder.mkdir(parents=True,exist_ok=True,mode=0o700)
    unit.parent.mkdir(parents=True,exist_ok=True)
    first=not state.exists()
    if first:
        with state.open('x') as out:json.dump({'value':current() if g.get_user_value(key)!=None else None},out)
    try:
        if not script.exists():script.write_bytes(src)
        if not unit.exists():unit.write_text(service)
        ctl('daemon-reload')
        ctl('enable','--now',name)
        time.sleep(.4)
        ctl('is-active','--quiet',name)
        if current()!=target:write(target)
    except Exception:
        if first:main('restore')
        raise
    print('已启用蓝色文件夹联动。当前图标',current())
    print('恢复命令  bash ~/.local/share/kuroframes-light-link/link.sh restore')
try:main(sys.argv[2])
except Exception as err:
    print('操作未完成',err,file=sys.stderr)
    sys.exit(1)
PY
