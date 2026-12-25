def recording_picker(parent,folder,theme):
    """Keep the Qt (non-native) picker, but pair every view's text and background."""
    from PySide6.QtGui import QPalette
    from PySide6.QtWidgets import QAbstractItemView
    t=THEMES[normalize_theme(theme)]
    dialog=QFileDialog(parent)
    dialog.setOption(QFileDialog.Option.DontUseNativeDialog,True)
    dialog.setWindowTitle("Выберите запись ЕЦТ")
    dialog.setNameFilter("MP4 (*.mp4)")
    dialog.setFileMode(QFileDialog.FileMode.ExistingFile)
    dialog.setAcceptMode(QFileDialog.AcceptMode.AcceptOpen)
    dialog.setViewMode(QFileDialog.ViewMode.Detail)
    dialog.setDirectory(Path(folder).resolve().as_posix())
    dialog.setLabelText(QFileDialog.DialogLabel.LookIn,"Папка:")
    dialog.setLabelText(QFileDialog.DialogLabel.FileName,"Имя файла:")
    dialog.setLabelText(QFileDialog.DialogLabel.FileType,"Тип файлов:")
    dialog.setLabelText(QFileDialog.DialogLabel.Accept,"Открыть")
    dialog.setLabelText(QFileDialog.DialogLabel.Reject,"Отмена")
    palette=QPalette(dialog.palette())
    colors={"Window":t["bg"],"WindowText":t["text"],"Base":t["field"],"AlternateBase":t["field"],
            "Text":t["text"],"Button":t["hover"],"ButtonText":t["text"],"Highlight":t["selection"],
            "HighlightedText":t["text"],"ToolTipBase":t["field"],"ToolTipText":t["text"],"PlaceholderText":t["label"]}
    for group in (QPalette.ColorGroup.Active,QPalette.ColorGroup.Inactive,QPalette.ColorGroup.Disabled):
        for role,color in colors.items():
            palette.setColor(group,getattr(QPalette.ColorRole,role),QColor(color))
    dialog.setPalette(palette)
    # All selectors are local to this dialog. Match foreground and background
    # for rows, sidebar, viewport, selection (also inactive), and headers.
    dialog.setStyleSheet(stylesheet(theme)+f"""
QAbstractItemView, QListView, QTreeView, QTableView {{
    background-color: {t['field']}; alternate-background-color: {t['field']};
    color: {t['text']}; selection-background-color: {t['selection']};
    selection-color: {t['text']}; border: 1px solid {t['border']};
}}
QAbstractItemView QWidget#qt_scrollarea_viewport {{
    background-color: {t['field']}; color: {t['text']};
}}
QListView::item, QTreeView::item, QTableView::item {{
    color: {t['text']}; background-color: {t['field']};
}}
QListView::item:hover, QTreeView::item:hover, QTableView::item:hover {{
    color: {t['text']}; background-color: {t['hover']};
}}
QListView::item:selected, QTreeView::item:selected, QTableView::item:selected {{
    color: {t['text']}; background-color: {t['selection']};
}}
QHeaderView, QHeaderView::section, QTableCornerButton::section {{
    background-color: {t['panel']}; color: {t['text']};
    border: 1px solid {t['border']}; padding: 4px;
}}
QComboBox QAbstractItemView {{
    background-color: {t['field']}; color: {t['text']};
    selection-background-color: {t['selection']}; selection-color: {t['text']};
}}
QLineEdit {{selection-color: {t['text']};}}
""")
    for view in dialog.findChildren(QAbstractItemView):
        view.setPalette(palette);view.viewport().setPalette(palette)
        view.viewport().setAutoFillBackground(True)
    return dialog

