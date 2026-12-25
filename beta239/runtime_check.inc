def picker_network_check(path):
    import tempfile,traceback
    from PySide6.QtGui import QPalette
    from PySide6.QtCore import QItemSelectionModel
    from PySide6.QtWidgets import QAbstractItemView,QTreeView,QListView
    result={"ok":False}
    try:
        app=QApplication(["picker-network-check","-platform","offscreen"]);app.setQuitOnLastWindowClosed(False)
        with tempfile.TemporaryDirectory() as td:
            old.ROOT=Path(td)/"profile";old.ROOT.mkdir();old.CONFIG=old.ROOT/"config.json"
            folder=Path(td)/"Записи";folder.mkdir();old.DEFAULTS["folder"]=str(folder)
            mp4=folder/"2026-12-25_12-00-00_ЕЦТ_Переводы.mp4";mp4.write_bytes(b"test")
            (folder/"не видео.txt").write_text("x",encoding="utf-8")
            w=Main();w.cloud_timer.stop();w.update_timer_check.stop();w.start_cloud=lambda:None;w.check_updates=lambda *args:None
            w.config["folder"]=str(folder);w.show();app.processEvents()
            cases=[];calls=[];w.queue_upload=lambda *args:calls.append(args)
            diagnostics={}
            def select_loaded_file(dialog):
                view=dialog.findChild(QTreeView,"treeView")
                if view is None:
                    diagnostics["views"]=[(v.objectName(),v.isVisible()) for v in dialog.findChildren(QAbstractItemView)]
                    return False
                model=view.model();root=view.rootIndex()
                rows=[model.index(i,0,root) for i in range(model.rowCount(root))]
                diagnostics.update(root=root.isValid(),rows=[str(model.data(i)) for i in rows],model=type(model).__name__)
                for index in rows:
                    path=model.filePath(index) if hasattr(model,"filePath") else ""
                    if str(model.data(index))!=mp4.name and not (path and Path(path).is_file() and Path(path).samefile(mp4)):continue
                    view.setCurrentIndex(index)
                    view.selectionModel().select(index,QItemSelectionModel.SelectionFlag.ClearAndSelect|QItemSelectionModel.SelectionFlag.Rows)
                    # QFileDialog's filename field is what a real click/typing fills.
                    dialog.selectFile(mp4.name)
                    edit=dialog.findChild(QLineEdit,"fileNameEdit")
                    if edit is not None and not edit.text():edit.setText(mp4.name)
                    app.processEvents()
                    selected=dialog.selectedFiles()
                    diagnostics.update(selected=selected,entry=edit.text() if edit else None)
                    return bool(selected and Path(selected[0]).is_file() and Path(selected[0]).samefile(mp4))
                return False
            def wait_selection(dialog):
                deadline=time.monotonic()+8
                while time.monotonic()<deadline:
                    app.processEvents()
                    if select_loaded_file(dialog):return
                    time.sleep(.025)
                raise AssertionError(("MP4 selection failed",dialog.directory().absolutePath(),dialog.selectedFiles(),diagnostics))
            def contrast(a,b):
                def lum(color):
                    c=QColor(color)
                    values=[c.redF(),c.greenF(),c.blueF()]
                    return sum(m*(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for m,v in zip((.2126,.7152,.0722),values))
                x,y=sorted([lum(a),lum(b)]);return (y+.05)/(x+.05)
            for mode in ("light","dark"):
                hostile=QPalette()
                for role in (QPalette.ColorRole.Base,QPalette.ColorRole.Window,QPalette.ColorRole.Text,QPalette.ColorRole.WindowText,QPalette.ColorRole.Highlight,QPalette.ColorRole.HighlightedText):
                    hostile.setColor(role,QColor("#ffffff" if mode=="light" else "#000000"))
                app.setPalette(hostile)
                for name,t in THEMES.items():
                    w.apply_theme(name);dlg=recording_picker(w,folder,name);dlg.show();app.processEvents()
                    assert dlg.nameFilters()==["MP4 (*.mp4)"] and dlg.fileMode()==QFileDialog.FileMode.ExistingFile
                    assert Path(dlg.directory().absolutePath()).samefile(folder),(name,dlg.directory().absolutePath(),str(folder))
                    views=[v for v in dlg.findChildren(QAbstractItemView) if isinstance(v,(QTreeView,QListView)) and v.isVisible()]
                    assert len(views)>=2,[(v.objectName(),v.isVisible()) for v in dlg.findChildren(QAbstractItemView)]
                    for v in views:
                        for group in (QPalette.ColorGroup.Active,QPalette.ColorGroup.Inactive):
                            p=v.palette();R=QPalette.ColorRole
                            assert p.color(group,R.Base)==QColor(t["field"]),(name,v.objectName(),p.color(group,R.Base).name())
                            assert p.color(group,R.Text)==QColor(t["text"]),(name,v.objectName(),p.color(group,R.Text).name())
                            assert contrast(p.color(group,R.Text),p.color(group,R.Base))>=4.5
                            assert contrast(p.color(group,R.HighlightedText),p.color(group,R.Highlight))>=4.5
                    wait_selection(dlg)
                    if mode=="light" and name in ("Midnight Glass","ЕЦТ Classic"):
                        assert dlg.grab().save(str(Path(path).parent/("picker-dark.png" if name=="Midnight Glass" else "picker-light.png")))
                    assert Path(dlg.selectedFiles()[0]).samefile(mp4),(name,dlg.selectedFiles(),str(mp4))
                    dlg.reject();dlg.deleteLater();app.processEvents()
                    cases.append([mode,name])
            # Exercise the actual upload handler, once cancelled and once accepted.
            for accept in (False,True):
                deadline=time.monotonic()+10
                def finish(accept=accept):
                    modal=app.activeModalWidget()
                    if isinstance(modal,QFileDialog):
                        if accept and time.monotonic()<deadline:
                            if select_loaded_file(modal):modal.accept()
                        else:modal.reject()
                timer=QTimer(w);timer.timeout.connect(finish);timer.start(100)
                w.pick_upload();timer.stop()
                assert len(calls)==int(accept),calls
            assert Path(calls[0][0]).samefile(mp4) and calls[0][1:]==("2026-12-25",False),calls
            error=updater.UpdateNetworkError("Не удалось подтвердить SSL-сертификат сервера.")
            w.switch_page(2);w.update_finished(None,error,"manual");assert not w.browser_update_btn.isHidden()
            w.update_finished(None,ValueError("Некорректная контрольная сумма"),"download");assert w.browser_update_btn.isHidden()
            w.update_finished(None,error,"download");assert not w.browser_update_btn.isHidden()
            w.unregister_hotkeys();w.tray.hide();w.panel.close();w.hide()
            # Exercise the real Windows path independent of OpenSSL.
            raw=bytearray();updater._winhttp_transfer(updater.MANIFEST,False,raw.extend,None)
            assert len(raw)<32768 and json.loads(raw)["channel"]=="beta"
            import hashlib
            package=json.loads(raw)
            assert package["version"]=="2.3.8"
            digest=hashlib.sha256();size=[0]
            def check_chunk(chunk):
                size[0]+=len(chunk);assert size[0]<=package["size"];digest.update(chunk)
            updater._winhttp_transfer(package["url"],True,check_chunk,None)
            assert digest.hexdigest()==package["sha256"] and size[0]==package["size"]
            result={"ok":True,"theme_system_pairs":cases,"file_filter":True,"cancel_no_queue":True,"accepted_original_path":True,"browser_fallback":True,"winhttp_verified_manifest":True,"winhttp_verified_asset":True}
    except BaseException as e:result.update(error=str(e),traceback=traceback.format_exc())
    Path(path).write_text(json.dumps(result,ensure_ascii=False),encoding="utf-8")
    return 0 if result["ok"] else 1

