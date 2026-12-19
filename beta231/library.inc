    def open_library(self):
        if not self.drive.connected():
            self.switch_page(0);self.connect_drive();return
        if self.busy:
            self.link_status.setText("Дождитесь окончания облачной операции.");return
        self.link_status.setText("Загружаем записи основной и тестовой версий…")
        self.work(self.drive.library_data,self.show_library)
    def show_library(self,data):
        records=list(data["records"]);self.set_records(records)
        dlg=QDialog(self);dlg.setWindowTitle("Мои облачные записи");dlg.resize(620,485);dlg.setMinimumSize(475,375)
        lay=QVBoxLayout(dlg);lay.setContentsMargins(15,14,15,14);lay.setSpacing(8)
        row=QHBoxLayout();title=QLabel("Облачная библиотека");title.setStyleSheet("font-weight:700;font-size:20px;");row.addWidget(title,1)
        refresh=QPushButton("Обновить");row.addWidget(refresh);lay.addLayout(row)
        account=QLabel();account.setTextFormat(Qt.TextFormat.PlainText);account.setWordWrap(True);lay.addWidget(account)
        search=QLineEdit();search.setPlaceholderText("Поиск по названию или дате");lay.addWidget(search)
        row=QHBoxLayout();channel=QComboBox();channel.setObjectName("libraryChannel");channel.addItems(["Все записи","Основная версия","TEST"]);row.addWidget(channel,1)
        order=QComboBox();order.addItems(["Сначала новые","Сначала старые","По названию"]);row.addWidget(order,1);lay.addLayout(row)
        listing=QListWidget();listing.setObjectName("libraryList");listing.setWordWrap(True);lay.addWidget(listing,1)
        hint=QLabel();hint.setWordWrap(True);lay.addWidget(hint)
        row=QHBoxLayout();pick=QPushButton("Выбрать");pick.setObjectName("libraryPick");copy=QPushButton("Скопировать ссылку");share=QPushButton("Открыть доступ")
        for b in (pick,copy,share):row.addWidget(b)
        lay.addLayout(row)
        row=QHBoxLayout();browse=QPushButton("Открыть в Google Drive");close=QPushButton("Закрыть");row.addWidget(browse);row.addStretch(1);row.addWidget(close);lay.addLayout(row)
        choice=[None,None];alive=[True];pending=[False]
        def fill(*args):
            key=search.text().casefold();old_item=listing.currentItem();old_id=old_item.data(Qt.ItemDataRole.UserRole) if old_item else None;listing.clear()
            items=list(records)
            if order.currentIndex()==1:items.reverse()
            elif order.currentIndex()==2:items.sort(key=lambda f:f.get("name","").casefold())
            match={"Основная версия":"Основная","TEST":"TEST"}.get(channel.currentText())
            for f in items:
                kind=f.get("channel","TEST")
                if match and kind!=match:continue
                name=f.get("name",f["id"]);date=(f.get("appProperties") or {}).get("recordedDate","")
                if key not in (name+" "+date).casefold():continue
                try:size=" · "+self.format_bytes(int(f.get("size",0))) if f.get("size") else ""
                except (ValueError,TypeError):size=""
                item=QListWidgetItem(name+"\n"+date+" · "+kind+size);item.setData(Qt.ItemDataRole.UserRole,f["id"]);listing.addItem(item)
                if f["id"]==old_id:listing.setCurrentItem(item)
            if listing.count() and listing.currentItem() is None:listing.setCurrentRow(0)
            if listing.count():hint.setText(f"Записей: {listing.count()} из {len(records)}. При копировании права не меняются.")
            elif records:hint.setText("Нет записей по выбранному фильтру.")
            else:hint.setText("В доступных папках ЕЦТ этого аккаунта не найдено видео. Если записи видны на другом аккаунте, переподключите его. Проверьте Google Drive.")
            for b in (pick,copy,share):b.setEnabled(bool(listing.currentItem()) and not pending[0])
        def update_account(info):
            email=info.get("account","");account.setText("Аккаунт: "+email if email else "Google Drive подключён · основные и тестовые видео")
        def choose(action):
            item=listing.currentItem()
            if item is None:return
            choice[:]=[item.data(Qt.ItemDataRole.UserRole),action];dlg.accept()
        def open_drive():
            item=listing.currentItem();fid=item.data(Qt.ItemDataRole.UserRole) if item else None
            url="https://drive.google.com/file/d/"+fid+"/view" if fid and re.fullmatch(r"[A-Za-z0-9_-]+",fid) else "https://drive.google.com/drive/my-drive"
            QDesktopServices.openUrl(QUrl(url))
        def reload():
            if pending[0] or self.busy:return
            pending[0]=True;refresh.setEnabled(False);hint.setText("Обновляем список…")
            for b in (pick,copy,share):b.setEnabled(False)
            def loaded(info):
                pending[0]=False
                if not alive[0]:return
                records[:]=info["records"];self.set_records(records);update_account(info);refresh.setEnabled(True);fill()
            # Error handling already reports the Drive error on the main window. Re-enable
            # this dialog immediately after completion, including failure.
            if not self.work(self.drive.library_data,loaded):pending[0]=False;refresh.setEnabled(True);fill()
        def poll():
            if alive[0] and pending[0] and not self.busy:
                pending[0]=False;refresh.setEnabled(True);fill();hint.setText(self.link_status.text())
        timer=QTimer(dlg);timer.setInterval(250);timer.timeout.connect(poll);timer.start()
        search.textChanged.connect(fill);channel.currentIndexChanged.connect(fill);order.currentIndexChanged.connect(fill);listing.itemDoubleClicked.connect(lambda _:choose("pick"))
        pick.clicked.connect(lambda:choose("pick"));copy.clicked.connect(lambda:choose("copy"));share.clicked.connect(lambda:choose("share"));close.clicked.connect(dlg.reject);browse.clicked.connect(open_drive);refresh.clicked.connect(reload)
        update_account(data);fill();self.library_open=True
        try:dlg.exec()
        finally:alive[0]=False;self.library_open=False;dlg.deleteLater()
        if choice[0] is not None:
            self.switch_page(0);index=self.cloud_records.findData(choice[0])
            if index>=0:
                self.cloud_records.setCurrentIndex(index)
                if choice[1]=="copy":self.copy_selected()
                elif choice[1]=="share":self.enable_selected()
