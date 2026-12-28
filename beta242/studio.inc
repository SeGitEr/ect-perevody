    def compact_ui(self):
        # Rebuild the entire shell, retaining the existing widget instances and
        # their signal connections. A recording surface and a cloud surface are
        # independent; navigation never competes with the recording controls.
        self.drive_card_parts=[];self.shot_busy=False;self.shot_menu_open=False;self.snapshot_overlay=None
        old_content=self.takeCentralWidget();old_content.hide();old_content.setParent(self);self._legacy_content=old_content
        content=AmbientCanvas(self);content.setObjectName("Content");outer=QHBoxLayout(content);outer.setContentsMargins(0,0,0,0);outer.setSpacing(0)
        rail=QFrame();rail.setObjectName("studioRail");rail.setFixedWidth(142);self.studio_rail=rail
        nav=QVBoxLayout(rail);nav.setContentsMargins(9,12,9,10);nav.setSpacing(5)
        brand=QLabel("ЕЦТ");brand.setObjectName("studioBrand");nav.addWidget(brand)
        brand_sub=QLabel("Переводы");brand_sub.setObjectName("studioBrandSub");nav.addWidget(brand_sub)
        nav.addSpacing(8)
        self.workspace_actions=[];self.tabs=[]
        def action(button,icon,text,tip,style="studioNav",height=36):
            button.setObjectName(style);button.setText(text);button.setToolTip(tip);button.setAccessibleName(text);button.setMinimumHeight(height)
            button.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed);button.setCursor(Qt.CursorShape.PointingHandCursor)
            self.workspace_actions.append((button,icon));return button
        def tab(i,icon,text):
            b=QPushButton();b.setCheckable(True);b.clicked.connect(lambda _,n=i:self.switch_page(n))
            self.tabs.append(b);return action(b,icon,text,text)
        home_tab=tab(0,"home","Запись");cloud_tab=tab(1,"cloud","Google Drive");settings_tab=tab(2,"settings","Настройки")
        nav.addWidget(home_tab)
        nav.addWidget(action(self.history_btn,"files","Библиотека","Локальные записи, Google Drive, обрезка и заметки"))
        nav.addWidget(cloud_tab)
        nav.addWidget(action(self.queue_btn,"upload","Загрузки","Очередь и состояние Google Drive"))
        nav.addWidget(action(self.notes_btn,"notes","Блокнот","Заметки и метки текущей записи"))
        nav.addStretch(1)
        nav.addWidget(action(self.diag_btn,"diag","Диагностика","Проверка системы и отчёт"))
        nav.addWidget(settings_tab)
        outer.addWidget(rail)
        # Header and pages stay together. The original fixed footer is installed later.
        body=QWidget();body.setObjectName("studioBody");layout=QVBoxLayout(body);layout.setContentsMargins(14,11,14,10);layout.setSpacing(8);outer.addWidget(body,1)
        top=QHBoxLayout();top.setSpacing(6)
        self.window_heading=QLabel("Студия записи");self.window_heading.setObjectName("studioHeading");top.addWidget(self.window_heading,1)
        self.festive_mark=FestiveMark(self);top.addWidget(self.festive_mark);self.festive_mark.hide()
        self.ready_btn=QPushButton("Проверить");self.ready_btn.setToolTip("Проверить готовность к записи");self.ready_btn.setObjectName("readyAction");self.ready_btn.clicked.connect(self.check_readiness);top.addWidget(self.ready_btn)
        layout.addLayout(top)
        self.render_btn=QPushButton("HD");self.render_btn.setFixedSize(64,34);self.render_btn.setToolTip("Переключить оформление: HD / слабый ПК");self.render_btn.clicked.connect(lambda:self.set_low_mode(not self.config.get("low_mode",False)))
        self.pages=QStackedWidget();self.pages.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Ignored);layout.addWidget(self.pages,1);self.page_scrollers=[]
        def page():
            scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setFrameShape(QScrollArea.Shape.NoFrame);scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            base=AmbientCanvas(self);base.setObjectName("studioPage");lay=QVBoxLayout(base);lay.setContentsMargins(0,0,0,0);lay.setSpacing(8)
            scroll.setWidget(base);self.pages.addWidget(scroll);self.page_scrollers.append(scroll);return lay
        home=page();cards=QHBoxLayout();cards.setSpacing(10);home.addLayout(cards,1)
        # Left: timer, recording, source and audio controls.
        rec=RibbonFrame(self);self._ribbon_frames.append(rec);rec.setObjectName("recordStudio");rec.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding)
        self.record_studio=rec;rl=QVBoxLayout(rec);rl.setContentsMargins(12,10,12,10);rl.setSpacing(5)
        self.record_caption=QLabel("Готов к записи");self.record_caption.setAlignment(Qt.AlignCenter);self.record_caption.setObjectName("recordCaption");rl.addWidget(self.record_caption)
        self.timer_label.setAlignment(Qt.AlignCenter);self.timer_label.setMinimumWidth(140);self.timer_label.setObjectName("studioTimer");rl.addWidget(self.timer_label)
        controls=QHBoxLayout();controls.setSpacing(6)
        controls.addWidget(action(self.start_btn,"record","Начать","Начать запись","studioStart",42),1)
        controls.addWidget(self.icon_control(self.pause_btn,"pause","Пауза / продолжить",42));controls.addWidget(self.icon_control(self.stop_btn,"stop","Остановить запись",42));rl.addLayout(controls)
        source=QHBoxLayout();source.setSpacing(6)
        source.addWidget(action(self.select_btn,"region","Область","Выбрать область","studioSource",35),1)
        source.addWidget(action(self.full_btn,"screen","Экран","Выбрать монитор и записывать весь экран","studioSource",35),1);rl.addLayout(source)
        audio=QHBoxLayout();audio.setContentsMargins(0,0,0,0);audio.setSpacing(6);self.audio_state_labels={}
        for kind,name in (("mic","Микрофон"),("system","Звук ПК")):
            column=QVBoxLayout();column.setSpacing(0);column.setContentsMargins(0,0,0,0);column.addWidget(self.audio_buttons[kind],0,Qt.AlignHCenter)
            label=QLabel(name);label.setAlignment(Qt.AlignCenter);label.setObjectName("studioAudioLabel");column.addWidget(label);self.audio_state_labels[kind]=label;audio.addLayout(column,1)
        rl.addLayout(audio)
        row=QHBoxLayout();row.setSpacing(4);row.addStretch(1)
        self.snapshot_btn=QPushButton();self.snapshot_btn.clicked.connect(self.show_snapshot_menu)
        row.addWidget(self.icon_control(self.snapshot_btn,"camera","Снимок области или всего экрана",41))
        row.addWidget(self.icon_control(self.files_btn,"files","Папка локальных записей",41))
        row.addWidget(self.icon_control(self.recovery_btn,"recovery","Восстановить запись",41))
        self.marker_btn=QPushButton();self.marker_btn.clicked.connect(lambda:self.add_marker());row.addWidget(self.icon_control(self.marker_btn,"flag","Отметить важный момент",41));self.marker_btn.setEnabled(False)
        row.addStretch(1);rl.addLayout(row)
        self.status.setWordWrap(True);self.status.setMaximumHeight(40);self.status.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred);rl.addWidget(self.status)
        rl.addStretch(1);cards.addWidget(rec,6)
        # Right: directly accessible link selection, cloud operations, no separate scrolling.
        drive=QFrame();drive.setObjectName("cloudStudio");drive.setMinimumWidth(220);drive.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding);self.cloud_studio=drive
        dl=QVBoxLayout(drive);dl.setContentsMargins(11,10,11,10);dl.setSpacing(7)
        head=QHBoxLayout();head.setSpacing(7);logo=QLabel();logo.setObjectName("driveLogo");logo.setFixedSize(32,32);head.addWidget(logo)
        stack=QVBoxLayout();stack.setContentsMargins(0,0,0,0);stack.setSpacing(1);title=QLabel("Google Drive");title.setObjectName("driveTitle");stack.addWidget(title)
        state=QLabel("Не подключён");state.setObjectName("driveState");stack.addWidget(state);head.addLayout(stack,1)
        dl.addLayout(head);self.drive_card_parts.append((logo,state))
        self.connect_btn.setObjectName("driveSignin");self.connect_btn.setText("Войти в Google Drive");self.connect_btn.setToolTip("Открывает безопасную авторизацию в браузере");dl.addWidget(self.connect_btn)
        self.links_heading.setText("Ссылка на запись");self.links_heading.setObjectName("studioSection");dl.addWidget(self.links_heading)
        self.cloud_records.setMinimumWidth(60);self.cloud_records.setMinimumContentsLength(8);self.cloud_records.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed);dl.addWidget(self.cloud_records)
        self.library_btn=QPushButton();self.library_btn.clicked.connect(self.open_library)
        row=QHBoxLayout();row.setSpacing(3)
        for btn,ico,tip in ((self.library_btn,"files","Мои облачные записи"),(self.refresh_btn,"refresh","Обновить список записей"),(self.share_btn,"unlock","Открыть доступ по ссылке"),(self.upload_btn,"upload","Загрузить локальную запись"),(self.disconnect_btn,"disconnect","Отключить Google")):
            row.addWidget(self.icon_control(btn,ico,tip,34))
        row.addStretch(1);dl.addLayout(row)
        dl.addWidget(action(self.copy_btn,"copy","Копировать ссылку","Скопировать проверенную ссылку","studioCopy",39))
        self.icon_control(self.open_link_btn,"link","Открыть ссылку в браузере",34);dl.addWidget(self.link_row)
        for label in (self.link_status,self.cloud_status):
            label.setWordWrap(True);label.setMaximumHeight(42);label.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred);dl.addWidget(label)
        dl.addWidget(self.upload_progress);dl.addWidget(self.upload_banner);dl.addStretch(1);cards.addWidget(drive,5)
        home.addWidget(self.auth_controls)
        # The cloud settings and preferences remain distinct destinations.
        cloud=page();cloud.addWidget(self.make_drive_card(True));self.cloud_heading.setText("Хранилище Google");cloud.addWidget(self.cloud_heading)
        row=QHBoxLayout();row.addWidget(self.quota_label,1);row.addWidget(self.icon_control(self.quota_refresh,"refresh","Обновить свободное место",40));cloud.addLayout(row);cloud.addWidget(self.quota_bar)
        for b in (self.auto_upload,self.auto_share,self.auto_clean):cloud.addWidget(b)
        cloud.addWidget(self.clean_hint)
        row=QHBoxLayout();row.addWidget(self.retry_btn);row.addWidget(self.clean_btn);cloud.addLayout(row);cloud.addStretch(1)
        prefs=page()
        for text,widget in (("Тема",self.theme_combo),("Качество",self.profile),("Прозрачность мини-панели",self.opacity_slider)):
            row=QHBoxLayout();row.addWidget(QLabel(text));row.addWidget(widget,1);prefs.addLayout(row)
        row=QHBoxLayout();row.addWidget(QLabel("Режим интерфейса"));self.render_mode=QComboBox();self.render_mode.setObjectName("renderMode");self.render_mode.addItems(["HD-клиент","Слабый ПК"]);self.render_mode.setCurrentIndex(int(bool(self.config.get("low_mode"))));self.render_mode.currentIndexChanged.connect(lambda i:self.set_low_mode(bool(i)));row.addWidget(self.render_mode,1);prefs.addLayout(row)
        self.low_box.hide();prefs.addWidget(self.animation_box)
        render_hint=QLabel("HD: объёмные иконки и мягкие эффекты. Слабый ПК: статичные иконки, без анимаций. Качество видео задаётся отдельно.");render_hint.setWordWrap(True);prefs.addWidget(render_hint)
        row=QHBoxLayout();row.addWidget(QLabel("Мини-панель"));self.panel_orientation=QComboBox();self.panel_orientation.addItems(["Горизонтальная","Вертикальная"]);self.panel_orientation.setCurrentIndex(int(bool(self.config.get("panel_vertical",False))));self.panel_orientation.currentIndexChanged.connect(self.change_orientation);row.addWidget(self.panel_orientation,1);prefs.addLayout(row)
        self.capture_panel_mode=QComboBox();self.capture_panel_mode.addItems(["Обычная","Исключать из захвата (Windows)","Без мини-панели"]);self.capture_panel_mode.setCurrentIndex(max(0,min(2,int(self.config.get("panel_capture_mode",1)))));self.capture_panel_mode.currentIndexChanged.connect(lambda v:self.setting("panel_capture_mode",v))
        row=QHBoxLayout();row.addWidget(QLabel("Видимость при записи"));row.addWidget(self.capture_panel_mode,1);prefs.addLayout(row)
        self.panel_capture_hint=QLabel("Исключение зависит от Windows и способа захвата. Режим без панели требует работающей горячей клавиши «Стоп».");self.panel_capture_hint.setWordWrap(True);prefs.addWidget(self.panel_capture_hint)
        row=QHBoxLayout();row.addWidget(QLabel("Папка, звук и горячие клавиши"),1);row.addWidget(self.icon_control(self.settings_btn,"settings","Открыть подробные настройки",40))
        test=QPushButton();test.clicked.connect(self.test_hotkeys);row.addWidget(self.icon_control(test,"keyboard","Проверить сочетания без начала записи",40));prefs.addLayout(row)
        self.reserve_box=QCheckBox("Резервный режим горячих клавиш");self.reserve_box.setChecked(bool(self.config.get("hotkey_reserve",False)));self.reserve_box.toggled.connect(self.set_hotkey_mode);prefs.addWidget(self.reserve_box);prefs.addWidget(self.hotkey_label);prefs.addWidget(self.disk_label)
        row=QHBoxLayout();row.addWidget(self.update_status,1);row.addWidget(self.icon_control(self.update_btn,"download","Проверить обновления",40));prefs.addLayout(row)
        self.browser_update_btn=QPushButton("Скачать через браузер");self.browser_update_btn.setToolTip("Официальная страница GitHub. Для тестовой сборки выбирайте TEST.");self.browser_update_btn.clicked.connect(self.open_update_browser);self.browser_update_btn.hide();prefs.addWidget(self.browser_update_btn);self.browser_update_url=None
        row=QHBoxLayout();row.addWidget(QLabel("Анимация сердца"));heart=QComboBox();heart.addItems(["Импульс Авроры","Electra","Тёплый импульс"]);heart.setCurrentText(self.config.get("heart_style","Импульс Авроры"));heart.currentTextChanged.connect(lambda t:self.setting("heart_style",t));row.addWidget(heart,1);prefs.addLayout(row)
        guide=QPushButton("Обучение работе с программой");guide.clicked.connect(self.start_tour);prefs.addWidget(guide);prefs.addStretch(1)
        self.setCentralWidget(content);self.switch_page(0);self.resize(920,570);self.setMinimumSize(720,500)
