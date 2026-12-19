from pathlib import Path
from capture_patch import patch_aurora, patch_theme, once
HERE=Path(__file__).resolve().parent
def source(s):
    s=patch_aurora(s)
    s=once(s,'QPainterPath,QImage,QTransform','QPainterPath,QImage,QTransform,QLinearGradient')
    s=once(s,'update_snooze=0)','update_snooze=0,mic_device="",snapshot_hotkey="",tour_version="",heart_style="Импульс Авроры")')
    s=once(s,'self.zero=old.np.zeros','self.device_id="";self.zero=old.np.zeros')
    s=once(s,'old.sc.default_microphone() if self.kind=="mic"','(old.sc.get_microphone(id=self.device_id) if self.device_id else old.sc.default_microphone()) if self.kind=="mic"')
    s=once(s,'worker=Audio(kind,path,self.stop_event,self.pause_event)','worker=Audio(kind,path,self.stop_event,self.pause_event)\n            if kind=="mic":worker.device_id=self.config.get("mic_device","")')
    s=once(s,'class SafeSettings(old.SettingsDialog):','''class SafeSettings(old.SettingsDialog):
    def __init__(self,config,parent):
        super().__init__(config,parent)
        self.mic_selector=QComboBox();self.mic_selector.addItem("Системный микрофон (по умолчанию)","")
        self.mic_selector.setEnabled(False);self.device_note=QLabel("Ищем микрофоны…");self.device_note.setWordWrap(True)
        self.snapshot_key=QLineEdit(str(config.get("snapshot_hotkey","")));self.snapshot_key.setPlaceholderText("например, ctrl+alt+s")
        self.layout().insertRow(0,"Микрофон",self.mic_selector);self.layout().insertRow(1,self.device_note)
        self.layout().insertRow(2,"Горячая клавиша скриншота",self.snapshot_key)
        self._mic_results=[];self._mic_done=threading.Event()
        results=self._mic_results;done=self._mic_done
        def enumerate_mics():
            try:results.extend((str(d.name),str(d.id)) for d in old.sc.all_microphones(include_loopback=False))
            except Exception:pass
            finally:done.set()
        threading.Thread(target=enumerate_mics,daemon=True).start()
        selected=str(config.get("mic_device",""))
        timer=QTimer(self);timer.setInterval(100)
        def populate():
            if not done.is_set():return
            timer.stop()
            self.mic_selector.clear();self.mic_selector.addItem("Системный микрофон (по умолчанию)","")
            for name,ident in results:self.mic_selector.addItem(name,ident)
            index=self.mic_selector.findData(selected)
            if index<0 and selected:self.mic_selector.addItem("Выбранный микрофон недоступен",selected);index=self.mic_selector.count()-1
            self.mic_selector.setCurrentIndex(max(0,index));self.mic_selector.setEnabled(True);self.device_note.setText("Выбор применяется при следующей записи." if results else "Устройства не найдены. Проверьте подключения.")
        if selected:self.mic_selector.addItem("Текущий микрофон",selected);self.mic_selector.setCurrentIndex(1)
        timer.timeout.connect(populate);timer.start()
    def values(self):
        result=super().values();result["mic_device"]=self.mic_selector.currentData() or "";result["snapshot_hotkey"]=self.snapshot_key.text().strip();return result''')
    # Preserve new preferences when the legacy settings dialog saves.
    s=once(s,'"profile","overlay_opacity"):', '"profile","overlay_opacity","tour_version","heart_style","animations","low_mode","hotkey_reserve","panel_vertical"):')
    s=once(s,'("show_hotkey","Окно",self.toggle_window)]','("show_hotkey","Окно",self.toggle_window),("snapshot_hotkey","Скриншот",self.show_snapshot_menu)]')
    s=once(s,'if self.settings_open or ident not in self.hotkey_actions:return','if self.settings_open or getattr(self,"tour_open",False) or getattr(self,"shot_busy",False) or getattr(self,"shot_menu_open",False) or getattr(self,"library_open",False) or ident not in self.hotkey_actions:return')
    s=once(s,'    def switch_page(self,index):',(HERE/'extras.inc').read_text()+'\n    def switch_page(self,index):')
    s=once(s,'row.addWidget(self.cloud_records,1)\n        for b,ico,title','row.addWidget(self.cloud_records,1)\n        self.library_btn=QPushButton();self.library_btn.clicked.connect(self.open_library);row.addWidget(self.icon_control(self.library_btn,"files","Мои облачные записи",40))\n        for b,ico,title')
    s=once(s,'        self.refresh_drive_cards()\n    def work','        self.refresh_drive_cards()\n        if hasattr(self,"library_btn"):self.library_btn.setEnabled(ok and not self.busy)\n    def work')
    s=once(s,'        prefs.addStretch(1)' if '        prefs.addStretch(1)' in s else 'prefs.addLayout(row);prefs.addStretch(1)','''prefs.addLayout(row)
        row=QHBoxLayout();row.addWidget(QLabel("Анимация сердца"));heart=QComboBox();heart.addItems(["Импульс Авроры","Electra","Тёплый импульс"]);heart.setCurrentText(self.config.get("heart_style","Импульс Авроры"));heart.currentTextChanged.connect(lambda t:self.setting("heart_style",t));row.addWidget(heart,1);prefs.addLayout(row)
        guide=QPushButton("Обучение работе с программой");guide.clicked.connect(self.start_tour);prefs.addWidget(guide);prefs.addStretch(1)''')
    s=once(s,'# The support link is intentionally blank until a verified payment page is chosen.\nSUPPORT_URL = ""',(HERE/'support.inc').read_text()+'\n'+(HERE/'heart.inc').read_text())
    i=s.index('    window.support_btn=QPushButton("Поддержи разработчика")');j=s.index('    window.privacy_btn=',i)
    s=s[:i]+'''    window.support_btn=SupportHeart(window)
    window.support_btn.clicked.connect(lambda:show_support(window));row.addWidget(window.support_btn)
'''+s[j:]
    s=s.replace('assert window.support_btn.isHidden() and not window.support_btn.isVisible()','assert window.support_btn.isVisible() and not window.support_btn.isHidden()').replace('assert window.footer.isVisible() and window.support_btn.isHidden()','assert window.footer.isVisible() and window.support_btn.isVisible()').replace('"support_hidden":True','"support_visible":True')
    s=once(s,'window=Main();window.show();return app.exec()','window=Main();window.show();QTimer.singleShot(900,window.maybe_tour);return app.exec()')
    s=once(s,'        old_value=window.config["mic_enabled"]','''        assert window.library_btn.isVisible()
        window._start_snapshot("ellipse",screen);overlay=SnapshotOverlay(screen,pix,"ellipse");window.snapshot_overlay=overlay;overlay.finished.connect(window._finish_snapshot);overlay.open_selection();overlay.select_rect(QRect(10,10,100,100));overlay.save_selection()
        image=QImage(str(window.last_screenshot_path));assert not image.isNull() and image.hasAlphaChannel() and image.pixelColor(0,0).alpha()==0
        dlg=make_support_dialog(window);assert dlg.findChild(QLineEdit,"supportAccount").text()==SUPPORT_ACCOUNT;dlg.deleteLater()
        old_value=window.config["mic_enabled"]''')
    compile(s,'aurora.py','exec');return s
