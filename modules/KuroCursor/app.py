#!/usr/bin/env python3
"""KuroCursor 0.6.7 · Millennium cursor configuration center."""
import tkinter.font as fonts
import base64, io, json, os, shutil, subprocess, sys, tkinter as tk
from pathlib import Path
from tkinter import ttk, filedialog, messagebox, simpledialog
from PIL import Image
from cursor_formats import load, nearest, resize_frames
from theme_store import Store, ROLES, ROLE_MAP, atomic_json
from ui import Ribbon,crest,butterflies,BG, SIDE, PAPER, INK, MUTED, LINE, HOVER, SELECT, ACCENT, ACCENT_ACTIVE, CYAN, BLUE, DEEP, FONT, SMALL, HEAD, TITLE, Pill, Popup, rounded, icon

ROOT=Path(__file__).resolve().parent
SIZES=(16,20,24,28,32,36,40,48,56,64,72,80,96,112,128)
ALL='全部素材'; IMPORTED='我的素材'; EXTRA='原版额外素材'; CURRENT='（当前系统）'
SHORT={'BlueArchive-Regular':'蔚蓝档案 · 普通','BlueArchive-Mini':'蔚蓝档案 · 迷你','BlueArchive-Millennium':'蔚蓝档案 · 千年','BlueArchive-Millennium-Animated':'蔚蓝档案 · 千年动态'}
RESAMPLE=getattr(Image,'Resampling',Image)


def role_label(role):
    return {'diag1':'对角调整 ↘','diag2':'对角调整 ↙'}.get(role,ROLE_MAP[role][0].split(' / ')[0])
def short(theme): return SHORT.get(theme,theme)
def photo(image,limit):
    im=image.copy(); scale=limit/max(im.size)
    im=im.resize(tuple(max(1,round(n*scale)) for n in im.size),RESAMPLE.NEAREST if scale>=1 else RESAMPLE.LANCZOS)
    buf=io.BytesIO(); im.save(buf,format='PNG'); return tk.PhotoImage(data=base64.b64encode(buf.getvalue()).decode('ascii'))

def text_pixels(width,height):
    return min(32,max(18,round(min(width/58,height/38))))

def set_pixels(font,px):
    # Measure against the actual display, including fontconfig scaling.
    font.configure(size=-px)
    measured=font.measure('指针用途')/4
    if measured:
        font.configure(size=-max(6,round(px*px/measured)))

class App:
    def __init__(self,root,store=None):
        global FONT, SMALL, HEAD, TITLE
        from ui import calibrate
        FONT,SMALL,HEAD,TITLE=calibrate(root)
        self.root=root; self.store=store or Store(); self.role='normal'; self.overrides={}; self.dirty=False
        self.thumbs={}; self.tiles=[]; self.preview_frames=[]; self.preview_index=0; self.job=None; self.catalog_job=None; self.active_name=None
        self.activefile=self.store.config/'active.json'; self.importfile=self.store.config/'materials.json'
        self.root.title('KuroCursor 0.6.7 — 光标配置中心')
        sw,sh=root.winfo_screenwidth(),root.winfo_screenheight()
        initial_w=min(1480,max(800,int(sw*0.90)))
        initial_h=min(880,max(560,int(sh*0.86)))
        root.geometry(f'{initial_w}x{initial_h}+{max(0,(sw-initial_w)//2)}+{max(0,(sh-initial_h)//2)}')
        root.minsize(min(800,sw),min(560,sh)); root.configure(bg=BG)
        self.popup=None
        root.option_add('*Font',FONT)
        style=ttk.Style(root); style.theme_use('clam')
        style.configure('.',font=FONT,background=BG,foreground=INK)
        style.configure('Treeview',background=SIDE,fieldbackground=SIDE,rowheight=44,borderwidth=0,relief='flat',padding=3)
        style.configure('Treeview.Heading',font=FONT,padding=6,background=PAPER)
        style.map('Treeview',background=[('selected',SELECT)],foreground=[('selected',INK)])
        style.layout('Treeview',[('Treeview.treearea',{'sticky':'nswe'})])
        style.configure('Muted.TLabel',foreground=MUTED,font=SMALL)
        style.configure('TFrame',background=BG)
        style.layout('Vertical.TScrollbar',[('Vertical.Scrollbar.trough',{'sticky':'ns','children':[('Vertical.Scrollbar.thumb',{'expand':1,'sticky':'nswe'})]})])
        style.configure('Vertical.TScrollbar',background='#d5d5d8',troughcolor=BG,borderwidth=0,arrowsize=8,width=8,relief='flat',gripcount=0,bordercolor=BG,lightcolor='#d5d5d8',darkcolor='#d5d5d8')
        style.configure('Side.Vertical.TScrollbar',troughcolor=SIDE,bordercolor=SIDE)
        try: theme,size=self.store.current()
        except Exception: theme,size='Adwaita',32
        self.system_theme,self.system_size=theme,size; self.base=theme; self.size=tk.StringVar(value=str(size)); self.scheme=tk.StringVar(value=CURRENT); self.source=tk.StringVar(value=short('BlueArchive-Millennium'))
        self.size_label=tk.StringVar(value=f'{size} px');self.size.trace_add('write',lambda *_:self.size_label.set(self.size.get()+' px'))
        self.status=tk.StringVar(value='选择用途后，在「素材管理」中替换指针。保存并应用后生效。'); self.preview_text=tk.StringVar(); self.editing=tk.StringVar(value='正在编辑：正常选择')
        self.build(); self.refresh_sources(); self.refresh_schemes()
        try:
            active=json.loads(self.activefile.read_text())
            if active['theme']==theme and active['name'] in self.store.list_schemes() and self.store.list_schemes()[active['name']]['size']==size: self.load_named(active['name'],quiet=True)
        except (OSError,ValueError,KeyError,TypeError): pass
        self.refresh_rows(); self.tree.selection_set('normal'); self.tree.focus('normal'); self.tree.see('normal'); self.show_preview(); self.show_catalog(); root.protocol('WM_DELETE_WINDOW',self.close)

    def build(self):
        r=self.root
        self.px=18
        self.bodyfont=fonts.Font(root=r,font=FONT)
        self.note=fonts.Font(root=r,font=SMALL)
        self.heading=fonts.Font(root=r,font=HEAD)
        self.badges=[]
        self.controls=[]
        def control(parent,**options):
            b=Pill(parent,font=self.bodyfont,**options)
            self.controls.append((b,options.get('width',120),options.get('height',36)))
            return b
        r.columnconfigure(0,weight=1)
        r.rowconfigure(1,weight=1)
        upper=tk.Frame(r,bg=BG)
        upper.grid(row=0,column=0,sticky='ew')
        upper.columnconfigure(0,weight=1)
        wave=tk.Canvas(upper,height=17,width=1,bg=BG,highlightthickness=0)
        wave.grid(row=0,column=0,sticky='ew')
        wave.bind('<Configure>',crest)
        header=tk.Frame(upper,bg=BG)
        header.grid(row=1,column=0,sticky='ew',padx=18)
        header.columnconfigure(1,weight=1)
        brand=tk.Frame(header,bg=BG)
        brand.grid(row=0,column=0,sticky='w')
        for part,color in [('Kuro',INK),('Cursor','#54C7DD')]:
            tk.Label(brand,text=part,font=('DejaVu Sans',-28,'bold'),bg=BG,fg=color,padx=0,pady=0,bd=0).pack(side='left')
        tk.Label(header,text='CURSOR CONFIGURATION SYSTEM',font=('DejaVu Sans',-13,'bold'),bg=BG,fg='#47ACC1',padx=0,pady=0).grid(row=1,column=0,sticky='w')
        art=tk.Canvas(header,bg=BG,width=1,height=1,highlightthickness=0)
        art.grid(row=0,column=1,rowspan=2,sticky='nsew')
        art.bind('<Configure>',butterflies)
        for i,(label,bg,fg) in enumerate([('MILLENNIUM',SELECT,INK),('v0.6.7',PAPER,INK)],2):
            c=tk.Canvas(header,width=1,height=1,bg=BG,bd=0,highlightthickness=0)
            c.grid(row=0,column=i,rowspan=2,padx=(9,0))
            self.badges.append((c,label,bg,fg))
        nav=tk.Frame(upper,bg=BG)
        nav.grid(row=2,column=0,sticky='ew',padx=16,pady=(7,0))
        self.tabs=[]
        for i,(label,fn,glyph) in enumerate([('素材管理',lambda:self.view(True),'plus'),('光标方案',lambda:self.view(False),'layers'),('同步与兼容',self.open_sync,'browser'),('关于',self.about,'info')]):
            nav.columnconfigure(i,weight=1,uniform='nav')
            b=control(nav,text=label,command=fn,width=1,height=44,bg=PAPER,kind='outline',glyph=glyph)
            b.grid(row=0,column=i,sticky='ew',padx=3)
            self.tabs.append(b)
        self.sync_button=self.tabs[2]
        self.body=tk.Frame(r,bg=BG)
        self.body.grid(row=1,column=0,sticky='nsew',padx=16,pady=10)
        self.body.rowconfigure(0,weight=1)
        def panel(i):
            self.body.columnconfigure(i,weight=(26,40,34)[i],uniform='panels')
            shell=tk.Canvas(self.body,bg=BG,bd=0,highlightthickness=0,width=1,height=1)
            shell.grid(row=0,column=i,sticky='nsew',padx=2)
            shell.bind('<Configure>',lambda e:(shell.delete('all'),rounded(shell,0,0,e.width,e.height,17,PAPER)))
            f=tk.Frame(shell,bg=PAPER)
            f.place(x=8,y=10,relwidth=1,width=-16,relheight=1,height=-20)
            f.columnconfigure(0,weight=1)
            return f
        left,mid,holder=panel(0),panel(1),panel(2)
        holder.rowconfigure(0,weight=1)
        def heading(parent,title,row):
            tk.Label(parent,text='▏'+title,bg=PAPER,fg=INK,font=self.heading,padx=0).grid(row=row,column=0,sticky='w')
        heading(left,f'指针用途 ({len(ROLES)})',0)
        left.rowconfigure(1,weight=1)
        self.tree=ttk.Treeview(left,style='Roles.Treeview',show='tree',selectmode='browse',height=2)
        self.tree.column('#0',width=160,minwidth=100,stretch=True)
        self.tree.grid(row=1,column=0,sticky='nsew',pady=8)
        sc=ttk.Scrollbar(left,orient='vertical',command=self.tree.yview)
        sc.grid(row=1,column=1,sticky='ns',pady=8)
        self.tree.configure(yscrollcommand=sc.set)
        self.tree.bind('<<TreeviewSelect>>',self.select_role)
        heading(mid,'预览',0)
        mid.rowconfigure(1,weight=1)
        stage=tk.Frame(mid,bg=PAPER)
        stage.grid(row=1,column=0,sticky='nsew',pady=6)
        self.preview=tk.Canvas(stage,bg='#FFFFFF',width=1,height=1,highlightthickness=0,bd=0)
        self.preview.bind('<Configure>',lambda e:self.draw_preview())
        quick=tk.Frame(stage,bg=PAPER)
        self.quick={}
        for i,key in enumerate(('normal','link','text','move','wait','blocked','horizontal','diag1')):
            b=tk.Button(quick,command=lambda k=key:self.tree.selection_set(k),relief='flat',bd=0,
                        bg=BG,activebackground=SELECT,highlightthickness=1,highlightbackground=LINE,cursor='hand2')
            b.grid(row=i//4,column=i%4,sticky='nsew',padx=3,pady=3)
            quick.columnconfigure(i%4,weight=1,uniform='q')
            quick.rowconfigure(i//4,weight=1,uniform='q')
            self.quick[key]=b
        def arrange(e):
            w,h=e.width,e.height
            side=min(w,h,max(140,min(260,round(w*.38))))
            if w>=405 and h>=135:
                self.preview.place(x=0,y=(h-side)//2,width=side,height=side)
                quick.place(x=side+6,y=(h-side)//2,width=w-side-6,height=side)
            elif h>=232:
                self.preview.place(x=(w-side)//2,y=0,width=side,height=min(side,h-100))
                quick.place(x=0,y=h-98,width=w,height=98)
            else:
                quick.place_forget()
                self.preview.place(x=0,y=0,width=w,height=h)
        stage.bind('<Configure>',arrange)
        self.schemebox=control(mid,variable=self.scheme,arrow=True,width=1,height=38,bg=BG,command=self.open_schemes)
        self.schemebox.grid(row=2,column=0,sticky='ew',pady=5)
        sizebar=tk.Frame(mid,bg=PAPER)
        sizebar.grid(row=3,column=0,sticky='ew',pady=4)
        sizebar.columnconfigure(1,weight=1)
        tk.Label(sizebar,text='尺寸调整',bg=PAPER,fg=INK,font=self.bodyfont).grid(row=0,column=0)
        self.sizebox=control(sizebar,variable=self.size_label,arrow=True,width=100,height=36,command=self.open_sizes,bg=BG)
        self.sizebox.grid(row=0,column=1,sticky='ew',padx=3)
        for j,(sign,d) in enumerate([('−',-1),('+',1)],2):
            control(sizebar,text=sign,width=38,height=36,bg=BG,kind='outline',command=lambda step=d:self.step_size(step)).grid(row=0,column=j,padx=1)
        self.library=tk.Frame(holder,bg=PAPER)
        self.library.grid(row=0,column=0,sticky='nsew')
        self.library.columnconfigure(0,weight=1)
        self.library.rowconfigure(1,weight=1)
        self.libtitle=tk.Label(self.library,font=self.heading,fg=INK,bg=PAPER,anchor='w')
        self.libtitle.grid(row=0,column=0,sticky='ew')
        self.cards=tk.Canvas(self.library,width=1,height=1,bg=PAPER,highlightthickness=0)
        self.cards.grid(row=1,column=0,sticky='nsew',pady=8)
        sb=ttk.Scrollbar(self.library,command=self.cards.yview)
        sb.grid(row=1,column=1,sticky='ns')
        self.cards.configure(yscrollcommand=sb.set)
        self.cards.bind('<Configure>',lambda e:self.paint_cards())
        self.cards.configure(cursor='hand2')
        self.cards.bind('<Button-1>',self.card_click)
        for num,d in [(4,-1),(5,1)]:
            self.cards.bind('<Button-%s>'%num,lambda e,d=d:self.cards.yview_scroll(d,'units'))
        right=tk.Frame(holder,bg=PAPER)
        right.grid(row=0,column=0,sticky='nsew')
        right.columnconfigure(0,weight=1)
        heading(right,'素材库',0)
        tools=tk.Frame(right,bg=PAPER)
        tools.grid(row=1,column=0,columnspan=2,sticky='ew',pady=(5,6))
        tools.columnconfigure(0,weight=1)
        self.sourcebox=control(tools,variable=self.source,arrow=True,width=100,height=34,command=self.open_sources,bg='#DEEFFD')
        self.sourcebox.grid(row=0,column=0,sticky='ew')
        right.rowconfigure(2,weight=1)
        self.gridcanvas=tk.Canvas(right,bg=PAPER,width=1,height=1,highlightthickness=0,bd=0)
        self.gridcanvas.grid(row=2,column=0,sticky='nsew')
        gs=ttk.Scrollbar(right,orient='vertical',command=self.gridcanvas.yview)
        gs.grid(row=2,column=1,sticky='ns')
        self.gridcanvas.configure(yscrollcommand=gs.set)
        self.grid=tk.Frame(self.gridcanvas,bg=PAPER)
        self.gridwindow=self.gridcanvas.create_window(0,0,window=self.grid,anchor='nw')
        self.grid.bind('<Configure>',lambda e:self.gridcanvas.configure(scrollregion=self.gridcanvas.bbox('all')))
        self.gridcanvas.bind('<Configure>',self.resize_catalog)
        for event in ('<MouseWheel>','<Button-4>','<Button-5>'):
            self.gridcanvas.bind(event,self.scroll)
        self.materials=right
        bar=tk.Frame(r,bg='#ABE1EB')
        bar.grid(row=2,column=0,sticky='ew')
        self.ribbon=[]
        for i,(en,cn,sym,fn) in enumerate([
            ('IMPORT','导入素材','download',self.import_files),('SAVE','保存并应用','save',self.apply),
            ('CONFIG','配置选项','layers',self.open_more),('RESTORE','恢复默认','reset',lambda:self.restore(False)),
            ('EXIT','退出程序','power',self.close)]):
            bar.columnconfigure(i,weight=1,uniform='bar')
            b=Ribbon(bar,en,cn,sym,fn,self.bodyfont,self.note)
            b.grid(row=0,column=i,sticky='ew')
            self.ribbon.append(b)
        self.more=self.ribbon[2]
        self.apply_button=self.ribbon[1]
        self.catalog_resume=None
        self.catalog_pending=False
        self.view(True)
        self.status_label=tk.Label(r,textvariable=self.status,bg=BG,fg=INK,font=self.note,anchor='w',justify='left',wraplength=730)
        self.status_label.grid(row=3,column=0,sticky='ew',padx=18,pady=4)
        r.bind('<Configure>',self.on_root_configure)

        self.resize_text(18)

    def resize_text(self,px):
        self.px=px
        for font,n in [(self.bodyfont,px),(self.heading,round(px*1.22)),(self.note,round(px*.85))]:
            set_pixels(font,n)
        line=self.bodyfont.metrics('linespace')
        ttk.Style(self.root).configure('Roles.Treeview',font=self.bodyfont,rowheight=max(44,line+12,px*2))
        for button,w,h in self.controls:
            width=w
            if button is self.sizebox:
                width=max(w,self.bodyfont.measure('128 px')+44)
            elif button.text:
                width=max(w,self.bodyfont.measure(button.text)+28)
            button.configure(width=width,height=max(h,line+10))
            button.draw()
        for c,label,bg,fg in self.badges:
            w=self.bodyfont.measure(label)+28
            h=line+8
            c.configure(width=w,height=h)
            c.delete('all')
            rounded(c,1,1,w-1,h-1,h/2,bg,BLUE if label.startswith('v') else '')
            c.create_text(w/2,h/2,text=label,font=self.bodyfont,fill=fg)
        for button in self.ribbon:
            button.configure(height=max(64,line+self.note.metrics('linespace')+14))
            button.draw()
        self.paint_cards()
        for tile,_,_ in self.tiles:
            tile.configure(height=self.tile_height(tile.show_group))
            self.draw_tile(tile)

    def tile_height(self,group):
        return 68+self.bodyfont.metrics('linespace')+(self.note.metrics('linespace')+3 if group else 0)

    def on_root_configure(self,event):
        if event.widget!=self.root or getattr(self,'_last_geometry',None)==(event.width,event.height,event.x,event.y):return
        self._last_geometry=(event.width,event.height,event.x,event.y)
        if self.popup:self.popup.close(restore=False)
        px=text_pixels(event.width,event.height)
        if px!=self.px:self.resize_text(px)
        self.status_label.configure(wraplength=max(260,event.width-48))

    def show_popup(self,anchor,entries,width=254,align='left',heading=None):
        if self.popup:
            previous=self.popup.anchor;self.popup.close()
            if previous==anchor:return
        self.popup=Popup(self.root,anchor,entries,width,align,heading,lambda:setattr(self,'popup',None),self.bodyfont,self.note)
    def open_schemes(self):
        entries=[('当前系统',lambda:self.pick_scheme(CURRENT),None,self.scheme.get()==CURRENT)]
        entries += [None,('另存为新方案',lambda:self.apply(True),'save',False),('整套替换为…',self.open_bases,'layers',False)]
        self.show_popup(self.schemebox,entries,width=276,heading='选择方案')
    def pick_scheme(self,name):
        if self.scheme.get()!=name:self.scheme.set(name);self.switch_scheme()
    def open_bases(self):
        self.show_popup(self.schemebox,[(short(t),lambda t=t:self.change_base(t),None,t==self.base) for t in self.theme_names],width=280,heading='整套替换为')
    def remove_saved(self,name):
        if name==CURRENT or name not in self.saved_data:return
        if not messagebox.askyesno('删除方案',f'删除「{name}」？原始素材和系统正在使用的指针将保留。',parent=self.root):return
        try:
            self.store.delete(name)
            if self.active_name==name:
                self.active_name=None
                self.scheme.set(CURRENT)
                self.dirty=True
            self.refresh_schemes()
            self.status.set(f'已删除「{name}」。系统指针未改变。')
        except Exception as e:self.error(e)

    def open_sizes(self):
        self.show_popup(self.sizebox,[(f'{n} px',lambda n=n:self.pick_size(n),None,str(n)==self.size.get()) for n in SIZES],width=148,align='right',heading='实际像素尺寸')
    def pick_size(self,n):
        if self.size.get()!=str(n):self.size.set(str(n));self.change_size()
    def open_sources(self):
        self.show_popup(self.sourcebox,[(s,lambda s=s:self.pick_source(s),None,s==self.source.get()) for s in self.source_values],width=min(380,max(240,self.sourcebox.winfo_width())),heading='选择素材来源')
    def pick_source(self,s):
        if self.source.get()!=s:self.source.set(s);self.show_catalog()
    def open_more(self):
        self.show_popup(self.more,[('刷新素材库',self.refresh_all,'refresh',False),None,('恢复当前用途',self.reset_role,'reset',False),('恢复 GNOME 默认…',lambda:self.restore(False),'reset',False),('恢复首次应用前设置…',lambda:self.restore(True),'reset',False),None,('方案选项',self.open_schemes,'layers',False)],width=272)
    def open_sync(self):
        self.show_popup(self.sync_button,[('浏览器兼容性检查',self.diagnose,'browser',False),
            ('同步 Snap 浏览器…',self.snap_help,'terminal',False)],width=272,align='right',heading='同步与兼容')

    def about(self):
        # Use the same Millennium typography as the main UI.  The native
        # messagebox inherits a small system font on some Ubuntu themes.
        win=tk.Toplevel(self.root)
        win.title('KuroCursor · 关于')
        win.transient(self.root)
        win.configure(bg=BG)
        win.resizable(False,False)
        win.geometry('560x330')
        win.columnconfigure(0,weight=1)

        top=tk.Frame(win,bg='#EAF7FC',padx=22,pady=16)
        top.grid(row=0,column=0,sticky='ew')
        tk.Label(top,text='KuroCursor',font=('Noto Sans CJK SC',-27,'bold'),
                 bg='#EAF7FC',fg=DEEP).pack(anchor='center')
        tk.Frame(win,bg='#A8DDE8',height=3).grid(row=1,column=0,sticky='ew')

        body=tk.Frame(win,bg=BG,padx=30,pady=22)
        body.grid(row=2,column=0,sticky='nsew')
        tk.Label(body,text='KuroCursor  v0.6.7',font=('Noto Sans CJK SC',-20,'bold'),
                 bg=BG,fg=DEEP).pack(anchor='w',pady=(0,12))
        tk.Label(body,text='Ubuntu / GNOME X11',font=('Noto Sans CJK SC',-18),
                 bg=BG,fg=BLUE).pack(anchor='w',pady=3)
        tk.Label(body,text='自定义静态与动态鼠标指针。',font=('Noto Sans CJK SC',-18),
                 bg=BG,fg=INK).pack(anchor='w',pady=3)

        foot=tk.Frame(win,bg='#A8DDE8',padx=18,pady=12)
        foot.grid(row=3,column=0,sticky='ew')
        Pill(foot,text='确定',width=112,height=42,kind='primary',bg='#A8DDE8',
             command=win.destroy,font=('Noto Sans CJK SC',-17,'bold')).pack()
        win.bind('<Escape>',lambda e:win.destroy())
        win.bind('<Return>',lambda e:win.destroy())
        win.protocol('WM_DELETE_WINDOW',win.destroy)
        win.update_idletasks()
        x=self.root.winfo_rootx()+(self.root.winfo_width()-win.winfo_width())//2
        y=self.root.winfo_rooty()+(self.root.winfo_height()-win.winfo_height())//2
        win.geometry(f'+{max(0,x)}+{max(0,y)}')
        win.grab_set()
        win.focus_set()

    def error(self,e): self.status.set(str(e)); messagebox.showerror('KuroCursor',str(e),parent=self.root)
    def paths(self):
        # Built-ins are also available directly if the user deleted an installed copy.
        if ROOT/'examples/themes' not in self.store.roots: self.store.roots.append(ROOT/'examples/themes')
    def refresh_sources(self):
        self.paths(); self.theme_names=[t for t in self.store.themes() if not t.startswith('KuroCursor-') and t!='default']
        self.sources={short(t):t for t in self.theme_names};self.source_values=[ALL,*self.sources,EXTRA,IMPORTED]
        if self.source.get() not in self.source_values:self.source.set(ALL)
    def refresh_all(self): self.thumbs.clear(); self.refresh_schemes(); self.refresh_sources(); self.refresh_rows(); self.show_catalog(); self.show_preview()
    def view(self,materials):
        if self.popup:self.popup.close(restore=False)
        self.material_mode=materials
        visible,hidden=(self.materials,self.library) if materials else (self.library,self.materials)
        hidden.grid_remove()
        visible.grid(row=0,column=0,sticky='nsew')
        for i,b in enumerate(self.tabs[:2]):
            b.kind='primary' if i==int(not materials) else 'outline'
            b.draw()
        if not materials:
            if self.catalog_job:
                self.root.after_cancel(self.catalog_job)
                self.catalog_job=None
            self.paint_cards()
        elif self.catalog_pending:
            self.show_catalog()
        elif self.catalog_resume and not self.catalog_job:
            self.catalog_job=self.root.after(8,self.catalog_resume)

    def step_size(self,d):
        size=int(self.size.get())
        self.pick_size(next((n for n in (SIZES if d>0 else reversed(SIZES)) if (n-size)*d>0),size))

    def card_click(self,e):
        y=self.cards.canvasy(e.y)
        i=int(y//self.card_h)
        if 0<=i<len(self.card_names):
            name=self.card_names[i]
            if i and self.delete_left<=e.x<=self.cards.winfo_width()-8 and abs(y-(i+.5)*self.card_h)<=self.delete_height/2:
                self.remove_saved(name)
                return 'break'
            if name==CURRENT or self.dirty or name!=self.active_name:
                self.scheme.set(name)
                self.switch_scheme()
                self.paint_cards()

    def paint_cards(self):
        c=self.cards
        c.delete('all')
        w=max(100,c.winfo_width())
        data=getattr(self,'saved_data',{})
        self.card_names=[CURRENT,*sorted(data,key=str.casefold)]
        self.libtitle.configure(text=f'▏方案库  ({len(data)} 个)')
        self.card_h=h=max(90,self.bodyfont.metrics('linespace')+self.note.metrics('linespace')+32)
        c.configure(scrollregion=(0,0,w,h*len(self.card_names)),yscrollincrement=h)
        self.delete_left=w-self.note.measure('删除')-30
        self.delete_height=self.note.metrics('linespace')+10
        def fit(text,font):
            if font.measure(text)<=limit:return text
            while text and font.measure(text+'…')>limit:text=text[:-1]
            return text+'…'
        for i,name in enumerate(self.card_names):
            limit=max(10,self.delete_left-66 if i else w-84)
            obj=data.get(name,{}) if i else {}
            base=obj.get('base',self.system_theme)
            size=obj.get('size',self.system_size)
            y=i*h
            chosen=(name==self.scheme.get())
            rounded(c,2,y+4,w-2,y+h-4,14,'#FFF8CD' if chosen else '#F2F8FD',ACCENT if chosen else LINE,2 if chosen else 1)
            im=getattr(self,'card_images',{}).get(name)
            if im:c.create_image(29,y+h/2,image=im)
            else:icon(c,'layers',29,y+h/2)
            c.create_text(55,y+h*.32,anchor='w',font=self.bodyfont,fill=DEEP,text=fit(name if i else '当前系统',self.bodyfont))
            c.create_text(55,y+h*.69,anchor='w',font=self.note,fill=BLUE,text=fit(f'{size} px · {short(base)}',self.note))
            if i:
                mid=y+h/2
                rounded(c,self.delete_left,mid-self.delete_height/2,w-8,mid+self.delete_height/2,10,'#FFF5F5','#EAC3C8')
                c.create_text((self.delete_left+w-8)/2,mid,text='删除',font=self.note,fill='#A13443')
            elif chosen:icon(c,'check',w-16,y+h/2)
        if len(self.card_names)==1:
            c.create_text(w/2,h+30,font=self.note,fill=BLUE,text='保存后，方案会显示在这里。',width=w-20)

    def refresh_schemes(self):
        self.saved_data=self.store.list_schemes()
        self.scheme_values=[CURRENT,*sorted(self.saved_data,key=str.casefold)]
        try:self.system_theme,self.system_size=self.store.current()
        except Exception:pass
        self.card_images={}
        for name in self.scheme_values:
            info=self.saved_data.get(name,{})
            try:
                a=info.get('overrides',{}).get('normal')
                p=self.store.asset_path(a['asset']) if a else self.store.resolve(info.get('base',self.system_theme),'normal')
                if p:self.card_images[name]=self.thumbnail(p,40)[0]
            except (OSError,ValueError,KeyError):pass
        self.paint_cards()

    def current_path(self,role):
        info=self.overrides.get(role)
        return self.store.asset_path(info['asset']) if info else self.store.resolve(self.base,role)
    def thumbnail(self,p,limit):
        key=(str(p),int(self.size.get()),limit)
        if key not in self.thumbs:
            _,frames=load(p); group=nearest(frames,int(self.size.get())); self.thumbs[key]=(photo(group[0].image,limit),len(group)>1)
        return self.thumbs[key]
    def refresh_rows(self):
        for role,_,_ in ROLES:
            image=''
            try:
                p=self.current_path(role)
                if p: image=self.thumbnail(p,29)[0]
            except (ValueError,OSError):pass
            if role in self.quick:
                self.quick[role].configure(image=image,text='' if image else role_label(role)[:1])
            text='  '+role_label(role)
            if self.tree.exists(role):self.tree.item(role,text=text,image=image)
            else:self.tree.insert('','end',iid=role,text=text,image=image)
    def select_role(self,event=None):
        selection=self.tree.selection()
        if selection:self.role=selection[0]; self.tree.see(self.role); self.editing.set('正在编辑：'+role_label(self.role)+'  |  点击素材直接替换'); self.show_preview(); self.highlight_tiles()
    def change_size(self,event=None): self.dirty=True; self.refresh_rows(); self.show_preview(); self.show_catalog()
    def change_base(self,theme):
        if self.overrides and not messagebox.askyesno('整套替换','将所有指针换成 '+short(theme)+'？',parent=self.root):return
        self.base=theme; self.overrides={}; self.dirty=True; self.refresh_rows(); self.show_preview(); self.highlight_tiles(); self.status.set('整套已替换，可继续混搭。')
    def reset_role(self): self.overrides.pop(self.role,None); self.dirty=True; self.refresh_rows(); self.show_preview(); self.highlight_tiles()
    def choose(self,path,label):
        try:
            key,_=self.store.import_asset(path); self.overrides[self.role]={'asset':key,'label':label}; self.dirty=True; self.refresh_rows(); self.show_preview(); self.highlight_tiles(); self.status.set(role_label(self.role)+' 已替换；可以继续选择其他用途。')
        except Exception as e:self.error(e)
    def imports(self):
        if not self.importfile.exists():return {}
        obj=json.loads(self.importfile.read_text(encoding='utf-8')); return obj if isinstance(obj,dict) else {}
    def import_files(self):
        paths=filedialog.askopenfilenames(parent=self.root,title='导入一个或多个鼠标素材',filetypes=[('Windows 光标','*.cur *.ani *.ico'),('全部文件 / Xcursor','*')]);
        if not paths:return
        try:
            items=self.imports(); errors=[]
            for path in paths:
                try:key,_=self.store.import_asset(path); items[key]=Path(path).name
                except (ValueError,OSError) as e:errors.append(Path(path).name+': '+str(e))
            atomic_json(self.importfile,items); self.view(True); self.source.set(IMPORTED); self.show_catalog(); self.status.set('素材已导入，点击图片即可替换。')
            if errors:messagebox.showwarning('部分素材未导入','\n'.join(errors[:8]),parent=self.root)
        except Exception as e:self.error(e)
    def theme_entries(self,theme):
        # List real roles, not duplicated X11 hashed aliases. Extra original Windows variants are separate.
        entries=[]; seen=set()
        import hashlib
        for role,_,aliases in ROLES:
            p=next((x for a in aliases.split() if (x:=self.store.raw_cursor(theme,a)) is not None),None)
            if not p:continue
            try:key=hashlib.sha256(p.read_bytes()).digest()
            except OSError:continue
            if key in seen:continue
            seen.add(key); entries.append((p,role_label(role),short(theme)))
        # Additional unique assets of third-party themes, excluding duplicate aliases.
        if theme not in SHORT:
            for name in self.store.cursor_files(theme):
                p=self.store.raw_cursor(theme,name)
                try:key=hashlib.sha256(p.read_bytes()).digest() if p and p.stat().st_size<=64*1024*1024 else None
                except OSError:continue
                if key is not None and key not in seen:seen.add(key); entries.append((p,name,short(theme)))
        return entries
    def catalog_entries(self):
        source=self.source.get(); entries=[]
        if source==ALL:
            for theme in self.theme_names:entries.extend(self.theme_entries(theme))
        elif source in self.sources:entries=self.theme_entries(self.sources[source])
        if source in (ALL,EXTRA):
            base=ROOT/'examples/windows'
            for p in sorted(base.rglob('*')):
                if p.suffix.lower() not in ('.cur','.ani','.ico'):continue
                if not any(x in ('Optional','Experimental') for x in p.relative_to(base).parts):continue
                entries.append((p,p.stem,'原版额外素材'))
        if source in (ALL,IMPORTED):
            for key,name in self.imports().items():
                try:entries.append((self.store.asset_path(key),name,IMPORTED))
                except ValueError:pass
        return entries
    def resize_catalog(self,event):
        if event.width<2:return
        self.gridcanvas.itemconfigure(self.gridwindow,width=event.width); cols=2 if event.width>=300 else 1
        if getattr(self,'cols',None)!=cols:
            self.cols=cols; self.layout_tiles()
    def layout_tiles(self,first=0):
        cols=getattr(self,'cols',2)
        for i,t in enumerate(self.tiles[first:],first):t[0].grid(row=i//cols,column=i%cols,sticky='nsew',padx=4,pady=4)
        for c in range(max(12,cols)):self.grid.columnconfigure(c,weight=1 if c<cols else 0,uniform='tiles' if c<cols else '')
    def show_catalog(self):
        if self.catalog_job:self.root.after_cancel(self.catalog_job); self.catalog_job=None
        self.catalog_resume=None
        self.catalog_pending=not self.material_mode
        if self.catalog_pending:return
        for child in self.grid.winfo_children():child.destroy()
        self.tiles=[]; self.gridcanvas.yview_moveto(0)
        try:entries=self.catalog_entries()
        except Exception as e:self.error(e);return
        if hasattr(self,'library_count'):self.library_count.configure(text=f'本地素材 {len(entries)} 项')
        if not entries:tk.Label(self.grid,text='没有素材，请从下方导入。',bg=BG,fg=MUTED,pady=24).grid(row=0,column=0);return
        def batch(start=0):
            self.catalog_job=None
            self.catalog_resume=None
            first=len(self.tiles)
            for p,label,group in entries[start:start+6]:
                try:im,anim=self.thumbnail(p,44)
                except (OSError,ValueError):continue
                tile=tk.Canvas(self.grid,bg=PAPER,height=self.tile_height(self.source.get()==ALL),width=116,bd=0,highlightthickness=0,cursor='hand2',takefocus=1)
                tile.image=im;tile.label=label;tile.group=group;tile.anim=anim;tile.selected=False;tile.hover=False;tile.focused=False;tile.show_group=self.source.get()==ALL
                tile.bind('<Configure>',lambda e,t=tile:self.draw_tile(t));tile.bind('<Enter>',lambda e,t=tile:self.tile_state(t,'hover',True));tile.bind('<Leave>',lambda e,t=tile:self.tile_state(t,'hover',False))
                tile.bind('<FocusIn>',lambda e,t=tile:self.tile_state(t,'focused',True));tile.bind('<FocusOut>',lambda e,t=tile:self.tile_state(t,'focused',False))
                for event in ('<Button-1>','<Return>','<space>'):
                    tile.bind(event,lambda e,p=p,label=label,group=group,t=tile:(t.focus_set(),self.choose(p,group+' / '+label)))
                tile.bind('<Button-4>',self.scroll);tile.bind('<Button-5>',self.scroll);tile.bind('<MouseWheel>',self.scroll)
                self.tiles.append((tile,p,group+' / '+label))
            self.layout_tiles(first); self.highlight_tiles()
            if start+6<len(entries):
                self.catalog_resume=lambda:batch(start+6)
                self.catalog_job=self.root.after(8,self.catalog_resume)
        batch()
    def scroll(self,event): self.gridcanvas.yview_scroll(-2 if getattr(event,'num',0)==4 or getattr(event,'delta',0)>0 else 2,'units'); return 'break'
    def highlight_tiles(self):
        label=self.overrides.get(self.role,{}).get('label','')
        try:current=self.current_path(self.role)
        except (ValueError,OSError):current=None
        for tile,p,name in self.tiles:
            selected=(label==name) or (not label and current is not None and current==p)
            if tile.selected!=selected:
                tile.selected=selected;self.draw_tile(tile)
    def tile_state(self,tile,key,value):
        setattr(tile,key,value);self.draw_tile(tile)
    def draw_tile(self,tile):
        tile.delete('all');w=max(100,tile.winfo_width());h=int(tile.cget('height'));selected=tile.selected
        import tkinter.font as tkfont
        rounded(tile,1,1,w-1,h-1,12,'#FFF1A4' if selected else (SIDE if tile.hover else '#E2F3F9'),CYAN if tile.focused else '')
        tile.create_image(w/2,31,image=tile.image)
        def caption(text,y,font,color):
            f=font
            text=' '.join(text.split())
            if f.measure(text)>w-16:
                while text and f.measure(text+'…')>w-16:text=text[:-1]
                text+='…'
            tile.create_text(w/2,y,text=text,font=font,fill=color)
        caption(tile.label+(' · 动' if tile.anim else ''),58+self.bodyfont.metrics('linespace')/2,self.bodyfont,INK)
        if tile.show_group:caption(tile.group,h-10-self.note.metrics('linespace')/2,self.note,MUTED)
        if selected:
            tile.create_oval(w-25,8,w-9,24,fill=ACCENT,outline='');icon(tile,'check',w-17,16,PAPER)
    def show_preview(self):
        if self.job:self.root.after_cancel(self.job); self.job=None
        self.paint_cards()
        for key,b in self.quick.items():
            b.configure(bg=SELECT if key==self.role else BG)
        self.preview_frames=[]; self.preview_index=0
        try:
            p=self.current_path(self.role)
            if p:
                _,frames=load(p); self.preview_frames=resize_frames(frames,int(self.size.get())); self.preview_text.set(role_label(self.role)+' · '+('动画' if len(self.preview_frames)>1 else '静态')+' · '+self.size.get()+' px\n'+self.overrides.get(self.role,{}).get('label',short(self.base)))
            else:self.preview_text.set(role_label(self.role)+' · 系统默认')
        except Exception:self.preview_text.set('暂无预览')
        self.draw_preview(); self.animate()
    def draw_preview(self):
        self.preview.delete('frame')
        w=max(100,self.preview.winfo_width());h=max(80,self.preview.winfo_height())
        if getattr(self,'grid_dimensions',None)!=(w,h):
            self.grid_dimensions=w,h
            self.preview.delete('all')
            self.draw_grid(w,h)
        self.draw_frame(w,h)
    def draw_grid(self,w,h):
        for x in range(0,w,22):self.preview.create_line(x,0,x,h,fill='#EFF6FA')
        for y in range(0,h,22):self.preview.create_line(0,y,w,y,fill='#EFF6FA')
        for x,dx in [(2,1),(w-2,-1)]:
            for y,dy in [(2,1),(h-2,-1)]:
                self.preview.create_line(x+dx*16,y,x,y,x,y+dy*16,fill=ACCENT,width=3)
    def draw_frame(self,w,h):
        if not self.preview_frames:
            self.preview.create_text(w/2,h/2,tags='frame',text='暂无预览',font=self.note,fill=INK)
            return
        f=self.preview_frames[self.preview_index]; self.preview_photo=photo(f.image,max(f.image.size)); self.preview.create_image(w//2,h//2,image=self.preview_photo,tags="frame")
    def animate(self):
        if len(self.preview_frames)>1:self.job=self.root.after(max(10,self.preview_frames[self.preview_index].delay or 100),self.next_frame)
    def next_frame(self): self.job=None; self.preview_index=(self.preview_index+1)%len(self.preview_frames); self.draw_preview(); self.animate()
    def switch_scheme(self,event=None):
        target=self.scheme.get()
        if self.dirty and not messagebox.askyesno('未保存修改','放弃未保存的修改？',parent=self.root):self.scheme.set(self.active_name or CURRENT);return
        try:
            if target==CURRENT:
                self.base,size=self.store.current(); self.size.set(str(size)); self.overrides={}; self.active_name=None; self.dirty=False
                self.refresh_rows(); self.show_preview(); self.show_catalog()
            else:self.load_named(target)
        except Exception as e:self.error(e); self.scheme.set(self.active_name or CURRENT)
    def load_named(self,name,quiet=False):
        s=self.store.list_schemes()[name]
        for info in s['overrides'].values():self.store.asset_path(info['asset'])
        self.base=s['base']; self.size.set(str(s['size'])); self.overrides=s['overrides']; self.scheme.set(name); self.active_name=name; self.dirty=False
        if not quiet:self.view(False); self.refresh_rows(); self.show_preview(); self.show_catalog(); self.status.set('已载入方案；保存并应用后生效。')
    def apply(self,save_as=False):
        try:
            name=self.active_name
            if save_as or not name:
                name=simpledialog.askstring('保存方案','方案名称：',initialvalue=(name+' 副本') if name else '我的方案',parent=self.root)
                if not name or not name.strip():return
                name=name.strip()
                if name==CURRENT:raise ValueError('请换一个方案名称。')
                if name in self.store.list_schemes() and not messagebox.askyesno('覆盖方案','覆盖 '+name+'？',parent=self.root):return
            size=int(self.size.get()); theme=self.store.compose(name,self.base,size,self.overrides); self.store.apply_settings(theme,size)
            atomic_json(self.activefile,{'name':name,'theme':theme}); self.active_name=name; self.scheme.set(name); self.dirty=False; self.refresh_schemes(); self.view(False)
            self.status.set(f'已保存并应用「{name}」· {size} px · 基础主题：{short(self.base)}。已打开的应用可能需要重启。'+(' Firefox Snap：请同步主题（同步与兼容）。' if Path('/snap/firefox/current').exists() else ''))
        except Exception as e:self.error(e)
    def restore(self,original):
        if not messagebox.askyesno('恢复设置','恢复系统鼠标设置？保存的方案不会删除。',parent=self.root):return
        try:theme,size=self.store.restore(original); self.refresh_schemes(); self.status.set('系统已恢复：'+theme+'。编辑方案保持不变。')
        except Exception as e:self.error(e)
    def snap_help(self):
        cmd='~/.local/bin/kurocursor snap sync'
        if self.dirty:
            messagebox.showinfo('同步浏览器','请先保存并应用当前方案，再同步浏览器。',parent=self.root); return
        if not messagebox.askokcancel('同步浏览器','请先完全退出 Firefox / Chromium。同步将在终端中执行，可能需要 sudo 确认。',parent=self.root):return
        script='"$1" "$2" sync; rc=$?; printf "\\nExit status: %s\\n" "$rc"; read -r -p "Press Enter to close... " _; exit "$rc"'
        args=['/bin/bash','-c',script,'kurocursor-sync',sys.executable,str(ROOT/'snap_bridge.py')]
        for terminal,sep in [('gnome-terminal','--'),('x-terminal-emulator','-e')]:
            exe=shutil.which(terminal)
            if exe:
                try:subprocess.Popen([exe,sep,*args],start_new_session=True); return
                except OSError:pass
        self.root.clipboard_clear(); self.root.clipboard_append(cmd); self.root.update()
        messagebox.showinfo('同步浏览器','未找到终端程序。请在终端运行（已复制）：\n\n'+cmd,parent=self.root)
    def diagnose(self):
        try:theme,size=self.store.current(); root=self.store.theme_dir(theme); missing=[r for r in ('normal','link','text','wait','progress') if not self.store.resolve(theme,r)]
        except Exception as e:self.error(e);return
        msg=f'当前主题：{theme}\n尺寸：{size}px\n目录：{root}\n常见网页指针：'+('缺少 '+', '.join(missing) if missing else '可读取')
        if Path('/snap/firefox/current').exists():msg+='\n\n检测到 Firefox Snap。普通主题目录无法保证被沙盒读取。请使用⋯ → 同步 Snap 浏览器，或使用 Mozilla 官方 DEB 版。'
        else:msg+='\n\n未发现标准 Firefox Snap 路径。请先完全退出浏览器再启动；网页也可能通过 CSS 指定自己的光标。'
        messagebox.showinfo('浏览器兼容性检查',msg,parent=self.root)
    def close(self):
        if self.dirty and not messagebox.askyesno('未保存修改','退出并放弃未保存修改？',parent=self.root):return
        if self.popup:self.popup.close(restore=False)
        if self.job:self.root.after_cancel(self.job)
        if self.catalog_job:self.root.after_cancel(self.catalog_job)
        self.root.destroy()

if __name__=='__main__':
    root=tk.Tk(); App(root); root.mainloop()
