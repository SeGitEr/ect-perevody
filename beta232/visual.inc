class AmbientCanvas(QWidget):
    """Paint the theme underneath controls. ECO never animates."""
    def __init__(self,owner,home=False):
        super().__init__();self.owner=owner;self.home=home;owner._ambient_canvases.append(self)
    def paintEvent(self,event):
        super().paintEvent(event)
        theme=normalize_theme(self.owner.config.get("theme"))
        if theme not in ("Neon Ribbon","Christmas Glow"):return
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w,h=self.width(),self.height()
        if w<1 or h<1:return
        phase=math.radians(self.owner.visual_phase if hd_enabled(self.owner) else 0)
        p.fillRect(self.rect(),QColor("#080D1C" if theme=="Neon Ribbon" else "#10282B"))
        if theme=="Neon Ribbon":
            for x,y,col in ((.1+.23*math.sin(phase),.22+.12*math.cos(phase),"#087DA8"),(.85+.13*math.cos(phase),.67+.12*math.sin(phase),"#683AB5"),(.48+.19*math.cos(phase),.95,"#087B80")):
                g=QRadialGradient(QPointF(w*x,h*y),max(w,h)*.69);a=QColor(col);a.setAlpha(115 if hd_enabled(self.owner) else 38);g.setColorAt(0,a);a.setAlpha(0);g.setColorAt(1,a);p.fillRect(self.rect(),QBrush(g))
        else:
            g=QLinearGradient(0,0,w,h);g.setColorAt(0,QColor("#123B35"));g.setColorAt(.55,QColor("#142835"));g.setColorAt(1,QColor("#294036"));p.fillRect(self.rect(),QBrush(g))
            p.setPen(Qt.PenStyle.NoPen)
            for i in range(32):
                x=((i*103+27)%997)/997*w;y=((i*173+31)%991)/991*h
                if hd_enabled(self.owner):y=(y+(i%3+1)*self.owner.snow_phase)%max(1,h)
                c=QColor("#E0F7FF");c.setAlpha(65+(i%4)*25);p.setBrush(c);r=1+(i%3)*.65;p.drawEllipse(QPointF(x,y),r,r)
            # Snowman is placed only in unused space, never over the cloud controls.
            if self.home and h>200:
                bottom=self.owner.cloud_status.geometry().bottom()
                for b in (self.owner.upload_progress,self.owner.upload_banner,self.owner.auth_controls,self.owner.link_row):
                    if b.isVisible():bottom=max(bottom,b.geometry().bottom())
                if h-bottom>=57:
                    p.save();p.translate(w-40,h-5);p.setBrush(QColor("#BDD9E2"));p.drawEllipse(QPointF(0,-12),14,11);p.setBrush(QColor("#F3FCFE"));p.drawEllipse(QPointF(0,-30),10,10)
                    p.setBrush(QColor("#263A48"));p.drawEllipse(QPointF(-3,-32),1.3,1.3);p.drawEllipse(QPointF(3,-32),1.3,1.3);p.drawEllipse(QPointF(0,-12),1.5,1.5)
                    p.setBrush(QColor("#F0A14B"));p.drawPolygon(QPolygonF([QPointF(0,-29),QPointF(10,-27),QPointF(0,-26)]))
                    p.setBrush(QColor("#D44E61"));p.drawRoundedRect(QRectF(-11,-22,22,4),2,2);p.drawRoundedRect(QRectF(6,-20,4,10),2,2);p.setBrush(QColor("#203A45"));p.drawRoundedRect(QRectF(-12,-40,24,4),1,1);p.drawRoundedRect(QRectF(-8,-49,16,11),2,2);p.restore()
        p.end()

class RibbonFrame(QFrame):
    def __init__(self,owner):
        super().__init__();self.owner=owner
    def paintEvent(self,event):
        super().paintEvent(event)
        theme=normalize_theme(self.owner.config.get("theme"))
        if theme not in ("Neon Ribbon","Christmas Glow"):return
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing);p.setBrush(Qt.BrushStyle.NoBrush)
        r=QRectF(self.rect()).adjusted(4,4,-4,-4);radius=15 if self.objectName()=="topStrip" else 10
        path=QPainterPath();path.addRoundedRect(r,radius,radius)
        hd=hd_enabled(self.owner);phase=self.owner.visual_phase if hd else 0
        if theme=="Neon Ribbon":
            g=QConicalGradient(r.center(),phase)
            stops=[(0,"#49DFFF"),(.16,"#7BF6FF"),(.34,"#9582FF"),(.49,"#E0A1FF"),(.64,"#277CE0"),(.8,"#3CE8D1"),(1,"#49DFFF")]
            if hd:
                for width,alpha in ((12,15),(9,29),(6,60),(4,115),(2.6,245)):
                    for at,col in stops:
                        c=QColor(col);c.setAlpha(alpha);g.setColorAt(at,c)
                    p.setPen(QPen(QBrush(g),width));p.drawPath(path)
            else:
                p.setPen(QPen(QColor("#496B8E"),1.5));p.drawPath(path)
        else:
            p.setPen(QPen(QColor("#648570"),1.25));p.drawPath(path)
            count=max(12,min(90,int(path.length()/22)))
            for i in range(count):
                point=path.pointAtPercent(i/count);c=QColor(("#F8CE76","#F17D91","#77E4B4","#A6DFFF")[i%4]);strength=.73+.24*math.sin(math.radians(phase)+i*.8) if hd else .85
                if hd:
                    glow=QColor(c);glow.setAlpha(int(70*strength));p.setPen(Qt.PenStyle.NoPen);p.setBrush(glow);p.drawEllipse(point,5,5)
                c.setAlpha(int(255*strength));p.setPen(Qt.PenStyle.NoPen);p.setBrush(c);p.drawEllipse(point,2.4,2.4)
        p.end()
