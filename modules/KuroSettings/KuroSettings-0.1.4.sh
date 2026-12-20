#!/usr/bin/env bash
set -eu
exec /usr/bin/python3 - "$@" <<'PY'
import os,sys,subprocess,tempfile,shutil
from pathlib import Path
src='#define STYLE ".kuro-light { background-color:#f8fbff; color:#233b59; }\\n.kuro-light headerbar {background-image:none;background-color:#e3f3ff;color:#233b59;border-color:#b6d2e6;}\\n.kuro-light separator {background-color:#ccdeed;}\\n.kuro-light frame > border {border-color:#b6d2e6;border-radius:10px;}\\n.kuro-light list.boxed-list, .kuro-light list.content {background-color:#ffffff;border-radius:10px;}\\n.kuro-light switch:checked:not(:disabled), .kuro-light scale highlight {background-image:none;background-color:#00baf3;border-color:#009dd7;}\\n.kuro-light .kuro-nav, .kuro-light .kuro-nav list {background-color:#f8fbff;color:#233b59;}\\n.kuro-light .kuro-nav list > row {border-radius:8px;margin:2px 6px;}\\n.kuro-light .kuro-nav list > row:hover {background:#e5f6ff;color:#153b60;}\\n.kuro-light .kuro-nav list > row:selected {background:#d7f3ff;color:#153b60;}\\n.kuro-light .kuro-nav list > row:selected label, .kuro-light .kuro-nav list > row:selected image {color:#153b60;}\\n.kuro-light .kuro-nav list.kuro-main > row:selected {\\n background-image:linear-gradient(120.963757deg,transparent 17.9487%,#ffe328 17.9487%,#ffe328 58.9744%,transparent 58.9744%,transparent 66.6667%,#00baf3 66.6667%,#00baf3 84.6154%,transparent 84.6154%);\\n background-repeat:no-repeat;background-size:39px 6px;background-position:0 0;\\n}\\n.kuro-light .kuro-nav list > row,\\n.kuro-light .kuro-nav list > row:hover,\\n.kuro-light .kuro-nav list > row:selected,\\n.kuro-light .kuro-nav list.kuro-main > row {\\n transition: none;\\n background-repeat:no-repeat;\\n background-size:39px 6px;\\n background-position:0 0;\\n}\\n.kuro-light .kuro-nav list.kuro-main > row:not(:selected) {background-image:none;}\\n"\n#include <string.h>\n#include <stdlib.h>\n#include <stdio.h>\ntypedef void *P;\ntypedef struct L { P data; struct L *next,*prev; } L;\nextern L *gtk_window_list_toplevels(void),*gtk_container_get_children(P);\nextern void g_list_free(L*),g_free(P),g_object_unref(P);\nextern const char *g_type_name_from_instance(P),*gtk_buildable_get_name(P);\nextern unsigned long gtk_container_get_type(void);\nextern int g_type_check_instance_is_a(P,unsigned long);\nextern P gtk_widget_get_style_context(P),gtk_css_provider_new(void),gdk_screen_get_default(void),g_settings_new(const char*);\nextern char *g_settings_get_string(P,const char*);\nextern void gtk_style_context_add_class(P,const char*),gtk_style_context_remove_class(P,const char*),gtk_style_context_add_provider_for_screen(P,P,unsigned);\nextern void gtk_container_forall(P,void(*)(P,P),P);\nextern int gtk_css_provider_load_from_data(P,const char*,long,P);\nextern unsigned g_timeout_add(unsigned,int(*)(P),P);\nextern unsigned long g_signal_connect_object(P,const char*,void(*)(P,char*,P),P,int);\nstatic P mainlist;\nstatic int best,tries;\nstatic void mark(P w,const char *c){gtk_style_context_add_class(gtk_widget_get_style_context(w),c);}\nstatic void walk(P w,P nav){\n const char *t=g_type_name_from_instance(w);\n if(!strcmp(t,"CcPanelList")){nav=w;mark(w,"kuro-nav");}\n if(nav && !strcmp(t,"GtkListBox")){\n   const char *n=gtk_buildable_get_name(w);\n   L *a=gtk_container_get_children(w);int count=0;\n   for(L *i=a;i;i=i->next)count++;\n   g_list_free(a);\n   if(n && (strstr(n,"search")||strstr(n,"privacy")||strstr(n,"details")))count=0;\n   if(n && (!strcmp(n,"main_listbox")||!strcmp(n,"main_list_box")))count+=100;\n   if(count>best){best=count;mainlist=w;}\n }\n if(g_type_check_instance_is_a(w,gtk_container_get_type()))gtk_container_forall(w,walk,nav);\n}\nextern P gtk_widget_get_settings(P);\nextern void g_object_set(P,const char*,...);\nextern void gtk_settings_reset_property(P,const char*);\nstatic int paused;\nstatic void update(P g,char *key,P win){\n char *scheme=g_settings_get_string(g,"color-scheme"),*theme=g_settings_get_string(g,"gtk-theme");\n if(strcmp(scheme,"prefer-dark") && !strncmp(theme,"Yaru",4) && !strstr(theme,"dark")){\n   if(!paused){g_object_set(gtk_widget_get_settings(win),"gtk-enable-animations",0,NULL);paused=1;}\n   mark(win,"kuro-light");\n }else{\n   gtk_style_context_remove_class(gtk_widget_get_style_context(win),"kuro-light");\n   if(paused){gtk_settings_reset_property(gtk_widget_get_settings(win),"gtk-enable-animations");paused=0;}\n }\n g_free(scheme);g_free(theme);\n}\nstatic P prefs;\nstatic int attach(P unused){\n L *all=gtk_window_list_toplevels();P w=NULL;\n for(L *a=all;a;a=a->next)if(!strcmp(g_type_name_from_instance(a->data),"CcWindow")){w=a->data;break;}\n g_list_free(all);\n if(!w)return ++tries<120;\n best=0;mainlist=NULL;walk(w,NULL);\n if(mainlist){mark(mainlist,"kuro-main");mainlist=NULL;}\n else fprintf(stderr,"KuroSettings: primary sidebar not detected\\n");\n P provider=gtk_css_provider_new();\n if(!gtk_css_provider_load_from_data(provider,STYLE,-1,NULL)){g_object_unref(provider);return 0;}\n gtk_style_context_add_provider_for_screen(gdk_screen_get_default(),provider,810);g_object_unref(provider);\n prefs=g_settings_new("org.gnome.desktop.interface");\n g_signal_connect_object(prefs,"changed::color-scheme",update,w,0);\n g_signal_connect_object(prefs,"changed::gtk-theme",update,w,0);\n update(prefs,NULL,w);fprintf(stderr,"KuroSettings: attached to CcWindow\\n");return 0;\n}\nvoid gtk_module_init(int *argc,char ***argv){\n const char *old=getenv("KURO_OLD_MODULES");\n if(old && *old)setenv("GTK_MODULES",old,1);else unsetenv("GTK_MODULES");\n unsetenv("KURO_OLD_MODULES");\n g_timeout_add(100,attach,NULL);\n}\n'
ff='/* KuroFrames Firefox 1 begin */\n#contentAreaContextMenu, #contentAreaContextMenu menupopup {\n --panel-background:#f8fbff !important;\n --panel-color:#233b59 !important;\n --panel-border-color:#b6d2e6 !important;\n --panel-border-radius:12px !important;\n --panel-shadow:0 6px 18px #153b6026 !important;\n}\n#contentAreaContextMenu :is(menu,menuitem):not([disabled="true"]){\n color:#233b59 !important;border-radius:8px !important;\n}\n#contentAreaContextMenu :is(menu,menuitem)[_moz-menuactive="true"]:not([disabled="true"]){\n background:#d7f3ff !important;color:#153b60 !important;\n}\n#contentAreaContextMenu > :is(menu,menuitem)[_moz-menuactive="true"]:not([disabled="true"]){\n background-image:linear-gradient(120.963757deg,transparent 17.9487%,#ffe328 17.9487%,#ffe328 58.9744%,transparent 58.9744%,transparent 66.6667%,#00baf3 66.6667%,#00baf3 84.6154%,transparent 84.6154%) !important;\n background-position:0 0 !important;background-size:39px 6px !important;background-repeat:no-repeat !important;\n}\n#contentAreaContextMenu menuseparator {border-color:#ccdeed !important;}\n/* KuroFrames Firefox 1 end */\n'
home=Path.home()
dest=home/'.local/share/kurosettings-preview'
launcher=dest/'open'
desktop=Path(os.environ.get('XDG_DATA_HOME') or home/'.local/share')/'applications/kurosettings-preview.desktop'
tag='# KuroSettings 0.1'
cmd=sys.argv[1] if len(sys.argv)>1 else 'help'
def build(d):
    cc=shutil.which('cc') or shutil.which('gcc')
    if not cc:sys.exit('需要本机 C 编译器，可用 sudo apt install gcc 安装后重试。')
    subprocess.run([cc,'-x','c','-shared','-fPIC','-O2','-Wall','-Werror','-o',str(d/'style.so'),'-','-Wl,-z,defs','-l:libgtk-3.so.0','-l:libgobject-2.0.so.0','-l:libgio-2.0.so.0','-l:libgdk-3.so.0','-l:libglib-2.0.so.0'],input=src.encode(),check=True)
    (d/'open').write_text("""#!/bin/bash
# KuroSettings 0.1
set -eu
dir="$(cd "$(dirname "$0")" && pwd)"
export KURO_OLD_MODULES="${GTK_MODULES-}"
export GTK_MODULES="$dir/style.so${GTK_MODULES:+:$GTK_MODULES}"
exec /usr/bin/gnome-control-center "$@"
""")
    (d/'open').chmod(0o700)
def own(p):
    if p.is_symlink() or (p.exists() and tag not in p.read_text().splitlines()):sys.exit('保留已有文件 '+str(p))
def browser():
    if len(sys.argv)==2:
        roots=[home/'snap/firefox/common/.mozilla/firefox',home/'.mozilla/firefox',home/'.config/mozilla/firefox',home/'.var/app/org.mozilla.firefox/.mozilla/firefox']
        found={p.parent.resolve() for r in roots for p in r.glob('*/prefs.js')}
        if len(found)!=1:sys.exit('找到 %d 个候选配置。请在 about:support 查看配置文件夹，在命令末尾追加带引号的完整目录路径。'%len(found))
        profile=found.pop()
    elif len(sys.argv)==3:profile=Path(sys.argv[2]).expanduser().resolve()
    else:sys.exit('请只指定一个 Firefox 配置目录')
    if not (profile/'prefs.js').is_file():sys.exit('该目录未找到 Firefox prefs.js，未写入')
    f=profile/'chrome/userChrome.css'
    if f.is_symlink() or f.parent.is_symlink():sys.exit('保留链接，未写入')
    data=f.read_bytes() if f.exists() else b''
    block=b'\n'+ff.encode()
    if cmd=='firefox':
        if block in data:return
        if b'KuroFrames Firefox' in data:sys.exit('已有其他版本的样式，保留原文件')
        f.parent.mkdir(exist_ok=True)
        new=data+block
    else:
        if block not in data:sys.exit('未找到完整样式块，未改动')
        new=data.replace(block,b'',1)
    if f.exists():
        fd,backup=tempfile.mkstemp(prefix='userChrome.css.kuro-backup-',dir=f.parent)
        with os.fdopen(fd,'wb') as out:out.write(data)
        print('备份',backup)
    fd,tmp=tempfile.mkstemp(dir=f.parent)
    with os.fdopen(fd,'wb') as out:out.write(new)
    os.replace(tmp,f)
    print('已更新',f,'请完整退出并重启 Firefox。')
import re,hashlib
entry=desktop.with_name('gnome-control-center.desktop')
system=Path('/usr/share/applications')/entry.name
signature='# KuroSettings managed entry '
def owned():
    if entry.is_symlink():sys.exit('保留已有的 Settings 入口链接。')
    if not entry.exists():return False
    first,_,body=entry.read_bytes().partition(b'\n')
    if first!=(signature+hashlib.sha256(body).hexdigest()).encode():
        sys.exit('已有其他用户自定义 Settings 入口，保留原文件，未覆盖。')
    return True
def render():
    body=system.read_text()
    if any(x in str(launcher) for x in ('"','%','\\','$','`','\n')):sys.exit('启动路径含特殊字符，未修改')
    body,count=re.subn(r'(?m)^Exec=(?:/usr/bin/)?gnome-control-center(?=\s|$)',lambda m:'Exec="'+str(launcher)+'"',body)
    if not count:sys.exit('无法识别系统 Settings 启动命令，未修改。')
    body=re.sub(r'(?m)^DBusActivatable=.*$', 'DBusActivatable=false',body).encode()
    return (signature+hashlib.sha256(body).hexdigest()+'\n').encode()+body
def publish(data):
    fd,tmp=tempfile.mkstemp(dir=entry.parent)
    try:
        with os.fdopen(fd,'wb') as out:out.write(data)
        os.chmod(tmp,0o644)
        os.replace(tmp,entry)
    finally:Path(tmp).unlink(missing_ok=True)
def status():
    from gi.repository import Gio
    try:info=Gio.DesktopAppInfo.new(entry.name)
    except (TypeError,ValueError):info=None
    print('Settings 入口',info.get_filename() if info else '未找到')
    print('独立入口', '存在' if desktop.exists() else '无')
    found=False
    for proc in Path('/proc').glob('[0-9]*'):
        try:
            if proc.stat().st_uid!=os.getuid() or os.readlink(proc/'exe')!='/usr/bin/gnome-control-center':continue
            found=True
            print('Settings 进程',proc.name,'已加载 KuroSettings' if str(dest/'style.so') in (proc/'maps').read_text(errors='replace') else '未检测到已安装的样式模块，请完全关闭 Settings 再从菜单打开')
        except OSError:continue
    if not found:print('当前未检测到 Settings 进程')

def running():
    for proc in Path('/proc').glob('[0-9]*'):
        try:
            if proc.stat().st_uid==os.getuid() and os.readlink(proc/'exe')=='/usr/bin/gnome-control-center':
                yield proc
        except OSError:pass

def verify(mode):
    import time
    from gi.repository import Gio
    g=Gio.Settings.new('org.gnome.desktop.interface')
    theme=g.get_string('gtk-theme')
    scheme=g.get_string('color-scheme')
    print('GTK',theme,'外观',scheme,flush=True)
    if not theme.startswith('Yaru') or 'dark' in theme or scheme=='prefer-dark':
        print('当前外观不满足浅色样式启用条件。没有改变主题。')
    if not owned() or not launcher.is_file() or not (dest/'style.so').is_file():
        sys.exit('用户入口或模块缺失，请运行 install')
    from shlex import split
    app=Gio.DesktopAppInfo.new_from_filename(str(entry))
    if not app or split(app.get_commandline())[0]!=str(launcher):sys.exit('入口命令异常')
    print('用户入口指向 KuroSettings，启动器可执行',os.access(launcher,os.X_OK),flush=True)
    if list(running()):sys.exit('请先关闭所有 Settings 窗口，再运行本命令。')
    if mode=='verify':
        if not app.launch([],None):sys.exit('GIO 启动失败')
    elif mode=='direct':
        subprocess.Popen([str(launcher)],stdin=subprocess.DEVNULL)
    else:print('请在 45 秒内点击右上角 → Settings',flush=True)
    deadline=time.monotonic()+(45 if mode=='menu' else 10)
    while time.monotonic()<deadline:
        procs=list(running())
        if procs:
            time.sleep(1.2)
            for proc in running():
                try:maps=(proc/'maps').read_text(errors='replace')
                except OSError:continue
                ok=str(dest/'style.so') in maps
                print(mode,'PID',proc.name,'模块已加载' if ok else '模块未加载')
                if not ok:sys.exit(2)
                return
        time.sleep(.2)
    sys.exit('未检测到持续运行的 Settings 窗口')

if os.getuid()==0:sys.exit('请勿使用 sudo 运行')
if cmd in ('firefox','firefox-off'):browser()
elif cmd in ('verify','direct','menu'):verify(cmd)
elif cmd=='status':status()
elif cmd=='check':
    with tempfile.TemporaryDirectory() as d:build(Path(d));print('编译与链接通过')
elif cmd in ('preview','install','restore'):
    if dest.is_symlink():sys.exit('目标目录是链接，已停止')
    own(desktop);own(launcher)
    if dest.exists() and not launcher.is_file():sys.exit('保留非本程序目录')
    if cmd=='restore':
        if owned():entry.unlink()
        desktop.unlink(missing_ok=True)
        if dest.exists():
            for n in ('open','style.so'):(dest/n).unlink(missing_ok=True)
            if not any(dest.iterdir()):dest.rmdir()
        print('已恢复原版 Settings 入口')
    else:
        exe='/usr/bin/gnome-control-center'
        if not Path(exe).exists() or 'libgtk-3.so' not in subprocess.check_output(['ldd',exe],text=True):sys.exit('需要 GTK 3 版 GNOME Settings')
        if cmd=='preview' and subprocess.run(['pgrep','-u',str(os.getuid()),'-f','^(/usr/bin/)?gnome-control-center( |$)'],stdout=subprocess.DEVNULL).returncode==0:sys.exit('请先关闭已打开的 Settings 窗口，再预览。')
        if cmd=='install':
            owned()
            content=render()
        dest.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            d=Path(tmp);build(d)
            if cmd=='preview':sys.exit(subprocess.call([str(d/'open')]))
            dest.mkdir(mode=0o700,exist_ok=True)
            for n in ('style.so','open'):
                path=dest/n
                if path.is_symlink():sys.exit('保留已有链接')
                if path.is_file() and path.read_bytes()==(d/n).read_bytes() and (n!='open' or os.access(path,os.X_OK)):continue
                os.replace(d/n,path)
            desktop.parent.mkdir(parents=True,exist_ok=True)
            if not entry.exists() or entry.read_bytes()!=content:publish(content)
            desktop.unlink(missing_ok=True)
            print('已合并到 Settings 入口。关闭所有设置窗口后，从右上角重新打开 Settings。')
            status()
else:print('verify | menu | direct | preview | install | status | restore | check | firefox PROFILE | firefox-off PROFILE')
PY
