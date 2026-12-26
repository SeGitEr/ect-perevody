"""Promote the confirmed 2.3.9 TEST fixes, keeping production identities."""
from pathlib import Path
import sys,re
BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'beta239'))
from patch239 import patch_app,patch_updater,patch_setup,once
VERSION='2.3.9'
ACCOUNT='40817810600154785203'
NOTES=('Исправлена читаемость списка файлов в окне «Выберите запись ЕЦТ» во всех шести темах.',
       'Добавлено резервное защищённое соединение Windows при сетевой ошибке обновления.',
       'При ошибке сети можно скачать обновление через браузер; автоматическая загрузка по-прежнему проверяет сертификаты и SHA-256.')
def updater_source(s):
    s=patch_updater(s.replace('\r\n','\n'))
    s=once(s,'_Beta_Setup.exe','_Setup.exe')
    assert 'MANIFEST=BASE+"update.json"' in s and 'beta-update.json' not in s and 'magic!=b"ECTSET01"' in s
    compile(s,'updater.py','exec')
    return s
def app_source(s):
    s=patch_app(s.replace('\r\n','\n'))
    s=once(s,'Официальная страница GitHub. Для тестовой сборки выбирайте TEST.','Официальная страница стабильного релиза GitHub.')
    s=once(s,'target="https://github.com/SeGitEr/ect-perevody/releases"','target="https://github.com/SeGitEr/ect-perevody/releases/latest"')
    # Use the real Windows platform for visual verification, as confirmed by beta QA.
    s=once(s,'QApplication(["picker-network-check","-platform","offscreen"])','QApplication(["picker-network-check"])')
    s=once(s,'assert len(raw)<32768 and json.loads(raw)["channel"]=="beta"','assert len(raw)<32768')
    s=once(s,'assert package["version"]=="2.3.8"','assert updater.parse_manifest(package,current="0.0.0") and package["version"]=="2.3.8"')
    s,n=re.subn(r'^_WHATS_NEW_LINES = .*$',lambda _: '_WHATS_NEW_LINES = '+repr(NOTES),s,flags=re.M)
    assert n==1 and 'ЕЦТ Переводы [ТЕСТ]' not in s and 'name="ECT_Perevody"' in s
    compile(s,'aurora.py','exec');return s
def setup_source(s):
    assert 'const string Version="2.3.8"' in s and 'WriteUpgradeNotice' in s
    return patch_setup(s)
