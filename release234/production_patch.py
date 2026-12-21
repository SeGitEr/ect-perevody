"""Promote 2.3.4 TEST to the production channel while retaining separate data roots."""
import sys
from pathlib import Path
import importlib.util
spec=importlib.util.spec_from_file_location('release223_patch',Path(__file__).resolve().parent.parent/'release223'/'production_patch.py')
prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
VERSION='2.3.4'
ACCOUNT=prior.ACCOUNT
NOTES=(
    'Шесть тем, включая Neon Ribbon и Christmas Glow; объёмные иконки и режим HD/слабый ПК.',
    'Снимки всего экрана, прямоугольной, круглой и произвольной области; редактируемый контур.',
    'Выбор микрофона, облачная библиотека с поиском и копированием ссылки.',
    'Интерактивное знакомство с интерфейсом; добровольная поддержка автора.',
    'Проверка обновлений при запуске, уведомление «Скачать» / «Скачать позже».',
    'Исправления установщика, запуска, горячих клавиш и интерфейса.'
)
NOTICE=prior.NOTICE.replace(repr(prior.NOTES),repr(NOTES))
INSTALL_NOTICE=prior.INSTALL_NOTICE
once=prior.once

def app_source(s):
    s=s.replace('\r\n','\n')
    s=once(s,'VERSION=updater.VERSION+" TEST · Aurora Flow"','VERSION=updater.VERSION+" · Aurora Flow"')
    s=s.replace('ЕЦТ Переводы [ТЕСТ]','ЕЦТ Переводы')
    s=once(s,'name="ECT_Perevody_Beta"','name="ECT_Perevody"')
    s=once(s,'ECT-Perevody-Aurora-Beta','ECT-Perevody-Aurora')
    s=once(s,'"ЕЦТ "+updater.VERSION+" TEST"','"ЕЦТ "+updater.VERSION')
    # Preserve the stable default and all existing user settings.
    s=once(s,'drive_auto_share=False,overlay_opacity','drive_auto_share=True,overlay_opacity')
    s=once(s,'update_skip="",update_snooze=0,','update_skip="",update_snooze=0,last_whats_new_version="",')
    s=once(s,'"update_skip","update_snooze","profile"','"update_skip","update_snooze","last_whats_new_version","profile"')
    s=s.replace('Автоочистка TEST:', 'Автоочистка Drive:').replace('Загружаем записи основной и тестовой версий…','Загружаем облачные записи…').replace('Google Drive подключён · основные и тестовые видео','Google Drive подключён · облачные записи')
    s=once(s,'channel.addItems(["Все записи","Основная версия","TEST"])','channel.addItems(["Все записи","Основная версия"])')
    s=once(s,'match={"Основная версия":"Основная","TEST":"TEST"}.get(channel.currentText())','match={"Основная версия":"Основная"}.get(channel.currentText())')
    s=s.replace('f.get("channel","TEST")','f.get("channel","Основная")')
    s=once(s,'("["+f.get("channel","Основная")+"] ")+f.get("name",f["id"])','f.get("name",f["id"])')
    s=once(s,'"[TEST] "+result["name"]','result["name"]')
    # Keep search/sort/link selection covered with two stable fixtures.
    s=once(s,'channel.setCurrentIndex(1);assert listing.count()==1 and listing.currentItem().data(Qt.ItemDataRole.UserRole)=="stable-fixture"','channel.setCurrentIndex(1);assert listing.count()==2;listing.setCurrentRow(1);assert listing.currentItem().data(Qt.ItemDataRole.UserRole)=="stable-fixture"')
    s=once(s,'{"id":"beta-fixture","name":"Beta.mp4","channel":"TEST"}','{"id":"other-fixture","name":"Other.mp4","channel":"Основная"}')
    # Stable-only upgrade notice, queued ahead of tour/update dialogs.
    s=once(s,'\ndef run():','\n'+NOTICE+'\ndef run():\n    if len(sys.argv)>2 and sys.argv[1]=="--notice-check":return notice_check(sys.argv[2])')
    s=once(s,'window=Main();shutdown=SetupShutdown(window);window.show();QTimer.singleShot(900,lambda:None if window.shutdown_requested else window.maybe_tour());return app.exec()',
           'window=Main();shutdown=SetupShutdown(window);window.show()\n    def first_run():\n        if window.shutdown_requested:return\n        show_whats_new(window)\n        QTimer.singleShot(900,lambda:None if window.shutdown_requested else window.maybe_tour())\n    QTimer.singleShot(120,first_run);return app.exec()')
    s=once(s,'if self.busy or self.recorder or self.settings_open or self.shot_busy or self.saving:QTimer.singleShot(2000,self.maybe_tour)',
           'if self.busy or self.recorder or self.settings_open or self.shot_busy or self.saving or QApplication.activeModalWidget():QTimer.singleShot(2000,self.maybe_tour)')
    # Exact account/copy action, tested in the native UI.
    s=once(s,'dlg=make_support_dialog(window);assert dlg.findChild(QLineEdit,"supportAccount").text()==SUPPORT_ACCOUNT;dlg.deleteLater()','''dlg=make_support_dialog(window);dlg.show();app.processEvents()
        account=dlg.findChild(QLineEdit,"supportAccount");copy=dlg.findChild(QPushButton,"supportCopy")
        assert account is not None and account.isReadOnly() and account.text()==SUPPORT_ACCOUNT and copy is not None
        copy.click()
        for i in range(50):
            app.processEvents();time.sleep(.02)
            if copy.isEnabled():break
        assert copy.isEnabled() and QApplication.clipboard().text()==SUPPORT_ACCOUNT
        dlg.grab().save(str(Path(path).with_name("support-preview.png")));dlg.close();dlg.deleteLater()''')
    s=once(s,'"support_visible":True,"compact_no_scroll":True','"support_visible":True,"support_copy":True,"compact_no_scroll":True')
    assert not any(n in s for n in ('ЕЦТ Переводы [ТЕСТ]','ECT_Perevody_Beta','+" TEST','[TEST]'))
    compile(s,'aurora.py','exec');return s

def drive_source(s):
    s=once(s,'TAG="ect-perevody-beta"','TAG="ect-perevody"')
    s=once(s,'LIBRARY_TAGS=("ect-perevody","ect-perevody-beta")','LIBRARY_TAGS=(TAG,)')
    s=once(s,'ЕЦТ Переводы — ТЕСТОВЫЕ записи','ЕЦТ Переводы — Записи')
    s=once(s,'channel="TEST" if tag==TAG else "Основная"','channel="Основная"')
    s=once(s,'Операция разрешена только для тестовой записи.','Операция разрешена только для записи основной версии.')
    return s

def setup_source(cs):
    cs=cs.replace('\r\n','\n')
    assert 'const string Version="2.3.4"' in cs
    cs=once(cs,'    static string InstallLocked(string input,bool desktop,bool test,Action<string,int> progress,bool allowExisting) {',INSTALL_NOTICE+'\n    static string InstallLocked(string input,bool desktop,bool test,Action<string,int> progress,bool allowExisting) {')
    cs=once(cs,'string target=Validate(input,test&&!allowExisting);CloseForInstall(target,test,progress);string parent=',
       'string target=Validate(input,test&&!allowExisting);CloseForInstall(target,test,progress);\n#if !BETA\n        string priorProductionVersion=(!test||allowExisting)?PriorProductionVersion(target):null;\n#endif\n        string parent=')
    cs=once(cs,'Compat(stage,report);CloseForInstall(target,test,progress);Validate(target,test&&!allowExisting);',
       'Compat(stage,report);CloseForInstall(target,test,progress);Validate(target,test&&!allowExisting);\n#if !BETA\n            WriteUpgradeNotice(stage,priorProductionVersion);\n#endif')
    return cs
