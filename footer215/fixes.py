"""Keep the footer outside the main scroll area; donation stays disabled."""
def aurora(s):
    start=s.index('        footer=QHBoxLayout();self.update_status=')
    end=s.index('        self.cloud_status_update(',start)
    s=s[:start]+'''        install_fixed_footer(self)
        self.apply_theme(self.theme_combo.currentText())
'''+s[end:]
    # Keep updater feedback next to its button, not below the scroll fold.
    marker='row.addWidget(self.update_btn);root.addLayout(row)'
    assert s.count(marker)==1
    s=s.replace(marker,marker+'\n        self.update_status=QLabel(\"\");self.update_status.setWordWrap(True);root.addWidget(self.update_status)')
    marker='class Main(old.MainWindow):'
    assert s.count(marker)==1
    s=s.replace(marker,'''# The support link is intentionally blank until a verified payment page is chosen.
SUPPORT_URL = ""

def install_fixed_footer(window):
    content=window.takeCentralWidget()
    content.setObjectName("Content")
    shell=QWidget()
    shell.setObjectName("Content")
    outer=QVBoxLayout(shell)
    outer.setContentsMargins(0,0,0,0)
    outer.setSpacing(0)
    window.content_scroll=QScrollArea()
    window.content_scroll.setWidgetResizable(True)
    window.content_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
    window.content_scroll.setWidget(content)
    outer.addWidget(window.content_scroll,1)
    window.footer=QWidget()
    window.footer.setObjectName("FixedFooter")
    row=QHBoxLayout(window.footer)
    row.setContentsMargins(10,7,10,7)
    row.setSpacing(6)
    row.addStretch(1)
    window.site_btn=QPushButton("Сайт")
    window.site_btn.clicked.connect(lambda:QDesktopServices.openUrl(QUrl(updater.BASE)))
    row.addWidget(window.site_btn)
    window.support_btn=QPushButton("Поддержи разработчика")
    row.addWidget(window.support_btn)
    # Do not show or activate an empty payment button.
    support=QUrl(SUPPORT_URL)
    if support.isValid() and support.scheme()=="https" and support.host():
        window.support_btn.clicked.connect(lambda:QDesktopServices.openUrl(support))
    else:
        window.support_btn.hide()
    window.privacy_btn=QPushButton("Конфиденциальность")
    window.privacy_btn.clicked.connect(lambda:QDesktopServices.openUrl(QUrl(updater.BASE+"privacy.html")))
    row.addWidget(window.privacy_btn)
    outer.addWidget(window.footer,0)
    window.setCentralWidget(shell)

'''+marker)
    marker='        style=stylesheet(name);t=THEMES[name];QApplication.instance().setStyleSheet(style);self.setStyleSheet(style)'
    assert s.count(marker)==1
    s=s.replace(marker,marker+'''
        self.footer.setStyleSheet("QWidget#FixedFooter{background:"+t["bg"]+";border-top:1px solid "+t["border"]+";}")''')
    # Run a real geometry test from the same bundled Qt used by the app,
    # without constructing the recording runtime or accessing any account.
    marker='\ndef run():\n'
    assert s.count(marker)==1
    s=s.replace(marker,'''
def footer_check(path):
    import json,traceback
    from PySide6.QtWidgets import QMainWindow
    result={"ok":False}
    try:
        app=QApplication(["footer-check","-platform","offscreen"])
        window=QMainWindow()
        content=QWidget()
        layout=QVBoxLayout(content)
        for i in range(40):
            layout.addWidget(QPushButton("Проверка прокрутки "+str(i)))
        window.setCentralWidget(content)
        install_fixed_footer(window)
        window.resize(700,450)
        window.show()
        tested=[]
        for name,t in THEMES.items():
            app.setStyleSheet(stylesheet(name))
            window.footer.setStyleSheet("QWidget#FixedFooter{background:"+t["bg"]+";border-top:1px solid "+t["border"]+";}")
            for width,height in [(700,450),(840,850),(480,350)]:
                window.resize(width,height)
                app.processEvents()
                bar=window.content_scroll.verticalScrollBar()
                bar.setValue(0)
                app.processEvents()
                assert bar.maximum()>0
                p=window.footer.mapTo(window, QPoint(0,0))
                assert p.y()+window.footer.height()==window.centralWidget().height()
                assert window.site_btn.isVisible() and window.privacy_btn.isVisible()
                assert window.support_btn.isHidden() and not window.support_btn.isVisible()
                assert window.footer.parentWidget() is window.centralWidget()
                assert window.content_scroll.widget() is content
                assert window.footer.y()>=window.content_scroll.y()+window.content_scroll.height()
                item=layout.itemAt(0).widget()
                y0=item.mapTo(window,QPoint(0,0)).y()
                bar.setValue(bar.maximum())
                app.processEvents()
                assert item.mapTo(window,QPoint(0,0)).y()<y0
                assert window.footer.mapTo(window,QPoint(0,0))==p
                tested.append([name,width,height])
        window.close()
        result={"ok":True,"scroll_footer_cases":tested,"support_hidden":True}
    except BaseException as e:
        result["error"]=str(e)
        result["traceback"]=traceback.format_exc()
    Path(path).write_text(json.dumps(result,ensure_ascii=False),encoding="utf-8")
    return 0 if result["ok"] else 1

def run():
    if len(sys.argv)>2 and sys.argv[1]=="--footer-check":return footer_check(sys.argv[2])
''')
    return s
