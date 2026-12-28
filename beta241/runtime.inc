def phase2_check(path):
    import tempfile,traceback
    result={"ok":False}
    try:
        app=QApplication(["phase2-check","-platform","offscreen"]);app.setQuitOnLastWindowClosed(False)
        with tempfile.TemporaryDirectory(prefix="ECT-workspace-") as tmp:
            root=Path(tmp);old.ROOT=root;old.CONFIG=root/"config.json";old.DEFAULTS["folder"]=str(root/"recordings")
            w=Main();w.cloud_timer.stop();w.update_timer_check.stop();w.check_updates=lambda *a:None;w.start_cloud=lambda:None
            w.show();w.resize(700,500);app.processEvents()
            w.drive.connected=lambda:True;w.refresh_cloud()
            assert w.history_btn.text()=="Библиотека" and w.queue_btn.text()=="Загрузки" and w.diag_btn.text()=="Диагностика"
            for theme in THEMES:
                w.theme_combo.setCurrentText(theme);app.processEvents()
                assert all(x.isVisible() for x in (w.history_btn,w.queue_btn,w.diag_btn,w.ready_btn,w.copy_btn))
                assert w.page_scrollers[0].verticalScrollBar().maximum()==0,w.page_scrollers[0].verticalScrollBar().maximum()
            w.theme_combo.setCurrentText("Aurora Flow");app.processEvents();assert w.grab().save(str(Path(path).with_name("workspace-preview.png")))
            result["workspace"]=True
            folder=Path(w.config["folder"]);folder.mkdir(exist_ok=True,parents=True);fixture=folder/"2026-01-01_fixture_ЕЦТ_Переводы.mp4"
            ffmpeg=Path(sys._MEIPASS)/"ffmpeg.exe"
            r=subprocess.run([str(ffmpeg),"-hide_banner","-loglevel","error","-f","lavfi","-i","color=c=blue:s=160x90:r=10:d=3","-c:v","libx264","-pix_fmt","yuv420p",str(fixture)],capture_output=True,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            assert r.returncode==0,r.stderr.decode("utf-8","replace")
            w.cloud_records.addItem("[TEST] cloud-fixture.mp4","cloud-fixture")
            errors=[]
            def library_probe():
                modal=app.activeModalWidget()
                try:
                    listing=modal.findChild(QListWidget,"unifiedList");source=modal.findChild(QComboBox,"unifiedSource")
                    assert listing.count()==2,listing.count()
                    source.setCurrentIndex(1);assert listing.count()==1 and modal.findChild(QPushButton,"unifiedTrim").isEnabled()
                    source.setCurrentIndex(2);assert listing.count()==1 and modal.findChild(QPushButton,"unifiedCopy").isEnabled()
                except BaseException as e:errors.append(str(e))
                finally:modal.reject()
            QTimer.singleShot(100,library_probe);w.show_history();assert not errors,errors;result["unified_library"]=True
            original=fixture.read_bytes();out=trim_copy(fixture,.5,1.8,ffmpeg,threading.Event());assert out.is_file() and fixture.read_bytes()==original and .9<video_duration(out,ffmpeg)<1.6;result["trim"]=True
            im=QImage(100,100,QImage.Format.Format_ARGB32);im.fill(QColor("white"));canvas=AnnotationCanvas(im);canvas.tool="cover";canvas.apply(QPoint(10,10),QPoint(40,40));assert canvas.image.pixelColor(20,20)==QColor("#131722");assert im.pixelColor(20,20)==QColor("white");canvas.undo();assert canvas.image.pixelColor(20,20)==QColor("white");result["annotation"]=True
            editor=ScreenshotEditor(w,im);editor.show();app.processEvents();assert editor.grab().save(str(Path(path).with_name("editor-preview.png")));editor.close()
            w.unregister_hotkeys();w.tray.hide();w.panel.close();w.hide()
            result["ok"]=True
    except BaseException:result["error"]=traceback.format_exc()
    Path(path).write_text(json.dumps(result,ensure_ascii=False),encoding="utf-8")
    return 0 if result["ok"] else 1
