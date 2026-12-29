# 2.4.3 TEST — non-destructive video montage.
def edit_ranges(ranges,duration):
    if not isinstance(ranges,(list,tuple)) or not 1<=len(ranges)<=80:raise ValueError("Добавьте от 1 до 80 фрагментов.")
    result=[]
    for a,b in ranges:
        a,b=float(a),float(b)
        if not math.isfinite(a) or not math.isfinite(b) or a<0 or b>duration+.005 or b-a<.1:raise ValueError("Некорректный диапазон видео.")
        result.append((round(a,3),round(min(b,duration),3)))
    return result

def edit_mask(mask):
    if mask is None:return None
    if not isinstance(mask,(tuple,list)) or len(mask)!=4:raise ValueError("Некорректная область скрытия.")
    x,y,w,h=map(float,mask)
    if not all(math.isfinite(v) for v in (x,y,w,h)) or min(x,y)<0 or min(w,h)<.01 or x+w>1.00001 or y+h>1.00001:raise ValueError("Некорректная область скрытия.")
    return [x,y,w,h]

def media_process(cmd,cancel,timeout=3600,cwd=None):
    """Cancelable subprocess with bounded runtime; no shell or unconsumed pipes."""
    if cancel.is_set():raise InterruptedError("Операция отменена.")
    with subprocess.Popen(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,cwd=cwd,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)|(getattr(subprocess,"BELOW_NORMAL_PRIORITY_CLASS",0) if Path(cmd[0]).name.lower()=="whisper-cli.exe" else 0)) as proc:
        deadline=time.monotonic()+timeout
        try:
            while proc.poll() is None:
                if cancel.wait(.15):raise InterruptedError("Операция отменена.")
                if time.monotonic()>deadline:raise TimeoutError("Превышено время обработки.")
            if proc.returncode:raise RuntimeError("Обработка не завершилась (код "+str(proc.returncode)+").")
        finally:
            if proc.poll() is None:
                proc.kill();proc.wait(timeout=10)
    if cancel.is_set():raise InterruptedError("Операция отменена.")

def edit_filters(mask):
    vf="scale=trunc(iw/2)*2:trunc(ih/2)*2,setsar=1"
    if mask:
        x,y,w,h=edit_mask(mask);vf+=f",drawbox=x=iw*{x:.6f}:y=ih*{y:.6f}:w=iw*{w:.6f}:h=ih*{h:.6f}:color=black:t=fill"
    return vf

def edit_preview(path,position,ffmpeg,mask=None):
    command=[str(ffmpeg),"-hide_banner","-loglevel","error","-nostdin","-ss",f"{max(0,position):.3f}","-i",str(path),"-map","0:v:0","-vf",edit_filters(mask)+",scale=640:360:force_original_aspect_ratio=decrease","-frames:v","1","-c:v","png","-threads","1","-f","image2pipe","pipe:1"]
    result=subprocess.run(command,capture_output=True,timeout=15,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    if result.returncode or not result.stdout:raise RuntimeError("Кадр недоступен.")
    return result.stdout

def edit_export(path,ranges,volume,mask,ffmpeg,cancel,progress=lambda i,n:None):
    import tempfile
    path=Path(path).resolve();duration=video_duration(path,ffmpeg);ranges=edit_ranges(ranges,duration);mask=edit_mask(mask)
    volume=float(volume)
    if not math.isfinite(volume) or not 0<=volume<=2:raise ValueError("Недопустимая громкость.")
    if not path.is_file() or path.suffix.lower()!=".mp4":raise ValueError("Выберите локальный MP4.")
    original=path.stat()
    dest=path.parent/(dt.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")+"_монтаж_"+os.urandom(4).hex()+"_ЕЦТ_Переводы.mp4")
    with tempfile.TemporaryDirectory(prefix=".ect-montage-",dir=path.parent) as tmp:
        tmp=Path(tmp);parts=[]
        base=[str(ffmpeg),"-hide_banner","-loglevel","error","-nostdin","-n"]
        for i,(a,b) in enumerate(ranges):
            progress(i,len(ranges)+1);part=tmp/f"clip-{i:03}.mp4"
            cmd=base+["-ss",f"{a:.3f}","-i",str(path),"-t",f"{b-a:.3f}","-map","0:v:0","-map","0:a:0?","-vf",edit_filters(mask),"-af",f"volume={volume:.3f}","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-movflags","+faststart",str(part)]
            media_process(cmd,cancel);validate_mp4(part,ffmpeg);parts.append(part)
        progress(len(parts),len(parts)+1)
        listing=tmp/"clips.txt";listing.write_text("".join("file '"+p.name+"'\n" for p in parts),encoding="ascii")
        out=tmp/"final.mp4";media_process(base+["-f","concat","-safe","1","-i",str(listing),"-c","copy","-movflags","+faststart",str(out)],cancel)
        validate_mp4(out,ffmpeg)
        actual=video_duration(out,ffmpeg);expected=sum(b-a for a,b in ranges)
        if abs(actual-expected)>max(.5,len(ranges)*.2):raise RuntimeError("Длительность результата не совпала с монтажом.")
        current=path.stat()
        if (current.st_size,current.st_mtime_ns)!=(original.st_size,original.st_mtime_ns):raise RuntimeError("Исходник изменился во время монтажа.")
        if cancel.is_set():raise InterruptedError("Монтаж отменён.")
        secure_publish(out,dest);progress(len(parts)+1,len(parts)+1)
    return dest

def edit_project_path(path):return Path(path).with_suffix(".edit.json")
def edit_project_write(source,ranges,volume,mask):
    p=edit_project_path(source);st=Path(source).stat();tmp=p.with_name(p.name+"."+os.urandom(5).hex()+".part")
    try:
        tmp.write_text(json.dumps({"version":1,"size":st.st_size,"mtime":st.st_mtime_ns,"ranges":ranges,"volume":volume,"mask":mask},ensure_ascii=False),encoding="utf-8")
        os.replace(tmp,p)
    finally:tmp.unlink(missing_ok=True)

def edit_project_read(source,duration):
    p=edit_project_path(source)
    if not p.exists():return ([(0,duration)],1.,None)
    if p.stat().st_size>100_000:raise ValueError("Проект повреждён.")
    d=json.loads(p.read_text(encoding="utf-8"));st=Path(source).stat()
    if d.get("version")!=1 or d.get("size")!=st.st_size or d.get("mtime")!=st.st_mtime_ns:raise ValueError("Исходный файл изменился. Старый проект сохранён.")
    volume=float(d["volume"])
    if not 0<=volume<=2:raise ValueError("Недопустимая громкость проекта.")
    return edit_ranges(d["ranges"],duration),volume,edit_mask(d.get("mask"))

class EditPreview(QWidget):
    maskChanged=Signal(object)
    def __init__(self,parent=None):
        super().__init__(parent);self.im=QPixmap();self.mask=None;self.anchor=None;self.cursor=None;self.drawing=False;self.setMinimumSize(320,190);self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding)
    def frame(self):
        size=self.im.size();size.scale(self.size(),Qt.AspectRatioMode.KeepAspectRatio);return QRect((self.width()-size.width())//2,(self.height()-size.height())//2,size.width(),size.height())
    def paintEvent(self,e):
        p=QPainter(self);p.fillRect(self.rect(),QColor("#10141C"));r=self.frame()
        if not self.im.isNull():p.drawPixmap(r,self.im)
        if self.mask and not self.im.isNull():
            x,y,w,h=self.mask;p.fillRect(QRectF(r.x()+x*r.width(),r.y()+y*r.height(),w*r.width(),h*r.height()),QColor("black"))
        if self.anchor is not None:
            p.setPen(QPen(QColor("#42DFE8"),2,Qt.PenStyle.DashLine));p.drawRect(QRect(self.anchor,self.cursor).normalized())
        p.end()
    def mousePressEvent(self,e):
        if self.drawing and not self.im.isNull() and self.frame().contains(e.position().toPoint()) and e.button()==Qt.MouseButton.LeftButton:self.anchor=e.position().toPoint();self.cursor=self.anchor;self.update()
    def mouseMoveEvent(self,e):
        if self.anchor is not None:self.cursor=e.position().toPoint();self.update()
    def mouseReleaseEvent(self,e):
        if self.anchor is None:return
        r=self.frame();box=QRect(self.anchor,e.position().toPoint()).normalized().intersected(r);self.anchor=None;self.update()
        if box.width()<5 or box.height()<5:return
        try:self.maskChanged.emit(edit_mask([(box.x()-r.x())/r.width(),(box.y()-r.y())/r.height(),box.width()/r.width(),box.height()/r.height()]))
        except ValueError:pass

class VideoEditor(QDialog):
    def __init__(self,owner,path):
        super().__init__(owner);from PySide6.QtWidgets import QDoubleSpinBox
        self.owner=owner;self.path=Path(path);self.ffmpeg=Path(sys._MEIPASS)/"ffmpeg.exe";self.duration=0;self.ranges=[];self.volume=1.;self.mask=None;self.history=[];self.future=[];self.task=None;self.results=[];self.cancel=threading.Event();self.preview_job=None;self.preview_results=[];self.seek_pending=None;self.output=None;self.closing=False;self.project_ok=True
        self.setWindowTitle("Монтаж · ЕЦТ Переводы");self.resize(870,690);self.setMinimumSize(650,530);lay=QVBoxLayout(self)
        name=QLabel(self.path.name);name.setTextFormat(Qt.TextFormat.PlainText);name.setWordWrap(True);lay.addWidget(name)
        top=QHBoxLayout();self.preview=EditPreview(self);top.addWidget(self.preview,3);side=QVBoxLayout();side.addWidget(QLabel("Фрагменты результата"))
        self.listing=QListWidget();self.listing.setMinimumWidth(165);side.addWidget(self.listing,1)
        for text,fn in (("Удалить",self.remove),("↑ Выше",lambda:self.move(-1)),("↓ Ниже",lambda:self.move(1)),("Отменить",lambda:self.undo(False)),("Повторить",lambda:self.undo(True))):
            b=QPushButton(text);b.clicked.connect(fn);side.addWidget(b)
        top.addLayout(side,1);lay.addLayout(top,1)
        seek=QHBoxLayout();self.timeline=QSlider(Qt.Orientation.Horizontal);self.timeline.setRange(0,0);self.timeline.setObjectName("editTimeline");seek.addWidget(self.timeline,1);self.position=QLabel("00:00:00 / 00:00:00");seek.addWidget(self.position);lay.addLayout(seek)
        row=QHBoxLayout();self.start=QDoubleSpinBox();self.end=QDoubleSpinBox()
        for title,spin in (("Начало",self.start),("Конец",self.end)):
            spin.setDecimals(2);spin.setSuffix(" с");row.addWidget(QLabel(title));row.addWidget(spin,1);setpos=QPushButton("К курсору");setpos.clicked.connect(lambda _,s=spin:s.setValue(self.timeline.value()/1000));row.addWidget(setpos)
        lay.addLayout(row)
        row=QHBoxLayout()
        for title,fn in (("Оставить диапазон",self.keep),("Добавить фрагмент",self.add),("Вырезать диапазон",self.cut)):
            b=QPushButton(title);b.clicked.connect(fn);row.addWidget(b)
        lay.addLayout(row)
        row=QHBoxLayout();self.mask_btn=QPushButton("Скрыть область");self.mask_btn.setCheckable(True);self.mask_btn.toggled.connect(lambda v:setattr(self.preview,"drawing",v));row.addWidget(self.mask_btn);clear=QPushButton("Убрать маску");clear.clicked.connect(lambda:self.set_mask(None));row.addWidget(clear)
        row.addWidget(QLabel("Звук"));self.vol=QSlider(Qt.Orientation.Horizontal);self.vol.setRange(0,200);self.vol.setValue(100);row.addWidget(self.vol,1);self.vol_text=QLabel("100%");row.addWidget(self.vol_text);lay.addLayout(row)
        self.hint=QLabel("Определяем длительность…");self.hint.setWordWrap(True);self.hint.setTextFormat(Qt.TextFormat.PlainText);lay.addWidget(self.hint)
        self.progress=QProgressBar();self.progress.setRange(0,0);lay.addWidget(self.progress)
        row=QHBoxLayout();open_=QPushButton("Воспроизвести оригинал");open_.clicked.connect(lambda:QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.path))));row.addWidget(open_)
        self.export_btn=QPushButton("Экспорт MP4");self.export_btn.setObjectName("primary");self.export_btn.clicked.connect(self.export);row.addWidget(self.export_btn)
        self.play_btn=QPushButton("Открыть результат");self.play_btn.clicked.connect(lambda:QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.output))));row.addWidget(self.play_btn)
        self.upload_btn=QPushButton("Загрузить в Drive");self.upload_btn.clicked.connect(self.upload);row.addWidget(self.upload_btn);self.close_btn=QPushButton("Закрыть");self.close_btn.clicked.connect(self.reject);row.addWidget(self.close_btn);lay.addLayout(row)
        self.preview.maskChanged.connect(self.set_mask);self.timeline.valueChanged.connect(self.seek);self.listing.itemDoubleClicked.connect(lambda item:self.jump(self.listing.row(item)))
        self.vol.sliderReleased.connect(lambda:self.set_volume(self.vol.value()/100));self.vol.valueChanged.connect(lambda v:self.vol_text.setText(str(v)+"%"))
        self.timer=QTimer(self);self.timer.timeout.connect(self.poll);self.timer.start(100)
        self.work("duration",lambda:video_duration(self.path,self.ffmpeg))
        self.refresh()
    def snapshot(self):return (list(self.ranges),self.volume,None if self.mask is None else list(self.mask))
    def commit(self,ranges,volume=None,mask="unchanged"):
        if self.task or not self.duration:return
        try:ranges=edit_ranges(ranges,self.duration);mask=self.mask if mask=="unchanged" else edit_mask(mask)
        except (ValueError,TypeError) as e:self.hint.setText(str(e));return
        self.history.append(self.snapshot());self.history=self.history[-30:];self.future.clear();self.ranges=ranges
        if volume is not None:self.volume=volume
        self.mask=mask;self.persist();self.refresh()
    def persist(self):
        if not self.project_ok:return
        try:edit_project_write(self.path,self.ranges,self.volume,self.mask);self.hint.setText("Проект сохранён. Оригинал не изменится.")
        except OSError:self.hint.setText("Не удалось сохранить проект; экспорт остаётся доступен.")
    def undo(self,redo):
        if self.task:return
        a,b=(self.future,self.history) if redo else (self.history,self.future)
        if a:b.append(self.snapshot());self.ranges,self.volume,self.mask=a.pop();self.persist();self.refresh()
    def selected_range(self):return (self.start.value(),self.end.value())
    def keep(self):self.commit([self.selected_range()])
    def add(self):self.commit(self.ranges+[self.selected_range()])
    def cut(self):
        a,b=self.selected_range()
        if not 0<=a<b<=self.duration:return
        out=[]
        for x,y in self.ranges:
            if y<=a or x>=b:out.append((x,y))
            else:
                if a-x>=.1:out.append((x,a))
                if y-b>=.1:out.append((b,y))
        self.commit(out)
    def remove(self):
        i=self.listing.currentRow()
        if i>=0:self.commit([r for j,r in enumerate(self.ranges) if j!=i])
    def move(self,direction):
        i=self.listing.currentRow();j=i+direction
        if i>=0 and 0<=j<len(self.ranges):
            data=list(self.ranges);data[i],data[j]=data[j],data[i];self.commit(data);self.listing.setCurrentRow(j)
    def jump(self,i):
        if 0<=i<len(self.ranges):
            a,b=self.ranges[i];self.start.setValue(a);self.end.setValue(b);self.timeline.setValue(round(a*1000))
    def set_mask(self,mask):self.commit(self.ranges,mask=mask);self.mask_btn.setChecked(False)
    def set_volume(self,volume):self.commit(self.ranges,volume=volume)
    def seek(self,v):
        self.position.setText(marker_time(int(v/1000))+" / "+marker_time(int(self.duration)));self.seek_pending=min(v/1000,max(0,self.duration-.12))
    def work(self,kind,fn):
        self.cancel.clear()
        def run():
            try:self.results.append((kind,True,fn()))
            except Exception as e:self.results.append((kind,False,str(e)))
        self.task=threading.Thread(target=run,daemon=True);self.task.start();self.progress.setRange(0,0);self.progress.show()
    def poll(self):
        if self.preview_results:
            ok,data=self.preview_results.pop(0);self.preview_job=None
            if ok:self.preview.im.loadFromData(data);self.preview.update()
        if self.duration and self.seek_pending is not None and not self.preview_job and not self.task and not self.closing:
            pos=self.seek_pending;self.seek_pending=None
            def frame():
                try:self.preview_results.append((True,edit_preview(self.path,pos,self.ffmpeg)))
                except Exception:self.preview_results.append((False,None))
            self.preview_job=threading.Thread(target=frame,daemon=True);self.preview_job.start()
        if not self.results:return
        kind,ok,value=self.results.pop(0);self.task=None;self.progress.hide()
        if kind=="duration" and ok:
            self.duration=value;self.timeline.setMaximum(min(2147483647,round(value*1000)));self.start.setMaximum(value);self.end.setMaximum(value);self.end.setValue(value)
            try:self.ranges,self.volume,self.mask=edit_project_read(self.path,value);self.hint.setText("Выберите диапазоны на шкале. Оригинал сохраняется.")
            except (OSError,ValueError,KeyError,TypeError):self.ranges=[(0,value)];self.project_ok=False;self.hint.setText("Старый проект не загружен и не будет перезаписан.")
            self.seek(0)
        elif kind=="export" and ok:self.output=value;self.hint.setText("Готово: "+value.name);self.owner.status.setText("Монтаж сохранён · "+value.name)
        elif not ok:self.hint.setText(value)
        self.refresh()
    def refresh(self):
        i=self.listing.currentRow();self.listing.clear()
        for a,b in self.ranges:self.listing.addItem(f"{marker_time(int(a))} – {marker_time(int(b))}  ·  {b-a:.2f} с")
        if self.ranges:self.listing.setCurrentRow(max(0,min(i,len(self.ranges)-1)))
        self.vol.setValue(round(self.volume*100));self.preview.mask=self.mask;self.preview.update()
        idle=not self.task and self.duration>0;self.export_btn.setEnabled(bool(idle and self.ranges));self.play_btn.setEnabled(bool(idle and self.output));self.upload_btn.setEnabled(bool(idle and self.output and self.owner.drive.connected() and not self.owner.busy))
        self.close_btn.setText("Отменить обработку" if self.task else "Закрыть")
    def export(self):
        if self.task or not self.ranges:return
        # Honour keyboard volume adjustments as well as dragging.
        if self.vol.value()!=round(self.volume*100):self.set_volume(self.vol.value()/100)
        ranges,vol,mask=self.snapshot();self.hint.setText("Создаём отдельную копию MP4…");self.work("export",lambda:edit_export(self.path,ranges,vol,mask,self.ffmpeg,self.cancel));self.refresh()
    def upload(self):
        if self.output and self.output.is_file() and self.owner.drive.connected():self.owner.queue_upload(self.output,today().isoformat(),False);self.hint.setText("Копия поставлена в очередь загрузки.")
    def reject(self):
        if self.task:self.cancel.set();self.hint.setText("Отмена… дождитесь завершения.");return
        self.closing=True;self.timer.stop();super().reject()
