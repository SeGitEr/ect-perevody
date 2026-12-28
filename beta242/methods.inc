    def open_legacy_notes(self):
        super().open_notes()
    def open_notes(self,video=None):
        # A clicked(bool) argument is not a file. Legacy content is untouched.
        if not isinstance(video,(str,Path)):
            video=self.recorder.final_path if self.recorder and getattr(self.recorder,"final_path",None) else None
        path=journal_path(video);title=Path(video).name if video else "Личный блокнот"
        if not hasattr(self,"note_windows"):self.note_windows={}
        key=str(path.resolve())
        if key in self.note_windows:
            old_window=self.note_windows[key];old_window.show();old_window.raise_();old_window.activateWindow();return
        try:dlg=SmartNotebook(self,path,title)
        except (OSError,ValueError) as e:QMessageBox.warning(self,"Блокнот","Не удалось прочитать заметки. Исходный файл не изменён. "+str(e));return
        self.note_windows[key]=dlg
        def closed(*_):
            self.note_windows.pop(key,None);dlg.deleteLater()
        dlg.finished.connect(closed);dlg.show();dlg.raise_();dlg.activateWindow()
    def add_marker(self,label=""):
        rec=self.recorder
        if not rec or self.saving or not getattr(rec,"final_path",None):return
        sec=max(0,int((self._pause_start or time.monotonic())-self._active_start-self._paused_elapsed))
        path=journal_path(rec.final_path);window=getattr(self,"note_windows",{}).get(str(path.resolve()))
        try:
            if window and not window.flush():return
            append_marker(path,sec,label)
            if window:window.update_markers();window.marker_label.clear()
            self.status.setText("Метка добавлена · "+marker_time(sec))
        except (OSError,ValueError) as exc:self.status.setText("Не удалось сохранить метку: "+str(exc))
    def has_stop_hotkey(self):
        return any(title in ("Стоп","Старт / стоп") for _,title,_ in self.hotkey_actions.values())
    def studio_state(self):
        if not hasattr(self,"record_caption"):return
        text="Сохранение видео…" if self.saving else "Пауза" if self.recorder and self.recorder.paused else "Идёт запись" if self.recorder else "Готов к записи"
        self.record_caption.setText(text)
        if hasattr(self,"marker_btn"):self.marker_btn.setEnabled(bool(self.recorder and not self.saving))
