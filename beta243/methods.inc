    def init_speech(self):
        from PySide6.QtGui import QShortcut,QKeySequence
        self.speech_armed=False;self.speech_language="ru";self.speech_job=None;self.speech_cancel=None;self.speech_mail=[];self.speech_retry_at=0;self.speech_failures=0;self.speech_menu_open=False
        self.speech_shortcut=QShortcut(QKeySequence("Ctrl+Shift+F12"),self);self.speech_shortcut.setContext(Qt.ShortcutContext.WindowShortcut);self.speech_shortcut.activated.connect(self.open_speech)
        self.speech_state=QLabel("");self.speech_state.setWordWrap(True);self.speech_state.hide();self.record_studio.layout().addWidget(self.speech_state)
        self.speech_stop_btn=QPushButton("Отменить");self.speech_stop_btn.clicked.connect(self.cancel_speech);self.speech_stop_btn.hide();self.record_studio.layout().addWidget(self.speech_stop_btn)
        self.speech_timer=QTimer(self);self.speech_timer.timeout.connect(self.poll_speech);self.speech_timer.start(250)
    def cancel_speech(self):
        self.speech_armed=False
        if self.recorder and getattr(self.recorder,"transcribe_requested",False):self.recorder.transcribe_requested=False;self.panel.speech_badge.hide()
        if self.speech_cancel:self.speech_cancel.set();self.speech_state.setText("Отмена расшифровки…")
        else:self.speech_state.hide();self.speech_stop_btn.hide()
    def speech_notice(self,text):
        self.speech_state.setText(text);self.speech_state.show();self.speech_stop_btn.show()
    def start_speech_job(self,kind,fn):
        if self.speech_job or self.recorder or self.saving:return False
        self.speech_cancel=threading.Event()
        cancel=self.speech_cancel
        def progress(msg):self.speech_mail.append(("progress",msg))
        def run():
            try:self.speech_mail.append(("done",(kind,True,fn(cancel,progress))))
            except Exception as e:self.speech_mail.append(("done",(kind,False,str(e))))
        self.speech_job=threading.Thread(target=run,daemon=True);self.speech_notice("Подготовка локальной расшифровки…");self.speech_job.start();return True
    def poll_speech(self):
        while self.speech_mail:
            typ,value=self.speech_mail.pop(0)
            if typ=="progress":self.speech_notice(value);continue
            kind,ok,value=value;self.speech_job=None;self.speech_cancel=None;self.speech_state.hide();self.speech_stop_btn.hide()
            if ok:
                message="Компоненты готовы. Откройте защищённый раздел." if kind=="install" else "Текст, субтитры и DOCX сохранены: "+str(value)
                self.status.setText(message);self.status.setToolTip(message)
                self.tray.showMessage("ЕЦТ Переводы",message,QSystemTrayIcon.MessageIcon.Information,5000)
                if kind=="transcribe" and not getattr(self,"shutdown_requested",False) and not self.quitting and self.isVisible():
                    if QMessageBox.question(self,"Расшифровка готова","Текст сохранён локально. Открыть папку?",QMessageBox.Yes|QMessageBox.No)==QMessageBox.Yes:QDesktopServices.openUrl(QUrl.fromLocalFile(str(value)))
            else:
                message="Расшифровка: "+str(value);self.status.setText(message);self.status.setToolTip(message)
                if not getattr(self,"shutdown_requested",False) and not self.quitting:self.tray.showMessage("ЕЦТ Переводы",message[:240],QSystemTrayIcon.MessageIcon.Warning,6000)
    def transcribe_local(self,path,language):
        return self.start_speech_job("transcribe",lambda c,p:speech_transcribe(path,speech_root(),Path(sys._MEIPASS)/"ffmpeg.exe",c,language,p))
    def open_speech(self):
        if self.recorder or self.saving or self.recovering or self.speech_menu_open or self.speech_job or self.settings_open or getattr(self,"shutdown_requested",False) or QApplication.activeModalWidget():return
        if time.monotonic()<self.speech_retry_at:return
        root=speech_root();cred=root/"access.json";create=not cred.exists();self.speech_menu_open=True
        try:
            dialog=SpeechAccess(self,create)
            if not dialog.exec():dialog.deleteLater();return
            password=dialog.password.text();dialog.deleteLater()
            try:
                if create:
                    root.mkdir(parents=True,exist_ok=True)
                    # Exclusive create prevents overwriting an existing password.
                    with cred.open("x",encoding="utf-8") as f:json.dump(speech_password(password),f)
                elif not speech_password_ok(password,json.loads(cred.read_text(encoding="utf-8"))):
                    self.speech_failures+=1;self.speech_retry_at=time.monotonic()+min(30,2**min(5,self.speech_failures));QMessageBox.warning(self,"Защищённый раздел","Неверный пароль.");return
            except (OSError,ValueError,TypeError):
                QMessageBox.warning(self,"Защищённый раздел","Не удалось проверить или записать пароль. Проверьте права на папку данных.");return
            finally:password=None
            self.speech_failures=0;self.speech_retry_at=0;self.speech_options()
        finally:self.speech_menu_open=False
    def speech_options(self):
        dlg=QDialog(self);dlg.setWindowTitle("Локальная расшифровка");dlg.resize(500,350);lay=QVBoxLayout(dlg)
        title=QLabel("Речь → текст");title.setStyleSheet("font-weight:700;font-size:21px;");lay.addWidget(title)
        info=QLabel("Распознавание выполняется на этом ПК после сохранения MP4. Аудио не отправляется в интернет. TXT, SRT и DOCX сохраняются локально. Сообщите участникам о записи и расшифровке.");info.setWordWrap(True);lay.addWidget(info)
        ready=speech_ready(speech_root());state=QLabel("Движок и модель готовы" if ready else "Нужны дополнительные компоненты · ~150 МБ");lay.addWidget(state)
        consent=QCheckBox("Участники уведомлены; разрешение на обработку получено");lay.addWidget(consent)
        lang=QComboBox()
        for title,code in (("Русский","ru"),("Автоматически","auto"),("Английский","en")):lang.addItem(title,code)
        lang.setCurrentIndex(max(0,lang.findData(self.speech_language)));lay.addWidget(lang)
        install=QPushButton("Скачать движок и модель");install.setVisible(not ready);lay.addWidget(install)
        manual=QPushButton("Установить из скачанных файлов");manual.setVisible(not ready);lay.addWidget(manual)
        dl_links=QPushButton("Открыть страницы скачивания");dl_links.setVisible(not ready);lay.addWidget(dl_links)
        arm=QPushButton("Расшифровать следующую запись");file=QPushButton("Расшифровать существующее видео");lay.addWidget(arm);lay.addWidget(file);arm.setEnabled(False);file.setEnabled(False)
        consent.toggled.connect(lambda v:(arm.setEnabled(ready and v),file.setEnabled(ready and v)))
        cancel_arm=QPushButton("Отключить автозапуск");cancel_arm.setVisible(self.speech_armed);lay.addWidget(cancel_arm)
        close=QPushButton("Закрыть раздел");close.clicked.connect(dlg.reject);lay.addWidget(close)
        choice=[]
        def choose(x):choice.append(x);dlg.accept()
        install.clicked.connect(lambda:choose("install"));manual.clicked.connect(lambda:choose("manual"))
        dl_links.clicked.connect(lambda:(QDesktopServices.openUrl(QUrl(SPEECH_ENGINE_URL)),QDesktopServices.openUrl(QUrl(SPEECH_MODEL_URL))))
        arm.clicked.connect(lambda:choose("arm"));file.clicked.connect(lambda:choose("file"));cancel_arm.clicked.connect(lambda:choose("off"))
        dlg.exec();language=lang.currentData();dlg.deleteLater()
        if not choice:return
        if choice[0]=="install":self.start_speech_job("install",lambda c,p:speech_install(speech_root(),c,p))
        elif choice[0]=="manual":
            archive,_=QFileDialog.getOpenFileName(self,"Выберите whisper-bin-x64.zip","","ZIP (*.zip)");model,_=QFileDialog.getOpenFileName(self,"Выберите ggml-base.bin","","Модель (*.bin)") if archive else ("","")
            if archive and model:self.start_speech_job("install",lambda c,p:speech_install(speech_root(),c,p,(archive,model)))
        elif choice[0]=="arm" and ready:
            self.speech_language=language;self.speech_armed=True;self.speech_notice("Следующая запись · расшифровка включена")
        elif choice[0]=="off":self.cancel_speech()
        elif choice[0]=="file" and ready:
            picker=recording_picker(self,self.config["folder"],self.config["theme"])
            try:
                if picker.exec() and picker.selectedFiles():self.transcribe_local(Path(picker.selectedFiles()[0]),language)
            finally:picker.deleteLater()

    def trim_video_dialog(self,path):
        if self.recorder or self.saving or self.recovering or self.speech_job:return
        dlg=VideoEditor(self,path);self.library_open=True
        try:dlg.exec()
        finally:self.library_open=False;dlg.deleteLater()
