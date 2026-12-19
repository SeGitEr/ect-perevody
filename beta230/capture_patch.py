from pathlib import Path
HERE=Path(__file__).resolve().parent
def once(s,a,b):
    if s.count(a)!=1:raise ValueError(f'Expected exactly one anchor: {a[:130]} (got {s.count(a)})')
    return s.replace(a,b,1)
def patch_aurora(s):
    s=once(s,'from PySide6.QtCore import QSize, QRectF, QAbstractNativeEventFilter','from PySide6.QtCore import QSize, QRect, QRectF, QAbstractNativeEventFilter')
    s=once(s,'QPainter,QColor,QPen,QPixmap,QPolygonF,QBrush','QPainter,QColor,QPen,QPixmap,QPolygonF,QBrush,QFont,QPainterPath,QImage,QTransform')
    s=once(s,'    elif name=="connect":','''    elif name=="camera":
        rect(2,7,20,14,3);line(7,7,9,4);line(9,4,15,4);line(15,4,17,7);circle(12,14,4)
    elif name=="drivebrand":
        q.setPen(Qt.PenStyle.NoPen)
        for shade,points in (("#0F9D58",[(8,2),(13,2),(5,16),(2,20),(0,15)]),("#F4B400",[(13,2),(23,19),(17,19),(8,2)]),("#4285F4",[(5,16),(21,16),(24,21),(3,21)])):
            q.setBrush(QColor(shade));poly(points)
    elif name=="connect":''')
    s=once(s,'def glyph(name,color):',(HERE/'snapshot.inc').read_text()+'\ndef glyph(name,color):')
    s=once(s,'    def compact_ui(self):','    def compact_ui(self):\n        self.drive_card_parts=[];self.shot_busy=False;self.shot_menu_open=False;self.snapshot_overlay=None\n')
    s=once(s,'        row.addStretch(1);home.addLayout(row)','''        self.snapshot_btn=QPushButton("Скриншот");self.snapshot_btn.setObjectName("snapshotAction");self.snapshot_btn.setFixedHeight(40);self.snapshot_btn.setToolTip("Снимок области или всего экрана");self.snapshot_btn.clicked.connect(self.show_snapshot_menu);row.addWidget(self.snapshot_btn)
        row.addStretch(1);home.addLayout(row)''')
    # Remove divider to keep the larger connection card within the existing compact height.
    a='''        sep=QFrame();sep.setFrameShape(QFrame.Shape.HLine);sep.setStyleSheet("color:#a6bace;");home.addWidget(sep)
        self.links_heading.setText("Google Drive");row=QHBoxLayout();row.addWidget(self.links_heading);row.addStretch(1)
        for b,ico,title in ((self.connect_btn,"connect","Подключить Google"),(self.disconnect_btn,"disconnect","Отключить Google"),(self.upload_btn,"upload","Загрузить локальную запись")):
            row.addWidget(self.icon_control(b,ico,title,35))
        home.addLayout(row)'''
    s=once(s,a,'        self.links_heading.hide();home.addWidget(self.make_drive_card())')
    s=once(s,'cloud=page();self.cloud_heading.setText("Хранилище Google");cloud.addWidget(self.cloud_heading)','cloud=page();cloud.addWidget(self.make_drive_card(True));self.cloud_heading.setText("Хранилище Google");cloud.addWidget(self.cloud_heading)')
    s=once(s,'    def switch_page(self,index):',(HERE/'methods.inc').read_text()+'\n    def switch_page(self,index):')
    s=once(s,'self.setting("theme",name);self.refresh_icons();self.sync_audio()','self.setting("theme",name);self.refresh_icons();self.refresh_drive_design();self.sync_audio()')
    s=once(s,'        for b in list(self.audio_buttons.values())+list(self.panel.buttons.values()):b.update()','        for b in list(self.audio_buttons.values())+list(self.panel.buttons.values()):b.update()\n        if hasattr(self,"snapshot_btn"):self.snapshot_btn.setEnabled(not (self.recorder or self.saving or self.starting or self.recovering or self.shot_busy))')
    s=once(s,'self.share_btn.setEnabled(ok and selected and not self.busy);self.copy_btn.setEnabled(ok and selected and not self.busy)','self.share_btn.setEnabled(ok and selected and not self.busy);self.copy_btn.setEnabled(ok and selected and not self.busy)\n        self.refresh_drive_cards()')
    s=once(s,'        if self.saving or self.recorder or self.settings_open or self.starting or self.recovering:return','        if self.saving or self.recorder or self.settings_open or self.starting or self.recovering or self.shot_busy or self.shot_menu_open:return')
    s=once(s,'        finally:self.starting=False','        finally:self.starting=False;self.refresh_icons()')
    s=once(s,'return not (self.recorder or self.saving or self.recovering or self.busy or self.settings_open or self.oauth_dialog is not None)','return not (self.recorder or self.saving or self.recovering or self.busy or self.settings_open or self.oauth_dialog is not None or self.shot_busy or self.shot_menu_open)')
    s=once(s,'    def quit_app(self):','''    def toggle_window(self):
        if not getattr(self,"shot_busy",False):super().toggle_window()
    def quit_app(self):
        if getattr(self,"shot_busy",False) or getattr(self,"shot_menu_open",False):return''')
    s=once(s,'        window.show();window.resize(700,500);app.processEvents()','        window.check_updates=lambda *args:None\n        window.show();window.resize(700,500);app.processEvents()')
    s=once(s,'            cases.append(name)','''            assert window.connect_btn.isVisible() and window.connect_btn.isEnabled() and window.connect_btn.text()=="Войти в Google Drive"
            assert window.snapshot_btn.isVisible() and window.snapshot_btn.text()=="Скриншот" and not window.snapshot_btn.icon().isNull()
            cases.append(name)''')
    s=once(s,'        old_value=window.config["mic_enabled"]','''        window.switch_page(1);app.processEvents();assert window.cloud_signin.isVisible() and window.cloud_signin.text()=="Войти в Google Drive"
        original_login=window.connect_drive;login_calls=[];window.connect_drive=lambda:login_calls.append(True)
        window.cloud_signin.click();assert login_calls==[True] and window.pages.currentIndex()==0;window.connect_drive=original_login
        connected=window.drive.connected;window.drive.connected=lambda:True;window.refresh_drive_cards();assert window.connect_btn.isHidden() and window.upload_btn.isVisible()
        window.drive.connected=connected;window.refresh_drive_cards()
        dlg=window.make_snapshot_dialog();dlg.show();app.processEvents();assert dlg.grab().save(str(Path(path).with_name("capture-preview.png")));dlg.close()
        screen=app.primaryScreen();assert screen is not None
        queue_before=len(window.pending_upload.items)
        def wait_until(fn):
            for _ in range(150):
                app.processEvents()
                if fn():return True
                time.sleep(.025)
            return False
        # A known fixture verifies native PNG persistence and exact selected pixels in CI,
        # independent of whether the Windows runner exposes a real interactive desktop.
        pix=QPixmap(320,240);pix.fill(QColor("#29bca0"))
        window._start_snapshot("full",screen);window._finish_snapshot(pix)
        shot1=window.last_screenshot_path;assert shot1.is_file() and QPixmap(str(shot1)).size()==QSize(320,240) and window.isVisible()
        # Real desktop capture is attempted separately; headless hosted runners may not expose it.
        real_pix=screen.grabWindow(0);real_capture=not real_pix.isNull()
        window._start_snapshot("area",screen);overlay=SnapshotOverlay(screen,pix);window.snapshot_overlay=overlay;overlay.finished.connect(window._finish_snapshot);overlay.open_selection();app.processEvents()
        r=QRect(10,10,80,60);expected=screenshot_box(320,240,overlay.width(),overlay.height(),10,10,90,70);overlay.select_rect(r);assert window.last_screenshot_path is None;overlay.save_selection()
        shot2=window.last_screenshot_path;assert shot2.is_file() and shot2!=shot1 and QPixmap(str(shot2)).size()==QSize(expected[2],expected[3])
        window._start_snapshot("area",screen);overlay=SnapshotOverlay(screen,pix);window.snapshot_overlay=overlay;overlay.finished.connect(window._finish_snapshot);overlay.open_selection();overlay.finish(None)
        assert not window.shot_busy and window.last_screenshot_path is None and window.isVisible() and len(list(shot1.parent.glob("*.png")))==2 and len(window.pending_upload.items)==queue_before
        old_value=window.config["mic_enabled"]''')
    s=once(s,'"panel_orientation":True}', '"panel_orientation":True,"drive_cta":True,"snapshot_png":True,"snapshot_area":True,"snapshot_cancel":True,"desktop_capture_available":real_capture}')
    # Delayed callback may run after a finished/cancelled shot. Each capture owns a unique token.
    s=once(s,'QTimer.singleShot(280,lambda:self._capture_snapshot(mode,screen))','token=object();self._shot_token=token;QTimer.singleShot(280,lambda:self._capture_snapshot(mode,screen) if self.shot_busy and self._shot_token is token else None)')
    compile(s,'aurora.py','exec')
    return s
def patch_theme(s):
    s=once(s,'    return f"""','    cta_text="#17382D" if normalize_theme(name)=="Midnight Glass" else "#FFFFFF"\n    return f"""')
    s=once(s,'QProgressBar {{background:', '''QFrame#driveCard {{background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {t['field']},stop:1 {t['panel']});border:1px solid {t['border']};border-radius:13px;}}
QLabel#driveTitle {{font-weight:700;color:{t['text']};font-size:13px;}}
QPushButton#driveSignin {{background:{t['primary']};color:{cta_text};border:1px solid {t['primaryborder']};border-radius:9px;padding:8px 13px;font-weight:700;}}
QPushButton#driveSignin:hover {{background:{t['button']};color:{cta_text};border-color:{t['hoverborder']};}}
QPushButton#driveSignin:disabled {{background:{t['disabled']};color:{t['muted']};border-color:{t['track']};}}
QPushButton#snapshotAction {{background:{t['panel']};border-color:{t['primaryborder']};color:{t['text']};padding:4px 8px;}}
QPushButton#snapshotAction:hover {{background:{t['pressed']};}}
QPushButton#snapshotAction:disabled {{background:{t['disabled']};color:{t['muted']};border-color:{t['track']};}}
QProgressBar {{background:''')
    compile(s,'themes.py','exec');return s
