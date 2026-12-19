    def open_library(self):
        if not self.drive.connected():
            self.switch_page(0);self.connect_drive();return
        if self.busy:
            self.link_status.setText("Дождитесь окончания облачной операции.");return
        self.link_status.setText("Обновляем облачную папку…")
        self.work(self.drive.recordings,self.show_library)
    def show_library(self,records):
        self.set_records(records)
        dlg=QDialog(self);dlg.setWindowTitle("Мои облачные записи");dlg.resize(550,420)
        lay=QVBoxLayout(dlg);title=QLabel("Видео в папке ЕЦТ Переводы");title.setStyleSheet("font-weight:700;font-size:17px");lay.addWidget(title)
        search=QLineEdit();search.setPlaceholderText("Поиск по названию или дате");lay.addWidget(search)
        order=QComboBox();order.addItems(["Сначала новые","Сначала старые","По названию"]);lay.addWidget(order)
        listing=QListWidget();lay.addWidget(listing,1)
        hint=QLabel("Выберите запись. Копирование не изменяет существующий доступ.");hint.setWordWrap(True);lay.addWidget(hint)
        row=QHBoxLayout();pick=QPushButton("Выбрать");copy=QPushButton("Скопировать ссылку");share=QPushButton("Открыть доступ");close=QPushButton("Закрыть")
        for b in (pick,copy,share,close):row.addWidget(b)
        lay.addLayout(row)
        choice=[None,None]
        def fill(*args):
            key=search.text().casefold();listing.clear()
            items=list(records)
            if order.currentIndex()==1:items.reverse()
            elif order.currentIndex()==2:items.sort(key=lambda f:f.get("name","").casefold())
            for f in items:
                name=f.get("name",f["id"]);date=(f.get("appProperties") or {}).get("recordedDate","")
                if key not in (name+" "+date).casefold():continue
                item=QListWidgetItem(name+"\n"+date);item.setData(Qt.ItemDataRole.UserRole,f["id"]);listing.addItem(item)
            if listing.count():listing.setCurrentRow(0)
            else:hint.setText("Записи не найдены.")
            for b in (pick,copy,share):b.setEnabled(bool(listing.currentItem()))
        def choose(action):
            item=listing.currentItem()
            if item is None:return
            choice[:]=[item.data(Qt.ItemDataRole.UserRole),action];dlg.accept()
        search.textChanged.connect(fill);order.currentIndexChanged.connect(fill);listing.itemDoubleClicked.connect(lambda _:choose("pick"))
        pick.clicked.connect(lambda:choose("pick"));copy.clicked.connect(lambda:choose("copy"));share.clicked.connect(lambda:choose("share"));close.clicked.connect(dlg.reject);fill()
        self.library_open=True
        try:dlg.exec()
        finally:self.library_open=False;dlg.deleteLater()
        if choice[0] is not None:
            self.switch_page(0);index=self.cloud_records.findData(choice[0])
            if index>=0:
                self.cloud_records.setCurrentIndex(index)
                if choice[1]=="copy":self.copy_selected()
                elif choice[1]=="share":self.enable_selected()
    def start_tour(self):
        if self.recorder or self.saving or self.shot_busy or self.settings_open or getattr(self,"tour_open",False):return
        self.tour_open=True;self.unregister_hotkeys();original=self.pages.currentIndex()
        steps=[(0,self.select_btn,"Выбор области","Выделите часть экрана, которую хотите записать. Иконка монитора рядом записывает весь экран."),
               (0,self.audio_buttons["mic"],"Микрофон и звук","Нажмите на круглыe иконки для включения и выключения звука. Диаграмма показывает уровень во время записи."),
               (0,self.start_btn,"Запись","Красная кнопка начинает запись. Пауза и стоп расположены рядом."),
               (0,self.snapshot_btn,"Скриншоты","Сделайте снимок экрана, прямоугольника, овала или произвольного контура. Перемещайте точки и нажмите «Сохранить»."),
               (0,self.connect_btn if not self.drive.connected() else self.library_btn,"Google Drive","Подключите свой аккаунт. Через облачную библиотеку можно найти загруженную запись и скопировать ссылку."),
               (2,self.settings_btn,"Настройки","Выберите тему, микрофон, качество записи и горячие клавиши.")]
        dlg=QDialog(self);dlg.setWindowFlags(dlg.windowFlags()|Qt.WindowType.Tool);dlg.setWindowTitle("Знакомство с ЕЦТ");dlg.setMinimumWidth(310);lay=QVBoxLayout(dlg)
        header=QLabel();header.setStyleSheet("font-weight:700;font-size:17px");lay.addWidget(header);body=QLabel();body.setWordWrap(True);body.setMaximumWidth(360);lay.addWidget(body)
        row=QHBoxLayout();skip=QPushButton("Пропустить");prev=QPushButton("Назад");next_=QPushButton("Далее");row.addWidget(skip);row.addWidget(prev);row.addWidget(next_);lay.addLayout(row)
        marker=QFrame(self);marker.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents);marker.setStyleSheet("background:transparent;border:3px solid #45d9ed;border-radius:9px;");arrow=QLabel("➜",self);arrow.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents);arrow.setStyleSheet("color:#45d9ed;font-size:25px;font-weight:900;background:transparent;")
        index=[0]
        def render():
            page,target,title,desc=steps[index[0]];self.switch_page(page);QApplication.processEvents()
            pos=target.mapTo(self,QPoint(0,0));marker.setGeometry(QRect(pos,target.size()).adjusted(-3,-3,3,3));marker.show();marker.raise_()
            arrow.move(max(0,pos.x()-27),pos.y());arrow.show();arrow.raise_()
            header.setText(f"{index[0]+1}/{len(steps)} · {title}");body.setText(desc);prev.setEnabled(index[0]>0);next_.setText("Готово" if index[0]==len(steps)-1 else "Далее")
            dlg.adjustSize();screen=(self.screen() or QApplication.primaryScreen()).availableGeometry();origin=target.mapToGlobal(QPoint(0,target.height()+12))
            x=max(screen.left(),min(origin.x(),screen.right()-dlg.width()+1));y=origin.y()
            if y+dlg.height()>screen.bottom():y=max(screen.top(),target.mapToGlobal(QPoint(0,0)).y()-dlg.height()-12)
            dlg.move(x,y)
        def advance():
            if index[0]==len(steps)-1:dlg.accept();return
            index[0]+=1;render()
        def back():index[0]-=1;render()
        skip.clicked.connect(dlg.reject);prev.clicked.connect(back);next_.clicked.connect(advance);render()
        try:dlg.exec()
        finally:
            marker.deleteLater();arrow.deleteLater();dlg.deleteLater();self.switch_page(original);self.tour_open=False;self.register_hotkeys();self.setting("tour_version",updater.VERSION)
    def maybe_tour(self):
        if self.config.get("tour_version")!=updater.VERSION and self.isVisible():
            if self.busy or self.recorder or self.settings_open or self.shot_busy or self.saving:QTimer.singleShot(2000,self.maybe_tour)
            else:self.start_tour()
