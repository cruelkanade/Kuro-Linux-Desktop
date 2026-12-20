#!/usr/bin/env python3
"""KuroShell -- independent GTK3/VTE terminal for Ubuntu."""
import argparse
import os
import sys
import re
from pathlib import Path
from urllib.parse import unquote, urlparse
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Vte", "2.91")
from gi.repository import Gtk, Gdk, Gio, GLib, Vte, Pango
from settings import load, save, catalog, import_zip, import_image
from background import Background

ROOT = Path(__file__).resolve().parent.parent
PALETTE = ("#263e54","#a52440","#18724e","#805600","#245fa7","#794696","#126f85","#536a7c",
           "#596e82","#b9314a","#19794c","#895e0a","#2367bb","#854ca4","#087c96","#e5edf5")
def color(value):
    c=Gdk.RGBA(); c.parse(value); return c

def local_cwd(term, default):
    try:
        uri=term.get_current_directory_uri()
        if uri:
            parsed=urlparse(uri)
            if parsed.scheme=="file" and parsed.netloc in ("","localhost",os.uname().nodename):
                p=unquote(parsed.path)
                if os.path.isdir(p): return p
        if term.get_pty():
            pid=os.tcgetpgrp(term.get_pty().get_fd())
            p=os.readlink(f"/proc/{pid}/cwd")
            if os.path.isdir(p): return p
    except (OSError, GLib.Error): pass
    return default if os.path.isdir(default) else str(Path.home())

def confirm(parent, title, detail):
    d=Gtk.MessageDialog(transient_for=parent,modal=True,message_type=Gtk.MessageType.QUESTION,
                        buttons=Gtk.ButtonsType.NONE,text=title)
    d.format_secondary_text(detail); d.add_button("Cancel",Gtk.ResponseType.CANCEL); d.add_button("Close",Gtk.ResponseType.OK)
    d.set_default_response(Gtk.ResponseType.CANCEL)
    result=d.run(); d.destroy(); return result==Gtk.ResponseType.OK

def error(parent,message):
    d=Gtk.MessageDialog(transient_for=parent,modal=True,message_type=Gtk.MessageType.ERROR,buttons=Gtk.ButtonsType.CLOSE,text=str(message))
    d.run(); d.destroy()

class Page(Gtk.Overlay):
    def __init__(self, app, cwd, argv=None):
        super().__init__()
        self.app=app; self.cwd=cwd; self.pid=None; self.exited=False
        self.zoom=1.0; self.started=False; self.cancel=Gio.Cancellable()
        self.get_style_context().add_class("kuro-page")
        self.bg=Background(app.settings); self.add(self.bg)
        self.term=Vte.Terminal()
        self.term.set_hexpand(True); self.term.set_vexpand(True)
        self.term.set_scrollback_lines(10000)
        self.term.set_mouse_autohide(True)
        self.term.set_allow_hyperlink(True)
        self.term.set_size(80,24)
        self.term.connect("window-title-changed",self.title_changed)
        self.term.connect("child-exited",self.exit_child)
        self.term.connect("button-press-event",self.context)
        self.term.connect("destroy",lambda *_: self.cancel.cancel())
        self.hbox=Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        self.hbox.pack_start(self.term,True,True,0)
        self.hbox.pack_start(Gtk.Scrollbar(orientation=Gtk.Orientation.VERTICAL,adjustment=self.term.get_vadjustment()),False,False,0)
        self.hbox.set_halign(Gtk.Align.FILL); self.hbox.set_valign(Gtk.Align.FILL)
        self.add_overlay(self.hbox)
        self.argv=argv or [os.environ.get("SHELL") or "/bin/bash"]
        self.title_label=None
        self.apply()

    def apply(self):
        bg=color("#f7fbff")
        self.term.set_clear_background(not self.app.settings["background"])
        self.term.set_colors(color("#263e54"),bg,[color(c) for c in PALETTE])
        self.term.set_color_cursor(color("#397da9"))
        self.term.set_color_highlight(color("#c6e4f8"))
        self.term.set_color_highlight_foreground(color("#233d55"))
        self.term.set_font(Pango.FontDescription.from_string(self.app.settings["font"]))
        self.term.set_font_scale(self.zoom)
        self.bg.refresh()

    def start(self):
        if self.started: return
        self.started=True
        env=[f"{k}={v}" for k,v in os.environ.items() if k not in ("TERM","COLORTERM","VTE_VERSION")]
        env.append("COLORTERM=truecolor")
        # No shell interpolation: argv is passed directly to VTE.
        try:
            self.term.spawn_async(Vte.PtyFlags.DEFAULT,self.cwd,self.argv,env,GLib.SpawnFlags.SEARCH_PATH,
                                  None,None,-1,self.cancel,self.spawn_done,None)
        except Exception as exc:
            self.spawn_done(self.term,-1,exc)

    def spawn_done(self,terminal,pid,err,*_):
        if self.cancel.is_cancelled(): return
        self.pid=pid if not err and pid>0 else None
        if err:
            self.exited=True
            self.term.feed(("\r\nCannot start shell: "+str(err)+"\r\n").encode())
            self.title_changed()

    def exit_child(self,terminal,status):
        self.exited=True
        # Keep explicit command output visible; ordinary exit closes normal tabs.
        if len(self.argv)==1 and self.pid:
            window=self.window()
            if window: GLib.idle_add(window.close_page,self,False)
        else:
            self.term.feed(f"\r\n[Process exited: {os.waitstatus_to_exitcode(status)}]\r\n".encode())
            self.title_changed()

    def title(self):
        return self.term.get_window_title() or ("Exited" if self.exited else "Terminal")

    def title_changed(self,*_):
        if self.title_label:
            self.title_label.set_text(self.title())
            self.title_label.set_tooltip_text(self.title())
        window=self.window()
        if window: window.update_title()

    def window(self):
        top=self.get_toplevel()
        return top if isinstance(top,ShellWindow) else None

    def busy(self):
        if self.exited: return False
        if not self.pid: return True
        try:
            # Foreground job or any direct background job should trigger confirmation.
            if os.tcgetpgrp(self.term.get_pty().get_fd()) != self.pid: return True
            return bool(Path(f"/proc/{self.pid}/task/{self.pid}/children").read_text().strip())
        except (OSError,AttributeError): return True

    def copy_text(self):
        # A stray copy without a selection must not replace the clipboard.
        if self.term.get_has_selection():
            self.term.copy_clipboard_format(Vte.Format.TEXT)

    def paste_text(self):
        self.term.grab_focus()
        self.term.paste_clipboard()

    def context(self,term,event):
        if event.button!=3: return False
        window=self.window()
        if not window: return False
        window.menu_at(event,[("Copy",self.copy_text),
            ("Paste",self.paste_text),("Select All",self.term.select_all),
            ("Find…",window.find),("New Tab",window.new_tab),("New Window",window.new_window),
            ("Preferences",self.app.preferences)])
        return True

def clipboard_key(event):
    """Match only Ctrl+Shift+C/V/P, without depending on lock keys."""
    mods = Gdk.ModifierType
    required = mods.CONTROL_MASK | mods.SHIFT_MASK
    mask = (required | mods.MOD1_MASK | mods.MOD4_MASK | mods.MOD5_MASK |
            mods.SUPER_MASK | mods.META_MASK | mods.HYPER_MASK)
    if event.state & mask != required:
        return None
    key = Gdk.keyval_to_lower(event.keyval)
    # If the current layout already produced a Latin letter, respect the layout.
    # Otherwise try the base group, e.g. after changing input language.
    if not Gdk.KEY_a <= key <= Gdk.KEY_z and event.hardware_keycode:
        display = Gdk.Display.get_default()
        if display:
            km = Gdk.Keymap.get_for_display(display)
            result = km.translate_keyboard_state(event.hardware_keycode, mods(0), 0)
            if result[0]:
                key = Gdk.keyval_to_lower(result[1])
    return {Gdk.KEY_c:"copy", Gdk.KEY_v:"paste", Gdk.KEY_p:"ignore"}.get(key)


class ShellWindow(Gtk.ApplicationWindow):
    def __init__(self,app):
        super().__init__(application=app)
        self.app=app; self.set_default_size(900,570)
        self.set_title("KuroShell")
        self.connect("delete-event",self.on_delete)
        self.connect("key-press-event",self.clipboard_shortcut)
        self.connect("notify::is-active",self.focus_changed)
        self.header=Gtk.HeaderBar()
        self.header.set_show_close_button(True); self.header.set_title("KuroShell")
        self.header.get_style_context().add_class("kuro-header")
        self.set_titlebar(self.header)
        new=Gtk.Button.new_from_icon_name("list-add-symbolic",Gtk.IconSize.BUTTON)
        new.set_tooltip_text("New tab (Ctrl+Shift+T)"); new.connect("clicked",lambda *_:self.new_tab())
        self.header.pack_start(new)
        menu=Gtk.MenuButton(); menu.set_image(Gtk.Image.new_from_icon_name("open-menu-symbolic",Gtk.IconSize.BUTTON)); self.header.pack_end(menu)
        self.notebook=Gtk.Notebook()
        self.notebook.get_style_context().add_class("kuro-notebook")
        self.notebook.set_scrollable(True); self.notebook.set_show_border(False); self.notebook.set_group_name("kuroshell-sessions")
        self.notebook.connect("switch-page",self.switched)
        self.notebook.connect("page-added",self.added)
        self.notebook.connect("page-removed",self.removed)
        self.notebook.connect("create-window",self.drag_out)
        self.add(self.notebook)
        groups=[[
            ("New Tab","new-tab",self.new_tab,["<Ctrl><Shift>t"]),("New Window","new-window",self.new_window,["<Ctrl><Shift>n"]),
            ("Detach Tab","detach",self.detach,[]),("Move Tab to Window…","move-tab",self.choose_window,[]),("Close Tab","close-tab",self.close_active,["<Ctrl><Shift>w"]),
            ("Close Window","close-window",self.close,["<Ctrl><Shift>q"])],
            [("Copy","copy",self.copy_text,[]),
             ("Paste","paste",self.paste_text,[]),
             ("Select All","select-all",lambda:self.with_term(lambda t:t.select_all()),["<Ctrl><Shift>a"]),
             ("Find…","find",self.find,["<Ctrl><Shift>f"]),
             ("Reset","reset",lambda:self.with_term(lambda t:t.reset(True,False)),[])],
            [("Zoom In","zoom-in",lambda:self.change_zoom(.1),["<Ctrl>plus","<Ctrl>equal","<Ctrl>KP_Add"]),
             ("Zoom Out","zoom-out",lambda:self.change_zoom(-.1),["<Ctrl>minus","<Ctrl>KP_Subtract"]),
             ("Normal Size","zoom-reset",lambda:self.change_zoom(0),["<Ctrl>0"]),
             ("Full Screen","fullscreen",self.toggle_fullscreen,["F11"]),
             ("Preferences","preferences",app.preferences,[])]]
        model=Gio.Menu()
        for group in groups:
            sub=Gio.Menu()
            for title,name,fn,keys in group:
                act=Gio.SimpleAction.new(name,None); act.connect("activate",lambda a,b,f=fn:f()); self.add_action(act)
                if keys: app.set_accels_for_action("win."+name,keys)
                sub.append(title,"win."+name)
            model.append_section(None,sub)
        for name,offset,keys in [("next-tab",1,["<Ctrl>Page_Down"]),("previous-tab",-1,["<Ctrl>Page_Up"])]:
            act=Gio.SimpleAction.new(name,None); act.connect("activate",lambda a,b,n=offset:self.cycle(n)); self.add_action(act)
            app.set_accels_for_action("win."+name,keys)
        menu.set_menu_model(model)

    def copy_text(self):
        page = self.active()
        if page:
            page.copy_text()

    def paste_text(self):
        page = self.active()
        if page:
            page.paste_text()

    def clipboard_shortcut(self, widget, event):
        # One route before GTK propagates the event to VTE. No duplicate
        # accelerator, latch, clipboard polling, or synthetic keyboard input.
        action = clipboard_key(event)
        if action is None:
            return False
        if action != "ignore":
            self.lookup_action(action).activate(None)
        return True

    def focus_changed(self,*_):
        if self.is_active(): self.app.last_window=self

    def active(self):
        return self.notebook.get_nth_page(self.notebook.get_current_page()) if self.notebook.get_n_pages() else None

    def pages(self):
        return [self.notebook.get_nth_page(i) for i in range(self.notebook.get_n_pages())]

    def with_term(self,fn):
        p=self.active()
        if p: fn(p.term)

    def update_title(self):
        p=self.active(); title=p.title() if p else "KuroShell"
        self.header.set_title(title); self.set_title(title)
        for page in self.pages():
            label=self.notebook.get_tab_label(page)
            if label: label.queue_draw()

    def switched(self,*_):
        GLib.idle_add(self.after_switch)

    def after_switch(self):
        self.update_title()
        if self.active(): self.active().term.grab_focus()
        return False

    def tab_label(self,page):
        tab=Gtk.Box(spacing=3); tab.get_style_context().add_class("kuro-tab"); tab.set_size_request(155,30)
        surface=tab
        def draw(w,cr):
            W,H=w.get_allocated_width(),w.get_allocated_height()
            owner=page.window()
            selected=owner and owner.active() is page
            cr.set_source_rgb(*((.25,.44,.60) if selected else (.91,.95,.98)))
            cr.move_to(9,1);cr.line_to(W-1,1);cr.line_to(W-9,H-1);cr.line_to(1,H-1);cr.close_path();cr.fill()
            if selected:
                cr.set_source_rgb(1,.85,.35);cr.move_to(2,H-4);cr.line_to(W-8,H-4);cr.line_to(W-9,H-1);cr.line_to(1,H-1);cr.close_path();cr.fill()
            return False
        surface.connect("draw",draw)
        row=tab
        label=Gtk.Label(label=page.title());label.get_style_context().add_class("tab-title");label.set_ellipsize(Pango.EllipsizeMode.END);label.set_max_width_chars(17);label.set_xalign(0)
        page.title_label=label
        btn=Gtk.Button.new_from_icon_name("window-close-symbolic",Gtk.IconSize.MENU);btn.set_relief(Gtk.ReliefStyle.NONE)
        btn.connect("clicked",lambda *_:page.window() and page.window().close_page(page))
        label.set_margin_start(12)
        btn.set_margin_end(12)
        row.pack_start(label,True,True,0)
        row.pack_end(btn,False,False,0)
        tab.show_all()
        return tab

    def tab_context(self,page,event):
        owner=page.window()
        if event.button!=3 or not owner: return False
        entries=[("Detach Tab",lambda:owner.detach(page))]
        for win in self.app.get_windows():
            if isinstance(win,ShellWindow) and win is not owner:
                entries.append(("Move to "+win.get_title(),lambda target=win:owner.transfer_page(page,target)))
        entries.append(("Close Tab",lambda:owner.close_page(page)))
        owner.menu_at(event,entries);return True

    def menu_at(self,event,entries):
        menu=Gtk.Menu()
        for text,fn in entries:
            item=Gtk.MenuItem(label=text);item.connect("activate",lambda _,f=fn:f());menu.append(item)
        menu.show_all();menu.popup_at_pointer(event)

    def added(self,book,page,index):
        book.set_tab_reorderable(page,True);book.set_tab_detachable(page,True)
        page.show_all(); book.set_current_page(index)
        GLib.idle_add(self.after_switch)

    def removed(self,*_):
        GLib.idle_add(self.close_if_empty)
    def close_if_empty(self):
        if not self.notebook.get_n_pages(): self.destroy()
        return False

    def add_page(self,page):
        idx=self.notebook.append_page(page,self.tab_label(page))
        self.notebook.set_current_page(idx)
        self.show_all();page.term.grab_focus()

    def new_tab(self,cwd=None,argv=None):
        p=self.active(); cwd=cwd or (local_cwd(p.term,p.cwd) if p else str(Path.home()))
        page=Page(self.app,cwd,argv); self.add_page(page);page.start();return page

    def new_window(self):
        p=self.active();cwd=local_cwd(p.term,p.cwd) if p else str(Path.home())
        win=self.app.make_window();win.new_tab(cwd);win.present()
        return win

    def drag_out(self,book,page,x,y):
        win=self.app.make_window()
        win.move(max(0,x-100),max(0,y-18));win.show_all();win.present()
        # GTK moves the original widget between grouped notebooks.
        return win.notebook

    def transfer_page(self,page,target):
        if target is self or page not in self.pages(): return
        self.notebook.remove(page)
        # Python references preserve the same VTE widget and its live PTY.
        target.add_page(page);target.present()

    def choose_window(self):
        page=self.active()
        targets=[w for w in self.app.get_windows() if isinstance(w,ShellWindow) and w is not self]
        if not page or not targets:return
        d=Gtk.Dialog(title="Move Tab to Window",transient_for=self,modal=True)
        d.add_button("Cancel",Gtk.ResponseType.CANCEL);d.add_button("Move",Gtk.ResponseType.OK)
        combo=Gtk.ComboBoxText()
        for i,w in enumerate(targets):combo.append(str(i),f"{i+1}: {w.get_title()}")
        combo.set_active(0);combo.set_margin_start(12);combo.set_margin_end(12)
        combo.set_margin_top(12);combo.set_margin_bottom(12)
        d.get_content_area().add(combo);d.show_all()
        result=d.run();idx=combo.get_active();d.destroy()
        if result==Gtk.ResponseType.OK and idx>=0:self.transfer_page(page,targets[idx])

    def detach(self,page=None):
        page=page or self.active()
        if not page or self.notebook.get_n_pages()==1:return
        target=self.app.make_window();self.transfer_page(page,target)

    def close_page(self,page,ask=True):
        if page not in self.pages(): return False
        if ask and page.busy() and not confirm(self,"Close this terminal?","A foreground or background process may still be running."):return False
        self.notebook.remove(page);page.destroy()
        return False

    def close_active(self):
        p=self.active()
        if p:self.close_page(p)

    def on_delete(self,*_):
        if any(p.busy() for p in self.pages()) and not confirm(self,"Close this window?","Running terminal processes may be interrupted."):return True
        return False

    def cycle(self,offset):
        n=self.notebook.get_n_pages()
        if n:self.notebook.set_current_page((self.notebook.get_current_page()+offset)%n)

    def change_zoom(self,delta):
        p=self.active()
        if p:
            p.zoom=max(.6,min(2.5,p.zoom+delta)) if delta else 1.0
            p.term.set_font_scale(p.zoom)

    def toggle_fullscreen(self):
        if self.get_window().get_state()&Gdk.WindowState.FULLSCREEN:self.unfullscreen()
        else:self.fullscreen()

    def find(self):
        p=self.active()
        if not p:return
        dlg=Gtk.Dialog(title="Find",transient_for=self,modal=False)
        dlg.add_button("Previous",1);dlg.add_button("Next",2);dlg.add_button("Close",Gtk.ResponseType.CLOSE)
        entry=Gtk.SearchEntry();entry.set_margin_start(12);entry.set_margin_end(12);entry.set_margin_top(12);entry.set_margin_bottom(12)
        dlg.get_content_area().add(entry)
        def search(d,r):
            if r not in (1,2): d.destroy(); return
            try:
                # VTE uses PCRE2; escape literal text and enable multiline.
                regex=Vte.Regex.new_for_search(re.escape(entry.get_text()),-1,0x00000400)
                p.term.search_set_regex(regex,0);p.term.search_set_wrap_around(True)
                (p.term.search_find_next if r==2 else p.term.search_find_previous)()
            except Exception as exc:error(self,exc)
        dlg.connect("response",search);entry.connect("activate",lambda *_:dlg.response(2));dlg.show_all();entry.grab_focus()

class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="io.github.kanade.KuroShell",flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.settings=load();self.last_window=None

    def do_startup(self):
        Gtk.Application.do_startup(self)
        style = ROOT / "assets/style.css"
        if style.is_file():
            css=Gtk.CssProvider();css.load_from_path(str(style))
            Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def make_window(self):
        w=ShellWindow(self);self.last_window=w;return w

    def do_command_line(self,line):
        parser=argparse.ArgumentParser(prog="kuroshell")
        parser.add_argument("--new-window",action="store_true")
        parser.add_argument("--working-directory")
        parser.add_argument("command",nargs=argparse.REMAINDER)
        try: args=parser.parse_args(line.get_arguments()[1:])
        except SystemExit as exc:return int(exc.code)
        cwd=os.fsdecode(line.get_cwd() or str(Path.home()))
        if args.working_directory:cwd=os.path.abspath(os.path.join(cwd,args.working_directory))
        if not os.path.isdir(cwd):return 2
        windows=[w for w in self.get_windows() if isinstance(w, ShellWindow)]
        win=self.last_window if self.last_window in windows else (windows[0] if windows else None)
        if args.new_window or not win:win=self.make_window()
        cmd=args.command
        if cmd[:1]==["--"]:cmd=cmd[1:]
        win.new_tab(cwd,cmd or None);win.present();return 0

    def do_activate(self):
        w=self.make_window();w.new_tab();w.present()

    def preferences(self):
        parent=self.get_active_window()
        d=Gtk.Dialog(title="Preferences",transient_for=parent,modal=True)
        d.add_button("Cancel",Gtk.ResponseType.CANCEL);d.add_button("Apply",Gtk.ResponseType.OK)
        area=d.get_content_area();area.set_spacing(12);area.set_border_width(16)
        current=self.settings.copy()
        grid=Gtk.Grid(column_spacing=12,row_spacing=12);area.add(grid)
        def row(i,label,w):grid.attach(Gtk.Label(label=label,xalign=0),0,i,1,1);grid.attach(w,1,i,1,1)
        bg=Gtk.Switch(active=current["background"]);bg.set_halign(Gtk.Align.START);row(0,"Data background",bg)
        combo=Gtk.ComboBoxText()
        def refresh():
            combo.remove_all();combo.append("","None")
            for name,path in catalog():combo.append(path,name)
            if current["logo"] and not any(p==current["logo"] for _,p in catalog()):combo.append(current["logo"],Path(current["logo"]).name)
            combo.set_active_id(current["logo"])
            if combo.get_active()==-1:combo.set_active(0)
        refresh();row(1,"Academy / organization",combo)
        buttons=Gtk.Box(spacing=8)
        def import_file(zip_mode):
            chooser=Gtk.FileChooserDialog(title="Import classified ZIP" if zip_mode else "Select emblem",transient_for=d,action=Gtk.FileChooserAction.OPEN)
            chooser.add_buttons("Cancel",Gtk.ResponseType.CANCEL,"Import",Gtk.ResponseType.OK)
            filt=Gtk.FileFilter();filt.set_name("ZIP" if zip_mode else "Image")
            for p in (["*.zip"] if zip_mode else ["*.svg","*.png","*.webp","*.jpg","*.jpeg"]):filt.add_pattern(p)
            chooser.add_filter(filt)
            result=chooser.run();path=chooser.get_filename();chooser.destroy()
            if result!=Gtk.ResponseType.OK or not path:return
            try:
                if zip_mode:
                    import_zip(path);current["logo"]=combo.get_active_id() or ""
                else:current["logo"]=import_image(path)
                refresh()
            except Exception as exc:error(d,exc)
        for title,mode in [("Import icon ZIP",True),("Import image",False)]:
            b=Gtk.Button(label=title);b.connect("clicked",lambda _,m=mode:import_file(m));buttons.pack_start(b,False,False,0)
        grid.attach(buttons,1,2,1,1)
        controls={}
        for i,(key,title,lo,hi) in enumerate([("texture","Data intensity (%)",0,60),("logo_opacity","Emblem opacity (%)",0,60),("logo_size","Emblem size (%)",50,150)],3):
            s=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,lo,hi,5);s.set_value(current[key]);s.set_digits(0);s.set_hexpand(True);s.set_size_request(220,-1);controls[key]=s;row(i,title,s)
        font=Gtk.FontButton(font=current["font"]);row(6,"Terminal font",font)
        d.show_all()
        if d.run()==Gtk.ResponseType.OK:
            current.update({k:int(s.get_value()) for k,s in controls.items()})
            current.update(background=bg.get_active(),logo=combo.get_active_id() or "",font=font.get_font())
            try:
                save(current);self.settings.update(current)
                for w in self.get_windows():
                    if isinstance(w,ShellWindow):
                        for p in w.pages():p.apply()
            except Exception as exc:error(d,exc)
        d.destroy()

if __name__=="__main__":
    sys.exit(App().run(sys.argv))
