"""Visible workspace update; only applied to the hash-pinned 2.4.0 TEST."""
from pathlib import Path
HERE=Path(__file__).parent
def once(s,a,b):
    if s.count(a)!=1:raise RuntimeError(f"anchor {a[:90]!r}: {s.count(a)}")
    return s.replace(a,b,1)
def section(s,start,end,body):
    a=s.index(start);b=s.index(end,a+len(start));return s[:a]+body.rstrip()+"\n"+s[b:]
def inc(n):return (HERE/n).read_text(encoding="utf-8")
def patch_app(s):
    s=once(s,"class Main(old.MainWindow):",inc("editors.inc")+"\nclass Main(old.MainWindow):")
    s=section(s,"    def show_history(self):","    def show_uploads(self):",inc("workspace.inc"))
    s=once(s,'home=page();strip=RibbonFrame(self);','''home=page()
        strip=RibbonFrame(self);''')
    s=once(s,'row.addWidget(self.audio_buttons["mic"]);row.addWidget(self.audio_buttons["system"]);row.addStretch(1)\n        self.timer_label.setMinimumWidth(132);self.timer_label.setAlignment(Qt.AlignCenter);row.addWidget(self.timer_label);row.addStretch(1)','''row.addWidget(self.audio_buttons["mic"]);row.addWidget(self.audio_buttons["system"]);row.addStretch(1)
        timebox=QVBoxLayout();timebox.setSpacing(0)
        self.record_caption=QLabel("Запись экрана");self.record_caption.setAlignment(Qt.AlignCenter);self.record_caption.setObjectName("recordCaption");timebox.addWidget(self.record_caption)
        self.timer_label.setMinimumWidth(132);self.timer_label.setAlignment(Qt.AlignCenter);timebox.addWidget(self.timer_label)
        row.addLayout(timebox);row.addStretch(1)''')
    s=once(s,'((self.select_btn,"region","Выбрать область"),(self.full_btn,"screen","Весь экран"),(self.notes_btn,"notes","Блокнот"),(self.files_btn,"files","Папка записей"),(self.history_btn,"history","История записей"),(self.queue_btn,"upload","Очередь загрузок"),(self.recovery_btn,"recovery","Восстановить запись"),(self.diag_btn,"diag","Диагностика"))','((self.select_btn,"region","Выбрать область"),(self.full_btn,"screen","Весь экран"),(self.notes_btn,"notes","Блокнот"),(self.files_btn,"files","Папка записей"),(self.recovery_btn,"recovery","Восстановить запись"))')
    s=once(s,'row.addStretch(1);home.addLayout(row)\n        self.status.setWordWrap(True);self.status.setMaximumHeight(40);self.status.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred);home.addWidget(self.status)',
      '''row.addStretch(1)
        self.ready_btn=QPushButton("Проверить");self.ready_btn.setToolTip("Проверить готовность к записи");self.ready_btn.setObjectName("readyAction");self.ready_btn.clicked.connect(self.check_readiness);row.addWidget(self.ready_btn)
        home.addLayout(row)
        self.status.setWordWrap(True);self.status.setMaximumHeight(40);self.status.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred);home.addWidget(self.status)
        actions=QHBoxLayout();actions.setSpacing(7)
        self.workspace_actions=[]
        for btn,ico,label,tip in ((self.history_btn,"files","Библиотека","Локальные и облачные видео"),(self.queue_btn,"upload","Загрузки","Очередь и состояние Google Drive"),(self.diag_btn,"diag","Диагностика","Проверка системы и отчёт")):
            btn.setObjectName("workspaceAction");btn.setText(label);btn.setToolTip(tip);btn.setAccessibleName(label);btn.setMinimumHeight(44);btn.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed);actions.addWidget(btn,1);self.workspace_actions.append((btn,ico))
        home.addLayout(actions)''')
    s=once(s,'        for btn,ico in ((self.panel.pause,','        for btn,ico in getattr(self,"workspace_actions",[]):\n            btn.setProperty("low_render",not hd_enabled(self));set_icon(btn,ico,name);btn.setIconSize(QSize(26,26))\n        for btn,ico in ((self.panel.pause,')
    s=once(s,'        self.timer_label.setStyleSheet("font-size:32px;font-weight:600;color:"+t["accent"]+";")',
        '''        self.timer_label.setStyleSheet("font-size:34px;font-weight:700;color:"+t["accent"]+";")
        if hasattr(self,"record_caption"):self.record_caption.setStyleSheet("font-size:12px;font-weight:600;color:"+t["label"]+";")''')
    s=once(s,'hint=QLabel("PNG · сохраняется локально в папку «Скриншоты»");hint.setWordWrap(True);lay.addWidget(hint)',
        '''edit=QPushButton("Редактор скриншотов");edit.setObjectName("openScreenshotEditor")
        def edit_saved():
            dlg.reject();QTimer.singleShot(0,self.open_screenshot_editor)
        edit.clicked.connect(edit_saved);lay.addWidget(edit)
        hint=QLabel("PNG · сохраняется локально в папку «Скриншоты»");hint.setWordWrap(True);lay.addWidget(hint)''')
    s=once(s,'    def refresh_disk(self):','''    def check_readiness(self):
        if self.recorder or self.saving:return
        issue=preflight(self.config,old.ROOT,Path(sys._MEIPASS)/"ffmpeg.exe")
        lines=["Сохранение: "+(issue or "папка доступна, FFmpeg найден, место есть.")]
        try:lines.append("Мониторы: "+str(len(recording_displays())))
        except Exception:lines.append("Мониторы: не удалось проверить.")
        lines.append("Микрофон: "+("включён" if self.config.get("mic_enabled") else "выключен"))
        lines.append("Звук ПК: "+("включён" if self.config.get("system_enabled") else "выключен"))
        lines.append("Google Drive: "+("подключён" if self.drive.connected() else "не подключён (локальная запись доступна)"))
        lines.append("Фактический захват и уровни звука проверяются при записи.")
        if issue:QMessageBox.warning(self,"Готовность записи","\\n".join(lines))
        else:QMessageBox.information(self,"Готовность записи","\\n".join(lines))
    def refresh_disk(self):''')
    s=once(s,'f"Облачных записей: {len(records)}. Выберите видео и скопируйте ссылку."','f"Загружено: {len(records)}. Выберите видео для ссылки."')
    s=once(s,'    if len(sys.argv)>2 and sys.argv[1]=="--phase1-check"','    if len(sys.argv)>2 and sys.argv[1]=="--phase2-check":return phase2_check(sys.argv[2])\n    if len(sys.argv)>2 and sys.argv[1]=="--phase1-check"')
    s=once(s,"\ndef run():\n","\n"+inc("runtime.inc")+"\ndef run():\n")
    compile(s,"aurora.py","exec");return s
def patch_theme(s):
    # The existing palettes and theme names stay compatible with user config.
    a="QFrame#topStrip {{"
    b="""QPushButton#workspaceAction {{background:{t['panel']};border:1px solid {t['border']};border-radius:13px;font-size:13px;font-weight:700;padding:5px 8px;color:{t['text']};}}
QPushButton#workspaceAction:hover {{background:{t['selection']};border:1px solid {t['primaryborder']};}}
QPushButton#workspaceAction:pressed {{background:{t['pressed']};}}
QPushButton#readyAction {{background:{t['field']};color:{t['accent']};border:1px solid {t['border']};border-radius:9px;font-weight:700;padding:7px;}}
QPushButton#readyAction:hover {{border-color:{t['primaryborder']};}}
QFrame#topStrip {{"""
    s=once(s,a,b);compile(s,"themes.py","exec");return s
