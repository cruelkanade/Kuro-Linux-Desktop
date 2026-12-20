"""Original static data-analysis decoration; the badge is user-provided."""
import math
import cairo
from gi.repository import Gtk, Gdk, GdkPixbuf

class Background(Gtk.DrawingArea):
    def __init__(self, settings):
        super().__init__()
        self.settings = settings
        self.pixbuf = None
        self.cached_key = None
        self.cached_pixbuf = None
        self.set_hexpand(True)
        self.set_vexpand(True)
        self.connect("draw", self.paint)
        self.refresh()

    def refresh(self):
        self.pixbuf = None
        self.cached_key = None
        self.cached_pixbuf = None
        try:
            if self.settings["logo"]:
                # Bound decode size while preserving aspect ratio.
                self.pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(self.settings["logo"], 768, 768, True)
        except Exception:
            pass
        self.queue_draw()

    def paint(self, widget, cr):
        w, h = self.get_allocated_width(), self.get_allocated_height()
        grad = cairo.LinearGradient(0, 0, w, h)
        grad.add_color_stop_rgb(0, .979, .991, 1)
        grad.add_color_stop_rgb(1, .884, .941, .982)
        cr.set_source(grad)
        cr.paint()
        if not self.settings["background"]: return False
        a = self.settings["texture"] / 100
        unit = min(1.3, max(.5, min(w/640, h/310)))
        cr.set_source_rgba(.20, .48, .68, a)
        cr.set_line_width(unit)
        def poly(points):
            cr.move_to(*points[0])
            for point in points[1:]: cr.line_to(*point)
            cr.stroke()
        # Narrow data traces; reserve the main text area.
        x, y = w-22*unit, 22*unit
        poly([(max(12, x-218*unit),y),(x-120*unit,y),(x-102*unit,y+16*unit),(x,y+16*unit)])
        poly([(x-110*unit,y+23*unit),(x,y+23*unit)])
        poly([(x-64*unit,y+29*unit),(x,y+29*unit)])
        for i in range(25):
            xx=x-i*5*unit
            poly([(xx,y-10*unit),(xx,y-(2 if i%4==0 else 6)*unit)])
        # Small analysis dial, independent from the bottom-right badge.
        if h>150*unit and w>220*unit:
            cr.save()
            cr.translate(x-32*unit,y+77*unit)
            for radius, width, dash in [(25,1,[]),(19,2.4,[17,5,7,9]),(12,.8,[2,4])]:
                cr.set_line_width(width*unit)
                cr.set_dash([v*unit for v in dash])
                cr.arc(0,0,radius*unit,0,2*math.pi); cr.stroke()
            cr.set_dash([])
            for i in range(32):
                angle=i*math.tau/32
                r=28*unit; rr=(33 if i%4==0 else 30)*unit
                poly([(r*math.cos(angle),r*math.sin(angle)),(rr*math.cos(angle),rr*math.sin(angle))])
            cr.restore()
        cr.set_line_width(unit)
        poly([(14*unit,h-16*unit),(108*unit,h-16*unit),(126*unit,h-34*unit),(180*unit,h-34*unit)])
        poly([(14*unit,h-9*unit),(77*unit,h-9*unit)])
        for i in range(12):
            cr.rectangle(14*unit+i*5*unit,h-24*unit,2*unit,3*unit)
        cr.fill()
        if self.pixbuf:
            margin = 24*unit
            extent = min(w*.35, h*.46, 220*unit)*self.settings["logo_size"]/100
            extent = min(extent, w-2*margin, h-2*margin)
            if extent > 2:
                ratio = min(extent/self.pixbuf.get_width(), extent/self.pixbuf.get_height())
                pw,ph = max(1,int(self.pixbuf.get_width()*ratio)),max(1,int(self.pixbuf.get_height()*ratio))
                key=(pw,ph)
                if self.cached_key!=key:
                    self.cached_pixbuf=self.pixbuf.scale_simple(pw,ph,GdkPixbuf.InterpType.BILINEAR)
                    self.cached_key=key
                Gdk.cairo_set_source_pixbuf(cr,self.cached_pixbuf,w-pw-margin,h-ph-margin)
                cr.paint_with_alpha(self.settings["logo_opacity"]/100)
        return False
