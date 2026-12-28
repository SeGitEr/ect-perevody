# 2.4.1 TEST — editor helpers. No source media is overwritten.
def local_recordings(folder):
    try:
        return sorted((p for p in Path(folder).glob("*_ЕЦТ_Переводы.mp4") if p.is_file() and not p.is_symlink()),reverse=True)
    except OSError:return []

def video_duration(path,ffmpeg):
    r=subprocess.run([str(ffmpeg),"-hide_banner","-i",str(path)],capture_output=True,timeout=25,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    match=re.search(rb"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)",r.stderr)
    if not match or b"Video:" not in r.stderr:raise RuntimeError("Не удалось определить длительность MP4.")
    h,m,s=map(float,match.groups());value=h*3600+m*60+s
    if not math.isfinite(value) or value<0.1:raise RuntimeError("Запись слишком короткая или повреждена.")
    return value

def trim_copy(path,start,end,ffmpeg,cancel):
    path=Path(path);start=float(start);end=float(end)
    if not math.isfinite(start) or not math.isfinite(end) or not 0<=start<end or end-start<0.1:raise ValueError("Неверный диапазон.")
    if not path.is_file() or path.suffix.lower()!=".mp4":raise ValueError("Нужен локальный MP4.")
    if end>video_duration(path,ffmpeg)+0.01:raise ValueError("Конец выходит за длительность записи.")
    date=dt.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    name=date+"_обрезка_"+os.urandom(4).hex()
    final=path.parent/(name+"_ЕЦТ_Переводы.mp4");temp=path.parent/(name+".partial.mp4")
    cmd=[str(ffmpeg),"-hide_banner","-loglevel","error","-nostdin","-n","-ss",f"{start:.3f}","-i",str(path),"-t",f"{end-start:.3f}","-map","0:v:0","-map","0:a?","-c:v","libx264","-preset","ultrafast","-crf","20","-pix_fmt","yuv420p","-c:a","aac","-movflags","+faststart",str(temp)]
    try:
        if cancel.is_set():raise InterruptedError("Обрезка отменена.")
        with subprocess.Popen(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)) as proc:
            while proc.poll() is None:
                if cancel.wait(.15):proc.terminate();proc.wait(timeout=10);raise InterruptedError("Обрезка отменена. Оригинал сохранён.")
            if proc.returncode:raise RuntimeError("FFmpeg не смог обрезать видео. Оригинал сохранён.")
        if cancel.is_set():raise InterruptedError("Обрезка отменена.")
        validate_mp4(temp,ffmpeg)
        if cancel.is_set():raise InterruptedError("Обрезка отменена.")
        secure_publish(temp,final);return final
    finally:
        try:temp.unlink(missing_ok=True)
        except OSError:pass

class AnnotationCanvas(QWidget):
    def __init__(self,image,parent=None):
        super().__init__(parent);self.image=image.convertToFormat(QImage.Format.Format_ARGB32);self.history=[];self.tool="arrow";self.color=QColor("#FF4A55");self.start=None;self.end=None;self.caption="Текст";self.setMinimumSize(260,180)
    def frame(self):
        size=self.image.size();size.scale(self.size(),Qt.AspectRatioMode.KeepAspectRatio)
        return QRect((self.width()-size.width())//2,(self.height()-size.height())//2,size.width(),size.height())
    def point(self,p):
        r=self.frame()
        return QPoint(max(0,min(self.image.width()-1,round((p.x()-r.x())*self.image.width()/max(1,r.width())))),max(0,min(self.image.height()-1,round((p.y()-r.y())*self.image.height()/max(1,r.height())))))
    def paintEvent(self,event):
        painter=QPainter(self);painter.fillRect(self.rect(),QColor("#20252E"));painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawImage(self.frame(),self.image)
        if self.start is not None and self.end is not None:
            pen=QPen(QColor("#FFFFFF"),1,Qt.PenStyle.DashLine);painter.setPen(pen);painter.drawRect(QRect(self.start,self.end).normalized())
        painter.end()
    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton and self.frame().contains(event.position().toPoint()):
            self.start=event.position().toPoint();self.end=self.start;self.update()
    def mouseMoveEvent(self,event):
        if self.start is not None:self.end=event.position().toPoint();self.update()
    def mouseReleaseEvent(self,event):
        if self.start is not None:
            a,b=self.point(self.start),self.point(event.position().toPoint());self.start=None;self.end=None;self.apply(a,b);self.update()
    def apply(self,a,b):
        if self.tool!="text" and (a-b).manhattanLength()<3:return
        self.history.append(self.image.copy())
        # Bound undo memory, especially for 4K screenshots.
        while len(self.history)>5 or sum(x.sizeInBytes() for x in self.history)>96*1024*1024:self.history.pop(0)
        box=QRect(a,b).normalized().intersected(self.image.rect())
        if self.tool=="mosaic":
            region=self.image.copy(box);tiny=region.scaled(max(1,box.width()//16),max(1,box.height()//16),Qt.AspectRatioMode.IgnoreAspectRatio,Qt.TransformationMode.SmoothTransformation);p=QPainter(self.image);p.drawImage(box,tiny);p.end()
        else:
            p=QPainter(self.image);p.setRenderHint(QPainter.RenderHint.Antialiasing);thickness=max(3,min(12,self.image.width()//230));p.setPen(QPen(self.color,thickness,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin))
            if self.tool=="rectangle":p.drawRect(box)
            elif self.tool=="cover":p.fillRect(box,QColor("#131722"))
            elif self.tool=="text":
                font=QFont("Segoe UI");font.setPixelSize(max(18,self.image.width()//55));font.setBold(True);p.setFont(font);p.drawText(a,self.caption[:120])
            else:
                p.drawLine(a,b);angle=math.atan2(b.y()-a.y(),b.x()-a.x());length=max(15,thickness*4)
                for off in (-.6,.6):p.drawLine(b,QPoint(round(b.x()-math.cos(angle+off)*length),round(b.y()-math.sin(angle+off)*length)))
            p.end()
        self.update()
    def undo(self):
        if self.history:self.image=self.history.pop();self.update()

class ScreenshotEditor(QDialog):
    def __init__(self,owner,image):
        super().__init__(owner);self.owner=owner;self.setWindowTitle("Редактор скриншотов");self.resize(820,580);lay=QVBoxLayout(self)
        row=QHBoxLayout();tools=QComboBox();tools.setObjectName("annotationTool")
        for name,value in (("Стрелка","arrow"),("Прямоугольник","rectangle"),("Текст","text"),("Пикселизация","mosaic"),("Скрыть полностью","cover")):tools.addItem(name,value)
        row.addWidget(tools);color=QComboBox()
        for name,value in (("Красный","#FF4A55"),("Голубой","#22B9FF"),("Жёлтый","#FFE05B"),("Белый","#FFFFFF"),("Чёрный","#101010")):color.addItem(name,value)
        row.addWidget(color);caption=QLineEdit("Текст");caption.setPlaceholderText("Подпись");caption.setVisible(False);row.addWidget(caption,1)
        undo=QPushButton("Отменить");row.addWidget(undo);lay.addLayout(row)
        self.canvas=AnnotationCanvas(image,self);lay.addWidget(self.canvas,1)
        hint=QLabel("Перетащите указатель по снимку. Для надёжного скрытия данных используйте «Скрыть полностью».");hint.setWordWrap(True);lay.addWidget(hint)
        row=QHBoxLayout();copy=QPushButton("В буфер");save=QPushButton("Сохранить копию");close=QPushButton("Закрыть");row.addWidget(copy);row.addWidget(save);row.addStretch(1);row.addWidget(close);lay.addLayout(row)
        def change():
            self.canvas.tool=tools.currentData();caption.setVisible(self.canvas.tool=="text")
        tools.currentIndexChanged.connect(change);color.currentIndexChanged.connect(lambda _:setattr(self.canvas,"color",QColor(color.currentData())));caption.textChanged.connect(lambda v:setattr(self.canvas,"caption",v));undo.clicked.connect(self.canvas.undo);copy.clicked.connect(lambda:QApplication.clipboard().setImage(self.canvas.image));close.clicked.connect(self.reject)
        def store():
            dest=screenshot_path(owner.config["folder"]);temp=dest.with_suffix(".part")
            try:
                if not self.canvas.image.save(str(temp),"PNG"):raise OSError()
                secure_publish(temp,dest);hint.setText("✓ Снимок сохранён: "+dest.name)
            except OSError:hint.setText("Не удалось сохранить копию. Исходный снимок не изменён.")
            finally:temp.unlink(missing_ok=True)
        save.clicked.connect(store)
