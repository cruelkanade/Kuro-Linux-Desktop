"""Run on Ubuntu desktop after dependency check. Creates short-lived test terminals."""
import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from kuroshell import App, GLib
app=App()
app.register(None)
w=app.make_window()
p=w.new_tab(str(Path.home()),["/bin/sh","-c","printf 'KURO-SMOKE\\n'; sleep 25"])
w.present()
loop=GLib.MainLoop()
status=[1]
def check():
    if p.pid is None:
        if p.exited:loop.quit();return False
        return True
    try:
        pid=p.pid
        w2=app.make_window()
        w.transfer_page(p,w2)
        assert p.window() is w2 and p.pid==pid
        os.kill(pid,0)
        w3=app.make_window()
        w2.transfer_page(p,w3)
        assert p.window() is w3 and p.pid==pid
        os.kill(pid,0)
        w3.close_page(p,False)
        status[0]=0
        print("PASS: real PTY spawned, same process survived two window transfers")
    finally:loop.quit()
    return False
GLib.timeout_add(200,check)
GLib.timeout_add_seconds(8,lambda:(loop.quit(),False)[1])
loop.run()
for win in app.get_windows():win.destroy()
sys.exit(status[0])
