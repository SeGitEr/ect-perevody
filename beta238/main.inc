    def remember_record_target(self):
        self.record_target_needs_selection=False
        layout=getattr(self,"record_area_layout",None)
        target={"version":1,"mode":"area" if layout is not None else "full","region":self.region}
        if layout is not None:target["layout"]=layout
        try:write_record_target(record_target_path(),target)
        except (OSError,ValueError) as exc:
            self.status.setText(self.status.text()+" · Не удалось сохранить область для следующего запуска.")
    def restore_record_target(self):
        try:target=read_record_target(record_target_path())
        except (OSError,ValueError):
            self.record_target_needs_selection=True
            self.status.setText("Сохранённая область недоступна. Выберите область или экран заново.")
            return
        if target is None:return
        self.region=target["region"]
        self.record_area_layout=target.get("layout")
        self.record_display=self.region if target["mode"]=="full" else None
        # Keep the saved target even if monitor enumeration fails. The existing
        # validate_record_display checks it before each recording and never
        # silently selects the primary monitor for a remembered area.
        try:valid=record_target_matches(target,recording_displays())
        except Exception:valid=False
        if valid:
            title="Область восстановлена" if target["mode"]=="area" else "Весь экран восстановлен"
            self.status.setText(f"● {title} · {self.region[2]} × {self.region[3]}")
        else:self.status.setText("Сохранённая область: проверьте расположение мониторов или выберите заново.")
