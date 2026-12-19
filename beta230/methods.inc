    def make_drive_card(self,cloud_page=False):
        box=QFrame();box.setObjectName("driveCard");row=QHBoxLayout(box);row.setContentsMargins(10,6,10,6);row.setSpacing(7)
        logo=QLabel();logo.setObjectName("driveLogo");logo.setFixedSize(34,34);row.addWidget(logo)
        stack=QVBoxLayout();stack.setContentsMargins(0,0,0,0);stack.setSpacing(1)
        title=QLabel("Google Drive");title.setObjectName("driveTitle");stack.addWidget(title)
        state=QLabel("Не подключён");state.setObjectName("driveState");stack.addWidget(state);row.addLayout(stack,1)
        if cloud_page:
            button=QPushButton("Войти в Google Drive");button.setObjectName("driveSignin");button.clicked.connect(self.open_cloud_login);row.addWidget(button)
            logout=QPushButton("Отключить");logout.setObjectName("driveLogout");logout.setToolTip("Отключить аккаунт Google");logout.clicked.connect(self.disconnect_drive);row.addWidget(logout)
            self.cloud_signin=button;self.cloud_logout=logout
        else:
            self.connect_btn.setObjectName("driveSignin");self.connect_btn.setText("Войти в Google Drive");self.connect_btn.setToolTip("Открывает безопасную авторизацию в браузере");row.addWidget(self.connect_btn)
            row.addWidget(self.icon_control(self.disconnect_btn,"disconnect","Отключить Google",35));row.addWidget(self.icon_control(self.upload_btn,"upload","Загрузить локальную запись",35))
        self.drive_card_parts.append((logo,state))
        return box
    def open_cloud_login(self):
        self.switch_page(0)
        if not self.drive.connected():self.connect_drive()
        else:self.open_library()
    def refresh_drive_cards(self):
        if not hasattr(self,"drive_card_parts"):return
        connected=self.drive.connected();waiting=self.auth_cancel is not None
        state="Подключён" if connected else "Вход через браузер…" if waiting else "Не подключён"
        for logo,label in self.drive_card_parts:
            label.setText(state);label.setProperty("connected",connected);label.setStyleSheet("color:"+THEMES[normalize_theme(self.config.get("theme"))]["secondary" if connected else "label"]+";font-size:11px;")
        self.connect_btn.setVisible(not connected);self.connect_btn.setEnabled(not self.busy and not connected)
        self.disconnect_btn.setVisible(connected);self.upload_btn.setVisible(connected)
        if hasattr(self,"cloud_signin"):
            self.cloud_signin.setText("К облачным записям" if connected else "Войти в Google Drive");self.cloud_signin.setEnabled(connected or not self.busy)
            self.cloud_logout.setVisible(connected);self.cloud_logout.setEnabled(connected and not self.busy)
    def refresh_drive_design(self):
        if not hasattr(self,"drive_card_parts"):return
        t=THEMES[normalize_theme(self.config.get("theme"))]
        for icon,_ in self.drive_card_parts:icon.setPixmap(glyph("drivebrand",t["accent"]).scaled(32,32,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
        set_icon(self.snapshot_btn,"camera",self.config["theme"])
        self.refresh_drive_cards()
    def make_snapshot_dialog(self):
        dlg=QDialog(self);dlg.setWindowTitle("Скриншот");dlg.setMinimumWidth(350)
        lay=QVBoxLayout(dlg);lay.setContentsMargins(18,16,18,16);lay.setSpacing(10)
        title=QLabel("Сделать скриншот");title.setStyleSheet("font-size:19px;font-weight:700;");lay.addWidget(title)
        screens=QApplication.screens();combo=QComboBox();combo.setObjectName("snapshotScreen")
        for i,screen in enumerate(screens,1):
            g=screen.geometry();combo.addItem(f"Экран {i} · {g.width()} × {g.height()}")
        current=self.screen() or QApplication.primaryScreen()
        if current in screens:combo.setCurrentIndex(screens.index(current))
        lay.addWidget(combo)
        row=QHBoxLayout();area=QPushButton("Выбрать область");area.setObjectName("snapshotArea");full=QPushButton("Весь экран");full.setObjectName("snapshotFull");row.addWidget(area);row.addWidget(full);lay.addLayout(row)
        row=QHBoxLayout();ellipse=QPushButton("Овал / круг");lasso=QPushButton("Произвольная форма");row.addWidget(ellipse);row.addWidget(lasso);lay.addLayout(row)
        set_icon(area,"region",self.config["theme"]);set_icon(full,"screen",self.config["theme"])
        hint=QLabel("PNG · сохраняется локально в папку «Скриншоты»");hint.setWordWrap(True);lay.addWidget(hint)
        row=QHBoxLayout();folder=QPushButton("Папка скриншотов");folder.clicked.connect(self.open_screenshot_folder);close=QPushButton("Отмена");close.clicked.connect(dlg.reject);row.addWidget(folder);row.addWidget(close);lay.addLayout(row)
        dlg.snapshot_choice=None
        def choose(mode):
            index=combo.currentIndex()
            if 0<=index<len(screens):dlg.snapshot_choice=(mode,screens[index]);dlg.accept()
        area.clicked.connect(lambda:choose("area"));ellipse.clicked.connect(lambda:choose("ellipse"));lasso.clicked.connect(lambda:choose("lasso"));full.clicked.connect(lambda:choose("full"));area.setEnabled(bool(screens));full.setEnabled(bool(screens))
        return dlg
    def open_screenshot_folder(self):
        try:
            root=Path(self.config["folder"])/"Скриншоты";root.mkdir(exist_ok=True,parents=True)
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(root.resolve()))):raise OSError("Не удалось открыть папку.")
        except Exception as error:QMessageBox.warning(self,"Скриншоты",str(error))
    def show_snapshot_menu(self):
        if self.recorder or self.saving or self.starting or self.recovering or self.settings_open or getattr(self,"shot_busy",False):return
        dlg=self.make_snapshot_dialog();self.shot_menu_open=True
        try:
            if dlg.exec()==QDialog.DialogCode.Accepted and dlg.snapshot_choice:
                self._start_snapshot(*dlg.snapshot_choice)
        finally:self.shot_menu_open=False;dlg.deleteLater()
    def _start_snapshot(self,mode,screen):
        if self.recorder or self.saving or self.starting or self.recovering or getattr(self,"shot_busy",False):return
        self.shot_busy=True;self.last_screenshot_path=None;self._shot_was_visible=self.isVisible();self._shot_state=self.windowState();self.snapshot_btn.setEnabled(False);self.start_btn.setEnabled(False);self.hide();self.panel.hide()
        # Allow Windows to remove the app window from the compositor before grabbing the desktop.
        QTimer.singleShot(280,lambda:self._capture_snapshot(mode,screen))
    def _capture_snapshot(self,mode,screen):
        try:
            if screen not in QApplication.screens():raise RuntimeError("Выбранный экран отключён.")
            pix=screen.grabWindow(0)
            if pix.isNull():raise RuntimeError("Не удалось получить изображение экрана.")
            if mode=="full":self._finish_snapshot(pix)
            else:
                overlay=SnapshotOverlay(screen,pix,mode);self.snapshot_overlay=overlay;overlay.finished.connect(self._finish_snapshot);overlay.open_selection()
        except Exception as error:self._finish_snapshot(None,str(error))
    def _finish_snapshot(self,image,error=None):
        if not getattr(self,"shot_busy",False):return
        overlay=getattr(self,"snapshot_overlay",None);self.snapshot_overlay=None
        if overlay is not None:overlay.deleteLater()
        path=None
        if image is not None and not image.isNull():
            temp=None
            try:
                path=screenshot_path(self.config["folder"]);temp=path.with_suffix(".part")
                if not image.save(str(temp),"PNG"):raise OSError("Не удалось записать PNG-файл.")
                os.replace(temp,path);self.last_screenshot_path=path
            except Exception as exc:
                if temp is not None:
                    try:temp.unlink(missing_ok=True)
                    except OSError:pass
                path=None;error=str(exc)
        self.shot_busy=False;self.snapshot_btn.setEnabled(True);self.start_btn.setEnabled(not self.recorder and not self.saving)
        if self._shot_was_visible:
            self.setWindowState(self._shot_state);self.show();self.raise_();self.activateWindow()
        if path is not None:self.status.setText("✓ Скриншот сохранён · "+path.name);self.status.setToolTip(str(path))
        elif error:self.status.setText("Скриншот не сохранён: "+error);self.status.setToolTip(error)
        else:self.status.setText("Создание скриншота отменено.");self.status.setToolTip("")

