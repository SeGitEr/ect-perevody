# Insert into aurora.py after Qt imports. No new runtime dependencies.
class SupportHeart(QPushButton):
    PRESETS = {"Электро":"#38bdf8","Импульс":"#fb7185","Аврора":"#a78bfa"}
    def __init__(self, owner):
        super().__init__(owner)
        self.owner=owner
        self.setFixedSize(38,38)
        self.setAccessibleName("Поддержать разработчика")
        self.setToolTip("Поддержать разработчика")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet("background:transparent;border:none;")
        self.phase=0
        self.timer=QTimer(self)
        self.timer.setInterval(100)
        self.timer.timeout.connect(self.tick)
    def showEvent(self,event):
        super().showEvent(event)
        self.timer.start()
    def hideEvent(self,event):
        self.timer.stop()
        super().hideEvent(event)
    def tick(self):
        if self.owner.config.get("low_mode") or not self.owner.config.get("animations",True):
            if self.phase:
                self.phase=0
                self.update()
            return
        self.phase=(self.phase+1)%30
        self.update()
    def paintEvent(self,event):
        from PySide6.QtGui import QPainterPath
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.translate(19,19)
        scale=.95+.05*math.sin(self.phase*math.tau/30)
        p.scale(scale,scale)
        c=QColor(self.PRESETS.get(self.owner.config.get("support_preset"),"#38bdf8"))
        path=QPainterPath()
        path.moveTo(0,12)
        path.cubicTo(-8,5,-18,-2,-12,-10)
        path.cubicTo(-8,-15,-2,-12,0,-7)
        path.cubicTo(2,-12,8,-15,12,-10)
        path.cubicTo(18,-2,8,5,0,12)
        glow=QColor(c);glow.setAlpha(70 if self.underMouse() else 35)
        p.setPen(QPen(glow,5));p.setBrush(Qt.BrushStyle.NoBrush);p.drawPath(path)
        p.setPen(QPen(c,1.7));p.drawPath(path)
        bolt=QPainterPath();bolt.moveTo(2,-10);bolt.lineTo(-6,1);bolt.lineTo(0,1);bolt.lineTo(-2,9);bolt.lineTo(7,-3);bolt.lineTo(1,-3);bolt.closeSubpath()
        p.setBrush(QBrush(c));p.drawPath(bolt)
        p.drawLine(QPointF(-17,-9),QPointF(-14,-14))
        p.drawLine(QPointF(14,12),QPointF(17,7))
        if self.hasFocus():
            p.setBrush(Qt.BrushStyle.NoBrush);p.setPen(QPen(c,1));p.drawRoundedRect(QRectF(-18,-18,36,36),5,5)
        p.end()
