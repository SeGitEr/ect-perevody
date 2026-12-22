    def __init__(self,screen,bounds,pix):
        fallback=screen is None
        screen=screen or QApplication.primaryScreen()
        if screen is None:raise RuntimeError("Не удалось открыть окно выделения.")
        super().__init__(screen,pix,"area");self.bounds=bounds;self.preview_fallback=fallback
        self.setWindowTitle("Запись — выделите область");self.actions.hide()
        self.winId();self.windowHandle().setScreen(screen)
        if fallback:
            # Even without a Qt/Windows display match, use the actual selected monitor image.
            # Keep its aspect ratio and translate local clicks to that monitor's MSS bounds.
            g=screen.availableGeometry();w,h=bounds[2:];scale=min(g.width()*.92/w,g.height()*.90/h)
            sw,sh=max(1,int(w*scale)),max(1,int(h*scale))
            self.setGeometry(g.x()+(g.width()-sw)//2,g.y()+(g.height()-sh)//2,sw,sh)
        else:self.setGeometry(screen.geometry())
    def paintEvent(self,event):
        super().paintEvent(event)
        if self.preview_fallback and self.selection.isEmpty():
            p=QPainter(self);p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor(8,15,32,235))
            r=QRect(8,64,max(1,self.width()-16),36);p.drawRoundedRect(r,8,8)
            p.setPen(QColor("white"));p.drawText(r,Qt.AlignmentFlag.AlignCenter,"Снимок выбранного монитора · выделите область здесь");p.end()
