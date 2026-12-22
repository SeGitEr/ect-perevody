    def can_select_record_region(self):
        return not (self.shutdown_requested or self.recorder or self.saving or self.starting or self.recovering or self.settings_open or self.shot_busy or self.shot_menu_open or getattr(self,"record_display_busy",False))
    def pick_region(self):
        if not self.can_select_record_region():return
        self.record_display_busy=True;self._record_area_pending=True
        self._record_area_visible=self.isVisible();self._record_area_state=self.windowState()
        self.hide();self.panel.hide()
        QTimer.singleShot(280,self.open_record_area)
    def full_screen(self):
        if not self.can_select_record_region():return
        self.record_display_busy=True
        try:
            displays=recording_displays()
            if len(displays)==1:chosen=displays[0]
            else:
                dlg=RecordMonitorDialog(self,displays,"full")
                try:chosen=dlg.chosen if dlg.exec()==QDialog.DialogCode.Accepted else None
                finally:dlg.deleteLater()
            if chosen is None:return
            screen,bounds,number,_=chosen
            self.record_area_layout=None;self.record_display=bounds;self.region=bounds
            self.status.setText(f"● Монитор {number} · весь экран · {bounds[2]} × {bounds[3]}")
        except Exception as exc:QMessageBox.warning(self,"Выбор монитора",str(exc))
        finally:self.record_display_busy=False
    def open_record_area(self):
        try:
            if self.shutdown_requested:raise RuntimeError("Выбор области отменён.")
            session=DesktopRegionSession(recording_displays(),self);self.record_area_overlay=session
            session.finished.connect(self.finish_record_area);session.start()
        except Exception as exc:
            session=getattr(self,"record_area_overlay",None)
            if session is not None:session.end(None,str(exc))
            else:self.finish_record_area(None,str(exc))
    def finish_record_area(self,region,error=None):
        if not getattr(self,"_record_area_pending",False):return
        session=getattr(self,"record_area_overlay",None);self.record_area_overlay=None
        if region is not None and session is not None:
            self.record_area_layout=session.layout;self.record_display=None;self.region=region
            self.status.setText(f"● Область · {region[2]} × {region[3]}")
        if session is not None:session.deleteLater()
        self._record_area_pending=False;self.record_display_busy=False
        if self._record_area_visible:self.setWindowState(self._record_area_state);self.show();self.raise_();self.activateWindow()
        if error:QMessageBox.warning(self,"Запись области",error)
        elif region is None:self.status.setText("Выбор области отменён.")
    def validate_record_display(self):
        displays=recording_displays()
        layout=getattr(self,"record_area_layout",None)
        if layout is not None:
            if tuple(sorted(d[1] for d in displays))==layout:return True
            QMessageBox.warning(self,"Запись","Расположение мониторов изменилось. Выделите область заново.");return False
        chosen=getattr(self,"record_display",None)
        if chosen is None:
            self.region=next((d[1] for d in displays if d[3]),displays[0][1]);return True
        if not any(d[1]==chosen for d in displays):
            self.status.setText("Монитор изменился. Выберите экран или область заново.")
            QMessageBox.warning(self,"Запись","Выбранный монитор отключён или изменил разрешение. Выберите его заново.")
            return False
        return True

