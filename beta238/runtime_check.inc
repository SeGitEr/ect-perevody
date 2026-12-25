def recording_target_check(mode,path):
    import traceback
    result={"ok":False}
    try:
        app=QApplication(["region-check"]);app.setQuitOnLastWindowClosed(False)
        import types
        root=Path(path).parent/"region-check-data";root.mkdir(exist_ok=True)
        old.ROOT=root;old.CONFIG=root/"config.json";old.DEFAULTS["folder"]=str(root/"recordings")
        left=(-1366,0,1366,768);right=(0,0,2560,1440)
        global recording_displays
        displays=[(None,left,2,False),(None,right,1,True)]
        recording_displays=lambda:displays
        region=(-1200,100,800,500)
        window=Main();window.cloud_timer.stop();window.update_timer_check.stop()
        if mode=="--region-check-write":
            window._record_area_pending=True;window._record_area_visible=False
            window.record_area_overlay=types.SimpleNamespace(layout=tuple(sorted((left,right))),deleteLater=lambda:None)
            window.finish_record_area(region)
            assert window.region==region and window.validate_record_display()
            saved=record_target_path().read_bytes()
            window._record_area_pending=True;window.record_area_overlay=None
            window.finish_record_area(None)
            assert record_target_path().read_bytes()==saved
        elif mode=="--region-check-read":
            assert window.region==region and window.record_area_layout==tuple(sorted((left,right))) and window.record_display is None
            assert window.validate_record_display()
            assert "восстановлена" in window.status.text()
        elif mode=="--region-check-full":
            displays[:]=[(None,left,2,True)]
            window.full_screen()
            assert window.region==left and window.record_display==left and window.record_area_layout is None
        else:
            assert window.region==left and window.record_display==left and window.record_area_layout is None
            assert window.validate_record_display()
        window.unregister_hotkeys();window.tray.hide();window.panel.close();window.hide()
        result={"ok":True,"mode":mode,"region":window.region}
    except BaseException as e:result.update(error=str(e),traceback=traceback.format_exc())
    Path(path).write_text(json.dumps(result,ensure_ascii=False),encoding="utf-8")
    return 0 if result["ok"] else 1
