    def show_history(self):
        # One library, usable offline; cloud actions keep the existing access checks.
        if getattr(self,"library_open",False) or self.recorder or self.saving:return
        dlg=QDialog(self);dlg.setWindowTitle("Единая библиотека видео");dlg.resize(720,520);dlg.setMinimumSize(500,400)
        lay=QVBoxLayout(dlg);lay.setContentsMargins(16,14,16,14);lay.setSpacing(8)
        row=QHBoxLayout();title=QLabel("Библиотека видео");title.setStyleSheet("font-size:21px;font-weight:700;");row.addWidget(title,1)
        refresh=QPushButton("Обновить");row.addWidget(refresh);lay.addLayout(row)
        row=QHBoxLayout();source=QComboBox();source.setObjectName("unifiedSource");source.addItems(["Все","На компьютере","Google Drive"]);row.addWidget(source)
        search=QLineEdit();search.setPlaceholderText("Поиск по названию или дате");search.setObjectName("unifiedSearch");row.addWidget(search,1);lay.addLayout(row)
        listing=QListWidget();listing.setObjectName("unifiedList");listing.setWordWrap(True);lay.addWidget(listing,1)
        hint=QLabel();hint.setWordWrap(True);lay.addWidget(hint)
        row=QHBoxLayout()
        play=QPushButton("Открыть");play.setObjectName("unifiedPlay")
        trim=QPushButton("Обрезать");trim.setObjectName("unifiedTrim")
        upload=QPushButton("Загрузить");upload.setObjectName("unifiedUpload")
        copy=QPushButton("Копировать ссылку");copy.setObjectName("unifiedCopy")
        for b in (play,trim,upload,copy):row.addWidget(b)
        lay.addLayout(row)
        row=QHBoxLayout();folder=QPushButton("Папка записей");folder.clicked.connect(self.open_files);row.addWidget(folder)
        row.addStretch(1);close=QPushButton("Закрыть");close.clicked.connect(dlg.reject);row.addWidget(close);lay.addLayout(row)
        alive=True;pending=False;action=None
        def cloud_rows():
            return [("cloud",self.cloud_records.itemText(i),str(self.cloud_records.itemData(i))) for i in range(self.cloud_records.count()) if self.cloud_records.itemData(i)]
        def selected():
            item=listing.currentItem()
            return item.data(Qt.ItemDataRole.UserRole) if item else None
        def buttons(*_):
            v=selected();local=bool(v and v[0]=="local");cloud=bool(v and v[0]=="cloud")
            play.setEnabled(local or cloud);trim.setEnabled(local);upload.setEnabled(local and not self.busy and self.drive.connected());copy.setEnabled(cloud and self.drive.connected() and not self.busy)
        def fill(*_):
            prev=selected();listing.clear();query=search.text().casefold();rows=[]
            if source.currentIndex()!=2:rows.extend(("local",p.name,str(p)) for p in local_recordings(self.config["folder"]))
            if source.currentIndex()!=1 and self.drive.connected():rows.extend(cloud_rows())
            rows.sort(key=lambda x:re.sub(r"^\[[^]]+\] ","",x[1]).casefold(),reverse=True)
            for entry in rows:
                kind,name,value=entry
                if query not in name.casefold():continue
                item=QListWidgetItem(name+"\n"+("На компьютере" if kind=="local" else "Google Drive"));item.setData(Qt.ItemDataRole.UserRole,[kind,value]);listing.addItem(item)
                if [kind,value]==prev:listing.setCurrentItem(item)
            if listing.count() and listing.currentItem() is None:listing.setCurrentRow(0)
            hint.setText("Выберите видео. Локальные и облачные файлы показаны отдельно." if listing.count() else "Нет записей по выбранному фильтру.")
            if not self.drive.connected():hint.setText(hint.text()+" Google Drive не подключён; локальные файлы доступны.")
            elif pending:hint.setText("Обновляем облачные записи…")
            buttons()
        def choose(which):
            nonlocal action
            item=selected()
            if item:action=(which,item[0],item[1]);dlg.accept()
        def reload():
            nonlocal pending
            if pending:return
            if not self.drive.connected() or self.busy:fill();return
            pending=True;refresh.setEnabled(False);fill()
            def loaded(data):
                nonlocal pending
                self.set_records(data)
                pending=False
                if alive:refresh.setEnabled(True);fill()
            if not self.work(self.drive.recordings,loaded):pending=False;refresh.setEnabled(True);fill()
        def poll():
            nonlocal pending
            if pending and not self.busy:pending=False;refresh.setEnabled(True);fill();hint.setText(self.link_status.text())
            buttons()
        timer=QTimer(dlg);timer.timeout.connect(poll);timer.start(500)
        source.currentIndexChanged.connect(fill);search.textChanged.connect(fill);listing.currentItemChanged.connect(buttons)
        listing.itemDoubleClicked.connect(lambda _:choose("play"));play.clicked.connect(lambda:choose("play"));trim.clicked.connect(lambda:choose("trim"));upload.clicked.connect(lambda:choose("upload"));copy.clicked.connect(lambda:choose("copy"));refresh.clicked.connect(reload)
        fill();self.library_open=True
        try:dlg.exec()
        finally:alive=False;timer.stop();self.library_open=False;dlg.deleteLater()
        if not action:return
        mode,kind,value=action
        if kind=="local":
            p=Path(value)
            if not p.is_file():QMessageBox.warning(self,"Библиотека","Файл больше не находится в папке записей.");return
            if mode=="play":QDesktopServices.openUrl(QUrl.fromLocalFile(str(p)))
            elif mode=="trim":self.trim_video_dialog(p)
            elif mode=="upload":
                try:date=dt.date.fromisoformat(p.name[:10]).isoformat()
                except ValueError:QMessageBox.warning(self,"Библиотека","Не удалось определить дату записи.");return
                self.queue_upload(str(p),date,False)
        elif mode=="play" and re.fullmatch(r"[A-Za-z0-9_-]+",value):QDesktopServices.openUrl(QUrl("https://drive.google.com/file/d/"+value+"/view"))
        elif mode=="copy":
            index=self.cloud_records.findData(value)
            if index>=0:self.switch_page(0);self.cloud_records.setCurrentIndex(index);self.copy_selected()
    def trim_video_dialog(self,path):
        if self.recorder or self.saving or self.recovering:return
        dlg=QDialog(self);dlg.setWindowTitle("Обрезка записи");dlg.resize(550,340);lay=QVBoxLayout(dlg)
        label=QLabel(path.name);label.setTextFormat(Qt.TextFormat.PlainText);label.setWordWrap(True);lay.addWidget(label)
        hint=QLabel("Определяем длительность видео…");hint.setWordWrap(True);lay.addWidget(hint)
        from PySide6.QtWidgets import QDoubleSpinBox
        row=QHBoxLayout();row.addWidget(QLabel("Начало"));start=QDoubleSpinBox();start.setDecimals(2);start.setSuffix(" с");row.addWidget(start,1)
        row.addWidget(QLabel("Конец"));end=QDoubleSpinBox();end.setDecimals(2);end.setSuffix(" с");row.addWidget(end,1);lay.addLayout(row)
        progress=QProgressBar();progress.setRange(0,0);lay.addWidget(progress)
        row=QHBoxLayout();preview=QPushButton("Открыть оригинал");preview.clicked.connect(lambda:QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))));row.addWidget(preview)
        save=QPushButton("Сохранить копию");save.setEnabled(False);row.addWidget(save)
        close=QPushButton("Закрыть");row.addWidget(close);lay.addLayout(row)
        ffmpeg=Path(sys._MEIPASS)/"ffmpeg.exe";results=[];job=None;cancel=threading.Event();duration=0
        def worker(fn):
            nonlocal job
            def run():
                try:results.append((True,fn()))
                except Exception as e:results.append((False,str(e)))
            job=threading.Thread(target=run,daemon=True);job.start()
        def valid(*_):save.setEnabled(job is None and duration>0 and end.value()-start.value()>=0.1)
        def poll():
            nonlocal job,duration
            if not results:return
            ok,value=results.pop(0);job=None;progress.hide()
            if duration==0:
                if ok:
                    duration=value;start.setMaximum(duration);end.setMaximum(duration);end.setValue(duration);hint.setText("Укажите начало и конец в секундах. Сохранится новый MP4, оригинал не изменится.")
                else:hint.setText(value)
            elif ok:hint.setText("✓ Сохранено: "+value.name);self.status.setText("✓ Обрезанная запись сохранена · "+value.name)
            else:hint.setText(value)
            close.setText("Закрыть");valid()
        def begin():
            a,b=start.value(),end.value()
            if not 0<=a<b<=duration or b-a<0.1:return
            cancel.clear();save.setEnabled(False);progress.show();close.setText("Отменить обработку");hint.setText("Сохраняем новый MP4…");worker(lambda:trim_copy(path,a,b,ffmpeg,cancel))
        def leave():
            if job is not None:cancel.set();hint.setText("Ожидаем завершения операции…")
            else:dlg.accept()
        # A modal editor must not allow starting another recording or silently abandoning a writer.
        dlg.reject=leave
        timer=QTimer(dlg);timer.timeout.connect(poll);timer.start(150)
        save.clicked.connect(begin);close.clicked.connect(leave);start.valueChanged.connect(valid);end.valueChanged.connect(valid)
        worker(lambda:video_duration(path,ffmpeg));self.library_open=True
        try:dlg.exec()
        finally:cancel.set();timer.stop();self.library_open=False;dlg.deleteLater()
    def open_screenshot_editor(self):
        if self.recorder or self.saving or self.shot_busy:return
        last=getattr(self,"last_screenshot_path",None)
        if last and Path(last).is_file():
            answer=QMessageBox.question(self,"Редактор скриншотов","Редактировать последний снимок?\n«Нет» — выбрать файл.",QMessageBox.Yes|QMessageBox.No|QMessageBox.Cancel)
            if answer==QMessageBox.Cancel:return
            path=str(last) if answer==QMessageBox.Yes else ""
        else:path=""
        if not path:
            path,_=QFileDialog.getOpenFileName(self,"Выберите снимок",str(Path(self.config["folder"])/"Скриншоты"),"PNG (*.png)")
        if not path:return
        image=QImage(path)
        if image.isNull():QMessageBox.warning(self,"Редактор скриншотов","Не удалось открыть изображение.");return
        dlg=ScreenshotEditor(self,image);self.library_open=True
        try:dlg.exec()
        finally:self.library_open=False;dlg.deleteLater()
