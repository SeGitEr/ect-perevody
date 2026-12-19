# Local screenshots; no implicit cloud upload.
def screenshot_box(width,height,canvas_width,canvas_height,left,top,right,bottom):
    if min(width,height,canvas_width,canvas_height)<=0:return None
    x1=max(0,min(width,math.floor(min(left,right)*width/canvas_width)))
    x2=max(0,min(width,math.ceil(max(left,right)*width/canvas_width)))
    y1=max(0,min(height,math.floor(min(top,bottom)*height/canvas_height)))
    y2=max(0,min(height,math.ceil(max(top,bottom)*height/canvas_height)))
    return (x1,y1,x2-x1,y2-y1) if x2>x1 and y2>y1 else None

def screenshot_path(folder,now=None):
    now=now or dt.datetime.now();root=Path(folder)/"Скриншоты"
    root.mkdir(exist_ok=True,parents=True)
    stem=now.strftime("%Y-%m-%d_%H-%M-%S_%f")+"_ЕЦТ"
    path=root/(stem+".png");i=1
    while path.exists():path=root/(stem+"_"+str(i)+".png");i+=1
    return path

class SnapshotOverlay(QWidget):
    finished=Signal(object)
    def __init__(self,screen,image,mode="area"):
        super().__init__(None,Qt.WindowType.FramelessWindowHint|Qt.WindowType.WindowStaysOnTopHint|Qt.WindowType.Tool)
        self.image=image;self.mode=mode;self.origin=None;self.selection=QRect();self.points=[];self.original_points=[];self.completed=False;self.drag=None
        self.setWindowTitle("Скриншот — выберите область");self.setGeometry(screen.geometry());self.setMouseTracking(True);self.setCursor(Qt.CursorShape.CrossCursor);self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.actions=QWidget(self);self.actions.setStyleSheet("QWidget{background:#12243a;color:white;border-radius:8px}QPushButton{padding:8px 14px;background:#28556a;color:white}")
        row=QHBoxLayout(self.actions);row.setContentsMargins(5,5,5,5)
        for label,fn in (("Заново",self.reset),("Сохранить",self.save_selection),("Отмена",lambda:self.finish(None))):
            b=QPushButton(label);b.clicked.connect(fn);row.addWidget(b)
        self.actions.adjustSize();self.actions.hide()
    def open_selection(self):
        self.show();self.raise_();self.activateWindow();self.setFocus()
    def path(self):
        path=QPainterPath()
        if self.selection.isEmpty():return path
        if self.mode=="ellipse":path.addEllipse(QRectF(self.selection))
        elif self.mode=="lasso" and len(self.points)>=3:
            path.addPolygon(QPolygonF([QPointF(p) for p in self.points]));path.closeSubpath()
        else:path.addRect(QRectF(self.selection))
        return path
    def handles(self):
        r=self.selection
        return [r.topLeft(),r.topRight(),r.bottomLeft(),r.bottomRight()]
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing);p.drawPixmap(self.rect(),self.image);p.fillRect(self.rect(),QColor(8,15,32,120))
        path=self.path()
        if not path.isEmpty():
            p.save();p.setClipPath(path);p.drawPixmap(self.rect(),self.image);p.restore();p.setPen(QPen(QColor("#72edff"),2));p.drawPath(path)
            if self.origin is None:
                p.setPen(QPen(QColor("#103048"),2));p.setBrush(QColor("#e9ffff"))
                for h in self.handles():p.drawEllipse(h,6,6)
        else:
            p.setFont(QFont("Segoe UI",12));r=QRect(0,0,min(self.width()-16,500),38);r.moveCenter(QPoint(self.width()//2,32));p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor(8,15,32,225));p.drawRoundedRect(r,12,12);p.setPen(QColor("#ffffff"));p.drawText(r,Qt.AlignmentFlag.AlignCenter,"Выделите область мышью · Esc — отменить")
        p.end()
    def clamp(self,p):return QPoint(max(0,min(self.width()-1,p.x())),max(0,min(self.height()-1,p.y())))
    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.RightButton:self.finish(None);return
        if event.button()!=Qt.MouseButton.LeftButton:return
        pos=self.clamp(event.position().toPoint());self.origin=pos;self.actions.hide();self.original=QRect(self.selection);self.original_points=list(self.points)
        for i,h in enumerate(self.handles() if not self.selection.isEmpty() else []):
            if (h-pos).manhattanLength()<=15:self.drag=i;return
        if self.path().contains(QPointF(pos)):self.drag="move";return
        self.drag="new";self.selection=QRect(pos,pos);self.points=[pos]
    def resize_points(self,r):
        a=self.original
        self.points=[QPoint(r.x()+round((p.x()-a.x())*r.width()/max(1,a.width())),r.y()+round((p.y()-a.y())*r.height()/max(1,a.height()))) for p in self.original_points]
    def mouseMoveEvent(self,event):
        if self.origin is None:return
        pos=self.clamp(event.position().toPoint())
        if self.drag=="new":
            if self.mode=="lasso":
                if (pos-self.points[-1]).manhattanLength()>=3:self.points.append(pos)
                self.selection=QPolygonF([QPointF(p) for p in self.points]).boundingRect().toAlignedRect()
            else:self.selection=QRect(self.origin,pos).normalized()
        elif self.drag=="move":
            dx=max(-self.original.x(),min(self.width()-self.original.right()-1,pos.x()-self.origin.x()));dy=max(-self.original.y(),min(self.height()-self.original.bottom()-1,pos.y()-self.origin.y()))
            self.selection=self.original.translated(dx,dy);self.points=[p+QPoint(dx,dy) for p in self.original_points]
        else:
            corners=[self.original.bottomRight(),self.original.bottomLeft(),self.original.topRight(),self.original.topLeft()]
            r=QRect(corners[self.drag],pos).normalized()
            if r.width()>=4 and r.height()>=4:self.selection=r;self.resize_points(r)
        self.update()
    def mouseReleaseEvent(self,event):
        if event.button()!=Qt.MouseButton.LeftButton or self.origin is None:return
        self.mouseMoveEvent(event);self.origin=None;self.drag=None
        if self.selection.width()<4 or self.selection.height()<4 or (self.mode=="lasso" and len(self.points)<3):self.reset();return
        self.place_actions();self.update()
    def place_actions(self):
        self.actions.adjustSize();w=self.actions.width();h=self.actions.height()
        x=max(0,min(self.width()-w,self.selection.center().x()-w//2));y=self.selection.bottom()+12
        if y+h>self.height():y=max(0,self.selection.top()-h-12)
        self.actions.move(x,y);self.actions.show();self.actions.raise_()
    def reset(self):
        self.selection=QRect();self.points=[];self.origin=None;self.drag=None;self.actions.hide();self.update()
    def select_rect(self,r):
        self.selection=r.intersected(self.rect());self.place_actions();self.update()
    def save_selection(self):
        r=self.selection;box=screenshot_box(self.image.width(),self.image.height(),self.width(),self.height(),r.x(),r.y(),r.x()+r.width(),r.y()+r.height())
        if box is None:return
        pix=self.image.copy(*box);pix.setDevicePixelRatio(1)
        if self.mode!="area":
            x,y,w,h=box;out=QImage(w,h,QImage.Format.Format_ARGB32_Premultiplied);out.fill(Qt.GlobalColor.transparent)
            p=QPainter(out);p.setRenderHint(QPainter.RenderHint.Antialiasing)
            # Map selection path from logical overlay to native pixels. Draw through a mask.
            transform=QTransform();transform.translate(-x,-y);transform.scale(self.image.width()/self.width(),self.image.height()/self.height())
            p.setClipPath(transform.map(self.path()));p.drawPixmap(0,0,pix);p.end();pix=QPixmap.fromImage(out)
        self.finish(pix)
    def keyPressEvent(self,event):
        if event.key()==Qt.Key.Key_Escape:self.finish(None)
        elif event.key() in (Qt.Key.Key_Return,Qt.Key.Key_Enter):self.save_selection()
        else:super().keyPressEvent(event)
    def closeEvent(self,event):
        if not self.completed:self.completed=True;self.finished.emit(None)
        super().closeEvent(event)
    def finish(self,image):
        if self.completed:return
        self.completed=True;self.hide();self.close();self.finished.emit(image)
