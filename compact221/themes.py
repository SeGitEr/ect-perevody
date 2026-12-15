"""Bright, low-cost original visual themes. Flat icon chrome, no heavy effects."""
THEMES={
"ЕЦТ Classic":dict(bg="#FFFFFF",text="#17382D",label="#426556",button="#16844F",border="#D6E8DB",hover="#E2F3E7",hoverborder="#159B60",disabled="#EDF3EF",muted="#82958A",field="#F4F9F5",selection="#C4F1D3",accent="#16844F",heading="#137A47",primary="#16844F",primaryborder="#21AD6E",pressed="#D2EEDD",track="#DCEBE1",buttontext="#17382D",panel="#F0FAF3",pulse="#E14768",secondary="#31B9A7",gradient="#FFFFFF"),
"Aurora Flow":dict(bg="#F8FBFF",text="#192D50",label="#536985",button="#326FE9",border="#DFE9F7",hover="#E6EEFF",hoverborder="#466DEC",disabled="#EAF0F8",muted="#8596AD",field="#FFFFFF",selection="#DAE8FF",accent="#3566DE",heading="#315BCD",primary="#3566DE",primaryborder="#4778F4",pressed="#DDE8FE",track="#DBE6F3",buttontext="#284B9E",panel="#E4F4FF",pulse="#F45176",secondary="#00A99B",gradient="#EDE9FF"),
"Midnight Glass":dict(bg="#253958",text="#F1F7FF",label="#C4D7F2",button="#4777C9",border="#405A85",hover="#3D5277",hoverborder="#83C9FF",disabled="#304360",muted="#97AFCB",field="#314765",selection="#496B9A",accent="#9DD8FF",heading="#B4E5FF",primary="#78AFFF",primaryborder="#A5D7FF",pressed="#42638E",track="#49617E",buttontext="#EAF5FF",panel="#334C79",pulse="#FF8EAC",secondary="#73E6D0",gradient="#3E537E"),
"Emerald Pulse":dict(bg="#F4FEFA",text="#173A34",label="#416C61",button="#159F7E",border="#D4EBE0",hover="#DDF6EA",hoverborder="#18AD85",disabled="#EBF6F0",muted="#82A99A",field="#FFFFFF",selection="#CDF1E1",accent="#098B74",heading="#0D8A71",primary="#079B80",primaryborder="#20B795",pressed="#CDEFE2",track="#D5EBE1",buttontext="#137963",panel="#DBF8EA",pulse="#EE5870",secondary="#319AC2",gradient="#F5FFE8"),
}
def normalize_theme(name):
    return {"Aurora Cloud":"Aurora Flow","Светлая · ЕЦТ":"ЕЦТ Classic","Неон · Violet Pulse":"Aurora Flow","Violet Pulse":"Aurora Flow"}.get(name,name if name in THEMES else "Aurora Flow")
def stylesheet(name):
    t=THEMES[normalize_theme(name)]
    return f"""
QMainWindow,QDialog,QWidget#Floating,QWidget#Content,QWidget#qt_scrollarea_viewport,QScrollArea {{background:{t['bg']};}}
QWidget {{color:{t['text']};font-family:'Segoe UI';font-size:10pt;}}
QLabel {{color:{t['label']};}}
QPushButton {{background:{t['hover']};border:1px solid {t['border']};border-radius:8px;padding:7px 10px;font-weight:600;color:{t['text']};}}
QPushButton:hover {{background:{t['pressed']};border-color:{t['hoverborder']};}}
QPushButton:disabled {{background:{t['disabled']};color:{t['muted']};border-color:{t['track']};}}
QPushButton:checked {{background:{t['pressed']};border-color:{t['primaryborder']};}}
QPushButton#flatIcon,QPushButton#recordStart,QPushButton#stopRecord,QPushButton#primary {{background:transparent;border:1px solid transparent;border-radius:12px;padding:2px;}}
QPushButton#flatIcon:hover,QPushButton#recordStart:hover,QPushButton#stopRecord:hover,QPushButton#primary:hover {{background:{t['hover']};border:1px solid {t['border']};}}
QPushButton#flatIcon:checked {{background:{t['pressed']};border:1px solid transparent;}}
QPushButton#flatIcon:disabled,QPushButton#recordStart:disabled,QPushButton#stopRecord:disabled,QPushButton#primary:disabled {{background:transparent;border:1px solid transparent;}}
QPushButton#flatIcon:focus,QPushButton#recordStart:focus,QPushButton#stopRecord:focus,QPushButton#primary:focus {{border:1px solid {t['hoverborder']};}}
QFrame#topStrip {{background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {t['panel']},stop:1 {t['gradient']});border-radius:20px;}}
QWidget#Floating {{background:{t['bg']};border:1px solid {t['border']};border-radius:18px;}}
QComboBox,QLineEdit,QTextEdit,QListWidget,QSpinBox {{background:{t['field']};color:{t['text']};border:1px solid {t['border']};border-radius:9px;padding:7px 9px;selection-background-color:{t['selection']};}}
QComboBox QAbstractItemView,QMenu {{background:{t['field']};color:{t['text']};selection-background-color:{t['selection']};}}
QCheckBox {{spacing:8px;}}
QProgressBar {{background:{t['track']};border:0;border-radius:4px;min-height:8px;text-align:center;}}
QProgressBar::chunk {{background:{t['accent']};border-radius:4px;}}
QSlider::groove:horizontal {{background:{t['track']};height:5px;}}
QSlider::handle:horizontal {{background:{t['accent']};width:14px;margin:-5px 0;border-radius:7px;}}
QToolTip {{background:{t['field']};color:{t['text']};border:1px solid {t['border']};padding:5px;}}
"""
