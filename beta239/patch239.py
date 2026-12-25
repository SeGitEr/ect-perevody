"""Surgical changes on the verified 2.3.8 TEST sources."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
def once(s,a,b):
    if s.count(a)!=1:raise RuntimeError(f"anchor {a[:160]!r}: {s.count(a)}")
    return s.replace(a,b)
def inc(name):return (HERE/name).read_text(encoding="utf-8")
def patch_setup(s):
    assert 'const string Version="2.3.8"' in s
    return s.replace('2.3.8','2.3.9')
def patch_updater(s):
    s=once(s,'VERSION="2.3.8"','VERSION="2.3.9"')
    s=once(s,'    return request.build_opener(SafeRedirect(download),request.HTTPSHandler(context=ssl.create_default_context()))','    context=ssl.create_default_context();context.minimum_version=ssl.TLSVersion.TLSv1_2\n    return request.build_opener(SafeRedirect(download),request.HTTPSHandler(context=context))')
    s=once(s,'if p.scheme!="https" or p.username or p.password or p.port not in (None,443):return False',
              'if p.scheme!="https" or p.username is not None or p.password is not None or p.port not in (None,443) or p.fragment:return False')
    a=s.index('def check():');b=s.index('def verify_package(',a)
    s=s[:a]+inc("transport.inc")+"\n"+s[b:]
    a=s.index('def download(')
    s=s[:a]+inc("download.inc")
    compile(s,'updater.py','exec')
    return s
def patch_app(s):
    s=once(s,'class Main(old.MainWindow):',inc('file_dialog.inc')+'\nclass Main(old.MainWindow):')
    s=once(s,'        path,_=QFileDialog.getOpenFileName(self,"Выберите запись ЕЦТ",self.config["folder"],"MP4 (*.mp4)",options=QFileDialog.Option.DontUseNativeDialog)',
           '''        picker=recording_picker(self,self.config["folder"],self.config["theme"])
        try:
            path=picker.selectedFiles()[0] if picker.exec()==QDialog.DialogCode.Accepted and picker.selectedFiles() else ""
        finally:picker.deleteLater()''')
    s=once(s,'row.addWidget(self.icon_control(self.update_btn,"download","Проверить обновления",40));prefs.addLayout(row)',
           '''row.addWidget(self.icon_control(self.update_btn,"download","Проверить обновления",40));prefs.addLayout(row)
        self.browser_update_btn=QPushButton("Скачать через браузер");self.browser_update_btn.setToolTip("Официальная страница GitHub. Для тестовой сборки выбирайте TEST.")
        self.browser_update_btn.clicked.connect(self.open_update_browser);self.browser_update_btn.hide();prefs.addWidget(self.browser_update_btn)
        self.browser_update_url=None''')
    s=once(s,'        self.update_busy=True;self.update_btn.setEnabled(False)\n        if manual:', '''        self.update_busy=True;self.update_btn.setEnabled(False)
        self.browser_update_btn.hide();self.browser_update_url=None
        if manual:''')
    s=once(s,'except Exception as e:self.bridge.update_done.emit(None,str(e),"manual" if manual else "check")','except Exception as e:self.bridge.update_done.emit(None,e,"manual" if manual else "check")')
    s=once(s,'            if error:self.update_status.setText("Обновление не установлено: "+error);return','''            if error:
                self.update_status.setText("Обновление не установлено: "+str(error))
                self.browser_update_btn.setVisible(isinstance(error,updater.UpdateNetworkError))
                return
            self.browser_update_btn.hide()''')
    s=once(s,'            if kind=="manual":self.update_status.setText("Сервер обновлений недоступен. Повторите позже.")','''            if isinstance(error,updater.UpdateNetworkError):
                self.update_status.setText("Не удалось проверить обновление: "+str(error))
                self.browser_update_btn.show()
            elif kind=="manual":self.update_status.setText("Не удалось проверить обновление: "+str(error))''')
    s=once(s,'    def start_update(self,upd):','''    def open_update_browser(self):
        target="https://github.com/SeGitEr/ect-perevody/releases"
        if self.browser_update_url and updater.source_allowed(self.browser_update_url,True):
            target=self.browser_update_url
        if not QDesktopServices.openUrl(QUrl(target)):
            self.update_status.setText("Не удалось открыть браузер. Адрес: "+target)
    def start_update(self,upd):''')
    s=once(s,'        self.update_busy=True;self.update_btn.setEnabled(False);self.update_cancel=threading.Event()','''        self.update_busy=True;self.update_btn.setEnabled(False);self.update_cancel=threading.Event()
        self.browser_update_btn.hide();self.browser_update_url=upd.get("url")''')
    s=once(s,'except Exception as e:self.bridge.update_done.emit(None,str(e),"download")','except Exception as e:self.bridge.update_done.emit(None,e,"download")')
    s=once(s,'\ndef run():\n    if len(sys.argv)>2 and sys.argv[1] in ("--region-check-write"', '\n'+inc('runtime_check.inc')+'\ndef run():\n    if len(sys.argv)>2 and sys.argv[1]=="--picker-network-check":return picker_network_check(sys.argv[2])\n    if len(sys.argv)>2 and sys.argv[1] in ("--region-check-write"')
    compile(s,'aurora.py','exec')
    return s
