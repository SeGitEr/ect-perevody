def montage_check(path):
    import tempfile,traceback,hashlib
    result={"ok":False}
    try:
        app=QApplication(["montage-check","-platform","offscreen"]);app.setQuitOnLastWindowClosed(False)
        with tempfile.TemporaryDirectory(prefix="ECT-montage-") as tmp:
            root=Path(tmp);old.ROOT=root;old.CONFIG=root/"config.json";old.DEFAULTS["folder"]=str(root/"recordings")
            w=Main();w.cloud_timer.stop();w.update_timer_check.stop();w.check_updates=lambda *a:None;w.start_cloud=lambda:None
            w.show();app.processEvents()
            assert not w.speech_state.isVisible() and not w.speech_stop_btn.isVisible() and not w.panel.speech_badge.isVisible()
            assert not speech_root().exists() and not w.speech_armed and w.speech_job is None
            result["hidden_default"]=True
            credential=speech_password("test-password")
            assert speech_password_ok("test-password",credential) and not speech_password_ok("wrong-password",credential)
            assert "test-password" not in json.dumps(credential);result["password"]=True
            folder=root/"recordings";folder.mkdir(exist_ok=True,parents=True);src=folder/"2026-01-01_fixture_ЕЦТ_Переводы.mp4";ffmpeg=Path(sys._MEIPASS)/"ffmpeg.exe"
            cmd=[str(ffmpeg),"-hide_banner","-loglevel","error","-f","lavfi","-i","testsrc2=s=160x90:r=15:d=4","-f","lavfi","-i","sine=frequency=250:duration=4","-c:v","libx264","-c:a","aac","-shortest",str(src)]
            media_process(cmd,threading.Event());original=hashlib.sha256(src.read_bytes()).hexdigest()
            out=edit_export(src,[(.3,1.3),(2,3.2)],.5,[.1,.1,.3,.3],ffmpeg,threading.Event())
            assert out.is_file() and 1.8<video_duration(out,ffmpeg)<2.7 and original==hashlib.sha256(src.read_bytes()).hexdigest()
            result["montage"]=True
            edit_project_write(src,[(.3,1.3),(2,3.2)],.5,[.1,.1,.3,.3]);assert len(edit_project_read(src,4)[0])==2
            d=VideoEditor(w,src);d.show()
            deadline=time.monotonic()+30
            while (not d.duration or d.preview.im.isNull()) and time.monotonic()<deadline:app.processEvents();time.sleep(.03)
            assert d.duration and not d.preview.im.isNull() and d.listing.count()==2 and d.export_btn.isEnabled()
            for theme in ("Aurora Flow","Neon Ribbon"):
                w.apply_theme(theme);d.setStyleSheet(stylesheet(theme));app.processEvents()
                assert d.grab().save(str(Path(path).with_name("montage-"+("light" if theme=="Aurora Flow" else "neon")+".png")))
            d.reject();result["editor_preview"]=True
            srt="1\n00:00:00,000 --> 00:00:01,000\nПривет мир\n\n"
            target=speech_publish(src,srt,"Привет мир",folder/"Расшифровки",threading.Event())
            assert "Привет мир" in (target/"Текст.txt").read_text(encoding="utf-8-sig")
            import zipfile
            with zipfile.ZipFile(target/"Расшифровка.docx") as z:assert "Привет мир" in z.read("word/document.xml").decode("utf-8") and z.testzip() is None
            result["transcript_formats"]=True
            # Verify actual bundled hashlib/zipfile imports without any network use.
            w.unregister_hotkeys();w.tray.hide();w.panel.close();w.hide()
            result["ok"]=True
    except BaseException:result["error"]=traceback.format_exc()
    Path(path).write_text(json.dumps(result,ensure_ascii=False),encoding="utf-8")
    return 0 if result["ok"] else 1

def speech_engine_check(path,wav):
    import tempfile,traceback
    result={"ok":False}
    try:
        with tempfile.TemporaryDirectory(prefix="ECT-speech-probe-") as tmp:
            root=Path(tmp);cancel=threading.Event();ffmpeg=Path(sys._MEIPASS)/"ffmpeg.exe"
            stage=root/"speech";speech_install(stage,cancel,lambda text:None);result["engine"]=True
            clip=root/"fixture.mp4"
            media_process([str(ffmpeg),"-hide_banner","-loglevel","error","-f","lavfi","-i","color=c=blue:s=160x90:r=10","-i",str(wav),"-c:v","libx264","-c:a","aac","-shortest",str(clip)],cancel,timeout=60)
            out=speech_transcribe(clip,stage,ffmpeg,cancel,"en",lambda text:None)
            txt=(out/"Текст.txt").read_text(encoding="utf-8-sig")
            assert "test" in txt.lower() or "record" in txt.lower(),txt
            result["recognition"]=True;result["ok"]=True
    except BaseException:result["error"]=traceback.format_exc()
    Path(path).write_text(json.dumps(result,ensure_ascii=False),encoding="utf-8")
    return 0 if result["ok"] else 1
