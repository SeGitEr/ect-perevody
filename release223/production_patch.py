"""Promote verified TEST sources, with production-only support and upgrade notice."""
VERSION='2.2.3'
ACCOUNT='40817810600154785203'
NOTES=(
    'Компактное окно, четыре темы и иконки с подсказками.',
    'Круговые индикаторы микрофона и звука, перемещаемая мини-панель.',
    'Улучшенные горячие клавиши и резервный режим; безопасный выбор папки.',
    'Контроль Google Drive, очередь загрузок, повторные попытки и диагностика.',
    'Исправлена установка поверх прежней версии и временно занятых файлов.',
    'Добавлена добровольная поддержка разработчика.',
)
def once(s,old,new):
    assert s.count(old)==1,repr(old[:110])
    return s.replace(old,new,1)

SUPPORT='''# Voluntary support. These are the account details supplied by the author.
SUPPORT_ACCOUNT = "40817810600154785203"

def make_support_dialog(window):
    dlg=QDialog(window);dlg.setWindowTitle("Поддержать разработчика");dlg.setMinimumWidth(365)
    lay=QVBoxLayout(dlg);lay.setContentsMargins(18,18,18,18);lay.setSpacing(12)
    title=QLabel("Спасибо за поддержку!");title.setStyleSheet("font-size:20px;font-weight:700;");lay.addWidget(title)
    text=QLabel("Если вам нравится ЕЦТ Переводы, вы можете добровольно поддержать разработчика и создание других бесплатных и полезных приложений.");text.setWordWrap(True);lay.addWidget(text)
    bank=QLabel("Т-Банк · расчётный счёт");bank.setStyleSheet("font-weight:600;");lay.addWidget(bank)
    account=QLineEdit(SUPPORT_ACCOUNT);account.setObjectName("supportAccount");account.setReadOnly(True);account.setAccessibleName("Расчётный счёт Т-Банка");lay.addWidget(account)
    info=QLabel("Поддержка добровольная. Все функции приложения остаются бесплатными.");info.setWordWrap(True);lay.addWidget(info)
    row=QHBoxLayout();copy=QPushButton("Скопировать счёт");copy.setObjectName("supportCopy");row.addWidget(copy,1)
    close=QPushButton("Закрыть");close.clicked.connect(dlg.accept);row.addWidget(close);lay.addLayout(row)
    def attempt(left=8):
        if not dlg.isVisible():return
        try:ok=put_text(SUPPORT_ACCOUNT,int(dlg.winId()))
        except Exception:ok=False
        if ok:info.setText("Счёт скопирован.");copy.setEnabled(True)
        elif left>1:QTimer.singleShot(100,lambda:attempt(left-1))
        else:info.setText("Не удалось скопировать. Выделите номер счёта и нажмите Ctrl+C.");copy.setEnabled(True)
    def start_copy():copy.setEnabled(False);attempt()
    copy.clicked.connect(start_copy)
    return dlg

def show_support(window):
    dlg=make_support_dialog(window);dlg.exec();dlg.deleteLater()
'''
NOTICE='''# Stable-channel release notes. The installer writes a marker only after validating an upgrade.
_WHATS_NEW_LINES = __NOTES__
def _whats_new_version(value):
    if not isinstance(value,str):return None
    parts=value.split(".")
    if len(parts)!=3 or any(not p.isascii() or not p.isdigit() or len(p)>4 for p in parts):return None
    return tuple(map(int,parts))

def _whats_new_needed(marker,current,acknowledged,root):
    if root!="ECT_Perevody" or not isinstance(marker,dict):return False
    if marker.get("to")!=current or acknowledged==current:return False
    before=_whats_new_version(marker.get("from"));after=_whats_new_version(current)
    return before is not None and after is not None and before<after

def show_whats_new(window):
    if old.ROOT.name!="ECT_Perevody" or "beta-update.json" in updater.MANIFEST:return False
    try:
        marker_path=Path(sys._MEIPASS)/"whats-new-upgrade.json"
        if marker_path.stat().st_size>2048:return False
        marker=json.loads(marker_path.read_text(encoding="utf-8-sig"))
    except (OSError,ValueError,TypeError):return False
    if not _whats_new_needed(marker,updater.VERSION,window.config.get("last_whats_new_version"),old.ROOT.name):return False
    box=QMessageBox(window);box.setWindowTitle("ЕЦТ Переводы — Что нового");box.setIcon(QMessageBox.Icon.Information)
    box.setTextFormat(Qt.TextFormat.PlainText);box.setText("Установлена версия "+updater.VERSION)
    box.setInformativeText("\\n".join("• "+line for line in _WHATS_NEW_LINES));button=box.addButton("Понятно",QMessageBox.ButtonRole.AcceptRole);box.setDefaultButton(button)
    box.exec()
    try:window.setting("last_whats_new_version",updater.VERSION)
    except OSError:pass
    return True

def notice_check(path):
    result={"ok":False}
    try:
        app=QApplication(["notice-check"]);window=QWidget();window.config={};window.setting=lambda k,v:window.config.__setitem__(k,v)
        old.ROOT=Path(path).parent/"ECT_Perevody";seen=[]
        def close_notice():
            box=app.activeModalWidget()
            if isinstance(box,QMessageBox):
                seen.append(box.informativeText());box.accept()
            else:QTimer.singleShot(20,close_notice)
        if (Path(sys._MEIPASS)/"whats-new-upgrade.json").exists():QTimer.singleShot(30,close_notice)
        first=show_whats_new(window);second=show_whats_new(window)
        result={"ok":True,"first":first,"second":second,"seen":seen,"acknowledged":window.config.get("last_whats_new_version")}
    except BaseException as e:result["error"]=str(e)
    Path(path).write_text(json.dumps(result,ensure_ascii=False),encoding="utf-8");return 0 if result["ok"] else 1
'''.replace('__NOTES__',repr(NOTES))
INSTALL_NOTICE='''#if !BETA
    static string PriorProductionVersion(string target) {
        try {
            using(var key=Registry.CurrentUser.OpenSubKey(KeyPrefix+AppKey)) {
                if(key==null){Note("Upgrade notice: no registered previous installation");return null;}
                string oldPath=key.GetValue("InstallLocation") as string;
                string previous=key.GetValue("DisplayVersion") as string;
                System.Version prior,current;
                if(String.IsNullOrEmpty(oldPath)||!IsApp(oldPath)||!Normalize(oldPath).Equals(Normalize(target),CI)||!System.Version.TryParse(previous,out prior)||!System.Version.TryParse(Version,out current)){Note("Upgrade notice: prior installation/version not validated; registered="+oldPath+"; target="+target+"; previous="+previous);return null;}
                Note("Upgrade notice: previous="+previous+"; current="+Version);return prior.CompareTo(current)<0?previous:null;
            }
        } catch(Exception e) {Note("Upgrade notice lookup failed: "+e);return null;}
    }
    static void WriteUpgradeNotice(string stage,string prior) {
        if(prior==null)return;
        try {
            var notice=new Dictionary<string,string>{{"from",prior},{"to",Version}};
            File.WriteAllText(Path.Combine(stage,"_internal","whats-new-upgrade.json"),new JavaScriptSerializer().Serialize(notice),Encoding.UTF8);Note("Upgrade notice marker written");
        } catch(Exception e) {Note("Upgrade notice unavailable: "+e.GetType().Name);}
    }
#endif
'''

def app_source(s):
    s=s.replace('\r\n','\n')
    s=once(s,'VERSION=updater.VERSION+" TEST · Aurora Flow"','VERSION=updater.VERSION+" · Aurora Flow"')
    s=s.replace('ЕЦТ Переводы [ТЕСТ]','ЕЦТ Переводы')
    s=once(s,'name="ECT_Perevody_Beta"','name="ECT_Perevody"')
    s=once(s,'"ЕЦТ "+updater.VERSION+" TEST"','"ЕЦТ "+updater.VERSION')
    # Same initial setting as production 2.1.2; existing settings keep their values.
    s=once(s,'drive_auto_share=False,overlay_opacity','drive_auto_share=True,overlay_opacity')
    s=once(s,'# The support link is intentionally blank until a verified payment page is chosen.\nSUPPORT_URL = ""',SUPPORT)
    start='    window.support_btn=QPushButton("Поддержи разработчика")';end='    window.privacy_btn=QPushButton("Конфиденциальность")'
    i=s.index(start);j=s.index(end,i)
    s=s[:i]+'''    window.support_btn=QPushButton("Поддержать разработчика")
    window.support_btn.setToolTip("Добровольная поддержка бесплатных приложений")
    window.support_btn.setAccessibleName("Поддержать разработчика")
    window.support_btn.clicked.connect(lambda:show_support(window))
    row.addWidget(window.support_btn)
'''+s[j:]
    s=once(s,'    elif name=="globe":','''    elif name=="heart":
        q.drawArc(QRectF(3,4,10,10),0,180*16);q.drawArc(QRectF(11,4,10,10),0,180*16);line(3,9,12,21);line(21,9,12,21)
    elif name=="globe":''')
    s=once(s,'name=self.config["theme"];t=THEMES[name]\n        for btn,ico,title,tip','name=self.config["theme"];t=THEMES[name]\n        if hasattr(self,"support_btn"):set_icon(self.support_btn,"heart",name)\n        for btn,ico,title,tip')
    # Retain ALL existing UI smoke assertions, now with the support widget visible.
    s=once(s,'assert window.support_btn.isHidden() and not window.support_btn.isVisible()','assert window.support_btn.isVisible() and not window.support_btn.isHidden()')
    s=once(s,'assert window.footer.isVisible() and window.support_btn.isHidden()','assert window.footer.isVisible() and window.support_btn.isVisible() and not window.support_btn.icon().isNull()')
    s=s.replace('"support_hidden":True','"support_visible":True')
    s=once(s,'        old_value=window.config["mic_enabled"]','''        dlg=make_support_dialog(window);dlg.show();app.processEvents()
        account=dlg.findChild(QLineEdit,"supportAccount");copy=dlg.findChild(QPushButton,"supportCopy")
        assert account is not None and account.isReadOnly() and account.text()==SUPPORT_ACCOUNT and copy is not None
        copy.click()
        for i in range(50):
            app.processEvents();time.sleep(.02)
            if copy.isEnabled():break
        assert copy.isEnabled() and QApplication.clipboard().text()==SUPPORT_ACCOUNT
        dlg.grab().save(str(Path(path).with_name("support-preview.png")));dlg.close()
        old_value=window.config["mic_enabled"]''')
    s=once(s,'"compact_no_scroll":True','"support_copy":True,"compact_no_scroll":True')
    s=once(s,'\ndef run():','\n'+NOTICE+'\ndef run():\n    if len(sys.argv)>2 and sys.argv[1]=="--notice-check":return notice_check(sys.argv[2])')
    s=once(s,'window=Main();window.show();return app.exec()','window=Main();window.show();QTimer.singleShot(120,lambda:show_whats_new(window));return app.exec()')
    assert not any(n in s for n in ('ЕЦТ Переводы [ТЕСТ]','ECT_Perevody_Beta','+" TEST'))
    compile(s,'aurora.py','exec');return s

def drive_source(s):
    s=once(s,'TAG="ect-perevody-beta"','TAG="ect-perevody"');return once(s,'ЕЦТ Переводы — ТЕСТОВЫЕ записи','ЕЦТ Переводы — Записи')

def setup_source(cs):
    cs=cs.replace('\r\n','\n').replace('2.2.2',VERSION)
    cs=once(cs,'    static string InstallLocked(string input,bool desktop,bool test,Action<string,int> progress,bool allowExisting) {',INSTALL_NOTICE+'\n    static string InstallLocked(string input,bool desktop,bool test,Action<string,int> progress,bool allowExisting) {')
    cs=once(cs,'string target=Validate(input,test&&!allowExisting);AppClosed();','string target=Validate(input,test&&!allowExisting);AppClosed();\n#if !BETA\n        string priorProductionVersion=(!test||allowExisting)?PriorProductionVersion(target):null;\n#endif\n        ')
    cs=once(cs,'Compat(stage,report);AppClosed();Validate(target,test&&!allowExisting);','Compat(stage,report);AppClosed();Validate(target,test&&!allowExisting);\n#if !BETA\n            WriteUpgradeNotice(stage,priorProductionVersion);\n#endif')
    return cs
