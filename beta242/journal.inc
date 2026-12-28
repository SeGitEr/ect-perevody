# Local recording journal. It is never attached to the Google Drive upload.
def journal_path(video=None):
    return Path(video).with_suffix(".notes.json") if video else old.CONFIG.parent/"smart-notebook.json"

def read_journal(path):
    path=Path(path)
    if not path.exists():return {"version":1,"text":"","markers":[]}
    if path.stat().st_size>2_000_000:raise ValueError("Файл заметок слишком большой.")
    data=json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data,dict) or data.get("version")!=1 or not isinstance(data.get("text"),str) or not isinstance(data.get("markers"),list):raise ValueError("Некорректный файл заметок.")
    for m in data["markers"]:
        if not isinstance(m,dict) or type(m.get("sec"))!=int or m["sec"]<0 or not isinstance(m.get("label"),str):raise ValueError("Некорректная метка.")
    return data

def write_journal(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    raw=json.dumps(data,ensure_ascii=False,indent=2).encode("utf-8")
    if len(raw)>2_000_000:raise ValueError("Слишком много заметок.")
    temp=path.with_name("."+path.name+"."+os.urandom(4).hex()+".part")
    try:
        with temp.open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
        os.replace(temp,path)
    finally:
        try:temp.unlink(missing_ok=True)
        except OSError:pass

def marker_time(sec):
    return f"{sec//3600:02}:{sec//60%60:02}:{sec%60:02}"

def append_marker(path,sec,label=""):
    data=read_journal(path)
    data["markers"].append({"sec":max(0,int(sec)),"label":str(label).strip()[:500] or "Важный момент"})
    write_journal(path,data);return data

def panel_exclusion(hwnd,enable):
    # WDA_EXCLUDEFROMCAPTURE is supported from Windows 10 version 2004.
    # Older builds may turn the window black instead, so never request it there.
    if sys.platform!="win32":return False
    try:
        if enable and sys.getwindowsversion().build<19041:return False
        user=ctypes.WinDLL("user32",use_last_error=True)
        setter=user.SetWindowDisplayAffinity;setter.argtypes=[wintypes.HWND,wintypes.DWORD];setter.restype=wintypes.BOOL
        getter=user.GetWindowDisplayAffinity;getter.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.DWORD)];getter.restype=wintypes.BOOL
        requested=0x11 if enable else 0
        if not setter(int(hwnd),requested):return False
        value=wintypes.DWORD()
        return bool(getter(int(hwnd),ctypes.byref(value)) and value.value==requested)
    except (AttributeError,OSError,ValueError):return False

class SmartNotebook(QDialog):
    def __init__(self,owner,path,title):
        super().__init__(None,Qt.WindowType.Tool);self.owner=owner;self.setWindowIcon(owner.windowIcon());self.path=Path(path);self.setWindowTitle("Умный блокнот");self.resize(570,475)
        data=read_journal(path);self.last_text=data["text"];self.failed=False
        layout=QVBoxLayout(self);title_label=QLabel(title);title_label.setTextFormat(Qt.TextFormat.PlainText);title_label.setWordWrap(True);title_label.setObjectName("studioHeading");layout.addWidget(title_label)
        self.editor=QTextEdit();self.editor.setObjectName("smartNoteText");self.editor.setPlaceholderText("Заметки, комментарии, что важно проверить…");self.editor.setPlainText(self.last_text);layout.addWidget(self.editor,2)
        row=QHBoxLayout();self.marker_label=QLineEdit();self.marker_label.setPlaceholderText("Название метки (необязательно)");row.addWidget(self.marker_label,1);self.mark=QPushButton("Отметить момент");self.mark.setObjectName("smartAddMarker");row.addWidget(self.mark);layout.addLayout(row)
        self.marker_list=QListWidget();self.marker_list.setObjectName("smartMarkerList");layout.addWidget(self.marker_list,1)
        self.status=QLabel("Сохраняется на компьютере");self.status.setWordWrap(True);layout.addWidget(self.status)
        row=QHBoxLayout();copy=QPushButton("Копировать заметки");row.addWidget(copy);legacy=QPushButton("Старый блокнот");row.addWidget(legacy);row.addStretch(1);close=QPushButton("Закрыть");row.addWidget(close);layout.addLayout(row)
        self.autosave=QTimer(self);self.autosave.setSingleShot(True);self.autosave.setInterval(450);self.autosave.timeout.connect(self.flush);self.editor.textChanged.connect(lambda:self.autosave.start())
        self.refresh_timer=QTimer(self);self.refresh_timer.timeout.connect(self.update_markers);self.refresh_timer.start(1000)
        self.mark.clicked.connect(lambda:self.owner.add_marker(self.marker_label.text()));close.clicked.connect(self.close);copy.clicked.connect(self.copy_notes);legacy.clicked.connect(self.owner.open_legacy_notes)
        self.last_markers=None;self.update_markers()
    def flush(self):
        value=self.editor.toPlainText()
        if value==self.last_text and not self.failed:return True
        try:
            data=read_journal(self.path);data["text"]=value;write_journal(self.path,data);self.last_text=value;self.failed=False;self.status.setText("Сохранено локально");return True
        except (OSError,ValueError) as e:
            self.failed=True;self.status.setText("Не удалось сохранить. Не закрывайте окно: "+str(e));return False
    def update_markers(self):
        self.mark.setEnabled(bool(self.owner.recorder is not None and not self.owner.saving and getattr(self.owner.recorder,"final_path",None) and self.path==journal_path(self.owner.recorder.final_path)))
        try:markers=read_journal(self.path)["markers"]
        except (OSError,ValueError):return
        if markers!=self.last_markers:
            self.marker_list.clear()
            for item in markers:self.marker_list.addItem(marker_time(item["sec"])+"  ·  "+item["label"])
            self.last_markers=markers
    def copy_notes(self):
        if not self.flush():return
        try:
            data=read_journal(self.path);text=data["text"]+"\n\n"+ "\n".join(marker_time(m["sec"])+"  "+m["label"] for m in data["markers"]);QApplication.clipboard().setText(text)
        except (OSError,ValueError):self.status.setText("Не удалось скопировать заметки.")
    def done(self,result):
        if self.flush():self.autosave.stop();self.refresh_timer.stop();super().done(result)
    def closeEvent(self,event):
        if not self.flush():event.ignore();return
        self.autosave.stop();self.refresh_timer.stop();super().closeEvent(event)
