import os
os.environ["GSETTINGS_BACKEND"]="memory"
import snapshot as s
import tempfile
from pathlib import Path
from gi.repository import Gio
with tempfile.TemporaryDirectory() as t:
    s.home=Path(t);s.store=s.home/'snap';s.store.mkdir()
    s.g=Gio.Settings.new('org.gnome.desktop.interface')
    s.g.set_string('icon-theme','KuroFrames-Blue')
    f=dict(enabled=True,active=True,route=True)
    s.flags=lambda:f.copy()
    def ctl(cmd):f['active' if cmd in ('start','stop') else 'enabled']=cmd in ('start','enable')
    def run(*a):
        if a[0]=='gnome-extensions':f['route']=a[1]=='enable'
    s.ctl=ctl;s.run=run
    for name in s.paths:
        p=s.home/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('before')
    d=s.snapshot('pre')
    for name in s.paths:(s.home/name).write_text('new')
    f.update(route=False,enabled=False,active=False)
    s.g.set_string('icon-theme','Yaru')
    s.restore(d)
    assert all(f.values()) and all((s.home/x).read_text()=='before' for x in s.paths)
    assert s.g.get_string('icon-theme')=='KuroFrames-Blue'
    for name in s.paths:(s.home/name).unlink()
    f.update(route=False,enabled=False,active=False)
    empty=s.snapshot('pre')
    for name in s.paths:(s.home/name).write_text('new')
    f.update(route=True,enabled=True,active=True)
    s.restore(empty)
    assert not any(f.values()) and not any((s.home/n).exists() for n in s.paths)
    (d/s.paths[0]).write_text('bad')
    try:s.restore(d)
    except RuntimeError as err:assert '校验失败' in str(err)
    else:raise AssertionError
    print('PASS')
