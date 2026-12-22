"""Promote the three tested monitor patches without replacing stable channel code."""
from pathlib import Path
import sys,re
BASE=Path(__file__).resolve().parent.parent
for p in ('beta235','beta236','beta237'):sys.path.insert(0,str(BASE/p))
from patch235 import patch_app as p235
from patch236 import patch_app as p236
from patch237 import patch_app as p237
VERSION='2.3.7'
ACCOUNT='40817810600154785203'
NOTES=('Запись всего экрана: выбор монитора с предпросмотром и разрешением.',
       'Запись области: выделение мышью на любом мониторе без дополнительного меню, включая область на двух экранах.',
       'Исправлено определение дисплеев и координат при разных разрешениях и масштабировании Windows.')
def once(s,a,b):
    if s.count(a)!=1:raise RuntimeError(f"anchor {a[:160]!r}: {s.count(a)}")
    return s.replace(a,b)
def app_source(s):
    s=p237(p236(p235(s.replace('\r\n','\n'))))
    s,n=re.subn(r'^_WHATS_NEW_LINES = .*$',lambda _: '_WHATS_NEW_LINES = '+repr(NOTES),s,flags=re.M)
    assert n==1 and 'ЕЦТ Переводы [ТЕСТ]' not in s and 'name="ECT_Perevody"' in s
    compile(s,'aurora.py','exec');return s
def setup_source(s):
    assert 'const string Version="2.3.4"' in s and 'WriteUpgradeNotice' in s
    return s.replace('2.3.4','2.3.7')
