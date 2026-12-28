"""Actual layout rebuild, notebook and mini-panel controls, isolated TEST only."""
from pathlib import Path
HERE=Path(__file__).parent
def once(s,a,b):
    if s.count(a)!=1:raise RuntimeError(f"anchor {a[:110]!r}: {s.count(a)}")
    return s.replace(a,b,1)
def section(s,start,end,body):
    a=s.index(start);b=s.index(end,a+len(start));return s[:a]+body.rstrip()+"\n"+s[b:]
def inc(n):return (HERE/n).read_text(encoding="utf-8")
def patch_app(s):
    s=section(s,"    def compact_ui(self):","    def make_drive_card(self,cloud_page=False):",inc("studio.inc"))
    s=once(s,"class Main(old.MainWindow):",inc("journal.inc")+"\nclass Main(old.MainWindow):")
    s=once(s,"    def toggle_recording_hotkey(self):",inc("methods.inc")+"\n    def toggle_recording_hotkey(self):")
    s=once(s,'panel_vertical=False,hotkey_reserve=False','panel_vertical=False,panel_capture_mode=1,hotkey_reserve=False')
    s=once(s,'("drive_auto_upload","drive_auto_share","drive_auto_clean","theme","update_skip","update_snooze","profile","overlay_opacity","tour_version","heart_style","animations","low_mode","hotkey_reserve","panel_vertical")','("drive_auto_upload","drive_auto_share","drive_auto_clean","theme","update_skip","update_snooze","profile","overlay_opacity","tour_version","heart_style","animations","low_mode","hotkey_reserve","panel_vertical","panel_capture_mode")')
    s=once(s,'opacity.setRange(50,100)','opacity.setRange(20,100)')
    s=once(s,'    elif name=="notes":','    elif name=="flag":\n        line(6,3,6,22);poly([(6,4),(20,4),(16,9),(20,14),(6,14)])\n    elif name=="notes":')
    s=once(s,'("notes","Блокнот",owner.open_notes),("show_window"','("notes","Блокнот",owner.open_notes),("mark","Отметить важный момент",lambda:owner.add_marker()),("show_window"')
    s=once(s,'self.update_state();self.clamp_position();self.show();self.raise_()',
        '''self.update_state();self.clamp_position()
        mode=int(self.owner.config.get("panel_capture_mode",1))
        self.setWindowOpacity(self.owner.config.get("overlay_opacity",95)/100)
        if mode==2 and self.owner.has_stop_hotkey():
            self.hide();self.owner.panel_capture_hint.setText("Мини-панель выключена. Остановите запись горячей клавишей.");return
        if mode==1:
            enabled=panel_exclusion(self.winId(),True)
            if enabled:self.owner.panel_capture_hint.setText("Windows принял исключение мини-панели. Проверьте короткую запись: возможность зависит от метода захвата.")
            else:
                panel_exclusion(self.winId(),False);self.setWindowOpacity(min(.45,self.windowOpacity()));self.owner.panel_capture_hint.setText("Исключение Windows недоступно: панель остаётся видимой, прозрачность снижена.")
        else:
            panel_exclusion(self.winId(),False)
            if mode==2:self.owner.panel_capture_hint.setText("Нет зарегистрированной клавиши «Стоп»: мини-панель оставлена видимой.")
        self.show();self.raise_()''')
    s=once(s,'        self.timer_label.setStyleSheet("font-size:34px;font-weight:700;color:"+t["accent"]+";")',
        '''        self.setWindowTitle("ЕЦТ Переводы [ТЕСТ] | "+updater.VERSION+" TEST · "+name)
        self.timer_label.setStyleSheet("font-size:46px;font-weight:700;color:"+t["accent"]+";")''')
    s=once(s,'        self.pages.setCurrentIndex(index)\n        for i,b in enumerate(self.tabs):b.setChecked(i==index)',
        '''        self.pages.setCurrentIndex(index)
        for i,b in enumerate(self.tabs):b.setChecked(i==index)
        if hasattr(self,"window_heading"):self.window_heading.setText(("Студия записи","Google Drive","Настройки")[index]);self.ready_btn.setVisible(index==0)''')
    s=once(s,'        for btn,ico in getattr(self,"workspace_actions",[]):\n            btn.setProperty("low_render",not hd_enabled(self));set_icon(btn,ico,name);btn.setIconSize(QSize(26,26))',
        '''        for btn,ico in getattr(self,"workspace_actions",[]):
            btn.setProperty("low_render",not hd_enabled(self));set_icon(btn,ico,name);btn.setIconSize(QSize(24,24))
            if btn is self.start_btn:
                btn.setText("Начать");btn.setIcon(QIcon(glyph("record","#FFFFFF")))
            elif btn is self.copy_btn:btn.setText("Копировать ссылку")
        self.studio_state()''')
    s=once(s,'(self.panel.notes,"notes"),(self.panel.show_window','(self.panel.notes,"notes"),(self.panel.mark,"flag"),(self.panel.show_window')
    s=once(s,'            for b in (self.audio_buttons[kind],self.panel.buttons[kind]):','''            if hasattr(self,"audio_state_labels"):
                self.audio_state_labels[kind].setText(base+(" · ошибка" if error else " · вкл." if enabled else " · выкл."))
            for b in (self.audio_buttons[kind],self.panel.buttons[kind]):''')
    s=s.replace('font-size:32px;font-weight:600;color:', 'font-size:46px;font-weight:700;color:')
    s=once(s,'self.pause_btn.setEnabled(False);self.stop_btn.setEnabled(False)\n        rec=self.recorder','self.pause_btn.setEnabled(False);self.stop_btn.setEnabled(False);self.studio_state()\n        rec=self.recorder')
    # Preserve the library workflow and add notes for selected local files.
    s=once(s,'copy=QPushButton("Копировать ссылку");copy.setObjectName("unifiedCopy")\n        for b in (play,trim,upload,copy):row.addWidget(b)',
        'copy=QPushButton("Копировать ссылку");copy.setObjectName("unifiedCopy")\n        notes=QPushButton("Заметки");notes.setObjectName("unifiedNotes")\n        for b in (play,trim,notes,upload,copy):row.addWidget(b)')
    s=once(s,'play.setEnabled(local or cloud);trim.setEnabled(local);upload.setEnabled','play.setEnabled(local or cloud);trim.setEnabled(local);notes.setEnabled(local);upload.setEnabled')
    s=once(s,'trim.clicked.connect(lambda:choose("trim"));upload.clicked.connect','trim.clicked.connect(lambda:choose("trim"));notes.clicked.connect(lambda:choose("notes"));upload.clicked.connect')
    s=once(s,'elif mode=="trim":self.trim_video_dialog(p)\n            elif mode=="upload":','elif mode=="trim":self.trim_video_dialog(p)\n            elif mode=="notes":self.open_notes(p)\n            elif mode=="upload":')
    # Don't lose a draft during cooperative shutdown.
    s=once(s,'        w.unregister_hotkeys();w.panel.hide();w.tray.hide();self.timer.stop();QApplication.instance().quit()',
        '        if not all(d.flush() for d in list(getattr(w,"note_windows",{}).values())):return\n        w.unregister_hotkeys();w.panel.hide();w.tray.hide();self.timer.stop();QApplication.instance().quit()')
    s=once(s,'        self.unregister_hotkeys();self.panel.hide();super().quit_app()\n\ndef footer_check(path):',
        '        if not all(d.flush() for d in list(getattr(self,"note_windows",{}).values())):return\n        self.unregister_hotkeys();self.panel.hide();super().quit_app()\n\ndef footer_check(path):')
    s=once(s,'or getattr(self,"library_open",False) or QApplication.activeModalWidget() or not self.isVisible()', 'or getattr(self,"library_open",False) or bool(getattr(self,"note_windows",{})) or QApplication.activeModalWidget() or not self.isVisible()')
    # Existing regression now checks the new, explicit copy CTA.
    s=once(s,'window.copy_btn.isVisible() and window.copy_btn.text()=="" and window.copy_btn.toolTip()', 'window.copy_btn.isVisible() and window.copy_btn.text()=="Копировать ссылку" and window.copy_btn.toolTip()')
    # Test the new structure, not merely presence of the old buttons.
    s=once(s,'    if len(sys.argv)>2 and sys.argv[1]=="--phase2-check"','    if len(sys.argv)>2 and sys.argv[1]=="--studio-layout-check":return studio_layout_check(sys.argv[2])\n    if len(sys.argv)>2 and sys.argv[1]=="--phase2-check"')
    s=once(s,"\ndef run():\n","\n"+inc("runtime.inc")+"\ndef run():\n")
    compile(s,"aurora.py","exec");return s
def patch_theme(s):
    anchor="QFrame#topStrip {{"
    css="""QFrame#studioRail {{background:{t['field']};border-right:1px solid {t['border']};}}
QWidget#studioBody,QWidget#studioPage {{background:transparent;}}
QLabel#studioBrand {{font-size:29px;font-weight:800;color:{t['accent']};padding:0 6px;}}
QLabel#studioBrandSub {{font-size:13px;font-weight:600;color:{t['label']};padding:0 7px;}}
QLabel#studioHeading {{font-size:24px;font-weight:700;color:{t['heading']};}}
QPushButton#studioNav {{background:transparent;border:1px solid transparent;border-radius:10px;text-align:left;padding:5px 6px;color:{t['text']};font-size:12px;font-weight:600;}}
QPushButton#studioNav:checked {{background:{t['selection']};border:1px solid {t['primaryborder']};color:{t['text']};font-weight:700;}}
QPushButton#studioNav:hover {{background:{t['hover']};border-color:{t['border']};}}
QFrame#recordStudio {{background:qlineargradient(x1:0,y1:0,x2:0.9,y2:1,stop:0 {t['field']},stop:0.64 {t['panel']},stop:1 {t['gradient']});border:1px solid {t['border']};border-radius:20px;}}
QFrame#cloudStudio {{background:{t['field']};border:1px solid {t['border']};border-radius:16px;}}
QLabel#recordCaption {{font-size:12px;font-weight:600;color:{t['label']};}}
QLabel#studioAudioLabel {{font-size:11px;color:{t['label']};}}
QLabel#studioSection {{font-size:12px;font-weight:700;color:{t['heading']};}}
QPushButton#studioStart {{background:qlineargradient(x1:0,y1:0,x2:1,y2:0.7,stop:0 #C82C56,stop:1 #E33C64);color:white;border:1px solid #F16084;border-radius:13px;font-size:15px;font-weight:700;padding:5px 8px;}}
QPushButton#studioStart:hover {{background:#B9254E;border-color:#FF8DA8;}}
QPushButton#studioStart:pressed {{background:#A72349;}}
QPushButton#studioStart:disabled {{background:{t['disabled']};color:{t['muted']};border-color:{t['track']};}}
QPushButton#studioSource {{background:{t['field']};color:{t['text']};border:1px solid {t['border']};border-radius:10px;font-weight:600;padding:3px 4px;}}
QPushButton#studioSource:hover {{background:{t['selection']};border-color:{t['primaryborder']};}}
QPushButton#studioCopy {{background:{t['selection']};color:{t['text']};border:1px solid {t['primaryborder']};border-radius:11px;font-weight:700;padding:6px;}}
QPushButton#studioCopy:hover {{background:{t['pressed']};border-color:{t['hoverborder']};}}
QPushButton#studioCopy:disabled,QPushButton#studioSource:disabled {{background:{t['disabled']};color:{t['muted']};border-color:{t['track']};}}
QFrame#topStrip {{"""
    s=once(s,anchor,css);compile(s,"themes.py","exec");return s
