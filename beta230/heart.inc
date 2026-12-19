class SupportHeart(QPushButton):
    def __init__(self,owner):
        super().__init__();self.owner=owner;self.phase=0;self.setFixedSize(44,34);self.setToolTip("Поддержать разработчика");self.setAccessibleName("Поддержать разработчика");self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clock=QTimer(self);self.clock.setInterval(90);self.clock.timeout.connect(self.tick);self.clock.start()
    def tick(self):
        if self.isVisible() and not getattr(self.owner,"config",{}).get("low_mode",False):self.phase=(self.phase+.14)%(2*math.pi);self.update()
    def paintEvent(self,event):
        settings=getattr(self.owner,"config",{});preset=settings.get("heart_style","Импульс Авроры");colors={"Electra":("#64f4ff","#b37aff"),"Импульс Авроры":("#47f5be","#46a9ff"),"Тёплый импульс":("#ff7ba6","#ffbc76")};a,b=colors.get(preset,colors["Импульс Авроры"])
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing);p.translate(self.width()/2,self.height()/2)
        pulse=1+.055*math.sin(self.phase) if settings.get("animations",True) and not settings.get("low_mode",False) else 1;p.scale(pulse,pulse)
        heart=QPainterPath();heart.moveTo(0,12);heart.cubicTo(-17,0,-18,-10,-8,-11);heart.cubicTo(-4,-12,0,-8,0,-5);heart.cubicTo(0,-8,4,-12,8,-11);heart.cubicTo(18,-10,17,0,0,12)
        for width,alpha in ((6,25),(3,95)):
            c=QColor(a);c.setAlpha(alpha);p.setPen(QPen(c,width));p.setBrush(Qt.BrushStyle.NoBrush);p.drawPath(heart)
        gradient=QLinearGradient(-14,-12,14,12);gradient.setColorAt(0,QColor(a));gradient.setColorAt(1,QColor(b));p.setPen(QPen(QColor(a),1.2));p.setBrush(QBrush(gradient));p.drawPath(heart)
        lightning=QPolygonF([QPointF(1,-10),QPointF(-5,1),QPointF(0,1),QPointF(-2,9),QPointF(7,-3),QPointF(2,-3)]);p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor("#24354d"));p.drawPolygon(lightning);p.end()
