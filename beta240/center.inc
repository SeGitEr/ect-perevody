    def show_uploads(self):
        dlg=QDialog(self);dlg.setWindowTitle('Центр загрузок');dlg.resize(660,410);layout=QVBoxLayout(dlg)
        summary=QLabel();summary.setWordWrap(True);layout.addWidget(summary)
        quota=QLabel();quota.setWordWrap(True);layout.addWidget(quota)
        bar=QProgressBar();layout.addWidget(bar);items=QListWidget();layout.addWidget(items)
        history=QLabel();history.setWordWrap(True);layout.addWidget(history)
        row=QHBoxLayout();pause=QPushButton('Пауза');resume=QPushButton('Продолжить');remove=QPushButton('Убрать из очереди');retry=QPushButton('Повторить');
        for b in (pause,resume,remove,retry):row.addWidget(b)
        layout.addLayout(row)
        def selected():
            cur=items.currentItem();path=cur.data(Qt.ItemDataRole.UserRole) if cur else None
            return next((x for x in self.pending_upload.items if x['path']==path),None)
        def buttons():
            item=selected();active=item is self.active_upload and item is not None
            pause.setEnabled(bool(item and not item.get('paused')));resume.setEnabled(bool(item and item.get('paused') and not active));remove.setEnabled(bool(item and not active));retry.setEnabled(not self.busy)
        def refresh():
            old_item=selected();path=old_item['path'] if old_item else None;items.clear();summary.setText(self.cloud_status.text());quota.setText(self.quota_label.text())
            bar.setVisible(bool(self.active_upload));bar.setRange(0,self.upload_progress.maximum());bar.setValue(self.upload_progress.value());bar.setFormat(self.upload_progress.format())
            for item in self.pending_upload.items:
                state='Пауза' if item.get('paused') else 'Загружается' if item is self.active_upload else 'Ожидание повтора' if item.get('last_error') else 'В очереди'
                if item.get('error_kind')=='missing':state='Файл недоступен'
                elif item.get('automatic') and not self.auto_upload.isChecked() and item is not self.active_upload and not item.get('paused'):state='Автозагрузка выключена'
                entry=QListWidgetItem(Path(item['path']).name+' · '+state);entry.setData(Qt.ItemDataRole.UserRole,item['path']);entry.setToolTip(str(item.get('last_error',''))[:350]);items.addItem(entry)
                if path==item['path']:items.setCurrentItem(entry)
            if not self.pending_upload.items:items.addItem('Очередь пуста')
            recent=getattr(self,'recent_upload',None);history.setText('Последняя успешная загрузка: '+recent if recent else '')
            buttons()
        def change(value):
            item=selected()
            if not item:return
            try:
                self.pending_upload.pause(item,value)
                if value and item is self.active_upload and self.upload_cancel:self.upload_cancel.set()
                if not value:self.cloud_tick()
                refresh()
            except OSError:self.cloud_status_update('Не удалось сохранить очередь.')
        def discard():
            item=selected()
            if not item or item is self.active_upload:return
            if QMessageBox.question(dlg,'Очередь','Убрать эту запись из очереди? Файл на компьютере и в Google Drive не удаляется.')==QMessageBox.Yes:
                try:self.pending_upload.remove(item);self.refresh_cloud();refresh()
                except OSError:self.cloud_status_update('Не удалось сохранить очередь.')
        items.currentItemChanged.connect(lambda *_:buttons());pause.clicked.connect(lambda:change(True));resume.clicked.connect(lambda:change(False));remove.clicked.connect(discard);retry.clicked.connect(self.retry_uploads)
        timer=QTimer(dlg);timer.timeout.connect(refresh);timer.start(1000);refresh();dlg.exec();timer.stop()
