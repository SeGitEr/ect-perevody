# Voluntary support. These are the account details supplied by the author.
SUPPORT_ACCOUNT = "40817810600154785203"

def make_support_dialog(window):
    dlg=QDialog(window);dlg.setWindowTitle("Поддержать разработчика");dlg.setMinimumWidth(365)
    lay=QVBoxLayout(dlg);lay.setContentsMargins(18,18,18,18);lay.setSpacing(12)
    title=QLabel("Спасибо за поддержку!");title.setStyleSheet("font-size:20px;font-weight:700;");lay.addWidget(title)
    text=QLabel("Если вам нравится ЕЦТ Переводы, вы можете добровольно поддержать разработчика и создание других бесплатных и полезных приложений.");text.setWordWrap(True);lay.addWidget(text)
    bank=QLabel("Т-Банк · расчётный счёт");bank.setStyleSheet("font-weight:600;");lay.addWidget(bank)
    account=QLineEdit(SUPPORT_ACCOUNT);account.setObjectName("supportAccount");account.setReadOnly(True);account.setAccessibleName("Расчётный счёт Т-Банка");lay.addWidget(account)
    info=QLabel("Поддержка добровольная. Все функции приложения остаются бесплатными.");info.setWordWrap(True);lay.addWidget(info)
    row=QHBoxLayout();copy=QPushButton("Скопировать счёт");copy.setObjectName("supportCopy");row.addWidget(copy,1)
    close=QPushButton("Закрыть");close.clicked.connect(dlg.accept);row.addWidget(close);lay.addLayout(row)
    def attempt(left=8):
        if not dlg.isVisible():return
        try:ok=put_text(SUPPORT_ACCOUNT,int(dlg.winId()))
        except Exception:ok=False
        if ok:info.setText("Счёт скопирован.");copy.setEnabled(True)
        elif left>1:QTimer.singleShot(100,lambda:attempt(left-1))
        else:info.setText("Не удалось скопировать. Выделите номер счёта и нажмите Ctrl+C.");copy.setEnabled(True)
    def start_copy():copy.setEnabled(False);attempt()
    copy.clicked.connect(start_copy)
    return dlg

def show_support(window):
    dlg=make_support_dialog(window);dlg.exec();dlg.deleteLater()
