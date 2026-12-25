"""Stable 2.3.8: apply the exact confirmed TEST 2.3.8 patch to stable 2.3.7."""
from pathlib import Path
import sys,re
BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'beta238'))
from patch238 import patch_app,once
VERSION='2.3.8'
ACCOUNT='40817810600154785203'
NOTES=('Выбранная область записи и монитор сохраняются после закрытия приложения и перезагрузки компьютера.',
       'При изменении расположения мониторов программа предложит выбрать область заново.',
       'Отмена нового выделения не сбрасывает ранее сохранённую область.')
def app_source(s):
    s=patch_app(s.replace('\r\n','\n'))
    s,n=re.subn(r'^_WHATS_NEW_LINES = .*$',lambda _: '_WHATS_NEW_LINES = '+repr(NOTES),s,flags=re.M)
    assert n==1 and 'ЕЦТ Переводы [ТЕСТ]' not in s and 'name="ECT_Perevody"' in s
    compile(s,'aurora.py','exec');return s
def setup_source(s):
    assert 'const string Version="2.3.7"' in s and 'WriteUpgradeNotice' in s
    return s.replace('2.3.7','2.3.8')
