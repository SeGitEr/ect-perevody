def hd_enabled(owner):
    return not bool(getattr(owner,"config",{}).get("low_mode",False))

def depth_glyph(name,color,theme):
    """Layered rounded icon, with inset edge and colour gradients, drawn once per state."""
    t=THEMES[normalize_theme(theme)];p=QPixmap(64,64);p.fill(Qt.GlobalColor.transparent)
    q=QPainter(p);q.setRenderHint(QPainter.RenderHint.Antialiasing);c=QColor(color)
    dark=QColor(t["bg"]).lightness()<125
    top=QColor(t["panel"]);bottom=QColor(t["field"])
    if dark:top=top.lighter(145);bottom=bottom.darker(115)
    else:top=QColor("#FFFFFF");bottom=QColor(t["selection"])
    q.setPen(Qt.PenStyle.NoPen);shadow=QColor("#000000");shadow.setAlpha(70 if dark else 26);q.setBrush(shadow);q.drawRoundedRect(QRectF(5,8,54,54),14,14)
    grad=QLinearGradient(4,3,58,59);grad.setColorAt(0,top);grad.setColorAt(.62,QColor(t["panel"]));grad.setColorAt(1,bottom)
    edge=QColor(c);edge.setAlpha(138 if dark else 85);q.setPen(QPen(edge,1.3));q.setBrush(QBrush(grad));q.drawRoundedRect(QRectF(4,3,56,55),14,14)
    hi=QColor("#FFFFFF");hi.setAlpha(70 if dark else 170);q.setPen(QPen(hi,1.4));q.setBrush(Qt.BrushStyle.NoBrush);q.drawRoundedRect(QRectF(6,5,52,51),12,12)
    symbol=glyph(name,color);q.drawPixmap(QRectF(13,11,38,38),symbol,QRectF(0,0,symbol.width(),symbol.height()));q.end();return p

class RibbonFrame(QFrame):
    def __init__(self,owner):
        super().__init__();self.owner=owner
    def paintEvent(self,event):
        super().paintEvent(event)
        theme=normalize_theme(getattr(self.owner,"config",{}).get("theme"))
        if theme not in ("Neon Ribbon","Christmas Glow"):return
        t=THEMES[theme];p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing);p.setBrush(Qt.BrushStyle.NoBrush)
        radius=18 if self.objectName()=="topStrip" else 12;r=QRectF(self.rect()).adjusted(2,2,-2,-2)
        if hd_enabled(self.owner):
            # One conical gradient follows the perimeter rather than flashing the card.
            g=QConicalGradient(r.center(),float(getattr(self.owner,"visual_phase",0)))
            if theme=="Neon Ribbon":stops=[(0,"#29324C"),(.19,"#355E80"),(.31,"#64F4FF"),(.45,"#926FFF"),(.58,"#263252"),(.78,"#213E56"),(1,"#29324C")]
            else:stops=[(0,"#52754E"),(.18,"#F5C96B"),(.29,"#D55363"),(.43,"#487C66"),(.67,"#FBE0A1"),(.81,"#498060"),(1,"#52754E")]
            for at,col in stops:g.setColorAt(at,QColor(col))
            faint=QColor(t["accent"]);faint.setAlpha(23);p.setPen(QPen(faint,5));p.drawRoundedRect(r,radius,radius)
            p.setPen(QPen(QBrush(g),2));p.drawRoundedRect(r,radius,radius)
        else:
            c=QColor(t["border"]);p.setPen(QPen(c,1));p.drawRoundedRect(r,radius,radius)
        p.end()

class ButtonHalo(QWidget):
    """Mouse-transparent paint overlay, no layout changes or stylesheet churn."""
    def __init__(self,button,owner):
        super().__init__(button);self.owner=owner;self.button=button;self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents);self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground);self.hide()
    def paintEvent(self,event):
        b=self.button
        if not hd_enabled(self.owner) or not b.isEnabled():return
        t=THEMES[normalize_theme(self.owner.config.get("theme"))];p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r=QRectF(self.rect()).adjusted(2,2,-2,-2);angle=getattr(self.owner,"visual_phase",0)
        alpha=round(120+45*math.sin(math.radians(angle*2)))
        g=QConicalGradient(r.center(),angle)
        c=QColor(t["accent"]);c.setAlpha(18);a=QColor(t["accent"]);a.setAlpha(alpha);z=QColor(t["secondary"]);z.setAlpha(alpha)
        for x,v in ((0,c),(.22,c),(.42,a),(.56,z),(.78,c),(1,c)):g.setColorAt(x,v)
        p.setPen(QPen(QBrush(g),2.1));p.setBrush(Qt.BrushStyle.NoBrush);p.drawRoundedRect(r,11,11);p.end()

class FestiveMark(QWidget):
    """Small hand-drawn decorated tree with a warm star, no external assets."""
    def __init__(self,owner):
        super().__init__();self.owner=owner;self.setFixedSize(38,42);self.setToolTip("С Новым годом!")
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing);p.translate(19,1)
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor("#A87949"));p.drawRoundedRect(QRectF(-3,30,6,9),2,2)
        for y,w,h in ((24,16,11),(14,13,16),(7,9,15)):
            path=QPainterPath();path.moveTo(0,y-h+5);path.lineTo(-w,y+7);path.lineTo(w,y+7);path.closeSubpath()
            g=QLinearGradient(-w,y,w,y+4);g.setColorAt(0,QColor("#3DC99B"));g.setColorAt(1,QColor("#116649"));p.setBrush(QBrush(g));p.drawPath(path)
        phase=math.radians(getattr(self.owner,"visual_phase",0))
        for i,(x,y) in enumerate(((-7,17),(5,20),(-11,27),(10,28),(0,31),(0,13))):
            c=QColor(("#FFD98A","#F77D89","#9DECE1")[i%3]);c.setAlpha(round(210+35*math.sin(phase+i)) if hd_enabled(self.owner) else 245);p.setBrush(c);p.drawEllipse(QPointF(x,y),2.1,2.1)
        star=QPainterPath()
        for i in range(10):
            a=math.radians(i*36-90);r=5 if i%2==0 else 2.2;pt=QPointF(math.cos(a)*r,5+math.sin(a)*r)
            star.moveTo(pt) if i==0 else star.lineTo(pt)
        star.closeSubpath();p.setBrush(QColor("#FFE7A3"));p.drawPath(star);p.end()
