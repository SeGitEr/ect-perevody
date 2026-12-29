from pathlib import Path
HERE=Path(__file__).parent
def once(s,a,b):
    if s.count(a)!=1:raise RuntimeError(f"anchor {a[:110]!r}: {s.count(a)}")
    return s.replace(a,b,1)
def section(s,start,end,body):
    a=s.index(start);b=s.index(end,a+len(start));return s[:a]+body.rstrip()+"\n"+s[b:]
def inc(n):return (HERE/n).read_text(encoding="utf-8")
def patch_app(s):
    s=once(s,"class Main(old.MainWindow):",inc("editor.inc")+"\n"+inc("speech.inc")+"\nclass Main(old.MainWindow):")
    s=section(s,"    def trim_video_dialog(self,path):","    def open_screenshot_editor(self):",inc("methods.inc"))
    s=once(s,"        self.compact_ui()\n        install_fixed_footer(self)","        self.compact_ui()\n        self.init_speech()\n        install_fixed_footer(self)")
    s=once(s,'trim=QPushButton("Обрезать");trim.setObjectName("unifiedTrim")','trim=QPushButton("Редактор");trim.setObjectName("unifiedTrim")')
    s=once(s,'        self.timer=QLabel("00:00:00");self.timer.setCursor(Qt.CursorShape.SizeAllCursor);self.timer.setToolTip("Перетащить панель");layout.addWidget(self.timer)','        self.timer=QLabel("00:00:00");self.timer.setCursor(Qt.CursorShape.SizeAllCursor);self.timer.setToolTip("Перетащить панель");layout.addWidget(self.timer)\n        self.speech_badge=QLabel("ТЕКСТ");self.speech_badge.setToolTip("Локальная расшифровка после записи включена");layout.addWidget(self.speech_badge);self.speech_badge.hide()')
    s=once(s,'        if getattr(self,"record_display_busy",False):return\n        try:\n            if not self.validate_record_display()','        if getattr(self,"record_display_busy",False) or getattr(self,"library_open",False) or getattr(self,"speech_menu_open",False):return\n        if self.speech_job:QMessageBox.information(self,"Запись","Дождитесь завершения локальной обработки или отмените её.");return\n        try:\n            if not self.validate_record_display()')
    s=once(s,'                self.panel.show_for_record();self.profile.setEnabled(False);self.settings_btn.setEnabled(False)','''                self.recorder.transcribe_requested=bool(self.speech_armed and speech_ready(speech_root()))
                self.recorder.transcribe_language=self.speech_language
                self.speech_armed=False
                self.panel.speech_badge.setVisible(self.recorder.transcribe_requested)
                if self.recorder.transcribe_requested:
                    self.speech_notice("Запись · затем локальная расшифровка");self.tray.showMessage("ЕЦТ Переводы","Запись началась. После сохранения будет создан текст.",QSystemTrayIcon.MessageIcon.Information,5000)
                else:self.speech_state.hide();self.speech_stop_btn.hide()
                self.panel.show_for_record();self.profile.setEnabled(False);self.settings_btn.setEnabled(False)''')
    s=once(s,'        self.maybe_notify_upload()\n        if self.quitting:self.quitting=False;self.quit_app()','''        self.panel.speech_badge.hide()
        if getattr(rec,"transcribe_requested",False):
            if not error and not self.quitting and not getattr(self,"shutdown_requested",False):self.transcribe_local(rec.final_path,rec.transcribe_language)
            else:self.speech_state.hide();self.speech_stop_btn.hide()
        self.maybe_notify_upload()
        if self.quitting:self.quitting=False;self.quit_app()''')
    s=once(s,'        if self.recovering:QMessageBox.information(self,"ЕЦТ","Дождитесь восстановления записи.");return','        if self.speech_job: self.cancel_speech();QMessageBox.information(self,"ЕЦТ","Дождитесь завершения отмены локальной обработки.");return\n        if self.recovering:QMessageBox.information(self,"ЕЦТ","Дождитесь восстановления записи.");return')
    s=once(s,'            w.status.setText("Обновление · сохраняем данные и закрываем программу…")','            w.cancel_speech()\n            w.status.setText("Обновление · сохраняем данные и закрываем программу…")')
    s=once(s,'if any((w.recorder,w.saving,w.busy,w.update_busy,w.recovering,','if any((w.recorder,w.saving,w.busy,w.update_busy,w.speech_job,w.recovering,')
    s=once(s,'    if len(sys.argv)>2 and sys.argv[1]=="--studio-layout-check"','    if len(sys.argv)>3 and sys.argv[1]=="--speech-engine-check":return speech_engine_check(sys.argv[2],sys.argv[3])\n    if len(sys.argv)>2 and sys.argv[1]=="--montage-check":return montage_check(sys.argv[2])\n    if len(sys.argv)>2 and sys.argv[1]=="--studio-layout-check"')
    s=once(s,"\ndef run():\n","\n"+inc("runtime.inc")+"\ndef run():\n")
    compile(s,"aurora.py","exec");return s
