def studio_layout_check(path):
    import tempfile,traceback,types
    result={"ok":False}
    try:
        app=QApplication(["studio-layout-check","-platform","offscreen"]);app.setQuitOnLastWindowClosed(False)
        with tempfile.TemporaryDirectory(prefix="ECT-new-studio-") as tmp:
            root=Path(tmp);old.ROOT=root;old.CONFIG=root/"config.json";old.DEFAULTS["folder"]=str(root/"recordings")
            w=Main();w.cloud_timer.stop();w.update_timer_check.stop();w.check_updates=lambda *a:None;w.start_cloud=lambda:None
            w.show();app.processEvents()
            w.resize(920,570);w.drive.connected=lambda:True;w.cloud_records.addItem("[TEST] 2026-12-28_10-09-56_ЕЦТ_Переводы.mp4","fixture");w.refresh_cloud();app.processEvents()
            tested=[]
            for theme in THEMES:
                w.theme_combo.setCurrentText(theme)
                for width,height in ((920,570),(720,500)):
                    w.resize(width,height);app.processEvents()
                    assert w.studio_rail.isVisible() and w.record_studio.isVisible() and w.cloud_studio.isVisible()
                    p=w.record_studio.mapTo(w,QPoint(0,0));q=w.cloud_studio.mapTo(w,QPoint(0,0))
                    assert q.x()>=p.x()+w.record_studio.width(),(theme,width,p.x(),q.x(),w.record_studio.width())
                    assert abs(p.y()-q.y())<=2
                    assert w.studio_rail.mapTo(w,QPoint(0,0)).x()+w.studio_rail.width()<=p.x()
                    assert w.start_btn.text()=="Начать" and w.copy_btn.text()=="Копировать ссылку" and w.copy_btn.isVisible()
                    assert w.page_scrollers[0].verticalScrollBar().maximum()==0,(theme,width,w.page_scrollers[0].verticalScrollBar().maximum())
                    assert w.copy_btn.mapTo(w,QPoint(0,0)).y()+w.copy_btn.height()<w.footer.mapTo(w,QPoint(0,0)).y()
                    tested.append([theme,width,height])
                    if width==920 and theme in ("Aurora Flow","Neon Ribbon"):
                        assert w.grab().save(str(Path(path).with_name("studio-light.png" if theme=="Aurora Flow" else "studio-neon.png")))
            w.tabs[1].click();app.processEvents();assert w.pages.currentIndex()==1 and w.window_heading.text()=="Google Drive"
            w.tabs[2].click();app.processEvents();assert w.pages.currentIndex()==2 and w.capture_panel_mode.isVisible()
            w.tabs[0].click();app.processEvents();assert w.pages.currentIndex()==0;result["layout_cases"]=tested
            # Journal is local and can be reopened after a fresh load.
            p=root/"recordings"/"fixture.mp4";p.parent.mkdir(exist_ok=True);jp=journal_path(p)
            write_journal(jp,{"version":1,"text":"Проверка заметок","markers":[]});append_marker(jp,15,"Начало диалога")
            w.open_notes(p);app.processEvents();note=next(iter(w.note_windows.values()));assert note.editor.toPlainText()=="Проверка заметок" and note.marker_list.count()==1
            note.editor.setPlainText("Новая заметка");assert note.flush();note.close();app.processEvents()
            assert read_journal(jp)["text"]=="Новая заметка" and read_journal(jp)["markers"][0]["sec"]==15
            # Verify marker timestamps exclude paused time without audio/capture hardware.
            w.recorder=types.SimpleNamespace(final_path=p,paused=False);w._active_start=time.monotonic()-21;w._pause_start=None;w._paused_elapsed=5;w.add_marker("Важный момент");w.recorder=None
            assert 15<=read_journal(jp)["markers"][-1]["sec"]<=17
            result["journal"]=True
            # No-panel preference must not hide the only stop control.
            w.config["panel_capture_mode"]=2;actions=w.hotkey_actions;w.hotkey_actions={1:(lambda:None,"Стоп","alt+v")}
            w.panel.show_for_record();assert not w.panel.isVisible()
            w.hotkey_actions={};w.panel.show_for_record();assert w.panel.isVisible()
            w.hotkey_actions=actions;w.panel.hide();result["panel_guard"]=True
            result["panel_affinity_api"]=panel_exclusion(w.panel.winId(),True);panel_exclusion(w.panel.winId(),False)
            w.unregister_hotkeys();w.tray.hide();w.panel.close();w.hide()
            result["ok"]=True
    except BaseException:result["error"]=traceback.format_exc()
    Path(path).write_text(json.dumps(result,ensure_ascii=False),encoding="utf-8")
    return 0 if result["ok"] else 1
