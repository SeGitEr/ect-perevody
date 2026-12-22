def physical_selection(bounds,canvas_width,canvas_height,left,top,right,bottom):
    """Convert monitor-local Qt coordinates to signed physical MSS coordinates."""
    x,y,w,h=bounds
    box=screenshot_box(w,h,canvas_width,canvas_height,left,top,right,bottom)
    if box is None:return None
    a,b,c,d=box
    return x+a,y+b,c,d

def native_display_bounds():
    """Use the exact same physical desktop coordinate system as MSS/BitBlt."""
    class MonitorInfo(ctypes.Structure):
        _fields_=[("cbSize",wintypes.DWORD),("rcMonitor",wintypes.RECT),("rcWork",wintypes.RECT),("dwFlags",wintypes.DWORD),("szDevice",wintypes.WCHAR*32)]
    user=ctypes.windll.user32
    callback=ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HANDLE,wintypes.HDC,ctypes.POINTER(wintypes.RECT),wintypes.LPARAM)
    user.GetMonitorInfoW.argtypes=[wintypes.HANDLE,ctypes.POINTER(MonitorInfo)]
    user.GetMonitorInfoW.restype=wintypes.BOOL
    user.EnumDisplayMonitors.argtypes=[wintypes.HDC,ctypes.POINTER(wintypes.RECT),callback,wintypes.LPARAM]
    user.EnumDisplayMonitors.restype=wintypes.BOOL
    result={}
    @callback
    def collect(handle,dc,rect,data):
        info=MonitorInfo();info.cbSize=ctypes.sizeof(info)
        if user.GetMonitorInfoW(handle,ctypes.byref(info)):
            r=info.rcMonitor
            result[info.szDevice.casefold()]=(r.left,r.top,r.right-r.left,r.bottom-r.top)
        return True
    if not user.EnumDisplayMonitors(None,None,collect,0):raise OSError("Не удалось определить мониторы Windows.")
    return result

def display_id(name):
    return name.casefold().removeprefix("\\\\.\\")
    
def recording_displays():
    screens=QApplication.screens();primary=QApplication.primaryScreen()
    with old.mss.MSS() as sct:
        mss_bounds={tuple(m[k] for k in ("left","top","width","height")) for m in sct.monitors[1:]}
        native={display_id(k):v for k,v in native_display_bounds().items()}
    out=[]
    for i,screen in enumerate(screens,1):
        bounds=native.get(display_id(screen.name()))
        # Never guess by list order. Only a single physical display is unambiguous.
        if bounds is None and len(screens)==len(mss_bounds)==1:bounds=next(iter(mss_bounds))
        if bounds not in mss_bounds:continue
        m=re.search(r"display(\d+)$",display_id(screen.name()),re.I)
        out.append((screen,bounds,int(m.group(1)) if m else i,screen==primary))
    if len(out)!=len(screens) or not out:raise RuntimeError("Не удалось сопоставить экраны Windows с устройствами захвата. Проверьте подключение мониторов.")
    return out

def display_pixmap(bounds):
    x,y,w,h=bounds
    with old.mss.MSS() as sct:
        shot=sct.grab(dict(left=x,top=y,width=w,height=h))
        rgb=shot.rgb
        image=QImage(rgb,shot.width,shot.height,shot.width*3,QImage.Format.Format_RGB888).copy()
    pix=QPixmap.fromImage(image);pix.setDevicePixelRatio(1)
    return pix

class RecordMonitorDialog(QDialog):
    def __init__(self,parent,displays,mode,preview=display_pixmap):
        super().__init__(parent);self.setWindowTitle("Монитор для записи");self.resize(390,390)
        self.displays=displays;self.chosen=None
        lay=QVBoxLayout(self);title=QLabel("Выберите монитор");title.setStyleSheet("font-size:19px;font-weight:700;");lay.addWidget(title)
        hint=QLabel("Предпросмотр экранов · "+("запись всего экрана" if mode=="full" else "выделение области"));hint.setWordWrap(True);lay.addWidget(hint)
        self.list=QListWidget();self.list.setIconSize(QSize(160,90));lay.addWidget(self.list,1)
        for screen,bounds,number,primary in displays:
            item=QListWidgetItem(f"Монитор {number}"+(" · основной" if primary else "")+f"\n{bounds[2]} × {bounds[3]}")
            try:
                pix=preview(bounds)
                if not pix.isNull():item.setIcon(QIcon(pix.scaled(160,90,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)))
            except Exception:item.setText(item.text()+"\nПредпросмотр недоступен")
            item.setSizeHint(QSize(300,104));self.list.addItem(item)
        self.list.setCurrentRow(next((i for i,d in enumerate(displays) if d[3]),0))
        row=QHBoxLayout();choose=QPushButton("Выбрать монитор");cancel=QPushButton("Отмена");row.addWidget(choose,1);row.addWidget(cancel);lay.addLayout(row)
        choose.clicked.connect(self.choose);cancel.clicked.connect(self.reject);self.list.itemDoubleClicked.connect(lambda _:self.choose())
    def choose(self):
        i=self.list.currentRow()
        if 0<=i<len(self.displays):self.chosen=self.displays[i];self.accept()

class RecordingAreaOverlay(SnapshotOverlay):
    def __init__(self,screen,bounds,pix):
        super().__init__(screen,pix,"area");self.bounds=bounds
        self.setWindowTitle("Запись — выделите область");self.actions.hide()
        self.winId();self.windowHandle().setScreen(screen);self.setGeometry(screen.geometry())
    def mouseReleaseEvent(self,event):
        if event.button()!=Qt.MouseButton.LeftButton or self.origin is None:return
        self.mouseMoveEvent(event);self.origin=None;self.drag=None
        if self.selection.width()<4 or self.selection.height()<4:self.reset();return
        self.save_selection()
    def save_selection(self):
        r=self.selection
        box=physical_selection(self.bounds,self.width(),self.height(),r.x(),r.y(),r.x()+r.width(),r.y()+r.height())
        if box is not None and box[2]>=4 and box[3]>=4:self.finish(box)
