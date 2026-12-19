from pathlib import Path
from drive_patch import once
HERE=Path(__file__).resolve().parent

def patch_app(s):
    s=once(s,'QTransform,QLinearGradient','QTransform,QLinearGradient,QConicalGradient')
    s=once(s,'def set_icon(button,name,theme):',(HERE/'design.inc').read_text(encoding="utf-8")+'\ndef set_icon(button,name,theme):')
    s=once(s,'    icon=QIcon();icon.addPixmap(glyph(name,col),QIcon.Mode.Normal);icon.addPixmap(glyph(name,t["muted"]),QIcon.Mode.Disabled)\n    button.setIcon(icon);button.setIconSize(QSize(27,27) if button.width()>=40 else QSize(23,23))','''    low=bool(button.property("low_render"))
    icon=QIcon();icon.addPixmap(glyph(name,col) if low else depth_glyph(name,col,theme),QIcon.Mode.Normal);icon.addPixmap(glyph(name,t["muted"]),QIcon.Mode.Disabled)
    button.setIcon(icon);button.setIconSize(QSize(27,27) if low and button.width()>=40 else QSize(23,23) if low else QSize(36,36) if button.width()>=40 else QSize(29,29))''')
    s=once(s,'key=(name,col.name())\n        if key not in self._glyph_cache:self._glyph_cache={key:glyph(name,col.name())}', '''key=(name,col.name(),normalize_theme(self.owner.config.get("theme")),hd_enabled(self.owner))
        if key not in self._glyph_cache:self._glyph_cache={key:depth_glyph(name,col.name(),self.owner.config.get("theme")) if hd_enabled(self.owner) else glyph(name,col.name())}''')
    s=once(s,'self._icon_buttons=[]\n        self.audio_label.hide()','''self._icon_buttons=[];self._ribbon_frames=[];self._button_halos=[];self.visual_phase=0.
        self.visual_timer=QTimer(self);self.visual_timer.setInterval(80);self.visual_timer.timeout.connect(self.visual_tick)
        self.audio_label.hide()''')
    s=once(s,'self._icon_buttons.append((button,ico,title,title));return button','''self._icon_buttons.append((button,ico,title,title));self._button_halos.append(ButtonHalo(button,self));return button''')
    s=once(s,'top=QHBoxLayout();brand=QLabel("ЕЦТ Переводы");brand.setObjectName("brand");top.addWidget(brand);top.addStretch(1)','''top=QHBoxLayout();self.festive_mark=FestiveMark(self);top.addWidget(self.festive_mark);self.festive_mark.hide()
        brand=QLabel("ЕЦТ Переводы");brand.setObjectName("brand");top.addWidget(brand);top.addStretch(1)
        self.render_btn=QPushButton("HD");self.render_btn.setFixedSize(48,33);self.render_btn.setToolTip("Переключить оформление: HD / слабый ПК");self.render_btn.clicked.connect(lambda:self.set_low_mode(not self.config.get("low_mode",False)));top.addWidget(self.render_btn)''')
    s=once(s,'home=page();strip=QFrame();strip.setObjectName("topStrip")','home=page();strip=RibbonFrame(self);self._ribbon_frames.append(strip);strip.setObjectName("topStrip")')
    # The action row shrinks at small Windows scales. Move the free-standing label to its tooltip instead.
    s=once(s,'self.snapshot_btn=QPushButton("Скриншот");self.snapshot_btn.setObjectName("snapshotAction");self.snapshot_btn.setFixedHeight(40);self.snapshot_btn.setToolTip("Снимок области или всего экрана");self.snapshot_btn.clicked.connect(self.show_snapshot_menu);row.addWidget(self.snapshot_btn)','''self.snapshot_btn=QPushButton("Скриншот");self.snapshot_btn.setObjectName("snapshotAction");self.snapshot_btn.setFixedHeight(40);self.snapshot_btn.setToolTip("Снимок области или всего экрана");self.snapshot_btn.clicked.connect(self.show_snapshot_menu);row.addWidget(self.snapshot_btn);self._button_halos.append(ButtonHalo(self.snapshot_btn,self))''')
    s=once(s,'box=QFrame();box.setObjectName("driveCard")','box=RibbonFrame(self);self._ribbon_frames.append(box);box.setObjectName("driveCard")')
    s=once(s,'row=QHBoxLayout();row.addWidget(self.animation_box);row.addWidget(self.low_box);prefs.addLayout(row)','''row=QHBoxLayout();row.addWidget(QLabel("Режим интерфейса"));self.render_mode=QComboBox();self.render_mode.setObjectName("renderMode");self.render_mode.addItems(["HD-клиент","Слабый ПК"]);self.render_mode.setCurrentIndex(int(bool(self.config.get("low_mode"))));self.render_mode.currentIndexChanged.connect(lambda i:self.set_low_mode(bool(i)));row.addWidget(self.render_mode,1);prefs.addLayout(row)
        self.low_box.hide();prefs.addWidget(self.animation_box)
        render_hint=QLabel("HD: объёмные иконки и мягкие эффекты. Слабый ПК: статичные иконки, без анимаций. Качество видео задаётся отдельно.");render_hint.setWordWrap(True);prefs.addWidget(render_hint)''')
    s=once(s,'self.setting("theme",name);self.refresh_icons();self.refresh_drive_design();self.sync_audio()','self.setting("theme",name);self.apply_visual_mode();self.refresh_icons();self.refresh_drive_design();self.sync_audio()')
    s=once(s,'        set_icon(self.snapshot_btn,"camera",self.config["theme"])','        self.snapshot_btn.setProperty("low_render",not hd_enabled(self));set_icon(self.snapshot_btn,"camera",self.config["theme"])')
    s=once(s,'        for btn,ico,title,tip in self._icon_buttons:\n','        for btn,ico,title,tip in self._icon_buttons:\n            btn.setProperty("low_render",not hd_enabled(self))\n')
    s=once(s,'self.config.get("animations",True))\n    def pulse_tick','self.config.get("animations",True) and hd_enabled(self))\n    def pulse_tick')
    # Keep panel icons in the same rendering mode.
    s=once(s,'(self.panel.rotate,"rotate")):set_icon(btn,ico,name)','(self.panel.rotate,"rotate")):btn.setProperty("low_render",not hd_enabled(self));set_icon(btn,ico,name)')
    a=s.index('    def set_low_mode(self,value):')
    b=s.index('    def refresh_disk(self):',a)
    s=s[:a]+'''    def apply_visual_mode(self):
        if not hasattr(self,"visual_timer"):return
        enabled=hd_enabled(self);theme=normalize_theme(self.config.get("theme"))
        if hasattr(self,"render_btn"):
            self.render_btn.setText("HD" if enabled else "ECO")
            self.render_btn.setToolTip("HD-клиент · нажмите для режима слабого ПК" if enabled else "Слабый ПК · нажмите для HD-клиента")
        if hasattr(self,"render_mode"):
            self.render_mode.blockSignals(True);self.render_mode.setCurrentIndex(0 if enabled else 1);self.render_mode.blockSignals(False)
        if hasattr(self,"festive_mark"):self.festive_mark.setVisible(theme=="Christmas Glow")
        if enabled:
            self.visual_timer.start()
            if hasattr(self,"support_btn"):self.support_btn.clock.start()
        else:
            self.visual_timer.stop()
            if hasattr(self,"support_btn"):self.support_btn.clock.stop();self.support_btn.update()
            for halo in self._button_halos:halo.hide()
        for frame in self._ribbon_frames:frame.update()
        if hasattr(self,"festive_mark"):self.festive_mark.update()
    def visual_tick(self):
        if not hd_enabled(self) or not self.isVisible() or self.isMinimized():return
        self.visual_phase=(self.visual_phase+4.0)%360
        theme=normalize_theme(self.config.get("theme"))
        if theme in ("Neon Ribbon","Christmas Glow"):
            for frame in self._ribbon_frames:
                if frame.isVisible():frame.update()
        if theme=="Christmas Glow" and self.festive_mark.isVisible():self.festive_mark.update()
        for halo in self._button_halos:
            button=halo.button
            active=button.isVisible() and button.isEnabled() and (button.underMouse() or button.isDown() or (button.isCheckable() and button.isChecked()) or (button is self.stop_btn and bool(self.recorder)))
            if active:halo.setGeometry(button.rect());halo.show();halo.raise_();halo.update()
            elif halo.isVisible():halo.hide()
    def set_low_mode(self,value):
        self.setting("low_mode",bool(value))
        if hasattr(self,"low_box"):
            self.low_box.blockSignals(True);self.low_box.setChecked(bool(value));self.low_box.blockSignals(False)
        self.apply_visual_mode();self.refresh_icons();self.refresh_drive_design();self.sync_audio()
        if self.recorder:self.pulse_timer.setInterval(450 if value else 80)
'''+s[b:]
    s=once(s,'if self.isVisible() and not getattr(self.owner,"config",{}).get("low_mode",False):self.phase','if self.isVisible() and hd_enabled(self.owner) and getattr(self.owner,"config",{}).get("animations",True):self.phase')
    a=s.index('    def open_library(self):')
    b=s.index('    def start_tour(self):',a)
    s=s[:a]+(HERE/'library.inc').read_text(encoding="utf-8")+'\n'+s[b:]
    s=once(s,'for f in records:self.cloud_records.addItem(f.get("name",f["id"]),f["id"])','for f in records:self.cloud_records.addItem(("["+f.get("channel","TEST")+"] ")+f.get("name",f["id"]),f["id"])')
    s=once(s,'self.cloud_records.insertItem(0,result["name"],result["id"])','self.cloud_records.insertItem(0,"[TEST] "+result["name"],result["id"])')
    s=once(s,'Облачных записей нет.','В доступных папках ЕЦТ записей нет.')
    s=once(s,'Автоочистка Drive: хранить записи 3 дня','Автоочистка TEST: хранить записи 3 дня')
    s=once(s,"self.drive.get_share_link(file_id,enable=False)","self.drive.get_share_link(file_id,enable=False,include_library=True)")
    s=once(s,"self.drive.get_share_link(file_id,enable=True)","self.drive.get_share_link(file_id,enable=True,include_library=True)")
    # More accurate contour transforms, explicit alpha mask for smooth antialiased edge.
    s=once(s,'self.points=[QPoint(r.x()+round((p.x()-a.x())*r.width()/max(1,a.width())),r.y()+round((p.y()-a.y())*r.height()/max(1,a.height()))) for p in self.original_points]','self.points=[QPoint(r.x()+round((p.x()-a.x())*max(1,r.width()-1)/max(1,a.width()-1)),r.y()+round((p.y()-a.y())*max(1,r.height()-1)/max(1,a.height()-1))) for p in self.original_points]')
    s=once(s,'p.setClipPath(transform.map(self.path()));p.drawPixmap(0,0,pix);p.end();pix=QPixmap.fromImage(out)','''p.drawPixmap(0,0,pix);p.end()
            mask=QImage(w,h,QImage.Format.Format_ARGB32_Premultiplied);mask.fill(Qt.GlobalColor.transparent)
            mp=QPainter(mask);mp.setRenderHint(QPainter.RenderHint.Antialiasing);mp.setBrush(QColor("white"));mp.setPen(Qt.PenStyle.NoPen);mp.drawPath(transform.map(self.path()));mp.end()
            p=QPainter(out);p.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn);p.drawImage(0,0,mask);p.end();pix=QPixmap.fromImage(out)''')
    s=once(s,'self.selection=QPolygonF([QPointF(p) for p in self.points]).boundingRect().toAlignedRect()','self.selection=QPolygonF([QPointF(p) for p in self.points]).boundingRect().toAlignedRect().adjusted(0,0,1,1).intersected(self.rect())')
    s=once(s,'for shade,points in (("#0F9D58",[(8,2),(13,2),(5,16),(2,20),(0,15)]),("#F4B400",[(13,2),(23,19),(17,19),(8,2)]),("#4285F4",[(5,16),(21,16),(24,21),(3,21)])):','for shade,points in (("#0F9D58",[(8,2),(14,2),(5.5,17),(2.5,22),(0,17)]),("#F4B400",[(8,2),(14,2),(24,19),(18,19)]),("#4285F4",[(5.5,17),(22.5,17),(24,19),(21,22),(2.5,22)])):')
    # Keep guide outline within the visible scroll area and avoid the clipped floating arrow.
    s=once(s,'page,target,title,desc=steps[index[0]];self.switch_page(page);QApplication.processEvents()','page,target,title,desc=steps[index[0]];self.switch_page(page);self.page_scrollers[page].ensureWidgetVisible(target,12,12);QApplication.processEvents()')
    s=once(s,'arrow.move(max(0,pos.x()-27),pos.y());arrow.show();arrow.raise_()','''arrow.setText("➜" if pos.x()>=34 else "⬆");arrow.adjustSize()
            arrow.move(pos.x()-arrow.width()-7 if pos.x()>=34 else pos.x()+target.width()//2-arrow.width()//2,max(4,pos.y()+(target.height()-arrow.height())//2 if pos.x()>=34 else pos.y()+target.height()+8));arrow.show();arrow.raise_()''')
    s=once(s,'dlg.adjustSize();screen=(self.screen() or QApplication.primaryScreen()).availableGeometry();origin=target.mapToGlobal(QPoint(0,target.height()+12))','dlg.adjustSize();screen=(target.screen() or self.screen() or QApplication.primaryScreen()).availableGeometry();origin=target.mapToGlobal(QPoint(0,target.height()+16))')
    s=once(s,'dlg.move(x,y)\n        def advance():','dlg.move(x,max(screen.top(),min(y,screen.bottom()-dlg.height()+1)))\n        def advance():')
    # New runtime visual tests; retain recording, capture, hotkey, and footer assertions.
    s=once(s,'            cases.append(name)\n        window.theme_combo.setCurrentText("Aurora Flow")','''            assert window.festive_mark.isVisible()==(name=="Christmas Glow")
            if name in ("Neon Ribbon","Christmas Glow","Emerald Depth"):
                window.visual_tick();app.processEvents();assert window.grab().save(str(Path(path).with_name({"Neon Ribbon":"neon-preview.png","Christmas Glow":"christmas-preview.png","Emerald Depth":"emerald-preview.png"}[name])))
            cases.append(name)
        window.set_low_mode(True);assert not window.visual_timer.isActive() and not window.support_btn.clock.isActive()
        assert window.render_btn.text()=="ECO" and window.start_btn.property("low_render")
        window.set_low_mode(False);assert window.visual_timer.isActive() and window.support_btn.clock.isActive() and window.render_btn.text()=="HD"
        window.theme_combo.setCurrentText("Aurora Flow")''')
    s=once(s,'        assert window.library_btn.isVisible()\n        window._start_snapshot("ellipse",screen);','''        assert window.library_btn.isVisible()
        library_errors=[]
        def library_probe():
            modal=app.activeModalWidget()
            try:
                assert modal is not None
                channel=modal.findChild(QComboBox,"libraryChannel");listing=modal.findChild(QListWidget,"libraryList")
                assert listing.count()==2
                channel.setCurrentIndex(1);assert listing.count()==1 and listing.currentItem().data(Qt.ItemDataRole.UserRole)=="stable-fixture"
                assert modal.findChild(QPushButton,"libraryPick").isEnabled()
                modal.findChild(QPushButton,"libraryPick").click()
            except BaseException as e:
                library_errors.append(repr(e))
                if modal:modal.reject()
        QTimer.singleShot(100,library_probe)
        window.show_library({"account":"fixture@example.test","records":[{"id":"beta-fixture","name":"Beta.mp4","channel":"TEST"},{"id":"stable-fixture","name":"Stable.mp4","channel":"Основная"}]})
        assert not library_errors and window.cloud_records.currentData()=="stable-fixture",library_errors
        window.cloud_records.clear()
        window._start_snapshot("ellipse",screen);''')
    s=once(s,'"desktop_capture_available":real_capture}', '"desktop_capture_available":real_capture,"render_modes":True,"festive":True,"library_filter":True}')
    compile(s,'aurora.py','exec')
    return s
