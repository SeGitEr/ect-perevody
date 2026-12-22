    def primary_region(self):
        try:
            displays=recording_displays()
            return next((d[1] for d in displays if d[3]),displays[0][1])
        except Exception:return super().primary_region()
    def pick_region(self):
        self.choose_record_display("area")
    def full_screen(self):
        self.choose_record_display("full")
    def choose_record_display(self,mode):
        if self.shutdown_requested or self.recorder or self.saving or self.starting or self.recovering or self.settings_open or self.shot_busy or self.shot_menu_open or getattr(self,"record_display_busy",False):return
        self.record_display_busy=True
        try:
            displays=recording_displays()
            if len(displays)==1:chosen=displays[0]
            else:
                dlg=RecordMonitorDialog(self,displays,mode)
                try:chosen=dlg.chosen if dlg.exec()==QDialog.DialogCode.Accepted else None
                finally:dlg.deleteLater()
            if chosen is None:return
            screen,bounds,number,_=chosen
            if mode=="full":self.apply_record_display(chosen,bounds,True);return
            self._record_area_pending=True
            # Reuse the screenshot compositor delay, but never save or upload the preview.
            self._record_area_visible=self.isVisible();self._record_area_state=self.windowState()
            self.hide();self.panel.hide()
            QTimer.singleShot(280,lambda:self.open_record_area(chosen))
        except Exception as exc:QMessageBox.warning(self,"Выбор монитора",str(exc))
        finally:
            if not getattr(self,"_record_area_pending",False):self.record_display_busy=False
    def open_record_area(self,chosen):
        try:
            screen,bounds,number,_=chosen
            if self.shutdown_requested or chosen not in recording_displays():raise RuntimeError("Конфигурация мониторов изменилась. Выберите экран заново.")
            pix=display_pixmap(bounds)
            overlay=RecordingAreaOverlay(screen,bounds,pix);self.record_area_overlay=overlay
            overlay.finished.connect(lambda region:self.finish_record_area(chosen,region));overlay.open_selection()
        except Exception as exc:self.finish_record_area(chosen,None,str(exc))
    def finish_record_area(self,chosen,region,error=None):
        if not getattr(self,"_record_area_pending",False):return
        overlay=getattr(self,"record_area_overlay",None);self.record_area_overlay=None
        if overlay is not None:overlay.deleteLater()
        self._record_area_pending=False;self.record_display_busy=False
        if self._record_area_visible:self.setWindowState(self._record_area_state);self.show();self.raise_();self.activateWindow()
        if region is not None:self.apply_record_display(chosen,region,False)
        elif error:QMessageBox.warning(self,"Запись области",error)
        else:self.status.setText("Выбор области отменён.")
    def apply_record_display(self,chosen,region,full):
        screen,bounds,number,_=chosen
        self.record_display=(screen.name(),bounds);self.region=region
        self.status.setText(f"● Монитор {number} · "+("весь экран" if full else "область")+f" · {region[2]} × {region[3]}")
    def validate_record_display(self):
        displays=recording_displays()
        chosen=getattr(self,"record_display",None)
        if chosen is None:
            self.region=next((d[1] for d in displays if d[3]),displays[0][1]);return True
        if not any((d[0].name(),d[1])==chosen for d in displays):
            self.status.setText("Монитор изменился. Выберите экран или область заново.")
            QMessageBox.warning(self,"Запись","Выбранный монитор отключён или изменил разрешение. Выберите его заново.")
            return False
        return True
