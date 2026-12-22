def monitor_ui_check(path):
    import traceback
    result={"ok":False}
    try:
        app=QApplication(["monitor-check"])
        actual=recording_displays()
        for screen,bounds,number,primary in actual:
            pix=display_pixmap(bounds)
            assert (pix.width(),pix.height())==bounds[2:]
        screen=app.primaryScreen()
        fixtures=[(screen,(0,0,1920,1080),1,True),(screen,(-2560,-200,2560,1440),2,False)]
        def preview(bounds):
            pix=QPixmap(192,108);pix.fill(QColor("red" if bounds[0]<0 else "blue"));return pix
        dlg=RecordMonitorDialog(None,fixtures,"full",preview)
        assert dlg.list.count()==2 and not dlg.list.item(1).icon().isNull()
        dlg.list.setCurrentRow(1);dlg.choose();assert dlg.chosen==fixtures[1];dlg.close()
        pix=preview(fixtures[1][1]);overlay=RecordingAreaOverlay(screen,fixtures[1][1],pix)
        overlay.resize(1280,720);overlay.selection=QRect(50,20,100,60);selected=[]
        overlay.finished.connect(selected.append);overlay.save_selection()
        assert selected==[(-2460,-160,200,120)],selected
        assert physical_selection((1920,0,2560,1440),1280,720,50,20,150,80)==(2020,40,200,120)
        assert physical_selection((0,-1080,1920,1080),1920,1080,-15,-15,100,100)==(0,-1080,100,100)
        result={"ok":True,"actual_monitor_count":len(actual),"native_preview":True,"second_monitor_selection":True,"negative_origin":True,"mixed_scaling":True}
    except BaseException as exc:result.update(error=str(exc),traceback=traceback.format_exc())
    Path(path).write_text(json.dumps(result,ensure_ascii=False),encoding="utf-8")
    return 0 if result["ok"] else 1

