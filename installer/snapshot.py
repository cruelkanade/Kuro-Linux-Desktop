#!/usr/bin/python3
import os,sys,shutil,json,fcntl,hashlib,subprocess,tempfile
from pathlib import Path
from datetime import datetime
from gi.repository import Gio
home=Path.home()
state=home/'.local/state/kuro-desktop'
store=state/'snapshots-v3'
uid='kurosettings-route@kanade.local'
unit='kuroframes-light-link.service'
paths=['Apps/KuroCursor','Plugins/KuroShell','Scripts/kuro-frames','.config/gtk-3.0/gtk.css','.config/systemd/user/'+unit,
       '.local/bin/kuroshell','.local/bin/kurocursor']
paths+=['.local/share/'+s for s in ['kuroframes','icons/KuroFrames-Blue','kuroframes-rabbit','kuroframes-light-link','kurosettings-preview','gnome-shell/extensions/'+uid]]
paths+=['.local/share/applications/'+s+'.desktop' for s in ['io.github.kanade.KuroShell','kurocursor','gnome-control-center','kurosettings-preview']]
paths+=['.icons/BlueArchive-'+s for s in ('Regular','Mini','Millennium','Millennium-Animated')]
def run(*a):
    return subprocess.check_output(a,text=True).strip()
def ctl(*a):
    run('systemctl','--user',*a,unit)
def flags():
    enabled=run('gnome-extensions','list','--enabled').splitlines()
    info=run('systemctl','--user','show','-p','UnitFileState','-p','ActiveState',unit)
    return dict(route=uid in enabled,enabled='UnitFileState=enabled' in info.splitlines(),active='ActiveState=active' in info.splitlines())
def check(p):
    if p.is_symlink() or p.resolve()!=p.absolute():raise RuntimeError('路径存在链接，保留原状 '+str(p))
def digest(p):
    h=hashlib.sha256()
    for x in [p,*sorted(p.rglob('*'))]:
        h.update(str(x.relative_to(p)).encode()+b'\0')
        if x.is_symlink():h.update(b'L'+os.fsencode(os.readlink(x)))
        elif x.is_file():h.update(b'F'+hashlib.sha256(x.read_bytes()).digest())
        elif x.is_dir():h.update(b'D')
        else:raise RuntimeError(str(x))
    return h.hexdigest()
def copy(p,q):
    q.parent.mkdir(parents=True,exist_ok=True)
    if p.is_dir():shutil.copytree(p,q,symlinks=True)
    else:shutil.copy2(p,q)
def snapshot(kind):
    meta=flags()
    v=g.get_user_value('icon-theme')
    meta.update(icon=v.unpack() if v is not None else None,home=str(home),items={})
    with tempfile.TemporaryDirectory(dir=store) as tmp:
        d=Path(tmp)/'snapshot';d.mkdir()
        for rel in paths:
            p=home/rel;check(p)
            if p.exists():
                copy(p,d/rel)
                meta['items'][rel]=digest(d/rel)
        (d/'record.json').write_text(json.dumps(meta))
        final=store/(kind+'-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
        d.rename(final)
    return final
def restore(d):
    check(d)
    if d.parent!=store:raise RuntimeError('仅接受本机 v3 快照')
    m=json.loads((d/'record.json').read_text())
    if m['home']!=str(home) or not set(m['items'])<=set(paths):raise RuntimeError('快照不匹配')
    for rel,value in m['items'].items():
        check(d/rel)
        if digest(d/rel)!=value:raise RuntimeError('快照校验失败 '+rel)
    print('恢复前保护快照',snapshot('rescue'),flush=True)
    now=flags()
    if now['route'] and not m['route']:run('gnome-extensions','disable',uid)
    if now['active']:ctl('stop')
    if now['enabled'] and not m['enabled']:ctl('disable')
    for rel in paths:
        p=home/rel
        if rel in m['items'] and p.exists() and digest(p)==m['items'][rel]:continue
        if not p.exists() and rel not in m['items']:continue
        p.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=p.parent) as tmp:
            new,old=Path(tmp)/'new',Path(tmp)/'old'
            if rel in m['items']:copy(d/rel,new)
            if p.exists():p.rename(old)
            try:
                if new.exists():new.rename(p)
            except BaseException:
                if old.exists():old.rename(p)
                raise
    if m['icon'] is None:g.reset('icon-theme')
    elif not g.set_string('icon-theme',m['icon']):raise RuntimeError('图标主题写入失败')
    Gio.Settings.sync()
    run('systemctl','--user','daemon-reload')
    if m['enabled']:ctl('enable')
    if m['active']:ctl('start')
    if m['route'] and not flags()['route']:run('gnome-extensions','enable',uid)
    if flags()!= {k:m[k] for k in ('enabled','active','route')}:raise RuntimeError('服务或扩展状态待确认')
    print('快照恢复完成')
def main():
    global g
    if not os.getuid():sys.exit('不要使用 sudo')
    os.umask(0o077)
    for k,p in [('XDG_CONFIG_HOME','.config'),('XDG_DATA_HOME','.local/share')]:
        if os.getenv(k) and Path(os.environ[k])!=home/p:sys.exit('当前版本只支持默认 XDG 路径')
    check(store);store.mkdir(parents=True,exist_ok=True)
    fd=os.open(store,os.O_RDONLY)
    fcntl.flock(fd,fcntl.LOCK_EX)
    g=Gio.Settings.new('org.gnome.desktop.interface')
    command=sys.argv[1]
    if command=='backup':print(snapshot('pre'))
    elif command=='restore':
        d=Path(sys.argv[2]).absolute() if len(sys.argv)>2 else max(store.glob('pre-*'),default=None)
        if not d:sys.exit('没有新版快照，旧 tar.gz 不会自动解压')
        print('目标快照',d)
        if input('恢复上述快照并覆盖模块目录？[y/N] ').lower() in ('y','yes'):restore(d)
if __name__=='__main__':main()
