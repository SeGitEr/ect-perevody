def desktop_bounds(rects):
    if not rects:raise RuntimeError("Экраны не найдены.")
    x=min(b[0] for b in rects);y=min(b[1] for b in rects)
    return (x,y,max(b[0]+b[2] for b in rects)-x,max(b[1]+b[3] for b in rects)-y)

def desktop_selection(bounds,first,last):
    x,y,w,h=bounds
    a=max(x,min(first[0],last[0]));b=max(y,min(first[1],last[1]))
    c=min(x+w,max(first[0],last[0])+1);d=min(y+h,max(first[1],last[1])+1)
    return (a,b,c-a,d-b) if c-a>=4 and d-b>=4 else None

def desktop_cursor():
    p=wintypes.POINT()
    user=ctypes.windll.user32
    if not user.GetCursorPos(ctypes.byref(p)):raise OSError("Не удалось определить положение курсора.")
    return p.x,p.y

def place_physical_pane(pane):
    """Place a frameless native HWND using the same signed desktop coordinates as MSS."""
    user=ctypes.windll.user32
    user.SetWindowPos.argtypes=[wintypes.HWND,wintypes.HWND,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,wintypes.UINT]
    user.SetWindowPos.restype=wintypes.BOOL
    handle=wintypes.HWND(int(pane.winId()))
    return bool(user.SetWindowPos(handle,wintypes.HWND(-1),*pane.bounds,0x0010|0x0040))

def pane_physical_bounds(pane):
    user=ctypes.windll.user32
    user.GetWindowRect.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.RECT)];user.GetWindowRect.restype=wintypes.BOOL
    r=wintypes.RECT()
    if not user.GetWindowRect(wintypes.HWND(int(pane.winId())),ctypes.byref(r)):return None
    return (r.left,r.top,r.right-r.left,r.bottom-r.top)

class DesktopRegionPane(QWidget):
    def __init__(self,session,bounds,pixmap,screen=None,fallback=False):
        super().__init__(None,Qt.WindowType.FramelessWindowHint|Qt.WindowType.WindowStaysOnTopHint|Qt.WindowType.Tool)
        self.session=session;self.bounds=bounds;self.image=pixmap;self.fallback=fallback
        self.setMouseTracking(True);self.setCursor(Qt.CursorShape.CrossCursor);self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setWindowTitle("ЕЦТ — выделите область")
        self.winId()
        if screen is not None:
            self.windowHandle().setScreen(screen);self.setGeometry(screen.geometry())
        if fallback:
            g=screen.availableGeometry();self.resize(pixmap.width(),pixmap.height())
            self.move(g.x()+(g.width()-self.width())//2,g.y()+(g.height()-self.height())//2)
    def local_rect(self,region):
        x,y,w,h=self.bounds;a,b,c,d=region
        return QRectF((a-x)*self.width()/w,(b-y)*self.height()/h,c*self.width()/w,d*self.height()/h)
    def position(self,event):
        if not self.fallback:return desktop_cursor()
        p=event.position();x,y,w,h=self.bounds
        return (x+max(0,min(w-1,int(p.x()*w/max(1,self.width())))),y+max(0,min(h-1,int(p.y()*h/max(1,self.height())))))
    def paintEvent(self,event):
        p=QPainter(self);p.drawPixmap(self.rect(),self.image);p.fillRect(self.rect(),QColor(8,15,32,120))
        region=self.session.region
        if region:
            r=self.local_rect(region)
            p.save();p.setClipRect(r);p.drawPixmap(self.rect(),self.image);p.restore();p.setPen(QPen(QColor("#72edff"),2));p.drawRect(r)
        elif self.session.first is None:
            r=QRect(8,12,max(1,self.width()-16),36);p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor(8,15,32,225));p.drawRoundedRect(r,8,8)
            p.setPen(QColor("white"));p.drawText(r,Qt.AlignmentFlag.AlignCenter,"Выделите область мышью · Esc — отменить" if not self.fallback else "Выделите область на снимке рабочего стола · Esc — отменить")
        p.end()
    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.RightButton:self.session.end(None);return
        if event.button()==Qt.MouseButton.LeftButton:
            try:self.session.begin(self.position(event),self)
            except Exception as exc:self.session.end(None,str(exc))
    def mouseMoveEvent(self,event):
        if self.session.first is not None:
            try:self.session.move(self.position(event))
            except Exception as exc:self.session.end(None,str(exc))
    def mouseReleaseEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton and self.session.first is not None:
            try:self.session.commit(self.position(event))
            except Exception as exc:self.session.end(None,str(exc))
    def keyPressEvent(self,event):
        if event.key()==Qt.Key.Key_Escape:self.session.end(None)
        else:super().keyPressEvent(event)
    def closeEvent(self,event):
        self.session.end(None);super().closeEvent(event)

class DesktopRegionSession(QObject):
    finished=Signal(object,object)
    def __init__(self,displays,parent=None):
        super().__init__(parent);self.displays=displays;self.layout=tuple(sorted(d[1] for d in displays))
        self.bounds=desktop_bounds(self.layout);self.panes=[];self.first=None;self.region=None;self.active=None;self.done=False;self.fallback=False
        self.timer=QTimer(self);self.timer.timeout.connect(self.poll)
    def start(self):
        images=[(d,display_pixmap(d[1])) for d in self.displays]
        try:
            for d,pix in images:self.panes.append(DesktopRegionPane(self,d[1],pix,d[0]))
            for pane in self.panes:
                pane.show()
                if not place_physical_pane(pane):raise OSError("Не удалось разместить окно.")
            QApplication.processEvents()
            for pane in self.panes:
                if not place_physical_pane(pane):raise OSError("Не удалось разместить окно.")
            QApplication.processEvents()
            if any(pane_physical_bounds(p)!=p.bounds for p in self.panes):raise OSError("Windows изменил координаты окон.")
        except Exception:
            # Fallback still offers every captured monitor at once (never a monitor chooser).
            for pane in self.panes:pane.hide();pane.deleteLater()
            self.panes=[];self.fallback=True
            screen=QApplication.primaryScreen()
            if screen is None:raise RuntimeError("Не удалось открыть окно выделения.")
            g=screen.availableGeometry();x,y,w,h=self.bounds
            scale=min(g.width()*.94/w,g.height()*.90/h,1.0)
            pix=QPixmap(max(1,int(w*scale)),max(1,int(h*scale)));pix.fill(QColor("#182231"))
            painter=QPainter(pix);painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            for d,image in images:
                a,b,c,e=d[1]
                target=QRect(round((a-x)*scale),round((b-y)*scale),max(1,round(c*scale)),max(1,round(e*scale)))
                painter.drawPixmap(target,image)
            painter.end()
            pane=DesktopRegionPane(self,self.bounds,pix,screen,True);self.panes=[pane];pane.show()
        focus=next((p for p in self.panes if p.bounds[:2]==(0,0)),self.panes[0])
        focus.raise_();focus.activateWindow();focus.setFocus()
        self.timer.start(25)
    def begin(self,pos,pane):
        if self.done or self.first is not None:return
        self.first=pos;self.active=pane;pane.grabMouse();self.move(pos)
    def move(self,pos):
        if self.first is None or self.done:return
        self.region=desktop_selection(self.bounds,self.first,pos)
        for pane in self.panes:pane.update()
    def commit(self,pos):
        if self.first is None or self.done:return
        self.move(pos)
        if self.region is not None:self.end(self.region)
        else:
            if self.active is not None:self.active.releaseMouse()
            self.active=None;self.first=None
            for pane in self.panes:pane.update()
    def poll(self):
        if self.done:return
        try:
            user=ctypes.windll.user32
            if user.GetAsyncKeyState(0x1B)&0x8000:self.end(None);return
            if self.first is None or self.fallback:return
            pos=desktop_cursor()
            if user.GetAsyncKeyState(1)&0x8000:self.move(pos)
            else:self.commit(pos)
        except Exception as exc:self.end(None,str(exc))
    def end(self,region=None,error=None):
        if self.done:return
        self.done=True;self.timer.stop()
        if self.active is not None:self.active.releaseMouse()
        for pane in self.panes:pane.hide();pane.deleteLater()
        self.panes=[];self.finished.emit(region,error)

