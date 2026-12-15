"""Low-cost, high-contrast themes; no blur effects or GPU requirement."""
THEMES={
"ЕЦТ Classic":dict(bg="#ffffff",text="#163c2b",label="#375b48",button="#187849",border="#176b43",hover="#25945e",hoverborder="#116b40",disabled="#edf4ef",muted="#547361",field="#f5faf6",selection="#c1eacf",accent="#087640",heading="#087640",primary="#08713f",primaryborder="#064d2c",pressed="#075535",track="#c7dfd1",buttontext="#ffffff",panel="#f0f7f2",pulse="#b4204e"),
"Aurora Flow":dict(bg="#0c1524",text="#e4f2ff",label="#a9bed2",button="#172b40",border="#304d62",hover="#22455a",hoverborder="#76e2d1",disabled="#111d2c",muted="#8b9db0",field="#111f31",selection="#236476",accent="#68e4c7",heading="#8edbea",primary="#145a59",primaryborder="#65d9c3",pressed="#15464c",track="#243f52",buttontext="#e4f2ff",panel="#111f30",pulse="#ff839c"),
"Midnight Glass":dict(bg="#12171e",text="#ebf1f7",label="#aab9ca",button="#202d3d",border="#3b5067",hover="#30465d",hoverborder="#85b8e9",disabled="#1a212c",muted="#8899aa",field="#1b2430",selection="#335a7c",accent="#9acbff",heading="#b1d9f5",primary="#254e77",primaryborder="#82b9ef",pressed="#244665",track="#34465a",buttontext="#ebf1f7",panel="#1a2531",pulse="#ff8499"),
"Emerald Pulse":dict(bg="#101c19",text="#e5f5ee",label="#adc8be",button="#1e3731",border="#3a6155",hover="#2a5146",hoverborder="#7bdfb2",disabled="#172622",muted="#8ba79b",field="#192b25",selection="#32664f",accent="#78e5b3",heading="#b0e8cf",primary="#226748",primaryborder="#78daa9",pressed="#275b44",track="#345649",buttontext="#e5f5ee",panel="#172b24",pulse="#ffa08d"),
}
def normalize_theme(name):
    return {"Aurora Cloud":"Aurora Flow","Светлая · ЕЦТ":"ЕЦТ Classic","Неон · Violet Pulse":"Aurora Flow","Violet Pulse":"Aurora Flow"}.get(name,name if name in THEMES else "Aurora Flow")
def stylesheet(name):
    t=THEMES[normalize_theme(name)]
    return f"""
QMainWindow,QDialog,QWidget#Floating,QWidget#Content,QWidget#qt_scrollarea_viewport,QScrollArea {{background:{t['bg']};}}
QWidget {{color:{t['text']};font-family:'Segoe UI';font-size:10pt;}}
QLabel {{color:{t['label']};}}
QPushButton {{background:{t['button']};border:1px solid {t['border']};border-radius:14px;padding:8px 11px;font-weight:600;color:{t['buttontext']};}}
QPushButton:hover {{background:{t['hover']};border-color:{t['hoverborder']};}}
QPushButton:disabled {{background:{t['disabled']};color:{t['muted']};border-color:{t['track']};}}
QPushButton:checked {{background:{t['pressed']};border:2px solid {t['primaryborder']};}}
QPushButton:focus {{border:2px solid {t['hoverborder']};}}
QPushButton#primary:enabled,QPushButton#recordStart:enabled {{background:{t['primary']};border-color:{t['primaryborder']};}}
QPushButton#stopRecord:enabled {{border-color:{t['pulse']};}}
QPushButton#round {{border-radius:19px;padding:5px;}}
QFrame#recordCard {{background:{t['panel']};border:1px solid {t['border']};border-radius:16px;}}
QComboBox,QLineEdit,QTextEdit,QListWidget,QSpinBox {{background:{t['field']};color:{t['text']};border:1px solid {t['border']};border-radius:9px;padding:6px;selection-background-color:{t['selection']};}}
QComboBox QAbstractItemView,QMenu {{background:{t['field']};color:{t['text']};selection-background-color:{t['selection']};}}
QCheckBox {{spacing:8px;}}
QProgressBar {{background:{t['track']};border:0;border-radius:4px;min-height:8px;text-align:center;}}
QProgressBar::chunk {{background:{t['accent']};border-radius:4px;}}
QSlider::groove:horizontal {{background:{t['track']};height:5px;}}
QSlider::handle:horizontal {{background:{t['heading']};width:14px;margin:-5px 0;border-radius:7px;}}
QToolTip {{background:{t['field']};color:{t['text']};border:1px solid {t['border']};padding:4px;}}
"""
