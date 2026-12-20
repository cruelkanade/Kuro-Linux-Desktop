#!/bin/bash
set -eu
exec /usr/bin/python3 - "$@" <<'PY'
from pathlib import Path
import os,json,sys,subprocess,tempfile,shlex,hashlib,time
from gi.repository import Gio,GLib
uuid='kurosettings-route@kanade.local'
data=Path(GLib.get_user_data_dir())
ext=data/'gnome-shell/extensions'/uuid
marker=Path(GLib.get_user_runtime_dir())/'kurosettings-route.log'
entry=data/'applications/gnome-control-center.desktop'
wrapper=Path.home()/'.local/share/kurosettings-preview/open'
js=r"""const {Gio, GLib} = imports.gi;
const Main = imports.ui.main;
const id = 'gnome-control-center.desktop';
const entry = GLib.build_filenamev([GLib.get_user_data_dir(),'applications',id]);
const wrapper = GLib.build_filenamev([GLib.get_home_dir(),'.local','share','kurosettings-preview','open']);
const marker = GLib.build_filenamev([GLib.get_user_runtime_dir(),'kurosettings-route.log']);
let item=null, prior=null, hook=null, own=false, menu=null, signal=0;
function note(msg) {
    try { GLib.file_set_contents(marker, msg); } catch(e) { log('KuroSettings ' + msg); }
}
function findItem() {
    const agg=Main.panel.statusArea.aggregateMenu;
    const queue=[agg._system?.menu,agg.menu];
    const seen=new Set(), candidates=new Set();
    const names=new Set(['Settings','设置',imports.gettext.dgettext('gnome-shell','Settings')]);
    const info=Gio.DesktopAppInfo.new_from_filename(entry);
    if(info) names.add(info.get_name());
    while(queue.length) {
        const m=queue.shift();
        if(!m || seen.has(m))continue;
        seen.add(m);
        const actions=m._settingsActions;
        const hit=actions?.[id] || actions?.get?.(id);
        if(typeof hit?.activate==='function')return hit;
        for(const row of m._getMenuItems?.() || []) {
            if(row.menu)queue.push(row.menu);
            if(row._getMenuItems)queue.push(row);
            if(names.has(row.label?.text) && typeof row.activate==='function')candidates.add(row);
        }
    }
    return candidates.size===1 ? [...candidates][0] : null;
}
function release() {
    if(item && item.activate===hook) {
        if(own)item.activate=prior;
        else delete item.activate;
    }
    item=prior=hook=null;
}
function bindItem() {
    const row=findItem();
    if(row && item===row && row.activate===hook)return;
    release();
    if(!row){note('NO_MATCH');return;}
    item=row;
    own=Object.prototype.hasOwnProperty.call(row,'activate');
    const original=prior=row.activate;
    hook=function(...args) {
        try {
            const info=Gio.DesktopAppInfo.new_from_filename(entry);
            if(info && GLib.shell_parse_argv(info.get_commandline())[1][0]===wrapper &&
               GLib.file_test(wrapper,GLib.FileTest.IS_EXECUTABLE) &&
               GLib.file_test(GLib.build_filenamev([GLib.path_get_dirname(wrapper),'style.so']),GLib.FileTest.IS_REGULAR) &&
               info.launch([],null)) {
                note('LAUNCHED');
                try { menu.close(); } catch(e) { logError(e); }
                return;
            }
        } catch(e) { logError(e); }
        note('FALLBACK');
        return original.apply(this,args);
    };
    item.activate=hook;
    note('READY');
}
function enable() {
    menu=Main.panel.statusArea.aggregateMenu.menu;
    signal=menu.connect('open-state-changed',(_m,open)=>{if(open)bindItem();});
    bindItem();
}
function disable() {
    if(signal)menu.disconnect(signal);
    signal=0;
    release();
    menu=null;
    note('DISABLED');
}
function init() {}
"""
files={'extension.js':js,'metadata.json':json.dumps({'name':'KuroSettings Route','description':'Open the verified user Settings entry from the GNOME 42 system menu','uuid':uuid,'shell-version':['42'],'version':1},indent=2)}
def ctl(*args):
    return subprocess.run(['gnome-extensions',*args],capture_output=True,text=True)
def check():
    if not os.access(wrapper,os.X_OK) or not wrapper.with_name('style.so').is_file():sys.exit('KuroSettings 组件不完整')
    first,_,body=entry.read_bytes().partition(b'\n')
    if first!=b'# KuroSettings managed entry '+hashlib.sha256(body).hexdigest().encode():sys.exit('用户入口非原版 KuroSettings 管理文件，保留原状')
    info=Gio.DesktopAppInfo.new_from_filename(str(entry))
    if not info or shlex.split(info.get_commandline())[0]!=str(wrapper):sys.exit('入口路径不同，保留原状')
def active():
    return uuid in ctl('list','--enabled').stdout.splitlines()
def owned():
    return not ext.is_symlink() and ext.is_dir() and all((ext/n).is_file() and not (ext/n).is_symlink() and (ext/n).read_text()==v for n,v in files.items())
def processes():
    for p in Path('/proc').glob('[0-9]*'):
        try:
            if p.stat().st_uid==os.getuid() and os.readlink(p/'exe')=='/usr/bin/gnome-control-center':
                yield p.name,str(wrapper.with_name('style.so')) in (p/'maps').read_text(errors='replace')
        except OSError:continue
def report():
    print('扩展已启用',active(),'最近事件',marker.read_text()[:30] if marker.is_file() else '无')
    for pid,ok in processes():print('PID',pid,'模块已加载' if ok else '模块未加载')
def main(cmd):
    if os.getuid()==0:sys.exit('无需 sudo')
    if cmd=='status':report();return
    if cmd=='restore':
        if not owned():sys.exit('扩展不存在或已修改，未删除')
        if active():
            r=ctl('disable',uuid)
            if r.returncode or active():sys.exit('扩展未停用，已保留')
        for n in files:(ext/n).unlink()
        if not any(ext.iterdir()):ext.rmdir()
        print('已撤回右上角修复，保留 KuroSettings 和原入口');return
    if cmd not in ('install','test'):sys.exit('install | test | status | restore')
    check()
    if cmd=='install':
        import re
        if not re.search(r'\b42\.',subprocess.check_output(['gnome-shell','--version'],text=True)):sys.exit('只适用于 GNOME 42')
        if not owned():
            if ext.exists() or ext.is_symlink():sys.exit('已有其他同名扩展，未覆盖')
            ext.parent.mkdir(parents=True,exist_ok=True)
            with tempfile.TemporaryDirectory(dir=ext.parent) as tmp:
                stage=Path(tmp)/uuid;stage.mkdir()
                for n,v in files.items():(stage/n).write_text(v)
                stage.rename(ext)
        print('已安装。刷新 GNOME Shell 后运行 test。');return
    if not owned():sys.exit('请先安装扩展')
    if list(processes()):sys.exit('请先关闭 Settings 窗口')
    if uuid not in ctl('list').stdout.splitlines():sys.exit('Shell 尚未发现扩展，请先刷新 GNOME Shell')
    if not active():
        r=ctl('enable',uuid)
        if r.returncode:sys.exit(r.stderr)
    time.sleep(.6)
    report()
    if not active():sys.exit('未启用，请检查 GNOME 扩展开关')
    stamp=marker.stat().st_mtime_ns if marker.exists() else 0
    print('请在 45 秒内点击右上角 Settings',flush=True)
    for _ in range(225):
        if list(processes()):
            time.sleep(1.5)
            report()
            if marker.exists() and marker.stat().st_mtime_ns!=stamp and marker.read_text()=='LAUNCHED' and any(v for _,v in processes()):
                print('本次右上角启动与模块加载均通过');return
            sys.exit('未通过，请保留以上输出')
        time.sleep(.2)
    sys.exit('超时，未检测到 Settings')
main(sys.argv[1] if len(sys.argv)>1 else 'status')
PY
